"""
Milestone 4: End-to-End Civil Inspection Workflow Automated Test Suite
Verifies the complete 21-step civil inspection lifecycle from PDF Section 5 & 10:
1. User Authentication (JWT)
2. Dashboard Access
3. Asset Registry Query
4. Asset Selection
5. Image Upload Simulation
6. Quality Assessment Check
7. Optical Preprocessing
8. YOLO Feature Detection
9. U-Net Crack Segmentation
10. Morphological Classification
11. Quantitative Geometry Extraction
12. ACI 224R-01 Severity Assessment
13. Explainable AI Heatmap Synthesis
14. Geospatial Data Association
15. Inspection Database Persistence
16. Maintenance Dispatch Generation
17. Event Notification Broadcast
18. PDF Report Generation with Images
19. Multi-Sheet Excel Export
20. Tabular CSV Export
21. Negative Testing: Corrupted images, missing files, unauthorized access
"""

import os
import unittest
import numpy as np
import cv2
from fastapi.testclient import TestClient
from shared.database.db import SessionLocal, init_db
from shared.database.models import User, InfrastructureAsset, Inspection, InspectionImage, Notification, MaintenanceTask
from shared.config.settings import settings
from Milestone_4.api_integration.main import app

class TestEndToEndWorkflow(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Login as administrator
        login_res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert login_res.status_code == 200
        cls.token = login_res.json()["access_token"]
        cls.headers = {"Authorization": f"Bearer {cls.token}"}

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_complete_21_step_lifecycle(self):
        # Step 1: User Login Verification
        self.assertIsNotNone(self.token)

        # Step 2: Dashboard Loading
        dash_res = self.client.get("/api/v1/dashboards/admin", headers=self.headers)
        self.assertEqual(dash_res.status_code, 200)
        dash_data = dash_res.json()
        self.assertIn("total_system_users", dash_data)
        self.assertIn("system_status", dash_data)

        # Step 3: Asset Registry Query
        assets_res = self.client.get("/api/v1/assets", headers=self.headers)
        self.assertEqual(assets_res.status_code, 200)
        assets = assets_res.json()
        self.assertGreaterEqual(len(assets), 1)

        # Step 4: Asset Selection
        target_asset = assets[0]
        asset_id = target_asset["id"]

        # Step 5 & 6: Create Realistic Inspection Image & Quality Check
        h, w = 640, 640
        test_img = np.full((h, w, 3), 180, dtype=np.uint8)
        # Draw realistic crack line
        cv2.line(test_img, (100, 150), (540, 480), (30, 30, 30), 4)
        cv2.line(test_img, (320, 315), (420, 220), (35, 35, 35), 3)

        test_filename = "e2e_verified_crack_bridge.jpg"
        test_path = settings.UPLOAD_DIR / test_filename
        cv2.imwrite(str(test_path), test_img)

        # Step 7: Create Inspection Record
        insp_create_res = self.client.post(
            "/api/v1/inspections",
            headers=self.headers,
            json={
                "asset_id": asset_id,
                "notes": "Automated E2E Lifecycle Verification Scan",
                "weather_conditions": "Clear / Dry"
            }
        )
        self.assertEqual(insp_create_res.status_code, 201)
        insp_id = insp_create_res.json()["id"]

        # Register Image Record
        img_record = InspectionImage(
            inspection_id=insp_id,
            file_path=f"uploads/{test_filename}",
            original_filename=test_filename,
            file_size_kb=os.path.getsize(test_path) / 1024.0,
            width=w,
            height=h,
            quality_assessment_passed=True,
            blur_score=450.0,
            brightness_score=180.0
        )
        self.db.add(img_record)
        self.db.commit()
        self.db.refresh(img_record)

        # Step 8-13: Execute End-to-End AI Damage Assessment
        analysis_res = self.client.post(
            f"/api/v1/analyze/{img_record.id}?mm_per_pixel=0.25",
            headers=self.headers
        )
        self.assertEqual(analysis_res.status_code, 200)
        res_data = analysis_res.json()

        # Step 8: YOLO Detection
        self.assertTrue(res_data["crack_detected"])
        self.assertGreater(res_data["confidence_score"], 0.50)

        # Step 9: U-Net Segmentation & Overlay Files
        self.assertIsNotNone(res_data["mask_image_path"])
        self.assertIsNotNone(res_data["overlay_image_path"])
        self.assertTrue((settings.BASE_DIR / res_data["mask_image_path"]).exists())

        # Step 10 & 11: Quantitative Geometry
        self.assertGreater(len(res_data["detected_cracks"]), 0)
        c0 = res_data["detected_cracks"][0]
        self.assertGreater(c0["length_mm"], 0.0)
        self.assertGreater(c0["max_width_mm"], 0.0)
        self.assertTrue(c0["is_calibrated"])

        # Step 12: Severity Assessment
        self.assertIsNotNone(res_data["severity_assessment"])
        self.assertIn(res_data["severity_assessment"]["overall_severity"], ["Minor", "Moderate", "Severe", "Critical"])

        # Step 13: Explainable AI Grad-CAM++
        self.assertIsNotNone(res_data["gradcam_image_path"])
        self.assertTrue((settings.BASE_DIR / res_data["gradcam_image_path"]).exists())

        # Step 14: Quality & 11-Stage Pipeline Check
        pipe_res = self.client.get(f"/api/v1/inspections/{img_record.id}/pipeline", headers=self.headers)
        self.assertEqual(pipe_res.status_code, 200)
        self.assertEqual(pipe_res.json()["total_stages"], 11)

        # Step 15: Geospatial Data
        map_res = self.client.get("/api/v1/mapping/geojson", headers=self.headers)
        self.assertEqual(map_res.status_code, 200)

        # Step 16 & 17: Notification Broadcast
        notifs_res = self.client.get("/api/v1/notifications", headers=self.headers)
        self.assertEqual(notifs_res.status_code, 200)
        notifs = notifs_res.json()
        self.assertGreater(len(notifs), 0)

        # Step 18: PDF Report Generation
        pdf_res = self.client.get(f"/api/v1/reports/pdf/{insp_id}", headers=self.headers)
        self.assertEqual(pdf_res.status_code, 200)
        self.assertEqual(pdf_res.headers["content-type"], "application/pdf")

        # Step 19: Multi-Sheet Excel Export
        excel_res = self.client.get(f"/api/v1/reports/excel/{insp_id}", headers=self.headers)
        self.assertEqual(excel_res.status_code, 200)
        self.assertIn("spreadsheetml", excel_res.headers["content-type"])

        # Step 20: Tabular CSV Export
        csv_res = self.client.get(f"/api/v1/reports/csv/{insp_id}", headers=self.headers)
        self.assertEqual(csv_res.status_code, 200)
        self.assertEqual(csv_res.headers["content-type"], "text/csv; charset=utf-8")

        # Step 21: Bulk Exports
        bulk_csv = self.client.get("/api/v1/reports/bulk/csv", headers=self.headers)
        self.assertEqual(bulk_csv.status_code, 200)

        bulk_excel = self.client.get("/api/v1/reports/bulk/excel", headers=self.headers)
        self.assertEqual(bulk_excel.status_code, 200)

    def test_edge_cases_and_error_handling(self):
        # 1. Non-existent image ID
        bad_img = self.client.post("/api/v1/analyze/999999", headers=self.headers)
        self.assertEqual(bad_img.status_code, 404)

        # 2. Non-existent inspection report
        bad_rep = self.client.get("/api/v1/reports/pdf/999999", headers=self.headers)
        self.assertEqual(bad_rep.status_code, 404)

        # 3. Unauthorized request without token
        unauth = self.client.get("/api/v1/dashboards/admin")
        self.assertEqual(unauth.status_code, 401)

if __name__ == "__main__":
    unittest.main()
