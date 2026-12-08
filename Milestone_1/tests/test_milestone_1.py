import os
import unittest
import numpy as np
import cv2
from pathlib import Path
from Milestone_1.dataset_analysis.dataset_catalog import get_all_dataset_metadata, get_dataset_by_key
from Milestone_1.dataset_analysis.eda_analyzer import generate_eda_report
from Milestone_1.auth_module.security import hash_password, verify_password, create_access_token, decode_access_token
from Milestone_1.upload_validation.validator import validate_image_file
from Milestone_1.upload_validation.upload_service import process_and_save_upload
from shared.config.settings import settings
from shared.database.db import SessionLocal, init_db
from shared.database.models import User, InfrastructureAsset
from shared.schemas.schemas import InfrastructureAssetCreate
from Milestone_1.asset_management.asset_routes import SUPPORTED_ASSET_TYPES

class TestMilestone1(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()

    def test_01_dataset_catalog(self):
        datasets = get_all_dataset_metadata()
        self.assertEqual(len(datasets), 5)
        keys = [d["dataset_key"] for d in datasets]
        self.assertIn("SDNET2018", keys)
        self.assertIn("Concrete_Crack_Images", keys)
        self.assertIn("RDD2022", keys)
        self.assertIn("CrackForest", keys)
        self.assertIn("Crack500", keys)

        cfd = get_dataset_by_key("CrackForest")
        self.assertEqual(cfd["primary_task"], "Crack Segmentation")

    def test_02_eda_analyzer(self):
        eda = generate_eda_report()
        self.assertGreater(eda["total_images_profiled"], 100000)
        self.assertIn("Longitudinal Cracks (D00)", eda["defect_class_distribution"])
        self.assertIn("Bridges", eda["infrastructure_type_coverage"])

    def test_03_auth_security(self):
        raw_password = "civil_engineering_pass_2026"
        hashed = hash_password(raw_password)
        self.assertTrue(verify_password(raw_password, hashed))
        self.assertFalse(verify_password("wrong_password", hashed))

        payload = {"sub": "inspector_unit_test", "role": "Infrastructure Inspector"}
        token = create_access_token(payload)
        decoded = decode_access_token(token)
        self.assertIsNotNone(decoded)
        self.assertEqual(decoded["sub"], "inspector_unit_test")
        self.assertEqual(decoded["role"], "Infrastructure Inspector")

    def test_04_target_infrastructure_types(self):
        expected_8_types = [
            "Buildings", "Bridges", "Roads", "Tunnels",
            "Dams", "Concrete structures", "Retaining walls", "Industrial structures"
        ]
        for t in expected_8_types:
            self.assertIn(t, SUPPORTED_ASSET_TYPES)

    def test_05_image_quality_validation(self):
        # 1. High contrast, sharp synthetic concrete image
        sharp_img = np.random.normal(150, 40, (300, 300, 3)).clip(0, 255).astype(np.uint8)
        _, sharp_buf = cv2.imencode(".jpg", sharp_img)
        res_sharp = validate_image_file(sharp_buf.tobytes(), "test_sharp.jpg")
        self.assertTrue(res_sharp["is_valid"])
        self.assertFalse(res_sharp["is_blurry"])

        # 2. Heavily blurred image
        blurred_img = cv2.GaussianBlur(sharp_img, (55, 55), 0)
        _, blur_buf = cv2.imencode(".jpg", blurred_img)
        res_blur = validate_image_file(blur_buf.tobytes(), "test_blur.jpg")
        self.assertTrue(res_blur["is_blurry"])

        # 3. Low-light image
        dark_img = np.full((300, 300, 3), 15, dtype=np.uint8)
        _, dark_buf = cv2.imencode(".jpg", dark_img)
        res_dark = validate_image_file(dark_buf.tobytes(), "test_dark.jpg")
        self.assertTrue(res_dark["is_low_light"])

    def test_06_image_upload_and_transforms(self):
        test_img = np.zeros((400, 400, 3), dtype=np.uint8)
        test_img[100:300, 100:300] = 200
        _, buf = cv2.imencode(".png", test_img)
        rel_path, w, h = process_and_save_upload(
            file_bytes=buf.tobytes(),
            original_filename="unit_test_transform.png",
            crop_box=(50, 50, 200, 200),
            rotation_angle=90
        )
        self.assertTrue((settings.UPLOAD_DIR / os.path.basename(rel_path)).exists())
        self.assertEqual(w, 200)
        self.assertEqual(h, 200)

if __name__ == "__main__":
    unittest.main()
