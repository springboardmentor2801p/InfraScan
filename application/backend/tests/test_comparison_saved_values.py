"""Focused isolated SQLite regression tests for per-inspection comparison values."""
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory
import unittest
from types import SimpleNamespace
from pathlib import Path
import sys
from unittest.mock import patch
from PIL import Image

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main
from database import Base
from models import Asset, UploadedImage
from user_models import User


class ComparisonSavedValuesTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        self.db = self.Session()
        self.user = User(id=991, name="Test Admin", email="comparison-test@example.invalid", hashed_password="unused", role="Administrator")
        asset = Asset(name="Comparison Fixture", type="Bridge", location="Test", latitude=12.5, longitude=77.5)
        self.db.add_all([self.user, asset])
        self.db.flush()
        now = datetime.now(timezone.utc)
        old_analysis = {
            "inspection_status": "partial",
            "classification": {"prediction": "Cracked", "confidence": 0.705},
            "severity_assessment": {},
            "segmentation": {"status": "unavailable"},
            "geometry": {"status": "available", "dimensions": {"width_px": 512, "height_px": 512},
                         "crack_pixel_area": 16192, "skeleton_length_px": 7030,
                         "calibration": {"status": "uncalibrated"}},
            "detection": {"status": "available", "count": 0, "detections": []},
        }
        new_analysis = {
            "inspection_status": "complete",
            "classification": {"prediction": "Cracked", "confidence": 0.91},
            "severity_assessment": {"category": "Medium", "score": 41},
            "segmentation": {"status": "available", "mask_dimensions": [227, 227], "crack_coverage_percent": 0.24},
            "geometry": {"status": "available", "dimensions": {"width_px": 227, "height_px": 227},
                         "crack_pixel_area": 125, "area_percentage": 0.24,
                         "skeleton_length_px": 23, "mean_width_px": 4.72,
                         "max_width_px": 6.32, "calibration": {"status": "uncalibrated"}},
            "detection": {"status": "available", "count": 0, "detections": []},
        }
        self.old = UploadedImage(asset_id=asset.id, image_id="comparison-old", original_filename="old.jpg",
            original_path="old.jpg", processed_path="old.jpg", original_format="JPEG", processed_format="JPEG",
            processed_width=512, processed_height=512, uploaded_by_id=self.user.id, uploaded_at=now-timedelta(days=10), analysis_json=old_analysis)
        self.new = UploadedImage(asset_id=asset.id, image_id="comparison-new", original_filename="new.jpg",
            original_path="new.jpg", processed_path="new.jpg", original_format="JPEG", processed_format="JPEG",
            processed_width=227, processed_height=227, uploaded_by_id=self.user.id, uploaded_at=now, analysis_json=new_analysis)
        self.db.add_all([self.old, self.new])
        self.db.commit()
        self.asset_id, self.old_id, self.new_id = asset.id, self.old.image_id, self.new.image_id

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_valid_latest_geometry_stays_visible_without_false_delta(self):
        result = main.compare_asset_inspections(self.asset_id, self.old_id, self.new_id, self.db, self.user)
        area = next(row for row in result["metrics"] if row["key"] == "crack_area_pixels")
        self.assertIsNone(area["older_value"])
        self.assertEqual(area["newer_value"], 125)
        self.assertEqual(area["trend"], "unavailable")
        self.assertIsNone(area["change"])
        self.assertEqual(area["comparability"], "not_comparable")

        severity = next(row for row in result["metrics"] if row["key"] == "severity_score")
        self.assertIsNone(severity["older_value"])
        self.assertEqual(severity["newer_value"], 41)
        self.assertEqual(severity["comparability"], "partial")
        self.assertEqual(severity["trend"], "unavailable")

        self.assertIn("Segmentation is unavailable", result["geometry_comparison"]["reason"])
        self.assertIn("uncalibrated", result["geometry_comparison"]["physical_reason"])
        self.assertEqual(result["yolo_comparison"]["previous_status"], "completed_zero_detections")
        self.assertEqual(result["yolo_comparison"]["latest_status"], "completed_zero_detections")

    def test_analytics_coverage_rejects_missing_or_misaligned_segmentation(self):
        stale = {
            "image": SimpleNamespace(processed_width=512, processed_height=512),
            "segmentation": {"status": "unavailable", "crack_coverage_percent": 6.1},
            "geometry": {"dimensions": {"width_px": 512, "height_px": 512}, "area_percentage": 6.1,
                         "crack_pixel_area": 16192, "skeleton_length_px": 7030},
        }
        self.assertEqual(main._coverage_metric(stale), (None, None))

        misaligned = {
            "image": SimpleNamespace(processed_width=227, processed_height=227),
            "segmentation": {"status": "available", "mask_dimensions": [256, 256], "crack_coverage_percent": 0.24},
            "geometry": {"status": "available", "dimensions": {"width_px": 227, "height_px": 227},
                         "area_percentage": 0.24, "crack_pixel_area": 125},
        }
        self.assertEqual(main._coverage_metric(misaligned), (None, None))

    def test_analytics_omits_invalid_geometry_and_returns_priority_breakdowns(self):
        result = main.get_damage_analytics(db=self.db, current_user=self.user)
        area = result["geometry"]["image_space"]["crack_pixel_area"]["by_dimensions"]
        self.assertEqual(set(area), {"227x227"})
        self.assertEqual(area["227x227"]["mean"], 125.0)
        self.assertEqual(result["infrastructure_type_distribution"], {"Bridge": 2})
        self.assertEqual(sum(result["maintenance_priority_distribution"].values()), 1)

    def test_selected_inspection_pdf_contains_pdf_header_and_includes_available_images(self):
        with TemporaryDirectory(prefix="infrascan-comparison-pdf-") as temporary_dir:
            root = Path(temporary_dir)
            processed_dir, results_dir = root / "processed", root / "results"
            processed_dir.mkdir(); results_dir.mkdir()
            for record, color in ((self.old, "white"), (self.new, "gray")):
                record.processed_path = str(processed_dir / f"{record.image_id}.jpg")
                Image.new("RGB", (record.processed_width, record.processed_height), color).save(record.processed_path)
                Image.new("RGB", (record.processed_width, record.processed_height), color).save(results_dir / f"{record.image_id}_annotated.jpg")
            self.db.commit()
            with patch.object(main, "BASE_DIR", root), patch.object(main, "PROCESSED_DIR", processed_dir), patch.object(main, "ML_RESULTS_DIR", results_dir):
                response = main.download_inspection_comparison_report(self.asset_id, self.old_id, self.new_id, self.db, self.user)
            self.assertEqual(response.media_type, "application/pdf")
            self.assertTrue(response.body.startswith(b"%PDF-"))

    def test_comparison_pdf_omits_annotated_image_when_yolo_is_unavailable(self):
        from reportlab.platypus import Spacer

        with TemporaryDirectory(prefix="infrascan-comparison-pdf-yolo-") as temporary_dir:
            root = Path(temporary_dir)
            processed_dir, results_dir = root / "processed", root / "results"
            processed_dir.mkdir(); results_dir.mkdir()
            for record, color in ((self.old, "white"), (self.new, "gray")):
                record.processed_path = str(processed_dir / f"{record.image_id}.jpg")
                Image.new("RGB", (record.processed_width, record.processed_height), color).save(record.processed_path)
                Image.new("RGB", (record.processed_width, record.processed_height), color).save(results_dir / f"{record.image_id}_annotated.jpg")
            updated = dict(self.new.analysis_json)
            updated["detection"] = {"status": "unavailable", "reason": "This saved result predates the current YOLO model."}
            self.new.analysis_json = updated
            self.db.commit()

            included_images = []
            def record_image(path, **_kwargs):
                included_images.append(Path(path).name)
                return Spacer(1, 1)

            with patch.object(main, "BASE_DIR", root), patch.object(main, "PROCESSED_DIR", processed_dir), \
                    patch.object(main, "ML_RESULTS_DIR", results_dir), patch("reportlab.platypus.Image", side_effect=record_image):
                response = main.download_inspection_comparison_report(self.asset_id, self.old_id, self.new_id, self.db, self.user)

            self.assertEqual(response.media_type, "application/pdf")
            self.assertTrue(response.body.startswith(b"%PDF-"))
            self.assertIn("comparison-old_annotated.jpg", included_images)
            self.assertNotIn("comparison-new_annotated.jpg", included_images)

    def test_map_returns_saved_detection_detail_for_latest_marker(self):
        updated = dict(self.new.analysis_json)
        updated["detection"] = {"status": "available", "count": 1, "detections": [
            {"class_id": 3, "class_name": "Pothole", "confidence": 0.82, "bbox": [10, 20, 80, 100]},
        ]}
        self.new.analysis_json = updated
        self.db.commit()
        result = main.get_mapping_overview(db=self.db, current_user=self.user)
        marker = next(item for item in result["markers"] if item["asset_id"] == self.asset_id)
        self.assertEqual(marker["inspection"]["detection_categories"], {"Pothole": 1})
        self.assertEqual(marker["inspection"]["detections"][0]["bbox"], [10, 20, 80, 100])
        self.assertIn("priority", marker["maintenance_priority"])


if __name__ == "__main__":
    unittest.main()
