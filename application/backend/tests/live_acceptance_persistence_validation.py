"""Validation-only PostgreSQL CRUD and genuine inference acceptance pass.

Requires backend/.env to explicitly target InfraScan_validation_db and the
local backend/.env.validation-test password created by the RBAC harness.
Creates uniquely labelled validation records and never edits/deletes existing
assets, inspections, users, uploads, checkpoints, or datasets.
"""
from datetime import datetime, timezone
from pathlib import Path
import os
import re
import sys
from time import perf_counter

from dotenv import dotenv_values
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
APP = BACKEND.parent
CONFIG = dotenv_values(BACKEND / ".env")
url_text = CONFIG.get("DATABASE_URL")
if not url_text:
    raise SystemExit("backend/.env must explicitly configure the validation database.")
target_url = make_url(url_text)
if target_url.database != "InfraScan_validation_db":
    raise SystemExit("backend/.env must target InfraScan_validation_db; refusing database access.")
override = os.environ.get("DATABASE_URL")
if override is not None and make_url(override) != target_url:
    raise SystemExit("DATABASE_URL override differs from backend/.env; refusing database access.")
test_config = dotenv_values(BACKEND / ".env.validation-test")
password = os.environ.get("INFRASCAN_VALIDATION_TEST_PASSWORD") or test_config.get("INFRASCAN_VALIDATION_TEST_PASSWORD")
if not password or len(password.encode("utf-8")) < 32:
    raise SystemExit("A local validation-only test password of at least 32 bytes is required.")
run_id = os.environ.get("INFRASCAN_VALIDATION_RBAC_RUN_ID", "")
if not re.fullmatch(r"[a-f0-9]{8}", run_id):
    raise SystemExit("A valid eight-character validation run id is required.")
os.environ["DATABASE_URL"] = url_text
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

import main  # noqa: E402
from database import Base, engine  # noqa: E402
from models import Asset, UploadedImage  # noqa: E402
from user_models import Notification  # noqa: E402
from user_models import User  # noqa: E402

# Assert the server-selected database before schema inspection or DB/API tests.
with engine.connect() as connection:
    active_database = connection.execute(text("SELECT current_database()")).scalar_one()
if active_database != "InfraScan_validation_db":
    raise SystemExit("Active PostgreSQL database is not InfraScan_validation_db; refusing schema inspection or writes.")
inspector = inspect(engine)
missing_tables = sorted(set(Base.metadata.tables) - set(inspector.get_table_names()))
missing_columns = {
    table.name: sorted({column.name for column in table.columns} - {column["name"] for column in inspector.get_columns(table.name)})
    for table in Base.metadata.sorted_tables if table.name in inspector.get_table_names()
}
missing_columns = {name: columns for name, columns in missing_columns.items() if columns}
if missing_tables or missing_columns:
    raise SystemExit("Validation database schema is not ORM-compatible; refusing writes.")

Session = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
client = TestClient(main.app)
results: list[str] = []


def require(label: str, ok: bool) -> None:
    if not ok:
        raise AssertionError(label)
    results.append(label)


def login(role_slug: str) -> tuple[dict[str, str], dict]:
    response = client.post("/auth/login", data={
        "username": f"rbac-val-{run_id}-{role_slug}@example.com", "password": password,
    })
    require(f"login {role_slug}", response.status_code == 200)
    payload = response.json()
    return {"Authorization": f"Bearer {payload['access_token']}"}, payload


try:
    manager, _ = login("manager")
    inspector_headers, _ = login("inspector")
    civil, _ = login("civil")
    admin, _ = login("admin")

    # Full supported asset CRUD on a record created by this test only.
    scratch_payload = {
        "name": f"VALIDATION CRUD {run_id} {datetime.now(timezone.utc).strftime('%H%M%S%f')}",
        "type": "Bridge", "location": "Validation CRUD lifecycle", "latitude": 12.51, "longitude": 77.51,
    }
    created = client.post("/assets", headers=manager, json=scratch_payload)
    require("manager creates asset", created.status_code == 201)
    scratch_id = created.json()["id"]
    require("asset read-after-create", client.get(f"/assets/{scratch_id}", headers=manager).status_code == 200)
    forbidden_update = client.put(f"/assets/{scratch_id}", headers=inspector_headers, json={**scratch_payload, "name": "forbidden"})
    require("inspector asset update forbidden", forbidden_update.status_code == 403)
    updated_payload = {**scratch_payload, "name": scratch_payload["name"] + " Updated", "location": "Updated test location"}
    updated = client.put(f"/assets/{scratch_id}", headers=manager, json=updated_payload)
    require("manager updates asset", updated.status_code == 200 and updated.json()["name"] == updated_payload["name"])
    require("asset read-after-update", client.get(f"/assets/{scratch_id}", headers=manager).json()["location"] == "Updated test location")
    deleted = client.delete(f"/assets/{scratch_id}", headers=admin)
    require("admin deletes only this run's scratch asset", deleted.status_code == 200)
    require("asset read-after-delete is 404", client.get(f"/assets/{scratch_id}", headers=manager).status_code == 404)

    # Create a dedicated persistent asset and inspection using an existing
    # genuine project image and the actual configured inference pipeline.
    prefix = f"VALIDATION REAL INFERENCE {run_id}"
    asset_response = client.post("/assets", headers=manager, json={
        "name": prefix, "type": "Bridge", "location": "Validation site; test image only",
        "latitude": 12.52, "longitude": 77.52,
    })
    require("create genuine-inference validation asset", asset_response.status_code == 201)
    asset_id = asset_response.json()["id"]
    db = Session()
    inspector_user = db.query(User).filter_by(email=f"rbac-val-{run_id}-inspector@example.com").first()
    inspector_user_id = inspector_user.id if inspector_user else None
    db.close()
    require("resolve dedicated Inspector test account", inspector_user_id is not None)
    assignment = client.post(f"/assets/{asset_id}/assignments", headers=manager,
                             json={"inspector_user_id": inspector_user_id})
    require("manager assigns genuine-inference asset", assignment.status_code == 201)

    source_image = APP / "datasets" / "eg.jpg"
    if not source_image.is_file():
        raise SystemExit("The preserved project sample datasets/eg.jpg is not available.")
    source_bytes = source_image.read_bytes()
    upload_start = perf_counter()
    upload = client.post("/images/upload", headers=inspector_headers,
                         data={"asset_id": str(asset_id)},
                         files={"file": ("VALIDATION_REAL_eg.jpg", source_bytes, "image/jpeg")})
    upload_seconds = perf_counter() - upload_start
    require("upload genuine project image", upload.status_code == 201)
    image_id = upload.json()["image_id"]
    require("inspection row persists before analysis", upload.json().get("id") is not None)

    if not main.HAS_ML:
        raise SystemExit("The application ML pipeline is unavailable; upload was saved, no inference was marked successful.")
    inference_start = perf_counter()
    inference = client.post(f"/images/{image_id}/inspect", headers=inspector_headers)
    inference_seconds = perf_counter() - inference_start
    require("actual inference returns a structured result", inference.status_code == 200)
    output = inference.json()
    require("inference status is explicit", output.get("inspection_status") in {"complete", "partial"})
    require("classification state is explicit", output.get("model_availability", {}).get("classification") in {"available", "unavailable"})
    require("segmentation state is explicit", output.get("model_availability", {}).get("segmentation") in {"available", "unavailable"})
    require("detection state is explicit", output.get("model_availability", {}).get("detection") in {"available", "failed", "unavailable"})
    persisted = client.get(f"/images/{image_id}/analysis", headers=civil)
    require("Civil Engineer reads saved actual analysis", persisted.status_code == 200 and persisted.json().get("inspection_status") == output.get("inspection_status"))
    history = client.get("/images/history", headers=civil)
    require("Civil Engineer history includes actual validation inspection", history.status_code == 200 and image_id in {row.get("image_id") for row in history.json()})
    mapped = client.get("/mapping/overview", headers=inspector_headers)
    require("assigned Inspector mapping query succeeds", mapped.status_code == 200)
    analytics = client.get("/analytics/damage", headers=civil)
    require("Civil Engineer analytics query succeeds", analytics.status_code == 200)
    notifications = client.get("/notifications", headers=inspector_headers)
    require("notification read succeeds", notifications.status_code == 200)
    require("inspection completion notification persisted", any(
        row.get("inspection_id") == upload.json()["id"] for row in notifications.json().get("items", [])
    ))

    db = Session()
    saved = db.query(UploadedImage).filter_by(image_id=image_id).first()
    require("database readback preserves asset/user relationships", saved is not None and saved.asset_id == asset_id and saved.uploaded_by_id is not None and bool(saved.analysis_json))
    require("database readback preserves actual inference provenance", bool(saved and saved.analysis_json and saved.analysis_json.get("fixture_provenance") is None))
    require("uploaded and processed files persist", bool(saved and (BACKEND / saved.original_path).is_file() and (BACKEND / saved.processed_path).is_file()))
    event_key = f"inspection:{saved.id}:processed" if saved else ""
    require("notification row persists", bool(saved and db.query(Notification).filter_by(event_key=event_key).count() == 1))
    db.close()

    print("active_database=InfraScan_validation_db")
    print("schema_orm_parity=PASS")
    print(f"validation_asset={prefix}")
    print(f"validation_image={image_id}")
    print(f"inference_status={output['inspection_status']}")
    for name, state in output.get("model_availability", {}).items():
        print(f"model_{name}_status={state}")
    print(f"upload_api_seconds={upload_seconds:.6f}")
    print(f"inference_api_seconds={inference_seconds:.6f}")
    print(f"checks_passed={len(results)}")
    for result in results:
        print("PASS " + result)
finally:
    client.close()
    engine.dispose()
