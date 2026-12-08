"""Explicit live RBAC integration pass for the isolated validation database.

Run from the application root with a local validation-only test password in
backend/.env.validation-test (or INFRASCAN_VALIDATION_TEST_PASSWORD).
Creates uniquely labeled records and leaves them in InfraScan_validation_db
for browser validation. It never updates or deletes pre-existing rows.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from uuid import uuid4
import os
import sys

from dotenv import dotenv_values
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker


BACKEND = Path(__file__).resolve().parents[1]
CONFIG = dotenv_values(BACKEND / ".env")
DATABASE_URL = CONFIG.get("DATABASE_URL")
if not DATABASE_URL:
    raise SystemExit("backend/.env must explicitly configure the validation database; refusing to continue.")
CONFIG_URL = make_url(DATABASE_URL)
if CONFIG_URL.database != "InfraScan_validation_db":
    raise SystemExit("backend/.env must target InfraScan_validation_db; refusing to connect.")
OVERRIDE = os.environ.get("DATABASE_URL")
if OVERRIDE is not None:
    OVERRIDE_URL = make_url(OVERRIDE)
    if OVERRIDE_URL.database != "InfraScan_validation_db" or OVERRIDE_URL != CONFIG_URL:
        raise SystemExit("DATABASE_URL override must exactly match backend/.env validation target; refusing to connect.")
TEST_CONFIG = dotenv_values(BACKEND / ".env.validation-test")
PASSWORD = os.environ.get("INFRASCAN_VALIDATION_TEST_PASSWORD") or TEST_CONFIG.get("INFRASCAN_VALIDATION_TEST_PASSWORD")
if not PASSWORD or len(PASSWORD.encode("utf-8")) < 32:
    raise SystemExit("A local validation-only test password of at least 32 bytes is required.")
os.environ["DATABASE_URL"] = DATABASE_URL
os.chdir(BACKEND)
sys.path.insert(0, str(BACKEND))

import main  # noqa: E402
from auth_utils import hash_password  # noqa: E402
from database import engine  # noqa: E402
from models import Asset, UploadedImage  # noqa: E402
from user_models import User  # noqa: E402
from rbac import canonical_role  # noqa: E402


SESSION = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
# Verify the server-selected database before any schema inspection or writes.
with engine.connect() as connection:
    ACTIVE_DATABASE = connection.execute(text("SELECT current_database()")).scalar_one()
if ACTIVE_DATABASE != "InfraScan_validation_db":
    raise SystemExit("Active PostgreSQL database is not InfraScan_validation_db; refusing schema inspection or writes.")
if not inspect(engine).has_table("engineering_reviews"):
    raise SystemExit("Assignment/review migration is missing from InfraScan_validation_db.")

RUN_ID = uuid4().hex[:8]
PREFIX = f"VALIDATION RBAC {RUN_ID}"
ROLE_VALUES = {
    "civil": "Civil Engineer",
    "inspector": "Infrastructure Inspector",
    "inspector2": "Infrastructure Inspector",
    "maintenance": "Maintenance Engineer",
    "manager": "Infrastructure Manager",
    "admin": "Administrator",
    "viewer": "viewer",
    "reviewer": "reviewer",
    "legacy_inspector": "inspector",
    "legacy_admin": "admin",
}


def analysis(severity: str, coverage: float) -> dict:
    return {
        "inspection_status": "validation_fixture_only",
        "fixture_provenance": "synthetic_test_fixture_not_model_inference",
        "classification": {"prediction": "Cracked", "confidence": 0.96},
        "segmentation": {"crack_coverage_percent": coverage, "crack_pixel_count": 100},
        "geometry": {
            "severity": severity, "area_percentage": coverage, "crack_pixel_area": 80,
            "skeleton_length_px": 40, "mean_width_px": 2, "max_width_px": 4,
            "dimensions": {"width_px": 320, "height_px": 240},
            "calibration": {"status": "uncalibrated"},
        },
        "severity_assessment": {"category": severity, "status": "complete", "score": 60},
    }


def make_image(asset: Asset, slug: str, timestamp: datetime, snapshot: dict, owner_id: int) -> UploadedImage:
    return UploadedImage(
        asset_id=asset.id, image_id=f"{slug}-{RUN_ID}",
        original_filename=f"{PREFIX} {slug}.jpg",
        original_path="validation-only/not-present.jpg",
        processed_path="validation-only/not-present.jpg",
        original_format="JPEG", processed_format="JPEG",
        processed_width=320, processed_height=240, uploaded_by_id=owner_id,
        uploaded_at=timestamp, analysis_json=snapshot,
    )


def require(label: str, condition: bool, detail: str = "") -> None:
    if not condition:
        raise AssertionError(f"{label}: {detail}")
    RESULTS.append(label)


RESULTS: list[str] = []
db = SESSION()
users: dict[str, User] = {}
for slug, role in ROLE_VALUES.items():
    email = f"rbac-val-{RUN_ID}-{slug}@example.com"
    user = User(name=f"{PREFIX} {slug}", email=email, hashed_password=hash_password(PASSWORD), role=role, is_active=True)
    db.add(user)
    db.flush()
    users[slug] = user
inactive_inspector = User(
    name=f"{PREFIX} inactive Inspector", email=f"rbac-val-{RUN_ID}-inactive@example.com",
    hashed_password=hash_password(PASSWORD), role="Infrastructure Inspector", is_active=False,
)
db.add(inactive_inspector)
now = datetime.now(timezone.utc)
asset = Asset(name=f"{PREFIX} Assigned Bridge", type="Bridge", location="Validation site A", latitude=12.5, longitude=77.5)
unassigned_asset = Asset(name=f"{PREFIX} Unassigned Road", type="Road", location="Validation site B", latitude=13.5, longitude=78.5)
db.add_all([asset, unassigned_asset])
db.flush()
older = make_image(asset, "older", now - timedelta(days=30), analysis("Medium", 4), users["manager"].id)
newer = make_image(asset, "newer", now - timedelta(days=1), analysis("High", 8), users["manager"].id)
foreign = make_image(unassigned_asset, "foreign", now, analysis("High", 8), users["manager"].id)
db.add_all([older, newer, foreign])
db.commit()
ids = {"asset": asset.id, "unassigned_asset": unassigned_asset.id, "older": older.id, "newer": newer.id,
       "foreign": foreign.id, "inactive_inspector": inactive_inspector.id}
ids.update({f"{slug}_user": user.id for slug, user in users.items()})
immutable_analysis = deepcopy(newer.analysis_json)
db.close()

# Disable model inference for the generated sample upload only.
main.HAS_ML = False
client = TestClient(main.app)
tokens: dict[str, tuple[dict[str, str], dict]] = {}
for slug in ROLE_VALUES:
    response = client.post("/auth/login", data={
        "username": f"rbac-val-{RUN_ID}-{slug}@example.com", "password": PASSWORD,
    })
    require(f"login {slug}", response.status_code == 200, response.text[:200])
    result = response.json()
    tokens[slug] = ({"Authorization": f"Bearer {result['access_token']}"}, result)

canonical = {
    "civil": "Civil Engineer", "inspector": "Infrastructure Inspector",
    "maintenance": "Maintenance Engineer", "manager": "Infrastructure Manager",
    "admin": "Administrator", "viewer": "Legacy Viewer", "reviewer": "Legacy Reviewer",
    "legacy_inspector": "Infrastructure Inspector", "legacy_admin": "Administrator",
}
for slug, role in canonical.items():
    require(f"effective login role {slug}", tokens[slug][1]["role"] == role)
require("Civil upload without assigned-work administration", "images.upload" in tokens["civil"][1]["permissions"]
        and "analysis.run" not in tokens["civil"][1]["permissions"]
        and "assignments.view_assigned" not in tokens["civil"][1]["permissions"]
        and "inspections.assign" not in tokens["civil"][1]["permissions"])
require("Inspector can view assigned work", "assignments.view_assigned" in tokens["inspector"][1]["permissions"])

admin = tokens["admin"][0]
manager = tokens["manager"][0]
inspector = tokens["inspector"][0]
inspector2 = tokens["inspector2"][0]
civil = tokens["civil"][0]
maintenance = tokens["maintenance"][0]

require("admin user list", client.get("/admin/users", headers=admin).status_code == 200)
managed = client.post("/admin/users", headers=admin, json={
    "name": f"{PREFIX} managed account", "email": f"rbac-val-{RUN_ID}-managed@example.com",
    "password": PASSWORD, "role": "Civil Engineer",
})
require("admin creates user without returning secret", managed.status_code == 201 and "hashed_password" not in managed.json())
managed_id = managed.json()["id"]
inactive = client.patch(f"/admin/users/{managed_id}/status", headers=admin, json={"is_active": False})
require("admin deactivates test account", inactive.status_code == 200 and inactive.json()["is_active"] is False)
require("admin audit endpoint", client.get("/admin/audit-logs", headers=admin).status_code == 200)

require("manager assigns asset", client.post(f"/assets/{ids['asset']}/assignments", headers=manager,
        json={"inspector_user_id": ids["inspector_user"]}).status_code == 201)
require("manager assigns inspection", client.post(f"/inspections/{ids['older']}/assignment", headers=manager,
        json={"inspector_user_id": ids["inspector_user"]}).status_code == 201)
require("reject wrong-role Inspector target", client.post(f"/inspections/{ids['newer']}/assignment", headers=manager,
        json={"inspector_user_id": ids["civil_user"]}).status_code == 422)
require("reject inactive Inspector target", client.post(f"/inspections/{ids['newer']}/assignment", headers=manager,
        json={"inspector_user_id": ids["inactive_inspector"]}).status_code == 422)
require("inspection reassignment", client.post(f"/inspections/{ids['newer']}/assignment", headers=manager,
        json={"inspector_user_id": ids["inspector2_user"]}).status_code == 201)
require("inspection assignment removal", client.delete(f"/inspections/{ids['newer']}/assignment", headers=manager).status_code == 200)

visible_assets = client.get("/assets", headers=inspector)
asset_ids = {row["id"] for row in visible_assets.json()}
require("Inspector sees assigned asset only", visible_assets.status_code == 200 and ids["asset"] in asset_ids and ids["unassigned_asset"] not in asset_ids)
require("Inspector direct unassigned asset denial", client.get(f"/assets/{ids['unassigned_asset']}", headers=inspector).status_code == 403)
assigned_inspections = client.get("/inspections/assigned", headers=inspector)
require("Inspector assigned-inspection list", assigned_inspections.status_code == 200 and ids["older"] in {row["id"] for row in assigned_inspections.json()})
require("Inspector assigned analysis access", client.get(f"/images/newer-{RUN_ID}/analysis", headers=inspector).status_code == 200)
require("Inspector unassigned inspection denial", client.get(f"/images/foreign-{RUN_ID}/analysis", headers=inspector).status_code == 403)
image_bytes = BytesIO()
Image.new("RGB", (48, 48), "white").save(image_bytes, format="PNG")
file_bytes = image_bytes.getvalue()
denied_upload = client.post("/images/upload", headers=inspector, data={"asset_id": str(ids["unassigned_asset"])},
                            files={("file"): (f"{PREFIX} denied.png", file_bytes, "image/png")})
require("reject Inspector upload to unassigned asset", denied_upload.status_code == 403)
authorized_upload = client.post("/images/upload", headers=inspector,
    data={"asset_id": str(ids["asset"]), "inspection_id": str(ids["older"])},
    files={"file": (f"{PREFIX} upload.png", file_bytes, "image/png")})
require("authorized Inspector image upload", authorized_upload.status_code == 201, authorized_upload.text[:200])
uploaded_id = authorized_upload.json()["id"]
require("upload parent inspection linkage", authorized_upload.json().get("parent_inspection_id") == ids["older"])
civil_upload = client.post("/images/upload", headers=civil,
    data={"asset_id": str(ids["asset"])},
    files={"file": (f"{PREFIX} civil upload.png", file_bytes, "image/png")})
require("Civil Engineer can upload asset image", civil_upload.status_code == 201, civil_upload.text[:200])
require("Civil Engineer cannot run AI analysis", client.post(
    f"/images/{civil_upload.json()['id']}/inspect", headers=civil, json={}
).status_code == 403)

for decision in ("Approved", "Rejected", "Requires Changes"):
    response = client.post(f"/engineering-reviews/{ids['newer']}", headers=civil,
                           json={"decision": decision, "comments": f"{PREFIX} {decision}"})
    require(f"Civil submits {decision}", response.status_code == 201 and response.json()["decision"] == decision)
history = client.get(f"/engineering-reviews/{ids['newer']}/history", headers=civil)
require("engineering review history", history.status_code == 200 and len(history.json()) == 3)
verify_db = SESSION()
preserved_analysis = verify_db.query(UploadedImage).filter_by(id=ids["newer"]).first().analysis_json
verify_db.close()
require("AI analysis remains unchanged", preserved_analysis == immutable_analysis)
require("Manager cannot submit engineering review", client.post(f"/engineering-reviews/{ids['newer']}", headers=manager,
        json={"decision": "Approved"}).status_code == 403)
require("legacy Reviewer cannot submit engineering review", client.post(f"/engineering-reviews/{ids['newer']}", headers=tokens["reviewer"][0],
        json={"decision": "Approved"}).status_code == 403)

recommendations = client.get("/maintenance/recommendations", headers=manager)
suggestion = next(row for row in recommendations.json()["recommendations"] if row["asset_id"] == ids["asset"])
plan = client.post("/maintenance", headers=manager, json={
    "asset_id": ids["asset"], "inspection_id": ids["newer"], "priority": suggestion["priority"],
    "priority_score": 0, "priority_reasons": ["tampered"], "provisional": True,
    "recommendation": suggestion["recommendation"],
})
require("Manager creates maintenance plan", plan.status_code == 201, plan.text[:200])
maintenance_id = plan.json()["id"]
require("Manager assigns maintenance task", client.post(f"/maintenance/{maintenance_id}/assignment", headers=manager,
        json={"maintenance_engineer_user_id": ids["maintenance_user"]}).status_code == 201)
require("reject wrong-role Maintenance target", client.post(f"/maintenance/{maintenance_id}/assignment", headers=manager,
        json={"maintenance_engineer_user_id": ids["inspector_user"]}).status_code == 422)
work = client.get("/maintenance", headers=maintenance)
require("Engineer sees only assigned task", work.status_code == 200 and [row["id"] for row in work.json()["items"]] == [maintenance_id])
require("Engineer cannot assign tasks", client.post(f"/maintenance/{maintenance_id}/assignment", headers=maintenance,
        json={"maintenance_engineer_user_id": ids["maintenance_user"]}).status_code == 403)
scheduled = client.patch(f"/maintenance/{maintenance_id}", headers=maintenance, json={
    "status": "Scheduled", "scheduled_at": (now + timedelta(days=3)).isoformat(),
})
require("Engineer schedules task", scheduled.status_code == 200 and scheduled.json()["status"] == "Scheduled")
completed = client.patch(f"/maintenance/{maintenance_id}", headers=maintenance, json={
    "status": "Completed", "follow_up_inspection_id": uploaded_id, "notes": f"{PREFIX} completed",
})
require("Engineer completes task with follow-up", completed.status_code == 200
        and completed.json()["status"] == "Completed"
        and completed.json()["follow_up_inspection_id"] == uploaded_id
        and completed.json()["completed_at"] is not None)
require("Inspector cannot modify maintenance", client.patch(f"/maintenance/{maintenance_id}", headers=inspector,
        json={"status": "Deferred"}).status_code == 403)

for role_name, paths in {
    "inspector": ("/dashboard/overview", "/mapping/overview"),
    "civil": ("/dashboard/overview", "/analytics/damage"),
    "maintenance": ("/dashboard/overview", "/maintenance"),
    "manager": ("/dashboard/overview", "/analytics/damage", "/mapping/overview"),
    "admin": ("/dashboard/overview", "/analytics/damage", "/mapping/overview"),
}.items():
    for path in paths:
        require(f"{role_name} {path}", client.get(path, headers=tokens[role_name][0]).status_code == 200)
require("Manager denied admin API", client.get("/admin/users", headers=manager).status_code == 403)
require("Civil denied maintenance API", client.get("/maintenance", headers=civil).status_code == 403)
require("Inspector denied analytics API", client.get("/analytics/damage", headers=inspector).status_code == 403)
comparison = client.get(f"/assets/{ids['asset']}/inspections/compare", headers=manager, params={
    "older_image_id": f"older-{RUN_ID}", "newer_image_id": f"newer-{RUN_ID}",
})
require("same-asset historical comparison", comparison.status_code == 200)
require("Legacy Viewer has minimal permissions", client.get("/assets", headers=tokens["viewer"][0]).status_code == 200
        and client.get("/dashboard/overview", headers=tokens["viewer"][0]).status_code == 403
        and client.get("/ml/reports/summary", headers=tokens["viewer"][0]).status_code == 403)
require("Administrator reaches ML summary gate", client.get("/ml/reports/summary", headers=admin).status_code == 503)
require("legacy inspector alias", client.get("/inspections/assigned", headers=tokens["legacy_inspector"][0]).status_code == 200)
require("legacy admin alias", client.get("/admin/users", headers=tokens["legacy_admin"][0]).status_code == 200)
audit = client.get("/admin/audit-logs", headers=admin)
actions = [row["action"] for row in audit.json()]
require("audit captures sensitive workflow changes", audit.status_code == 200
        and "engineering_review.recorded" in actions and "maintenance.assigned" in actions
        and "user.deactivated" in actions)

print("target_database=InfraScan_validation_db")
print("validation_prefix=" + PREFIX)
for slug, role in ROLE_VALUES.items():
    email = f"rbac-val-{RUN_ID}-{slug}@example.com"
    canonical = canonical_role(role)
    print(f"test_account={email}; role={canonical}")
print("new_maintenance_id=" + str(maintenance_id))
print("new_uploaded_image_id=" + str(uploaded_id))
print(f"live_checks_passed={len(RESULTS)}")
for result in RESULTS:
    print("PASS " + result)
client.close()
engine.dispose()
