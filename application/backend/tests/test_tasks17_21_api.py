"""Isolated API regression coverage for Tasks 17–21; uses SQLite only."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import ExitStack
from unittest.mock import patch
import numpy as np

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from PIL import Image
from io import BytesIO

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main
import auth_routes
import auth_dependencies
from database import Base
from models import Asset, UploadedImage, AssetAssignment, InspectionAssignment, EngineeringReview, MaintenanceRecord
from user_models import User, Notification
from auth_dependencies import get_current_user


def analysis(category="High", classification="Cracked", coverage=8.0, status="complete"):
    return {
        "inspection_status": status,
        "classification": {"prediction": classification},
        "segmentation": {"status": "available", "mask_dimensions": [100, 100], "crack_coverage_percent": coverage, "crack_pixel_count": 40},
        "geometry": {
            "status": "available",
            "severity": category, "area_percentage": coverage,
            "crack_pixel_area": int(coverage * 10), "skeleton_length_px": 20,
            "mean_width_px": 2, "max_width_px": 4,
            "dimensions": {"width_px": 100, "height_px": 100},
            "calibration": {"status": "uncalibrated"},
        },
        "severity_assessment": {"category": category, "status": "complete", "score": 60},
    }


class TaskApiIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        self.user = User(id=1, name="Test Inspector", email="test@example.invalid", hashed_password="unused", role="inspector")

        def db_override():
            session = self.Session()
            try:
                yield session
            finally:
                session.close()

        main.app.dependency_overrides[main.get_db] = db_override
        main.app.dependency_overrides[auth_routes.get_db] = db_override
        main.app.dependency_overrides[auth_dependencies.get_db] = db_override
        main.app.dependency_overrides[get_current_user] = lambda: self.user
        self.client = TestClient(main.app)
        self.seed()

    def tearDown(self):
        main.app.dependency_overrides.clear()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def seed(self):
        db = self.Session()
        db.add(self.user)
        self.manager = User(id=2, name="Test Manager", email="manager@example.invalid", hashed_password="unused", role="Infrastructure Manager", is_active=True)
        self.admin = User(id=3, name="Test Admin", email="admin@example.invalid", hashed_password="unused", role="Administrator", is_active=True)
        self.inactive_inspector = User(id=4, name="Inactive Inspector", email="inactive@example.invalid", hashed_password="unused", role="Infrastructure Inspector", is_active=False)
        self.wrong_role_user = User(id=5, name="Civil User", email="civil@example.invalid", hashed_password="unused", role="Civil Engineer", is_active=True)
        self.maintenance_engineer = User(id=6, name="Test Maintenance Engineer", email="maint@example.invalid", hashed_password="unused", role="Maintenance Engineer", is_active=True)
        self.inactive_maintenance_engineer = User(id=7, name="Inactive Maintenance Engineer", email="inactive-maint@example.invalid", hashed_password="unused", role="Maintenance Engineer", is_active=False)
        self.second_inspector = User(id=8, name="Second Inspector", email="inspector2@example.invalid", hashed_password="unused", role="Infrastructure Inspector", is_active=True)
        db.add_all([self.manager, self.admin, self.inactive_inspector, self.wrong_role_user,
                    self.maintenance_engineer, self.inactive_maintenance_engineer, self.second_inspector])
        self.asset = Asset(name="TEST Bridge A", type="Bridge", location="Test location", latitude=12.5, longitude=77.5)
        self.unmapped = Asset(name="TEST Bridge B", type="Bridge", location="No GPS")
        self.other = Asset(name="TEST Road C", type="Road", location="Other location", latitude=13.0, longitude=78.0)
        self.missing_severity_asset = Asset(name="TEST Tunnel D", type="Tunnel", location="Missing severity", latitude=14.0, longitude=79.0)
        db.add_all([self.asset, self.unmapped, self.other, self.missing_severity_asset])
        db.flush()
        now = datetime.now(timezone.utc)
        self.old = UploadedImage(
            asset_id=self.asset.id, image_id="test-old", original_filename="old.jpg",
            original_path="/test/old.jpg", processed_path="/test/old-p.jpg", original_format="JPEG",
            processed_format="JPEG", processed_width=100, processed_height=100,
            uploaded_at=now - timedelta(days=30), uploaded_by_id=self.user.id, analysis_json=analysis("Medium", coverage=5.0),
        )
        self.new = UploadedImage(
            asset_id=self.asset.id, image_id="test-new", original_filename="new.jpg",
            original_path="/test/new.jpg", processed_path="/test/new-p.jpg", original_format="JPEG",
            processed_format="JPEG", processed_width=100, processed_height=100,
            uploaded_at=now - timedelta(days=1), uploaded_by_id=self.user.id, analysis_json=analysis("High", coverage=8.0),
        )
        self.review = UploadedImage(
            asset_id=self.other.id, image_id="test-review", original_filename="review.jpg",
            original_path="/test/review.jpg", processed_path="/test/review-p.jpg", original_format="JPEG",
            processed_format="JPEG", processed_width=100, processed_height=100,
            uploaded_at=now, uploaded_by_id=self.user.id, analysis_json={**analysis("High"), "severity_assessment": {"status": "review_required", "category": None}},
        )
        self.pending = UploadedImage(
            asset_id=self.unmapped.id, image_id="test-pending", original_filename="pending.jpg",
            original_path="/test/pending.jpg", processed_path="/test/pending-p.jpg", original_format="JPEG",
            processed_format="JPEG", processed_width=100, processed_height=100,
            uploaded_at=now, uploaded_by_id=self.user.id, analysis_json=None,
        )
        missing_analysis = analysis()
        missing_analysis["geometry"]["severity"] = "Unavailable"
        missing_analysis["severity_assessment"] = {"status": "complete", "category": None}
        self.missing_severity = UploadedImage(
            asset_id=self.missing_severity_asset.id, image_id="test-missing-severity", original_filename="missing.jpg",
            original_path="/test/missing.jpg", processed_path="/test/missing-p.jpg", original_format="JPEG",
            processed_format="JPEG", processed_width=120, processed_height=120,
            uploaded_at=now, uploaded_by_id=self.user.id, analysis_json=missing_analysis,
        )
        db.add_all([self.old, self.new, self.review, self.pending, self.missing_severity])
        db.flush()
        db.add_all([
            InspectionAssignment(inspection_id=image.id, inspector_user_id=self.user.id, assigned_by_user_id=self.manager.id)
            for image in (self.old, self.new, self.review, self.pending, self.missing_severity)
        ])
        db.commit()
        self.inspector = self.user
        self.asset_id, self.unmapped_id, self.other_id = self.asset.id, self.unmapped.id, self.other.id
        self.missing_severity_asset_id = self.missing_severity_asset.id
        self.old_id, self.new_id, self.review_id = self.old.id, self.new.id, self.review.id
        self.pending_id = self.pending.id
        self.old_uuid, self.new_uuid, self.review_uuid = self.old.image_id, self.new.image_id, self.review.image_id
        db.close()

    def test_mapping_gps_validation_filters_and_unmapped_assets(self):
        self.user.role = "Infrastructure Manager"
        response = self.client.get("/mapping/overview")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["counts"], {"mapped_assets": 3, "assets_without_coordinates": 1})
        marker = next(item for item in payload["markers"] if item["asset_id"] == self.asset_id)
        self.assertEqual(marker["inspection"]["severity"], "High")
        self.assertTrue(marker["inspection"]["comparison_available"])
        self.assertIn("image_id=test-new", marker["inspection"]["detail_url"])
        self.assertEqual(payload["without_coordinates"][0]["asset_id"], self.unmapped_id)
        filtered = self.client.get("/mapping/overview", params={"severity": "Review Required"})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual([row["inspection"]["severity"] for row in filtered.json()["markers"]], ["Review Required"])
        self.assertEqual(self.client.post("/assets", json={"name": "Manager must not create", "type": "Road", "location": "X"}).status_code, 403)
        self.assertEqual(self.client.put(f"/assets/{self.unmapped_id}", json={"name": "Manager must not edit", "type": "Road", "location": "X"}).status_code, 403)
        self.user.role = "Administrator"
        bad = self.client.put(f"/assets/{self.asset_id}", json={"name": "A", "type": "Bridge", "location": "X", "latitude": 91, "longitude": 0})
        self.assertEqual(bad.status_code, 422)
        mismatched = self.client.put(f"/assets/{self.asset_id}", json={"name": "A", "type": "Bridge", "location": "X", "latitude": 1, "longitude": None})
        self.assertEqual(mismatched.status_code, 422)
        updated = self.client.put(f"/assets/{self.unmapped_id}", json={"name": "TEST Bridge B", "type": "Bridge", "location": "No GPS", "latitude": 12, "longitude": 77})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["latitude"], 12)
        created = self.client.post("/assets", json={"name": "TEST boundary", "type": "Road", "location": "GPS boundary", "latitude": 90, "longitude": 180})
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["longitude"], 180)
        no_matches = self.client.get("/mapping/overview", params={"severity": "No recorded damage"})
        self.assertEqual(no_matches.status_code, 200)
        self.assertEqual(no_matches.json()["markers"], [])

    def test_inspector_inspection_ownership_and_missing_asset_assignment_scope(self):
        self.user.role = "Infrastructure Inspector"
        db = self.Session()
        unassigned_asset = Asset(name="TEST Unassigned Asset", type="Bridge", location="Restricted")
        db.add(unassigned_asset)
        db.flush()
        self.unassigned_asset_id = unassigned_asset.id
        foreign = UploadedImage(
            asset_id=self.asset_id, image_id="test-foreign-owner", original_filename="other.jpg",
            original_path="/test/other.jpg", processed_path="/test/other-p.jpg", original_format="JPEG",
            processed_format="JPEG", processed_width=100, processed_height=100,
            uploaded_by_id=999, uploaded_at=datetime.now(timezone.utc), analysis_json=analysis(),
        )
        db.add(foreign); db.commit(); db.close()
        history = self.client.get("/images/history")
        self.assertEqual(history.status_code, 200)
        history_ids = {record["image_id"] for record in history.json()}
        self.assertIn(self.old_uuid, history_ids)
        self.assertNotIn("test-foreign-owner", history_ids)
        denied_compare = self.client.get(
            f"/assets/{self.asset_id}/inspections/compare",
            params={"older_image_id": self.old_uuid, "newer_image_id": "test-foreign-owner"},
        )
        self.assertEqual(denied_compare.status_code, 403)
        # Review finding: the current schema has no asset assignment table, so
        # the listing endpoint exposes all assets to an Inspector.
        assets = self.client.get("/assets")
        self.assertEqual(assets.status_code, 200)
        self.assertEqual(len(assets.json()), 4)
        denied_asset = self.client.get(f"/assets/{self.unassigned_asset_id}")
        self.assertEqual(denied_asset.status_code, 403)

    def test_assigned_inspector_can_preview_other_users_inspection_but_not_unassigned_media(self):
        self.user.role = "Infrastructure Inspector"
        with tempfile.TemporaryDirectory(prefix="infrascan-preview-auth-") as temp:
            root = Path(temp)
            processed_dir = root / "processed"
            original_dir = root / "originals"
            processed_dir.mkdir()
            original_dir.mkdir()
            image_path = processed_dir / "assigned.jpg"
            Image.new("RGB", (24, 16), "steelblue").save(image_path)
            Image.new("RGB", (24, 16), "steelblue").save(original_dir / "assigned.jpg")
            db = self.Session()
            unassigned_asset = Asset(name="TEST Preview Unassigned", type="Bridge", location="Restricted")
            db.add(unassigned_asset)
            db.flush()
            assigned = UploadedImage(
                asset_id=self.asset_id, image_id="test-assigned-foreign-preview",
                original_filename="assigned.jpg", original_path="originals/assigned.jpg",
                processed_path="processed/assigned.jpg", original_format="JPEG",
                processed_format="JPEG", processed_width=24, processed_height=16,
                uploaded_at=datetime.now(timezone.utc), uploaded_by_id=self.second_inspector.id,
                analysis_json=analysis(),
            )
            unassigned = UploadedImage(
                asset_id=unassigned_asset.id, image_id="test-unassigned-foreign-preview",
                original_filename="unassigned.jpg", original_path="originals/assigned.jpg",
                processed_path="processed/assigned.jpg", original_format="JPEG",
                processed_format="JPEG", processed_width=24, processed_height=16,
                uploaded_at=datetime.now(timezone.utc), uploaded_by_id=self.second_inspector.id,
                analysis_json=analysis(),
            )
            db.add_all([assigned, unassigned])
            db.flush()
            db.add(InspectionAssignment(
                inspection_id=assigned.id, inspector_user_id=self.user.id,
                assigned_by_user_id=self.manager.id,
            ))
            db.commit()
            db.close()

            with patch.object(main, "BASE_DIR", root), patch.object(main, "PROCESSED_DIR", processed_dir), patch.object(main, "ORIGINAL_DIR", original_dir):
                allowed = self.client.get("/images/test-assigned-foreign-preview/preview")
                denied = self.client.get("/images/test-unassigned-foreign-preview/preview")
                original_allowed = self.client.get("/images/test-assigned-foreign-preview/original")
                original_denied = self.client.get("/images/test-unassigned-foreign-preview/original")
                assigned_comparison = self.client.get(
                    f"/assets/{self.asset_id}/inspections/compare",
                    params={"older_image_id": self.old_uuid, "newer_image_id": "test-assigned-foreign-preview"},
                )
            self.assertEqual(allowed.status_code, 200)
            self.assertTrue(allowed.headers["content-type"].startswith("image/"))
            self.assertEqual(denied.status_code, 403)
            self.assertEqual(original_allowed.status_code, 200)
            self.assertTrue(original_allowed.headers["content-type"].startswith("image/"))
            self.assertEqual(original_denied.status_code, 403)
            self.assertEqual(assigned_comparison.status_code, 200)

    def test_yolo_refresh_updates_saved_history_and_preserves_other_analysis(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            root = Path(temporary_dir)
            processed_dir = root / "processed"
            results_dir = root / "results"
            processed_dir.mkdir()
            results_dir.mkdir()
            image_path = processed_dir / "test-old.jpg"
            Image.new("RGB", (100, 100), "white").save(image_path)
            db = self.Session()
            image = db.query(UploadedImage).filter_by(id=self.old_id).first()
            image.processed_path = str(image_path)
            image.analysis_json = {
                **analysis("Medium", coverage=5.0),
                "model_availability": {"classification": "available", "detection": "unavailable", "segmentation": "available"},
                "classification": {"status": "available", "prediction": "Cracked", "confidence": 0.91},
                "segmentation": {"status": "available", "crack_pixel_count": 40},
                "detection": {"status": "unavailable", "detections": [], "count": None, "reason": "old runtime"},
            }
            db.commit()
            db.close()
            detection = {
                "status": "available", "model_name": "YOLO11n India RDD four-class",
                "count": 1, "detections": [{"class_id": 0, "class_name": "Longitudinal Crack", "confidence": 0.8, "bbox": [1, 2, 30, 40]}],
                "annotated_image": Image.new("RGB", (100, 100), "white"),
            }
            db = self.Session()
            with patch.object(main, "PROCESSED_DIR", processed_dir), patch.object(main, "ML_RESULTS_DIR", results_dir), \
                 patch.object(main, "HAS_ML", True), patch.object(main, "detect_damage", return_value=detection):
                payload = main.refresh_image_detection(self.old_uuid, db, self.inspector)
                self.assertEqual(payload["detection"]["status"], "available")
                self.assertEqual(payload["detection"]["count"], 1)
                self.assertEqual(payload["classification"]["prediction"], "Cracked")
                self.assertEqual(payload["severity_assessment"]["score"], 60)
                self.assertEqual(payload["severity_assessment"]["detection_context"]["damage_categories"], ["Longitudinal Crack"])
                self.assertTrue((results_dir / f"{self.old_uuid}_annotated.jpg").is_file())
                history = main.get_inspection_history(db, self.inspector)
                refreshed = next(row for row in history if row["image_id"] == self.old_uuid)
                self.assertEqual(refreshed["detection_status"], "available")
                self.assertEqual(refreshed["detection_count"], 1)
                self.assertEqual(refreshed["detection_categories"], {"Longitudinal Crack": 1})
                comparison = main.compare_asset_inspections(self.asset_id, self.old_uuid, self.new_uuid, db, self.inspector)
                self.assertEqual(comparison["older"]["detection_status"], "available")
                self.assertEqual(comparison["older"]["detection_categories"], {"Longitudinal Crack": 1})
            db.close()

    def test_role_boundary_direct_api_checks_and_legacy_viewer(self):
        self.user.role = "Civil Engineer"
        self.assertEqual(self.client.get("/admin/users").status_code, 403)
        self.assertEqual(self.client.post("/maintenance", json={"asset_id": self.asset_id, "priority": "Low Priority", "recommendation": "test"}).status_code, 403)

    def test_platform_health_is_administrator_only(self):
        self.user.role = "Infrastructure Manager"
        self.assertEqual(self.client.get("/admin/system/health").status_code, 403)
        self.user.role = "Administrator"
        response = self.client.get("/admin/system/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["database"], "healthy")

    def test_manager_asset_and_inspection_assignment_validation_reassignment_removal(self):
        self.user = self.manager
        assigned_asset = self.client.post(
            f"/assets/{self.unmapped_id}/assignments",
            json={"inspector_user_id": self.inspector.id},
        )
        self.assertEqual(assigned_asset.status_code, 201)
        self.assertEqual(assigned_asset.json()["inspector_user_id"], self.inspector.id)
        self.assertEqual(self.client.post(
            f"/assets/{self.unmapped_id}/assignments", json={"inspector_user_id": self.inactive_inspector.id}
        ).status_code, 422)
        self.assertEqual(self.client.post(
            f"/assets/{self.unmapped_id}/assignments", json={"inspector_user_id": self.wrong_role_user.id}
        ).status_code, 422)

        first = self.client.post(f"/inspections/{self.pending_id}/assignment", json={"inspector_user_id": self.second_inspector.id})
        self.assertEqual(first.status_code, 201)
        reassigned = self.client.post(f"/inspections/{self.pending_id}/assignment", json={"inspector_user_id": self.inspector.id})
        self.assertEqual(reassigned.status_code, 201)
        self.assertEqual(reassigned.json()["inspector_user_id"], self.inspector.id)
        self.assertEqual(self.client.get(f"/inspections/{self.pending_id}/assignment").json()["inspector_user_id"], self.inspector.id)
        self.assertEqual(self.client.post(
            f"/inspections/{self.pending_id}/assignment", json={"inspector_user_id": self.inactive_inspector.id}
        ).status_code, 422)
        self.assertEqual(self.client.delete(f"/inspections/{self.pending_id}/assignment").status_code, 200)
        self.assertEqual(self.client.delete(f"/assets/{self.unmapped_id}/assignments/{self.inspector.id}").status_code, 200)

        self.user = self.inspector
        assigned_assets = self.client.get("/assets/assigned")
        self.assertEqual(assigned_assets.status_code, 200)
        self.assertNotIn(self.unmapped_id, {asset["id"] for asset in assigned_assets.json()})
        self.assertEqual(self.client.get(f"/assets/{self.unmapped_id}").status_code, 403)

        self.user = self.admin
        audit = self.client.get("/admin/audit-logs")
        actions = {item["action"] for item in audit.json()}
        self.assertIn("asset.assigned", actions)
        self.assertIn("asset.assignment_removed", actions)
        self.assertIn("inspection.reassigned", actions)

    def test_image_upload_requires_asset_and_optional_inspection_scope(self):
        self.user = self.inspector
        unassigned_asset = Asset(name="TEST Upload Restricted", type="Bridge", location="Restricted")
        db = self.Session()
        db.add(unassigned_asset); db.commit()
        unassigned_asset_id = unassigned_asset.id
        db.add(AssetAssignment(asset_id=self.asset_id, inspector_user_id=self.inspector.id, assigned_by_user_id=self.manager.id))
        db.commit(); db.close()
        image_stream = BytesIO()
        Image.new("RGB", (32, 32), "white").save(image_stream, format="PNG")
        image_bytes = image_stream.getvalue()
        original_has_ml = main.HAS_ML
        main.HAS_ML = False
        created_paths = []
        try:
            denied = self.client.post("/images/upload", data={"asset_id": str(unassigned_asset_id)}, files={"file": ("restricted.png", image_bytes, "image/png")})
            self.assertEqual(denied.status_code, 403)
            mismatch = self.client.post("/images/upload", data={"asset_id": str(self.asset_id), "inspection_id": str(self.review_id)}, files={"file": ("mismatch.png", image_bytes, "image/png")})
            self.assertEqual(mismatch.status_code, 400)
            accepted = self.client.post("/images/upload", data={"asset_id": str(self.asset_id), "inspection_id": str(self.old_id)}, files={"file": ("assigned.png", image_bytes, "image/png")})
            self.assertEqual(accepted.status_code, 201, accepted.text)
            self.assertEqual(accepted.json()["parent_inspection_id"], self.old_id)
            created_paths = [main.BASE_DIR / accepted.json()["original_file"], main.BASE_DIR / accepted.json()["processed_file"]]
            db = self.Session()
            child = db.query(UploadedImage).filter_by(image_id=accepted.json()["image_id"]).first()
            self.assertEqual(child.parent_inspection_id, self.old_id)
            self.assertEqual(db.query(InspectionAssignment).filter_by(inspection_id=child.id, inspector_user_id=self.inspector.id).count(), 1)
            db.close()
        finally:
            main.HAS_ML = original_has_ml
            for path in created_paths:
                path.unlink(missing_ok=True)

    def test_image_upload_rejects_invalid_corrupt_and_oversized_files_without_records(self):
        self.user = self.inspector
        db = self.Session()
        db.add(AssetAssignment(asset_id=self.asset_id, inspector_user_id=self.inspector.id, assigned_by_user_id=self.manager.id))
        db.commit()
        before = db.query(UploadedImage).count()
        db.close()
        original_files_before = {path.name for path in main.ORIGINAL_DIR.iterdir()}
        processed_files_before = {path.name for path in main.PROCESSED_DIR.iterdir()}

        empty = self.client.post(
            "/images/upload", data={"asset_id": str(self.asset_id)},
            files={"file": ("empty.png", b"", "image/png")},
        )
        self.assertEqual(empty.status_code, 400)
        self.assertIn("Empty file", empty.json()["detail"])

        invalid_format = self.client.post(
            "/images/upload", data={"asset_id": str(self.asset_id)},
            files={"file": ("notes.txt", b"not an image", "text/plain")},
        )
        self.assertEqual(invalid_format.status_code, 400)
        self.assertIn("Only JPG and PNG", invalid_format.json()["detail"])

        corrupted = self.client.post(
            "/images/upload", data={"asset_id": str(self.asset_id)},
            files={"file": ("broken.jpg", b"not a valid JPEG" * 24, "image/jpeg")},
        )
        self.assertEqual(corrupted.status_code, 400)
        self.assertIn("Image quality check failed", corrupted.json()["detail"])

        oversized = self.client.post(
            "/images/upload", data={"asset_id": str(self.asset_id)},
            files={"file": ("large.png", b"x" * (main.MAX_FILE_SIZE + 1), "image/png")},
        )
        self.assertEqual(oversized.status_code, 413)
        self.assertIn("10 MB or smaller", oversized.json()["detail"])

        after = self.Session()
        self.assertEqual(after.query(UploadedImage).count(), before)
        after.close()
        self.assertEqual({path.name for path in main.ORIGINAL_DIR.iterdir()}, original_files_before)
        self.assertEqual({path.name for path in main.PROCESSED_DIR.iterdir()}, processed_files_before)

    def test_upload_database_commit_failure_rolls_back_record_and_uploaded_files(self):
        db = self.Session()
        db.add(AssetAssignment(asset_id=self.asset_id, inspector_user_id=self.inspector.id, assigned_by_user_id=self.manager.id))
        db.commit()
        before_rows = db.query(UploadedImage).count()
        db.close()
        originals_before = {path.name for path in main.ORIGINAL_DIR.iterdir()}
        processed_before = {path.name for path in main.PROCESSED_DIR.iterdir()}
        image_stream = BytesIO()
        Image.new("RGB", (32, 32), "white").save(image_stream, format="PNG")

        def failing_db():
            session = self.Session()
            with patch.object(session, "commit", side_effect=SQLAlchemyError("synthetic commit failure")):
                try:
                    yield session
                finally:
                    session.close()

        main.app.dependency_overrides[main.get_db] = failing_db
        try:
            with patch.object(main, "HAS_ML", False):
                response = self.client.post("/images/upload", data={"asset_id": str(self.asset_id)},
                    files={"file": ("db-failure.png", image_stream.getvalue(), "image/png")})
        finally:
            def db_override():
                session = self.Session()
                try:
                    yield session
                finally:
                    session.close()
            main.app.dependency_overrides[main.get_db] = db_override
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["detail"], "Failed to save image metadata in the database")
        after = self.Session()
        self.assertEqual(after.query(UploadedImage).count(), before_rows)
        after.close()
        self.assertEqual({path.name for path in main.ORIGINAL_DIR.iterdir()}, originals_before)
        self.assertEqual({path.name for path in main.PROCESSED_DIR.iterdir()}, processed_before)

    def test_upload_storage_failure_leaves_no_database_record_or_orphan_file(self):
        db = self.Session()
        db.add(AssetAssignment(asset_id=self.asset_id, inspector_user_id=self.inspector.id, assigned_by_user_id=self.manager.id))
        db.commit()
        before_rows = db.query(UploadedImage).count()
        db.close()
        originals_before = {path.name for path in main.ORIGINAL_DIR.iterdir()}
        processed_before = {path.name for path in main.PROCESSED_DIR.iterdir()}
        image_stream = BytesIO()
        Image.new("RGB", (32, 32), "white").save(image_stream, format="PNG")
        original_write_bytes = Path.write_bytes

        def failing_original_write(path, content):
            if path.parent.resolve() == main.ORIGINAL_DIR.resolve():
                raise OSError("synthetic file-storage failure")
            return original_write_bytes(path, content)

        with patch.object(main, "HAS_ML", False), patch.object(Path, "write_bytes", failing_original_write):
            response = self.client.post("/images/upload", data={"asset_id": str(self.asset_id)},
                files={"file": ("storage-failure.png", image_stream.getvalue(), "image/png")})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["detail"], "Failed to save or process image files")
        after = self.Session()
        self.assertEqual(after.query(UploadedImage).count(), before_rows)
        after.close()
        self.assertEqual({path.name for path in main.ORIGINAL_DIR.iterdir()}, originals_before)
        self.assertEqual({path.name for path in main.PROCESSED_DIR.iterdir()}, processed_before)

    def test_unavailable_and_failed_inference_never_mark_saved_analysis_successful(self):
        db = self.Session()
        record = db.query(UploadedImage).filter_by(id=self.new_id).first()
        previous_analysis = dict(record.analysis_json)
        db.close()

        with patch.object(main, "HAS_ML", False):
            unavailable = self.client.post(f"/images/{self.new_uuid}/inspect")
        self.assertEqual(unavailable.status_code, 503)

        with tempfile.TemporaryDirectory(prefix="infrascan-failed-inspection-") as temporary_dir:
            root = Path(temporary_dir)
            processed, results = root / "processed", root / "results"
            processed.mkdir(); results.mkdir()
            image_path = processed / "test-new.jpg"
            Image.new("RGB", (100, 100), "white").save(image_path)
            db = self.Session()
            row = db.query(UploadedImage).filter_by(id=self.new_id).first()
            row.processed_path = str(image_path)
            db.commit(); db.close()
            with (
                patch.object(main, "HAS_ML", True),
                patch.object(main, "BASE_DIR", root),
                patch.object(main, "ML_RESULTS_DIR", results),
                patch.object(main, "assess_image_quality", side_effect=RuntimeError("synthetic test failure")),
            ):
                failed = self.client.post(f"/images/{self.new_uuid}/inspect")
            self.assertEqual(failed.status_code, 500)
            self.assertIn("AI damage inspection failed", failed.json()["detail"])

        db = self.Session()
        row = db.query(UploadedImage).filter_by(id=self.new_id).first()
        self.assertEqual(row.analysis_json, previous_analysis)
        self.assertEqual(db.query(Notification).filter_by(
            inspection_id=self.new_id, kind="inspection_failed"
        ).count(), 1)
        self.assertEqual(db.query(Notification).filter_by(
            event_key=f"inspection:{self.new_id}:processed"
        ).count(), 0)
        db.close()


    def _prepare_inference_fixture(self, root):
        processed = root / "processed"
        results = root / "results"
        processed.mkdir()
        results.mkdir()
        image_path = processed / "source.jpg"
        Image.new("RGB", (100, 100), "white").save(image_path)
        db = self.Session()
        record = db.query(UploadedImage).filter_by(id=self.new_id).first()
        record.processed_path = str(image_path)
        previous = dict(record.analysis_json)
        db.commit()
        db.close()
        return processed, results, previous

    def _mock_inference_stages(self):
        segmentation = {
            "mask_array": np.zeros((100, 100), dtype=np.uint8),
            "mask_image": Image.new("L", (100, 100), 0),
            "crack_pixel_count": 0, "crack_coverage_percent": 0.0,
            "threshold": 0.35,
        }
        geometry = {"status": "available", "severity": "Low", "calibration": {"status": "uncalibrated"}}
        severity = {"category": "Low", "status_label": "Low", "status": "complete"}
        return (
            patch.object(main, "assess_image_quality", return_value={}),
            patch.object(main, "predict_crack", return_value={"class_id": -1, "prediction": None, "confidence": None, "probabilities": {}}),
            patch.object(main, "detect_damage", return_value={"status": "unavailable", "detections": [], "count": None}),
            patch.object(main, "segment_crack", return_value=segmentation),
            patch.object(main, "extract_crack_geometry", return_value=geometry),
            patch.object(main, "assess_damage_severity", return_value=severity),
            patch.object(main, "visualize_geometry", side_effect=lambda image, *_: image),
            patch.object(main, "build_analysis_result", return_value={"inspection_status": "complete"}),
        )

    def test_interrupted_inference_restores_artifacts_and_preserves_analysis(self):
        with tempfile.TemporaryDirectory(prefix="infrascan-inference-interrupted-") as temp:
            root = Path(temp)
            _, results, previous = self._prepare_inference_fixture(root)
            with (
                patch.object(main, "HAS_ML", True), patch.object(main, "BASE_DIR", root),
                patch.object(main, "ML_RESULTS_DIR", results),
                patch.object(main, "assess_image_quality", side_effect=InterruptedError("controlled interruption")),
            ):
                response = self.client.post(f"/images/{self.new_uuid}/inspect")
            self.assertEqual(response.status_code, 500)
            self.assertEqual(list(results.iterdir()), [])
            db = self.Session()
            self.assertEqual(db.query(UploadedImage).filter_by(id=self.new_id).first().analysis_json, previous)
            db.close()
            self.assertNotIn(self.new_uuid, main._inspections_in_progress)

    def test_inference_database_commit_failure_removes_partial_files_and_rolls_back(self):
        with tempfile.TemporaryDirectory(prefix="infrascan-inference-db-failure-") as temp:
            root = Path(temp)
            _, results, previous = self._prepare_inference_fixture(root)
            prior_mask = results / f"{self.new_uuid}_mask.png"
            prior_analysis_file = results / f"{self.new_uuid}_analysis.json"
            prior_mask.write_bytes(b"previous test mask artifact")
            prior_analysis_file.write_text('{"prior": true}', encoding="utf-8")
            def failing_db():
                session = self.Session()
                with patch.object(session, "commit", side_effect=SQLAlchemyError("synthetic inference commit failure")):
                    try:
                        yield session
                    finally:
                        session.close()
            main.app.dependency_overrides[main.get_db] = failing_db
            patches = self._mock_inference_stages()
            try:
                with ExitStack() as stack:
                    stack.enter_context(patch.object(main, "HAS_ML", True))
                    stack.enter_context(patch.object(main, "BASE_DIR", root))
                    stack.enter_context(patch.object(main, "ML_RESULTS_DIR", results))
                    for stage_patch in patches:
                        stack.enter_context(stage_patch)
                    response = self.client.post(f"/images/{self.new_uuid}/inspect")
            finally:
                def db_override():
                    session = self.Session()
                    try:
                        yield session
                    finally:
                        session.close()
                main.app.dependency_overrides[main.get_db] = db_override
            self.assertEqual(response.status_code, 500)
            self.assertEqual({path.name for path in results.iterdir()}, {prior_mask.name, prior_analysis_file.name})
            self.assertEqual(prior_mask.read_bytes(), b"previous test mask artifact")
            self.assertEqual(prior_analysis_file.read_text(encoding="utf-8"), '{"prior": true}')
            db = self.Session()
            self.assertEqual(db.query(UploadedImage).filter_by(id=self.new_id).first().analysis_json, previous)
            self.assertEqual(db.query(Notification).filter_by(inspection_id=self.new_id, kind="inspection_completed").count(), 0)
            db.close()

    def test_inference_artifact_storage_failure_preserves_saved_analysis(self):
        with tempfile.TemporaryDirectory(prefix="infrascan-inference-storage-failure-") as temp:
            root = Path(temp)
            _, results, previous = self._prepare_inference_fixture(root)
            patches = self._mock_inference_stages()
            real_save = Image.Image.save
            def failing_save(image, fp, *args, **kwargs):
                if Path(fp).parent.resolve() == results.resolve():
                    raise OSError("synthetic inference artifact storage failure")
                return real_save(image, fp, *args, **kwargs)
            with ExitStack() as stack:
                stack.enter_context(patch.object(main, "HAS_ML", True))
                stack.enter_context(patch.object(main, "BASE_DIR", root))
                stack.enter_context(patch.object(main, "ML_RESULTS_DIR", results))
                for stage_patch in patches:
                    stack.enter_context(stage_patch)
                stack.enter_context(patch.object(Image.Image, "save", failing_save))
                response = self.client.post(f"/images/{self.new_uuid}/inspect")
            self.assertEqual(response.status_code, 500)
            self.assertEqual(list(results.iterdir()), [])
            db = self.Session()
            self.assertEqual(db.query(UploadedImage).filter_by(id=self.new_id).first().analysis_json, previous)
            db.close()

    def test_civil_engineering_review_is_persisted_and_audited_separately(self):
        before = self.Session()
        original_analysis = dict(before.query(UploadedImage).filter_by(id=self.new_id).first().analysis_json)
        before.close()
        self.user = User(id=9, name="Review Engineer", email="review-engineer@example.invalid", hashed_password="unused", role="Civil Engineer", is_active=True)
        db = self.Session(); db.add(self.user); db.commit(); db.close()
        queue = self.client.get("/engineering-reviews/pending")
        self.assertEqual(queue.status_code, 200)
        self.assertIn(self.new_id, {item["inspection_id"] for item in queue.json()})
        recorded = self.client.post(f"/engineering-reviews/{self.new_id}", json={"decision": "Requires Changes", "comments": "Please capture a clearer view."})
        self.assertEqual(recorded.status_code, 201)
        self.assertEqual(recorded.json()["decision"], "Requires Changes")
        history = self.client.get(f"/engineering-reviews/{self.new_id}/history")
        self.assertEqual(len(history.json()), 1)
        self.assertEqual(history.json()[0]["reviewer_id"], self.user.id)
        self.assertIn(self.new_id, {item["inspection_id"] for item in self.client.get("/engineering-reviews/pending").json()})
        after = self.Session()
        self.assertEqual(after.query(UploadedImage).filter_by(id=self.new_id).first().analysis_json, original_analysis)
        after.close()

        self.user = self.inspector
        self.assertEqual(self.client.post(f"/engineering-reviews/{self.new_id}", json={"decision": "Approved"}).status_code, 403)
        self.user = self.manager
        self.assertEqual(self.client.post(f"/engineering-reviews/{self.new_id}", json={"decision": "Approved"}).status_code, 403)
        self.user = self.admin
        audit = self.client.get("/admin/audit-logs")
        self.assertTrue(any(item["action"] == "engineering_review.recorded" and item["details"]["inspection_id"] == self.new_id for item in audit.json()))

    def test_interrupted_inference_recovery_restores_previous_files_when_db_did_not_commit(self):
        import json
        import tempfile
        from pathlib import Path

        results = Path(tempfile.mkdtemp(prefix="infrascan-recovery-test-"))
        seed_db = self.Session()
        image = seed_db.query(UploadedImage).filter_by(id=self.new_id).first()
        image_id = image.image_id
        previous = dict(image.analysis_json)
        seed_db.close()
        names = [f"{image_id}_{suffix}" for suffix in (
            "mask.png", "gradcam_heatmap.png", "gradcam_overlay.jpg", "gradcampp_heatmap.png",
            "gradcampp_overlay.jpg", "saliency_heatmap.png", "saliency_overlay.jpg", "annotated.jpg", "analysis.json",
        )]
        backup = results / f".{image_id}-backup-test"
        backup.mkdir()
        (backup / "recovery.json").write_text(json.dumps({
            "image_id": image_id,
            "previous_analysis_sha256": main._analysis_digest(previous),
            "artifacts": names,
        }), encoding="utf-8")
        target = results / names[0]
        target.write_bytes(b"partial-new-result")
        (backup / names[0]).write_bytes(b"previous-valid-result")
        db = self.Session()
        try:
            result = main.recover_interrupted_inspections(db, results)
        finally:
            db.close()
        self.assertEqual(result, {"restored": 1, "finalized": 0, "unknown": 0})
        self.assertEqual(target.read_bytes(), b"previous-valid-result")
        self.assertFalse(backup.exists())
        import shutil
        shutil.rmtree(results)

    def test_interrupted_inference_recovery_keeps_outputs_when_db_commit_completed(self):
        import json
        import shutil
        import tempfile
        from pathlib import Path

        results = Path(tempfile.mkdtemp(prefix="infrascan-recovery-test-"))
        db = self.Session()
        image = db.query(UploadedImage).filter_by(id=self.new_id).first()
        image_id = image.image_id
        previous = dict(image.analysis_json)
        image.analysis_json = {**previous, "recovery_test_committed": True}
        db.commit()
        names = [f"{image_id}_{suffix}" for suffix in (
            "mask.png", "gradcam_heatmap.png", "gradcam_overlay.jpg", "gradcampp_heatmap.png",
            "gradcampp_overlay.jpg", "saliency_heatmap.png", "saliency_overlay.jpg", "annotated.jpg", "analysis.json",
        )]
        backup = results / f".{image_id}-backup-test"
        backup.mkdir()
        (backup / "recovery.json").write_text(json.dumps({
            "image_id": image_id,
            "previous_analysis_sha256": main._analysis_digest(previous),
            "artifacts": names,
        }), encoding="utf-8")
        target = results / names[0]
        target.write_bytes(b"completed-result")
        (backup / names[0]).write_bytes(b"old-result")
        try:
            result = main.recover_interrupted_inspections(db, results)
            self.assertEqual(result, {"restored": 0, "finalized": 1, "unknown": 0})
            self.assertEqual(target.read_bytes(), b"completed-result")
            cache = results / f"{image_id}_analysis.json"
            self.assertEqual(json.loads(cache.read_text(encoding="utf-8")), image.analysis_json)
            self.assertFalse(backup.exists())
        finally:
            db.rollback()
            db.close()
            shutil.rmtree(results)

    def test_maintenance_assignment_and_follow_up_inspection_lifecycle(self):
        db = self.Session()
        record = MaintenanceRecord(
            asset_id=self.asset_id, inspection_id=self.new_id, priority="High Priority",
            priority_score=60, priority_reasons=["test fixture"], provisional=True,
            recommendation="Test maintenance plan", status="Pending",
        )
        db.add(record); db.commit(); maintenance_id = record.id; db.close()
        self.user = self.manager
        assigned = self.client.post(f"/maintenance/{maintenance_id}/assignment", json={"maintenance_engineer_user_id": self.maintenance_engineer.id})
        self.assertEqual(assigned.status_code, 201)
        self.assertEqual(assigned.json()["assignee_user_id"], self.maintenance_engineer.id)
        self.assertEqual(self.client.post(
            f"/maintenance/{maintenance_id}/assignment", json={"maintenance_engineer_user_id": self.inactive_maintenance_engineer.id}
        ).status_code, 422)
        self.assertEqual(self.client.post(
            f"/maintenance/{maintenance_id}/assignment", json={"maintenance_engineer_user_id": self.inspector.id}
        ).status_code, 422)
        self.user = self.maintenance_engineer
        work = self.client.get("/maintenance")
        self.assertEqual([item["id"] for item in work.json()["items"]], [maintenance_id])
        scheduled = self.client.patch(f"/maintenance/{maintenance_id}", json={"status": "Scheduled", "scheduled_at": "2026-12-01T10:00:00Z"})
        self.assertEqual(scheduled.status_code, 200)
        completed = self.client.patch(f"/maintenance/{maintenance_id}", json={"status": "Completed", "follow_up_inspection_id": self.old_id, "notes": "Repair complete"})
        self.assertEqual(completed.status_code, 200)
        self.assertEqual(completed.json()["follow_up_inspection_id"], self.old_id)
        self.assertIsNotNone(completed.json()["completed_at"])
        wrong_asset = self.client.patch(f"/maintenance/{maintenance_id}", json={"follow_up_inspection_id": self.review_id})
        self.assertEqual(wrong_asset.status_code, 400)
        self.user = self.inspector
        self.assertEqual(self.client.patch(f"/maintenance/{maintenance_id}", json={"status": "Deferred"}).status_code, 403)
        self.user = self.admin
        audit = self.client.get("/admin/audit-logs")
        self.assertTrue(any(item["action"] == "maintenance.assigned" and item["details"]["maintenance_id"] == maintenance_id for item in audit.json()))
        self.user.role = "Infrastructure Inspector"
        self.assertEqual(self.client.post("/maintenance", json={"asset_id": self.asset_id, "priority": "Low Priority", "recommendation": "test"}).status_code, 403)
        self.user.role = "Maintenance Engineer"
        self.assertEqual(self.client.get("/dashboard/overview").status_code, 200)
        self.assertEqual(self.client.get("/maintenance").status_code, 200)
        self.user.role = "Infrastructure Manager"
        self.assertEqual(self.client.get("/analytics/damage").status_code, 200)
        self.assertEqual(self.client.get("/mapping/overview").status_code, 200)
        self.user.role = "viewer"
        self.assertEqual(self.client.get("/assets").status_code, 200)
        self.assertEqual(self.client.get("/dashboard/overview").status_code, 403)
        self.assertEqual(self.client.get("/analytics/damage").status_code, 403)
        self.assertEqual(self.client.get("/ml/reports/summary").status_code, 403)
        self.user.role = "reviewer"
        self.assertEqual(self.client.get("/admin/users").status_code, 403)
        self.assertEqual(self.client.post("/maintenance", json={"asset_id": self.asset_id, "priority": "Low Priority", "recommendation": "test"}).status_code, 403)

    def test_comparison_validations_ordering_and_unavailable_values(self):
        base = f"/assets/{self.asset_id}/inspections/compare"
        valid = self.client.get(base, params={"older_image_id": self.old_uuid, "newer_image_id": self.new_uuid})
        self.assertEqual(valid.status_code, 200)
        self.assertEqual(valid.json()["older"]["image_id"], self.old_uuid)
        self.assertEqual(valid.json()["newer"]["image_id"], self.new_uuid)
        self.assertIsNone(next(row for row in valid.json()["metrics"] if row["key"] == "crack_length_mm")["change"])
        reversed_pair = self.client.get(base, params={"older_image_id": self.new_uuid, "newer_image_id": self.old_uuid})
        self.assertEqual(reversed_pair.status_code, 400)
        same_pair = self.client.get(base, params={"older_image_id": self.old_uuid, "newer_image_id": self.old_uuid})
        self.assertEqual(same_pair.status_code, 400)
        wrong_asset = self.client.get(f"/assets/{self.other_id}/inspections/compare", params={"older_image_id": self.old_uuid, "newer_image_id": self.new_uuid})
        self.assertEqual(wrong_asset.status_code, 400)
        missing_inspection = self.client.get(base, params={"older_image_id": self.old_uuid, "newer_image_id": "missing-id"})
        self.assertEqual(missing_inspection.status_code, 404)
        db = self.Session()
        pending_same_asset = UploadedImage(
            asset_id=self.asset_id, image_id="test-same-asset-pending", original_filename="pending.jpg",
            original_path="/test/pending.jpg", processed_path="/test/pending-p.jpg", original_format="JPEG",
            processed_format="JPEG", processed_width=100, processed_height=100,
            uploaded_at=datetime.now(timezone.utc), uploaded_by_id=self.user.id, analysis_json=None,
        )
        db.add(pending_same_asset)
        db.flush()
        db.add(InspectionAssignment(
            inspection_id=pending_same_asset.id,
            inspector_user_id=self.user.id,
            assigned_by_user_id=self.manager.id,
        ))
        db.commit(); db.close()
        unanalyzed = self.client.get(base, params={"older_image_id": self.old_uuid, "newer_image_id": "test-same-asset-pending"})
        self.assertEqual(unanalyzed.status_code, 409)

    def test_maintenance_recompute_lifecycle_filters_and_role_gate(self):
        self.user = self.manager
        recommendation = self.client.get("/maintenance/recommendations")
        self.assertEqual(recommendation.status_code, 200)
        suggested = next(item for item in recommendation.json()["recommendations"] if item["asset_id"] == self.asset_id)
        self.assertEqual(suggested["priority"], "Critical Priority")
        self.assertTrue(suggested["provisional"])
        self.assertIn("not an engineering safety assessment", recommendation.json()["disclaimer"])
        missing = next(item for item in recommendation.json()["recommendations"] if item["asset_id"] == self.missing_severity_asset_id)
        self.assertEqual(missing["priority"], "Requires Manual Review")
        self.assertIsNone(missing["score"])
        body = {"asset_id": self.asset_id, "inspection_id": self.new_id, "priority": suggested["priority"], "priority_score": 0, "priority_reasons": ["tampered"], "provisional": True, "recommendation": suggested["recommendation"]}
        created = self.client.post("/maintenance", json=body)
        self.assertEqual(created.status_code, 201)
        self.assertNotEqual(created.json()["priority_score"], 0)
        self.assertNotEqual(created.json()["priority_reasons"], ["tampered"])
        assigned = self.client.post(f"/maintenance/{created.json()['id']}/assignment", json={"maintenance_engineer_user_id": self.maintenance_engineer.id})
        self.assertEqual(assigned.status_code, 201)
        self.user = self.maintenance_engineer
        self.assertEqual(self.client.get("/maintenance").json()["items"][0]["id"], created.json()["id"])
        scoped_recommendations = self.client.get("/maintenance/recommendations").json()["recommendations"]
        self.assertEqual([item["asset_id"] for item in scoped_recommendations], [self.asset_id])
        duplicate = self.client.post("/maintenance", json=body)
        self.assertEqual(duplicate.status_code, 409)
        for status_value in ("Scheduled", "In Progress", "Completed", "Deferred", "Pending"):
            patch = {"status": status_value, "scheduled_at": "2000-01-01T10:00:00Z" if status_value == "Scheduled" else None, "notes": "test note"}
            result = self.client.patch(f"/maintenance/{created.json()['id']}", json=patch)
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json()["status"], status_value)
        self.assertIsNotNone(result.json()["completed_at"])
        self.assertEqual(result.json()["notes"], "test note")
        self.assertEqual(self.client.get("/dashboard/overview").json()["summary"]["overdue_maintenance"], 0)
        scheduled = self.client.get("/maintenance", params={"status_filter": "Pending"})
        self.assertEqual(scheduled.status_code, 200)
        scheduled_record = self.client.patch(f"/maintenance/{created.json()['id']}", json={"status": "Scheduled", "scheduled_at": "2000-01-01T10:00:00Z"})
        self.assertEqual(scheduled_record.status_code, 200)
        self.assertEqual(self.client.get("/dashboard/overview").json()["summary"]["overdue_maintenance"], 1)
        self.user = self.manager
        duplicate = self.client.post("/maintenance", json=body)
        self.assertEqual(duplicate.status_code, 409)
        manual = self.client.post("/maintenance", json={"asset_id": self.other_id, "inspection_id": self.review_id, "priority": "Requires Manual Review", "recommendation": "Manual review", "provisional": True})
        self.assertEqual(manual.status_code, 201)
        self.assertIsNone(manual.json()["priority_score"])
        missing_asset = self.client.post("/maintenance", json={"asset_id": 999, "priority": "Requires Manual Review", "recommendation": "Check"})
        self.assertEqual(missing_asset.status_code, 404)
        wrong_link = self.client.post("/maintenance", json={"asset_id": self.asset_id, "inspection_id": self.review_id, "priority": "Requires Manual Review", "recommendation": "Check"})
        self.assertEqual(wrong_link.status_code, 400)
        self.assertIsNotNone(self.client.get("/maintenance", params={"status_filter": "Pending"}).json()["items"])
        self.user = self.maintenance_engineer
        self.user.role = "viewer"
        denied = self.client.post("/maintenance", json=body)
        self.assertEqual(denied.status_code, 403)
        denied_update = self.client.patch(f"/maintenance/{created.json()['id']}", json={"status": "Completed"})
        self.assertEqual(denied_update.status_code, 403)

    def test_dashboard_and_analytics_use_saved_records_and_filters(self):
        dashboard = self.client.get("/dashboard/overview")
        self.assertEqual(dashboard.status_code, 200)
        data = dashboard.json()
        self.assertEqual(data["summary"]["total_assets"], 4)
        self.assertEqual(data["summary"]["total_inspections"], 4)
        self.assertEqual(data["summary"]["review_required_inspections"], 1)
        self.assertEqual(data["summary"]["total_uploads"], 5)
        filtered = self.client.get("/dashboard/overview", params={"asset_id": self.asset_id, "classification": "Cracked"})
        self.assertEqual(filtered.json()["summary"]["total_inspections"], 2)
        self.user.role = "Infrastructure Manager"
        analytics = self.client.get("/analytics/damage")
        self.assertEqual(analytics.status_code, 200)
        result = analytics.json()
        self.assertEqual(result["classification_distribution"], {"Cracked": 4})
        self.assertEqual(result["totals"]["cracked"], 4)
        self.assertIn("100x100", str(result["geometry"]))
        self.assertEqual(result["geometry"]["calibrated_physical"], {})
        self.assertTrue(result["historical_trends"])
        filtered_analytics = self.client.get("/analytics/damage", params={"asset_id": self.asset_id})
        self.assertEqual(filtered_analytics.json()["totals"]["cracked"], 2)

    def test_dashboard_maintenance_data_respects_role_permissions_and_assignment(self):
        db = self.Session()
        assigned = MaintenanceRecord(
            asset_id=self.asset_id, assignee_user_id=self.maintenance_engineer.id,
            priority="High Priority", priority_score=60, priority_reasons=["test"],
            provisional=True, recommendation="Assigned validation work", status="Pending",
        )
        other = MaintenanceRecord(
            asset_id=self.other_id, assignee_user_id=self.manager.id,
            priority="Critical Priority", priority_score=80, priority_reasons=["test"],
            provisional=True, recommendation="Other user's validation work", status="Completed",
        )
        db.add_all([assigned, other]); db.commit()
        assigned_id = assigned.id
        db.close()

        # Dashboard access alone must not expose maintenance information.
        for user in (self.inspector, self.wrong_role_user):
            self.user = user
            payload = self.client.get("/dashboard/overview").json()
            self.assertEqual(payload["recent_maintenance"], [])
            self.assertEqual(payload["summary"]["pending_maintenance"], 0)
            self.assertEqual(payload["summary"]["completed_maintenance"], 0)
            self.assertEqual(
                self.client.get("/dashboard/overview", params={"maintenance_status": "Pending"}).status_code,
                403,
            )

        # Maintenance Engineers see only their assigned rows, matching /maintenance.
        self.user = self.maintenance_engineer
        payload = self.client.get("/dashboard/overview").json()
        self.assertEqual([row["id"] for row in payload["recent_maintenance"]], [assigned_id])
        self.assertEqual(payload["summary"]["pending_maintenance"], 1)
        self.assertEqual(payload["summary"]["completed_maintenance"], 0)
        assets = self.client.get("/assets")
        self.assertEqual([row["id"] for row in assets.json()], [self.asset_id])
        history = self.client.get("/images/history")
        self.assertTrue(history.json())
        self.assertTrue(all(row["asset_id"] == self.asset_id for row in history.json()))
        self.assertEqual(self.client.get(f"/assets/{self.other_id}").status_code, 403)
        self.assertEqual(self.client.get(f"/images/{self.review_uuid}/analysis").status_code, 403)

    def test_xlsx_maintenance_sheet_contains_only_engineers_assigned_rows(self):
        db = self.Session()
        other_engineer = User(id=9, name="Other Maintenance Engineer", email="other-maint@example.invalid",
                              hashed_password="unused", role="Maintenance Engineer", is_active=True)
        db.add(other_engineer)
        assigned = MaintenanceRecord(asset_id=self.asset_id, assignee_user_id=self.maintenance_engineer.id,
            priority="High Priority", provisional=True, recommendation="Assigned task", status="Pending",
            notes="assigned private note")
        unrelated = MaintenanceRecord(asset_id=self.other_id, assignee_user_id=other_engineer.id,
            priority="Critical Priority", provisional=True, recommendation="Unrelated task", status="Pending",
            notes="unrelated private note")
        db.add_all([assigned, unrelated])
        db.commit()
        assigned_id, unrelated_id = assigned.id, unrelated.id
        db.close()

        self.user = self.maintenance_engineer
        response = self.client.get("/exports/inspections.xlsx")
        if response.status_code == 503:
            self.assertIn("Excel export dependency", response.json()["detail"])
            return
        self.assertEqual(response.status_code, 200)
        from openpyxl import load_workbook
        workbook = load_workbook(BytesIO(response.content), read_only=True, data_only=True)
        sheet = workbook["Maintenance Priorities"]
        rows = list(sheet.iter_rows(values_only=True))
        self.assertIn(assigned_id, [row[0] for row in rows[1:]])
        self.assertNotIn(unrelated_id, [row[0] for row in rows[1:]])
        self.assertIn("assigned private note", [row[-1] for row in rows[1:]])
        self.assertNotIn("unrelated private note", [row[-1] for row in rows[1:]])
        asset_summary = workbook["Asset Summary"]
        summary_rows = list(asset_summary.iter_rows(values_only=True))
        self.assertEqual([row[0] for row in summary_rows[1:]], [self.asset_id])
        workbook.close()

    def test_report_exports_apply_asset_and_search_filters(self):
        self.user = self.manager
        csv_response = self.client.get("/exports/inspections.csv", params={
            "asset_id": self.asset_id, "search_query": "new.jpg",
        })
        self.assertEqual(csv_response.status_code, 200)
        self.assertIn("test-new", csv_response.text)
        self.assertNotIn("test-old", csv_response.text)
        self.assertNotIn("test-review", csv_response.text)
        import csv
        csv_rows = list(csv.reader(csv_response.text.lstrip("\ufeff").splitlines()))
        self.assertEqual(len(csv_rows), 2)
        self.assertEqual(csv_rows[1][1], "test-new")

        pdf_response = self.client.get(f"/images/test-new/report.pdf")
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response.headers["content-type"], "application/pdf")
        self.assertTrue(pdf_response.content.startswith(b"%PDF-"))

        xlsx_response = self.client.get("/exports/inspections.xlsx", params={
            "asset_id": self.asset_id, "search_query": "new.jpg",
        })
        if xlsx_response.status_code == 503:
            self.assertIn("Excel export dependency", xlsx_response.json()["detail"])
            return
        self.assertEqual(xlsx_response.status_code, 200)
        self.assertEqual(xlsx_response.headers["content-type"], "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.assertTrue(xlsx_response.content.startswith(b"PK"))
        from openpyxl import load_workbook
        workbook = load_workbook(BytesIO(xlsx_response.content), read_only=True, data_only=True)
        self.assertEqual(workbook.sheetnames, ["Asset Summary", "Inspection Records", "Damage Detections", "Geometry Measurements", "Maintenance Priorities", "Analytics"])
        asset_sheet = workbook["Asset Summary"]
        self.assertEqual(asset_sheet.max_row, 2)
        self.assertEqual(asset_sheet["A2"].value, self.asset_id)
        self.assertEqual(asset_sheet["G2"].value, 1)
        inspection_sheet = workbook["Inspection Records"]
        self.assertEqual(inspection_sheet.max_row, 2)
        self.assertEqual(inspection_sheet["B2"].value, "test-new")
        self.assertEqual(workbook["Analytics"]["B2"].value, 1)
        self.assertEqual(workbook["Analytics"]["B3"].value, 1)
        workbook.close()

        formatted = load_workbook(BytesIO(xlsx_response.content), read_only=False, data_only=False)
        inspection_sheet = formatted["Inspection Records"]
        self.assertEqual(inspection_sheet.freeze_panes, "A2")
        self.assertEqual(inspection_sheet.auto_filter.ref, inspection_sheet.dimensions)
        self.assertTrue(inspection_sheet["A1"].font.bold)
        self.assertGreater(inspection_sheet.column_dimensions["F"].width, 10)
        self.assertIn("yyyy-mm-dd", inspection_sheet["G2"].number_format)
        formatted.close()

    def test_notification_lifecycle_is_user_scoped_and_clickable(self):
        db = self.Session()
        first = Notification(user_id=self.user.id, inspection_id=self.new_id, asset_id=self.asset_id,
                             event_key="test:inspection:complete", kind="inspection_completed", message="Inspection completed")
        second = Notification(user_id=self.user.id, asset_id=self.unmapped_id,
                              event_key="test:maintenance:needed", kind="maintenance_required", message="Maintenance required")
        private = Notification(user_id=self.manager.id, asset_id=self.other_id,
                               event_key="test:private:event", kind="inspection_completed", message="Private notification")
        db.add_all([first, second, private]); db.commit()
        first_id, second_id, private_id = first.id, second.id, private.id
        db.close()

        listed = self.client.get("/notifications")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["unread_count"], 2)
        by_id = {item["id"]: item for item in listed.json()["items"]}
        self.assertEqual(set(by_id), {first_id, second_id})
        self.assertEqual(by_id[first_id]["url"], "/history?image_id=test-new")
        self.assertEqual(by_id[second_id]["url"], f"/assets/{self.unmapped_id}")

        marked = self.client.patch(f"/notifications/{first_id}/read")
        self.assertEqual(marked.status_code, 200)
        self.assertEqual(self.client.get("/notifications").json()["unread_count"], 1)
        self.assertEqual(self.client.patch(f"/notifications/{private_id}/read").status_code, 404)
        self.assertEqual(self.client.post("/notifications/read-all").status_code, 200)
        refreshed = self.client.get("/notifications").json()
        self.assertEqual(refreshed["unread_count"], 0)
        self.assertTrue(all(item["read"] for item in refreshed["items"]))

    def test_persisted_yolo_categories_feed_dashboard_and_date_analytics(self):
        db = self.Session()
        older = db.query(UploadedImage).filter(UploadedImage.id == self.old_id).first()
        newer = db.query(UploadedImage).filter(UploadedImage.id == self.new_id).first()
        older.analysis_json = {**analysis("Medium", coverage=5.0), "detection": {
            "status": "available", "count": 2, "detections": [
                {"class_id": 0, "class_name": "Longitudinal Crack", "confidence": 0.8},
                {"class_id": 99, "class_name": "Damage_99", "confidence": 0.4},
            ],
        }}
        newer.analysis_json = {**analysis("High", coverage=8.0), "detection": {
            "status": "available", "count": 1, "detections": [
                {"class_id": 3, "class_name": "Pothole", "confidence": 0.9},
            ],
        }}
        db.commit()
        dashboard = main.get_dashboard_overview(db=db, current_user=self.manager)
        self.assertEqual(dashboard["detection_category_distribution"], {
            "Longitudinal Crack": 1, "Pothole": 1, "Unmapped class (ID 99)": 1,
        })
        analytics = main.get_damage_analytics(db=db, current_user=self.manager)
        self.assertEqual(analytics["totals"]["detected_damage_instances"], 3)
        self.assertEqual(analytics["totals"]["unmapped_detection_instances"], 1)
        self.assertEqual(len(analytics["detection_by_date"]), 2)
        db.close()

    def test_administrator_user_management_and_self_protection(self):
        self.user.role = "Administrator"
        roles = self.client.get("/admin/roles")
        self.assertEqual(roles.status_code, 200)
        self.assertEqual(len(roles.json()["roles"]), 5)
        created = self.client.post("/admin/users", json={
            "name": "RBAC Test User", "email": "rbac-user@example.com",
            "password": "Temporary-Password-2026", "role": "Civil Engineer",
        })
        self.assertEqual(created.status_code, 201)
        user_id = created.json()["id"]
        self.assertNotIn("hashed_password", created.json())
        self.assertNotIn("password", created.json())
        self.assertEqual(created.json()["role"], "Civil Engineer")
        changed = self.client.patch(f"/admin/users/{user_id}", json={"role": "Maintenance Engineer"})
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.json()["role"], "Maintenance Engineer")
        profile_update = self.client.patch(f"/admin/users/{user_id}", json={"name": "RBAC User Updated", "email": "rbac-user-updated@example.com"})
        self.assertEqual(profile_update.status_code, 200)
        disabled = self.client.patch(f"/admin/users/{user_id}/status", json={"is_active": False})
        self.assertEqual(disabled.status_code, 200)
        self.assertFalse(disabled.json()["is_active"])
        inactive_login = self.client.post("/auth/login", data={"username": "rbac-user-updated@example.com", "password": "Temporary-Password-2026"})
        self.assertEqual(inactive_login.status_code, 401)
        enabled = self.client.patch(f"/admin/users/{user_id}/status", json={"is_active": True})
        self.assertTrue(enabled.json()["is_active"])
        active_login = self.client.post("/auth/login", data={"username": "rbac-user-updated@example.com", "password": "Temporary-Password-2026"})
        self.assertEqual(active_login.status_code, 200)
        self.assertEqual(self.client.patch("/admin/users/1", json={"role": "Civil Engineer"}).status_code, 403)
        self.assertEqual(self.client.patch("/admin/users/1/status", json={"is_active": False}).status_code, 403)
        logs = self.client.get("/admin/audit-logs")
        self.assertEqual(logs.status_code, 200)
        self.assertGreaterEqual(len(logs.json()), 2)
        update_log = next(item for item in logs.json() if item["action"] == "user.updated" and item["details"].get("updated_fields"))
        self.assertEqual(set(update_log["details"]["updated_fields"]), {"name", "email"})
        self.assertNotIn("Temporary-Password-2026", logs.text)
        self.assertNotIn("access_token", logs.text)

    def test_registration_cannot_assign_privileged_role_and_login_returns_effective_role(self):
        registered = self.client.post("/auth/register", json={
            "name": "Registration Test", "email": "registration-test@example.com",
            "password": "Temporary-Password-2026", "role": "Administrator",
        })
        self.assertEqual(registered.status_code, 201)
        self.assertEqual(registered.json()["role"], "Infrastructure Inspector")
        role_rows = ["Civil Engineer", "Infrastructure Inspector", "Maintenance Engineer", "Infrastructure Manager", "Administrator"]
        db = self.Session()
        for index, role in enumerate(role_rows):
            account = User(name=f"Role {index}", email=f"role-{index}@example.com", hashed_password="unused", role=role)
            from auth_utils import hash_password
            account.hashed_password = hash_password("Temporary-Password-2026")
            db.add(account)
        db.commit()
        db.close()
        for index, role in enumerate(role_rows):
            response = self.client.post("/auth/login", data={"username": f"role-{index}@example.com", "password": "Temporary-Password-2026"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["role"], role)
            self.assertIsInstance(response.json()["permissions"], list)
        main.app.dependency_overrides.pop(get_current_user, None)
        self.assertEqual(self.client.get("/admin/users").status_code, 401)

    def test_inspector_can_register_asset_and_receives_initial_assignment(self):
        self.user.role = "Infrastructure Inspector"
        response = self.client.post("/assets", json={
            "name": "Newly registered bridge",
            "type": "Bridge",
            "location": "North approach",
            "latitude": 12.3,
            "longitude": 77.4,
        })
        self.assertEqual(response.status_code, 201)
        asset_id = response.json()["id"]
        listed = self.client.get("/assets")
        self.assertIn(asset_id, [item["id"] for item in listed.json()])
        db = self.Session()
        assignment = db.query(AssetAssignment).filter_by(
            asset_id=asset_id, inspector_user_id=self.user.id
        ).first()
        self.assertIsNotNone(assignment)
        db.close()

    def test_maintenance_engineer_cannot_create_work_on_unassigned_asset(self):
        self.user = self.maintenance_engineer
        response = self.client.post("/maintenance", json={
            "asset_id": self.other.id,
            "priority": "Requires Manual Review",
            "recommendation": "Inspect assigned asset before planning repair",
            "provisional": True,
        })
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
