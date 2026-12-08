import unittest
from fastapi.testclient import TestClient
from Milestone_4.api_integration.main import app
from shared.database.db import SessionLocal, init_db
from shared.database.models import User, InfrastructureAsset, Inspection, InspectionImage
from shared.config.settings import settings
import numpy as np
import cv2

class TestAdvancedFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        login_res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert login_res.status_code == 200
        cls.headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

        # Ensure a test image exists
        cls.image = cls.db.query(InspectionImage).first()
        if not cls.image:
            # Create synthetic test asset, inspection, image
            asset = cls.db.query(InfrastructureAsset).first()
            if not asset:
                asset = InfrastructureAsset(
                    asset_uid="TST-ASSET-01",
                    name="Test Bridge Pier",
                    asset_type="Bridges",
                    material_type="Reinforced Concrete",
                    location_description="Test Locus",
                    latitude=37.77,
                    longitude=-122.42,
                    construction_year=2000,
                    department="DOT"
                )
                cls.db.add(asset)
                cls.db.commit()
                cls.db.refresh(asset)

            user = cls.db.query(User).first()
            insp = Inspection(
                inspection_uid="INSP-TST-99",
                asset_id=asset.id,
                inspector_id=user.id if user else 1,
                status="Completed",
                weather_conditions="Clear"
            )
            cls.db.add(insp)
            cls.db.commit()
            cls.db.refresh(insp)

            # Create synthetic image on disk
            img_bgr = np.ones((640, 640, 3), dtype=np.uint8) * 128
            cv2.line(img_bgr, (200, 100), (200, 500), (30, 30, 30), 4)
            test_path = settings.UPLOAD_DIR / "test_synth_adv.jpg"
            cv2.imwrite(str(test_path), img_bgr)

            cls.image = InspectionImage(
                inspection_id=insp.id,
                file_path=f"uploads/test_synth_adv.jpg",
                original_filename="test_synth_adv.jpg",
                width=640,
                height=640
            )
            cls.db.add(cls.image)
            cls.db.commit()
            cls.db.refresh(cls.image)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_quality_assessment_endpoint(self):
        res = self.client.get(f"/api/v1/inspections/{self.image.id}/quality", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("overall_accepted", data)
        self.assertIn("checks_table", data)
        self.assertTrue(len(data["checks_table"]) >= 6)

    def test_02_augmentations_endpoint(self):
        res = self.client.get(f"/api/v1/inspections/{self.image.id}/augmentations", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("augmentations", data)
        self.assertTrue(len(data["augmentations"]) >= 7)

    def test_03_calibration_endpoint(self):
        payload = {
            "point_a_x": 100.0,
            "point_a_y": 100.0,
            "point_b_x": 300.0,
            "point_b_y": 100.0,
            "reference_length_mm": 50.0
        }
        res = self.client.post(f"/api/v1/inspections/{self.image.id}/calibrate", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("is_calibrated"))
        self.assertAlmostEqual(data.get("scale_factor_mm_per_pixel"), 50.0 / 200.0, places=2)

    def test_04_pipeline_endpoint(self):
        res = self.client.get(f"/api/v1/inspections/{self.image.id}/pipeline", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("stages", data)
        self.assertEqual(len(data["stages"]), 11)

    def test_05_metadata_endpoint(self):
        res = self.client.get(f"/api/v1/inspections/{self.image.id}/metadata", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("file_information", data)
        self.assertIn("inspection_context", data)
        self.assertIn("infrastructure_asset", data)
        self.assertIn("calibration_status", data)

if __name__ == "__main__":
    unittest.main()
