import os
import unittest
from pathlib import Path

from Milestone_4.reporting_system.report_generator import generate_pdf_report, generate_csv_report, generate_excel_report
from Milestone_4.dashboards.dashboard_service import (
    get_inspector_dashboard, get_civil_engineer_dashboard,
    get_infrastructure_manager_dashboard, get_administrator_dashboard
)
from Milestone_4.notification_system.alert_service import create_system_alert, mark_notification_read
from Milestone_4.monitoring_logging.telemetry import check_system_health
from Milestone_4.api_integration.main import (
    app, run_ai_damage_assessment, get_map_geojson, get_map_hotspots,
    compare_asset_inspections, api_system_health, get_model_benchmarks
)
from Milestone_1.auth_module.auth_routes import login_user
from Milestone_1.asset_management.asset_routes import list_infrastructure_assets
from shared.schemas.schemas import UserLogin
from shared.database.db import SessionLocal, init_db
from shared.database.models import User, InfrastructureAsset, Inspection, InspectionImage
from shared.config.settings import settings

class TestMilestone4(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()

    def test_01_report_generation_formats(self):
        sample_report_data = {
            "inspection_uid": "INSP-TEST-001",
            "inspection_date": "2026-10-17",
            "weather_conditions": "Clear / Dry",
            "review_status": "Approved",
            "inspector_name": "Sarah Jenkins",
            "asset_uid": "BRG-2026-002",
            "asset_name": "Golden Valley Suspension Bridge Pier 4",
            "asset_type": "Bridges",
            "material_type": "Prestressed Concrete",
            "latitude": 37.8199,
            "longitude": -122.4783,
            "construction_year": 1974,
            "department": "State DOT",
            "crack_detected": True,
            "confidence_score": 0.94,
            "crack_type": "Vertical cracks",
            "severity": "Severe",
            "priority": "High Priority",
            "recommendation": "Perform structural epoxy injection within 14 days.",
            "rationale": "Crack width exceeds 1.50mm in primary shear transfer zone.",
            "geometry": {
                "length_mm": 120.0,
                "length_px": 480.0,
                "max_width_mm": 1.85,
                "max_width_px": 7.4,
                "avg_width_mm": 1.15,
                "avg_width_px": 4.6,
                "orientation_deg": 88.0,
                "orientation_class": "Vertical",
                "branching_points": 1,
                "crack_density_percent": 1.85,
                "is_calibrated": True
            }
        }

        # 1. PDF Export
        pdf_path = generate_pdf_report(sample_report_data, "test_out.pdf")
        self.assertTrue(os.path.exists(pdf_path))
        self.assertGreater(os.path.getsize(pdf_path), 1000)

        # 2. CSV Export
        csv_path = generate_csv_report(sample_report_data, "test_out.csv")
        self.assertTrue(os.path.exists(csv_path))
        self.assertGreater(os.path.getsize(csv_path), 50)

        # 3. Excel Export (.xlsx)
        excel_path = generate_excel_report(sample_report_data, "test_out.xlsx")
        self.assertTrue(os.path.exists(excel_path))
        self.assertGreater(os.path.getsize(excel_path), 1000)

    def test_02_dashboard_services(self):
        db = SessionLocal()
        try:
            insp = get_inspector_dashboard(db, inspector_id=1)
            self.assertEqual(insp["dashboard_role"], "Infrastructure Inspector")

            eng = get_civil_engineer_dashboard(db)
            self.assertEqual(eng["dashboard_role"], "Civil Engineer")

            mgr = get_infrastructure_manager_dashboard(db)
            self.assertEqual(mgr["dashboard_role"], "Infrastructure Manager")

            adm = get_administrator_dashboard(db)
            self.assertEqual(adm["dashboard_role"], "Administrator")
        finally:
            db.close()

    def test_03_notification_service(self):
        db = SessionLocal()
        try:
            user = db.query(User).first()
            notif = create_system_alert(
                db=db,
                user_id=user.id,
                title="Critical Shear Crack Alert",
                message="Crack width exceeds 2.5mm on Pier 4.",
                alert_level="Critical",
                event_type="Severe damage identified"
            )
            self.assertIsNotNone(notif.id)
            self.assertFalse(notif.is_read)

            success = mark_notification_read(db, notif.id)
            self.assertTrue(success)
        finally:
            db.close()

    def test_04_system_health_telemetry(self):
        db = SessionLocal()
        try:
            health = check_system_health(db)
            self.assertEqual(health["status"], "Healthy")
            self.assertIn("Connected", health["database"]["status"])
            self.assertTrue(health["storage"]["upload_directory_writable"])
        finally:
            db.close()

    def test_05_api_endpoints_integration(self):
        db = SessionLocal()
        try:
            # 1. Test Auth login function
            login_req = UserLogin(username="admin", password="admin123")
            auth_res = login_user(login_req, db)
            self.assertIsNotNone(auth_res["access_token"])
            self.assertEqual(auth_res["user"].role, "Administrator")

            # 2. Test Assets API function
            assets = list_infrastructure_assets(None, None, None, db)
            self.assertGreaterEqual(len(assets), 8)

            # 3. Test Mapping GeoJSON API function
            geojson = get_map_geojson(None, db)
            self.assertEqual(geojson["type"], "FeatureCollection")

            # 4. Test Health API function
            health = api_system_health(db)
            self.assertEqual(health["status"], "Healthy")

            # 5. Test Models Benchmarks function
            benchmarks = get_model_benchmarks()
            self.assertIn("detection_comparison", benchmarks)
            self.assertIn("segmentation_comparison", benchmarks)
        finally:
            db.close()

    def test_06_end_to_end_assessment_with_4k_dimensions(self):
        """
        End-to-end integration test verifying run_ai_damage_assessment with a 4K resolution image (2160x3840).
        Verifies that no broadcasting error occurs and all derivative images are successfully generated.
        """
        import cv2
        import numpy as np
        db = SessionLocal()
        try:
            # 1. Create a 4K test image (2160x3840x3) on disk
            h, w = 2160, 3840
            img_4k = np.full((h, w, 3), 170, dtype=np.uint8)
            # Add crack line across the center
            cv2.line(img_4k, (400, 1080), (3440, 1100), (30, 30, 30), 8)
            test_filename = "test_4k_bridge_pier.jpg"
            img_path = settings.UPLOAD_DIR / test_filename
            cv2.imwrite(str(img_path), img_4k)

            # 2. Register InspectionImage in database
            asset = db.query(InfrastructureAsset).first()
            insp = db.query(Inspection).first()
            test_img_record = InspectionImage(
                inspection_id=insp.id,
                file_path=f"uploads/{test_filename}",
                original_filename=test_filename,
                file_size_kb=os.path.getsize(img_path) / 1024.0,
                width=w,
                height=h,
                quality_assessment_passed=True,
                blur_score=150.0,
                is_blurry=False,
                brightness_score=170.0,
                is_low_light=False
            )
            db.add(test_img_record)
            db.commit()
            db.refresh(test_img_record)

            admin = db.query(User).filter(User.username == "admin").first()

            # 3. Call run_ai_damage_assessment
            result = run_ai_damage_assessment(
                image_id=test_img_record.id,
                mm_per_pixel=0.35,
                current_user=admin,
                db=db
            )

            # 4. Validate output
            self.assertTrue(hasattr(result, "crack_detected"))
            self.assertGreater(result.confidence_score, 0.0)
            self.assertIsNotNone(result.severity_assessment)

            # 5. Check generated overlay image dimensions
            overlay_rel = result.overlay_image_path
            overlay_full = settings.BASE_DIR / overlay_rel
            self.assertTrue(overlay_full.exists())
            saved_overlay = cv2.imread(str(overlay_full))
            self.assertIsNotNone(saved_overlay)
            self.assertEqual(saved_overlay.shape, (2160, 3840, 3))

            gradcam_rel = result.gradcam_image_path
            gradcam_full = settings.BASE_DIR / gradcam_rel
            self.assertTrue(gradcam_full.exists())
            saved_gradcam = cv2.imread(str(gradcam_full))
            self.assertIsNotNone(saved_gradcam)
            self.assertEqual(saved_gradcam.shape, (2160, 3840, 3))

        finally:
            db.close()

if __name__ == "__main__":
    unittest.main()
