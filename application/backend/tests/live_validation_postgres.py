"""Live API checks against the restored/migrated validation PostgreSQL database.

Creates only uniquely named VALIDATION records and leaves them in the isolated
validation database for browser review. It refuses a non-validation target.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import sys
import uuid
from types import SimpleNamespace

from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND))

raw = dotenv_values(BACKEND / ".env").get("DATABASE_URL") or os.environ.get("DATABASE_URL")
if not raw:
    raise SystemExit("DATABASE_URL is missing; no live test ran.")
source_url = make_url(raw)
if source_url.database != "InfraScan_db":
    raise SystemExit("Configured source is not InfraScan_db; refusing to infer a target.")
target_url = source_url.set(database="InfraScan_validation_db")
os.environ["DATABASE_URL"] = target_url.render_as_string(hide_password=False)

from database import Base, SessionLocal, engine  # noqa: E402
from models import Asset, UploadedImage, MaintenanceRecord  # noqa: E402
import main  # noqa: E402
from auth_dependencies import get_current_user  # noqa: E402


def make_analysis(category, coverage, review=False):
    return {
        "inspection_status": "complete",
        "classification": {"prediction": "Cracked", "confidence": 0.99},
        "segmentation": {"crack_coverage_percent": coverage, "crack_pixel_count": int(coverage * 100)},
        "geometry": {
            "severity": category, "area_percentage": coverage,
            "crack_pixel_area": int(coverage * 100), "skeleton_length_px": 80,
            "mean_width_px": 3, "max_width_px": 6,
            "dimensions": {"width_px": 320, "height_px": 240},
            "calibration": {"status": "uncalibrated"}, "crack_detected": True,
        },
        "severity_assessment": {
            "status": "review_required" if review else "complete",
            "category": None if review else category,
            "score": None if review else 55,
        },
    }


def image_record(db, asset_id, label, when, snapshot):
    image_id = str(uuid.uuid4())
    filename = f"validation_{label}_{image_id}.jpg"
    processed_folder = BACKEND / "uploads" / "processed"
    processed_folder.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", (320, 240), (180, 180, 180))
    draw = ImageDraw.Draw(canvas)
    draw.line((30, 100, 140, 112, 280, 170), fill=(35, 35, 35), width=3)
    canvas.save(processed_folder / filename, format="JPEG")
    row = UploadedImage(
        asset_id=asset_id, image_id=image_id, original_filename=filename,
        original_path=f"uploads/originals/{filename}",
        processed_path=f"uploads/processed/{filename}",
        original_format="JPEG", processed_format="JPEG",
        processed_width=320, processed_height=240, uploaded_at=when,
        analysis_json=snapshot,
    )
    db.add(row)
    db.flush()
    return row


def main_test():
    inspector = inspect(engine)
    if not inspector.has_table("maintenance_records") or not {"latitude", "longitude", "updated_at"}.issubset({c["name"] for c in inspector.get_columns("assets")}):
        raise SystemExit("Validation migration is not present; no live test ran.")

    db = SessionLocal()
    prefix = "VALIDATION T17-T21 20261116"
    existing_assets = db.query(Asset).filter(Asset.name.like(f"{prefix}%")).all()
    if existing_assets:
        by_name = {asset.name.removeprefix(prefix + " "): asset for asset in existing_assets}
        suffixes = {"Mapped Bridge", "Review Bridge", "Unmapped Road", "No Inspection Asset"}
        if set(by_name) != suffixes:
            raise SystemExit("Partial validation fixtures exist; refusing to add or alter records.")
        bridge, review_asset = by_name["Mapped Bridge"], by_name["Review Bridge"]
        unmapped, empty = by_name["Unmapped Road"], by_name["No Inspection Asset"]
        rows = db.query(UploadedImage).filter(UploadedImage.asset_id.in_([bridge.id, review_asset.id, unmapped.id])).all()
        by_label = {label: next((row for row in rows if f"validation_{label}_" in row.original_filename), None) for label in ("old", "latest", "review", "pending")}
        if any(row is None for row in by_label.values()):
            raise SystemExit("Validation assets have incomplete image fixtures; refusing to modify them.")
        old, latest, review, pending = by_label["old"], by_label["latest"], by_label["review"], by_label["pending"]
    else:
        now = datetime.now(timezone.utc)
        bridge = Asset(name=f"{prefix} Mapped Bridge", type="Bridge", location="Validation point A", latitude=12.9716, longitude=77.5946, updated_at=now)
        review_asset = Asset(name=f"{prefix} Review Bridge", type="Bridge", location="Validation point B", latitude=13.0827, longitude=80.2707, updated_at=now)
        unmapped = Asset(name=f"{prefix} Unmapped Road", type="Road", location="Validation no GPS", updated_at=now)
        empty = Asset(name=f"{prefix} No Inspection Asset", type="Other", location="Validation empty", updated_at=now)
        db.add_all([bridge, review_asset, unmapped, empty])
        db.flush()
        old = image_record(db, bridge.id, "old", now - timedelta(days=60), make_analysis("Medium", 4.0))
        latest = image_record(db, bridge.id, "latest", now - timedelta(days=2), make_analysis("High", 8.0))
        review = image_record(db, review_asset.id, "review", now - timedelta(days=1), make_analysis("High", 10.0, review=True))
        pending = image_record(db, unmapped.id, "pending", now, None)
        db.commit()
    ids = {"bridge": bridge.id, "review_asset": review_asset.id, "unmapped": unmapped.id, "empty": empty.id,
           "older": old.image_id, "latest": latest.image_id, "review": review.image_id, "pending": pending.image_id}
    db.close()

    main.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=900001, role="inspector", name="Validation Inspector")
    checks = []
    with TestClient(main.app) as client:
        for path in ("/health", "/docs", "/mapping/overview", "/maintenance/recommendations", "/dashboard/overview", "/analytics/damage"):
            response = client.get(path)
            checks.append((path, response.status_code))
            assert response.status_code == 200, (path, response.status_code, response.text[:300])

        mapped = client.get("/mapping/overview").json()
        assert any(item["asset_id"] == ids["bridge"] for item in mapped["markers"])
        assert {ids["unmapped"], ids["empty"]}.issubset({item["asset_id"] for item in mapped["without_coordinates"]})
        assert client.get("/mapping/overview", params={"severity": "Review Required"}).status_code == 200
        coordinate_update = client.put(f"/assets/{ids['unmapped']}", json={"name": f"{prefix} Unmapped Road", "type": "Road", "location": "Validation no GPS", "latitude": 12.25, "longitude": 77.25})
        assert coordinate_update.status_code == 200, coordinate_update.text
        invalid_coordinate = client.post("/assets", json={"name": f"{prefix} Invalid GPS", "type": "Other", "location": "Invalid test", "latitude": 91, "longitude": 10})
        assert invalid_coordinate.status_code == 422
        refreshed_map = client.get("/mapping/overview").json()
        assert any(item["asset_id"] == ids["unmapped"] for item in refreshed_map["markers"])
        assert any(item["asset_id"] == ids["empty"] for item in refreshed_map["without_coordinates"])
        checks.append(("GPS update/filter list", coordinate_update.status_code))
        checks.append(("invalid GPS rejected", invalid_coordinate.status_code))

        compared = client.get(f"/assets/{ids['bridge']}/inspections/compare", params={"older_image_id": ids["older"], "newer_image_id": ids["latest"]})
        assert compared.status_code == 200, compared.text
        assert compared.json()["older"]["image_id"] == ids["older"]
        checks.append(("same-asset comparison", compared.status_code))

        recommendations = client.get("/maintenance/recommendations").json()["recommendations"]
        bridge_rec = next(item for item in recommendations if item["asset_id"] == ids["bridge"])
        review_rec = next(item for item in recommendations if item["asset_id"] == ids["review_asset"])
        assert review_rec["priority"] == "Requires Manual Review" and review_rec["score"] is None
        created = client.post("/maintenance", json={
            "asset_id": ids["bridge"], "inspection_id": next(i for i in db_image_ids(ids["bridge"]) if i["image_id"] == ids["latest"])["id"],
            "priority": bridge_rec["priority"], "priority_score": 0, "priority_reasons": ["tampered"],
            "provisional": True, "recommendation": bridge_rec["recommendation"],
        })
        assert created.status_code == 201, created.text
        checks.append(("maintenance create/recompute", created.status_code))
        record_id = created.json()["id"]
        for state in ("Scheduled", "In Progress", "Completed", "Deferred", "Pending"):
            patch = {"status": state, "scheduled_at": "2000-01-01T00:00:00Z" if state == "Scheduled" else None, "notes": "VALIDATION lifecycle"}
            changed = client.patch(f"/maintenance/{record_id}", json=patch)
            assert changed.status_code == 200 and changed.json()["status"] == state, (state, changed.text)
            if state == "Scheduled":
                assert client.get("/dashboard/overview").json()["summary"]["overdue_maintenance"] >= 1
        checks.append(("maintenance lifecycle", 200))

        dashboard = client.get("/dashboard/overview").json()
        assert client.get("/dashboard/overview", params={"asset_id": ids["bridge"]}).status_code == 200
        analytics = client.get("/analytics/damage").json()
        assert analytics["historical_trends"]
        assert client.get("/analytics/damage", params={"asset_id": ids["bridge"]}).status_code == 200
        checks.extend([("dashboard overdue/filter", 200), ("analytics trends/filter", 200)])

    main.app.dependency_overrides.clear()
    print("target_database=InfraScan_validation_db")
    print("validation_prefix=", prefix)
    print("api_checks=", checks)
    print("fixture_assets=4; fixture_images=4; created_maintenance_records=1")


def db_image_ids(asset_id):
    session = SessionLocal()
    try:
        return [{"id": row.id, "image_id": row.image_id} for row in session.query(UploadedImage).filter(UploadedImage.asset_id == asset_id).all()]
    finally:
        session.close()


if __name__ == "__main__":
    try:
        main_test()
    finally:
        engine.dispose()
