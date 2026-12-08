import ast
import io
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from geometry import extract_crack_geometry, resolve_calibration
from severity import assess_damage_severity, DISAGREEMENT_REVIEW_COVERAGE_PERCENT

try:
    import explainability
    import classification
    import torch
    EXPLAINABILITY_AVAILABLE = True
except ModuleNotFoundError:
    explainability = None
    classification = None
    torch = None
    EXPLAINABILITY_AVAILABLE = False


def valid_inputs(area_pct=0.2, max_width=2, length=50, class_name="Cracked", width=1000, height=1000):
    return (
        {"status": "available", "prediction": class_name, "class_id": int(class_name == "Cracked"), "confidence": 0.99},
        {"status": "available", "area_percentage": area_pct, "crack_pixel_area": int(area_pct * width * height / 100),
         "skeleton_length_px": length, "mean_width_px": max_width / 2, "max_width_px": max_width,
         "dimensions": {"width_px": width, "height_px": height}, "calibration": {"status": "uncalibrated"}},
        {"is_valid": True, "status": "PASSED"},
    )


class Milestone3Tests(unittest.TestCase):
    def test_empty_mask_and_missing_scale(self):
        result = extract_crack_geometry(np.zeros((32, 48), dtype=np.uint8))
        self.assertEqual(result["crack_pixel_area"], 0)
        self.assertEqual(result["skeleton_length_px"], 0)
        self.assertIsNone(result["crack_length_mm"])
        self.assertEqual(result["calibration"]["status"], "uncalibrated")


    def test_single_component_pixel_geometry_and_calibration(self):
        mask = np.zeros((32, 48), dtype=np.uint8)
        mask[10:14, 8:28] = 1
        result = extract_crack_geometry(mask, {"method": "reference_object", "reference_pixels": 100, "reference_mm": 10})
        self.assertEqual(result["crack_pixel_area"], 80)
        self.assertEqual(result["connected_region_count"], 1)
        self.assertEqual(result["bounding_box"], [8, 10, 20, 4])
        self.assertEqual(result["bounding_box_width_px"], 20)
        self.assertGreater(result["skeleton_pixel_count"], 0)
        self.assertEqual(result["calibration"]["mm_per_pixel"], 0.1)
        self.assertEqual(result["crack_length_mm"], round(result["skeleton_length_px"] * 0.1, 3))
        self.assertIsNotNone(result["mean_width_mm"])
        self.assertAlmostEqual(result["min_width_mm"], result["min_width_px"] * 0.1, places=3)
        self.assertLessEqual(result["min_width_px"], result["mean_width_px"])
        self.assertLessEqual(result["mean_width_px"], result["max_width_px"])
        self.assertEqual(set(result["width_distribution_px"]), {"p10", "p50", "p90"})


    def test_multiple_components_and_invalid_calibration(self):
        mask = np.zeros((40, 50), dtype=np.uint8)
        mask[2:6, 3:10] = 1
        mask[25:28, 35:45] = 1
        result = extract_crack_geometry(mask, {"method": "reference_object", "reference_pixels": 0, "reference_mm": 25})
        self.assertEqual(result["connected_region_count"], 2)
        self.assertEqual(len(result["region_statistics"]), 2)
        self.assertEqual(result["calibration"]["status"], "invalid")
        self.assertIsNone(result["crack_length_mm"])


    def test_severity_scenarios(self):
        cases = [
            ({"area_pct": 0.2, "max_width": 2, "length": 50}, "Low"),
            ({"area_pct": 2.0, "max_width": 5, "length": 200}, "Medium"),
            ({"area_pct": 4.0, "max_width": 10, "length": 300}, "High"),
            ({"area_pct": 5.0, "max_width": 20, "length": 500}, "Critical"),
        ]
        for kwargs, expected in cases:
            with self.subTest(expected=expected):
                cls, geometry, quality = valid_inputs(**kwargs)
                result = assess_damage_severity(cls, geometry, quality)
                self.assertEqual(result["category"], expected)
                self.assertEqual(result["status"], "preliminary")
                self.assertTrue(result["classifier_confidence_separate"])
                self.assertTrue(math.isclose(sum(x["score_contribution"] for x in result["contributing_factors"]), result["score"], abs_tol=0.2))
                self.assertEqual(sum(x["maximum_contribution"] for x in result["score_breakdown"]), 100.0)
                self.assertIn("/", result["explanation"])


    def test_severity_requires_available_segmentation_and_detects_conflict(self):
        cls, geometry, quality = valid_inputs()
        self.assertEqual(assess_damage_severity(cls, {"status": "unavailable"}, quality)["status"], "insufficient_data")
        cls, geometry, quality = valid_inputs(class_name="Cracked")
        geometry["crack_pixel_area"] = 0
        geometry["area_percentage"] = 0
        geometry["skeleton_length_px"] = 0
        geometry["max_width_px"] = 0
        self.assertEqual(assess_damage_severity(cls, geometry, quality)["status"], "insufficient_data")


    def test_severity_uncalibrated_and_quality_warning_is_limited(self):
        cls, geometry, quality = valid_inputs(class_name="Uncracked")
        quality["status"] = "WARNING"
        result = assess_damage_severity(cls, geometry, quality)
        self.assertEqual(result["category"], "Low")
        self.assertEqual(result["calibration_status"], "uncalibrated")
        self.assertEqual(result["assessment_confidence"], "limited")
        self.assertTrue(result["missing_information"])


    def test_low_classifier_confidence_is_reported_but_not_used_as_severity(self):
        high, geometry, quality = valid_inputs(class_name="Cracked")
        low = dict(high, confidence=0.2)
        high_result = assess_damage_severity(high, geometry, quality)
        low_result = assess_damage_severity(low, geometry, quality)
        self.assertEqual(low_result["score"], high_result["score"])
        self.assertEqual(low_result["category"], high_result["category"])
        self.assertEqual(low_result["classifier_confidence"], 0.2)
        confidence_factor = next(
            item for item in low_result["contributing_factors"]
            if "Classifier confidence" in item["name"]
        )
        self.assertEqual(confidence_factor["score_contribution"], 0.0)


    def test_cracked_classification_small_and_substantial_masks_keep_visual_score(self):
        cls, geometry, quality = valid_inputs(class_name="Cracked", area_pct=0.2, max_width=2, length=50)
        small = assess_damage_severity(cls, geometry, quality)
        self.assertEqual(small["status"], "preliminary")
        self.assertIsNotNone(small["category"])

        cls, geometry, quality = valid_inputs(class_name="Cracked", area_pct=6.0, max_width=10, length=300)
        substantial = assess_damage_severity(cls, geometry, quality)
        self.assertEqual(substantial["status"], "preliminary")
        self.assertIsNotNone(substantial["category"])
        self.assertEqual(substantial["classifier_prediction"], "Cracked")


    def test_uncracked_zero_mask_remains_low(self):
        cls, geometry, quality = valid_inputs(class_name="Uncracked")
        geometry.update({"area_percentage": 0.0, "crack_pixel_area": 0, "skeleton_length_px": 0.0,
                         "mean_width_px": 0.0, "max_width_px": 0.0})
        result = assess_damage_severity(cls, geometry, quality)
        self.assertEqual(result["status"], "preliminary")
        self.assertEqual(result["category"], "Low")
        self.assertEqual(result["score"], 0.0)


    def test_uncracked_substantial_mask_requires_review_without_category(self):
        cls, geometry, quality = valid_inputs(class_name="Uncracked", area_pct=6.0, max_width=20, length=500)
        result = assess_damage_severity(cls, geometry, quality)
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["status_label"], "Review Required – Model Disagreement")
        self.assertIsNone(result["category"])
        self.assertIsNotNone(result["score"])  # provisional geometry score retained for review
        self.assertEqual(result["classifier_prediction"], "Uncracked")
        self.assertEqual(result["classifier_confidence"], cls["confidence"])
        self.assertEqual(result["review_trigger_coverage_percent"], DISAGREEMENT_REVIEW_COVERAGE_PERCENT)
        self.assertEqual(len(result["score_breakdown"]), 4)


    def test_uncracked_coverage_below_review_trigger_does_not_trigger_review(self):
        cls, geometry, quality = valid_inputs(class_name="Uncracked", area_pct=4.99)
        result = assess_damage_severity(cls, geometry, quality)
        self.assertEqual(result["status"], "preliminary")
        self.assertIsNotNone(result["category"])

        cls, geometry, quality = valid_inputs(
            class_name="Uncracked", area_pct=DISAGREEMENT_REVIEW_COVERAGE_PERCENT
        )
        result = assess_damage_severity(cls, geometry, quality)
        self.assertEqual(result["status"], "review_required")


    def test_uncracked_critical_geometry_requires_review_below_area_trigger(self):
        cls, geometry, quality = valid_inputs(
            class_name="Uncracked", area_pct=4.99, max_width=40, length=500
        )
        result = assess_damage_severity(cls, geometry, quality)
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["category"], None)
        self.assertEqual(result["score"], 91.1)
        self.assertEqual(
            result["review_reason"],
            "critical_geometry_score_with_uncracked_prediction",
        )
        self.assertEqual(result["review_trigger_coverage_percent"], 5.0)
        self.assertTrue(any("below the 5% area review trigger" in item for item in result["missing_information"]))


    def test_warning_quality_retains_limited_confidence_with_mask(self):
        cls, geometry, quality = valid_inputs(class_name="Cracked", area_pct=1.0, max_width=4, length=100)
        quality["status"] = "WARNING"
        result = assess_damage_severity(cls, geometry, quality)
        self.assertEqual(result["status"], "preliminary")
        self.assertEqual(result["assessment_confidence"], "limited")
        self.assertTrue(any("quality warnings" in item.lower() for item in result["missing_information"]))


    def test_missing_classifier_returns_insufficient_data(self):
        _, geometry, quality = valid_inputs()
        result = assess_damage_severity({"status": "unavailable", "prediction": None}, geometry, quality)
        self.assertEqual(result["status"], "insufficient_data")
        self.assertIsNone(result["category"])
        self.assertEqual(result["assessment_confidence"], "unavailable")


    @unittest.skipUnless(EXPLAINABILITY_AVAILABLE, "PyTorch is not installed in this local environment.")
    def test_classifier_identifies_binary_crack_presence_task(self):
        class FixedClassifier(torch.nn.Module):
            def forward(self, image_tensor):
                return torch.tensor([[0.0, 2.0]], device=image_tensor.device).repeat(image_tensor.shape[0], 1)

        with patch.object(classification, "load_classifier", return_value=FixedClassifier()):
            result = classification.predict_crack(Image.new("RGB", (64, 48), "gray"))
        self.assertEqual(result["task"], "crack_presence")
        self.assertEqual(result["task_label"], "Binary crack presence classification")
        self.assertEqual(result["model_name"], "MobileNetV2")
        self.assertEqual(result["prediction"], "Cracked")
        self.assertGreater(result["confidence"], 0.5)


    def test_inspection_handler_returns_review_status_and_original_outputs(self):
        backend_dir = ML_DIR.parent / "backend"
        sys.path.insert(0, str(backend_dir))
        import main as backend_main
        from database import Base
        from models import Asset, UploadedImage, AssetAssignment
        from user_models import User
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        from tempfile import TemporaryDirectory

        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(engine)
        db = sessionmaker(bind=engine)()
        old_dirs = (backend_main.ORIGINAL_DIR, backend_main.PROCESSED_DIR, backend_main.ML_RESULTS_DIR)
        user = User(id=31, name="Test", email="severity-test@example.invalid", hashed_password="x", role="inspector")
        try:
            with TemporaryDirectory(prefix="infrascan-severity-api-") as temp_dir:
                root = Path(temp_dir)
                originals, processed, results = root / "originals", root / "processed", root / "results"
                originals.mkdir(); processed.mkdir(); results.mkdir()
                backend_main.ORIGINAL_DIR, backend_main.PROCESSED_DIR, backend_main.ML_RESULTS_DIR = originals, processed, results
                image_id = "severity-review-test"
                original_path, processed_path = originals / "original.png", processed / "processed.jpg"
                Image.new("RGB", (32, 32), "gray").save(original_path)
                Image.new("RGB", (32, 32), "gray").save(processed_path)
                asset = Asset(name="Test", type="Bridge", location="Local")
                db.add(asset); db.flush()
                # Inspector analysis is assignment-scoped; model that required
                # authorization context in this isolated handler fixture.
                db.add(AssetAssignment(asset_id=asset.id, inspector_user_id=user.id))
                record = UploadedImage(asset_id=asset.id, image_id=image_id, original_filename="test.png",
                    original_path=str(original_path), processed_path=str(processed_path), original_format="PNG",
                    processed_format="JPEG", processed_width=32, processed_height=32, uploaded_by_id=user.id)
                db.add(record); db.commit()

                mask = np.zeros((32, 32), dtype=np.uint8); mask[:12, :] = 1
                def fake_segmentation(_):
                    return {"mask_array": mask, "mask_image": Image.fromarray(mask * 255), "crack_pixel_count": int(mask.sum()), "crack_coverage_percent": 37.5, "threshold": 0.5}
                def fake_gradcam(_, target_class):
                    return {"heatmap": Image.new("RGB", (32, 32)), "overlay": Image.new("RGB", (32, 32)),
                        "predicted_class": target_class, "target_class": target_class, "confidence": 0.9,
                        "target_layer": "test", "method": "test input gradients", "width": 32, "height": 32}
                with patch.object(backend_main, "HAS_ML", True), \
                     patch.object(backend_main, "assess_image_quality", return_value={"is_valid": True, "status": "PASSED"}), \
                     patch.object(backend_main, "predict_crack", return_value={"class_id": 0, "prediction": "Uncracked", "confidence": 0.88, "probabilities": {"Uncracked": 0.88, "Cracked": 0.12}}), \
                     patch.object(backend_main, "detect_damage", return_value={"status": "unavailable", "detections": [], "count": None, "error": "YOLO intentionally unavailable in this unit fixture."}), \
                     patch.object(backend_main, "segment_crack", side_effect=fake_segmentation), \
                     patch.object(backend_main, "generate_gradcam", side_effect=fake_gradcam):
                    response = backend_main.run_ml_inspection(image_id, None, db, user)
                self.assertEqual(response["severity_assessment"]["status"], "review_required")
                self.assertEqual(response["schema_version"], "1.0")
                self.assertEqual(response["classification"]["task"], "crack_presence")
                self.assertEqual(response["detection"]["status"], "unavailable")
                self.assertEqual(response["severity_assessment"]["detection_context"]["status"], "unavailable")
                self.assertEqual(response["severity_assessment"]["detection_context"]["score_contribution"], 0.0)
                self.assertEqual(response["segmentation"]["model_name"], "Lightweight U-Net")
                self.assertIsNone(response["severity_assessment"]["category"])
                self.assertEqual(response["classification"]["prediction"], "Uncracked")
                self.assertEqual(response["classification"]["confidence"], 0.88)
                self.assertEqual(response["segmentation"]["crack_pixel_count"], int(mask.sum()))
                self.assertEqual(len(response["severity_assessment"]["score_breakdown"]), 4)
                self.assertEqual(db.query(UploadedImage).filter_by(image_id=image_id).first().analysis_json["severity_assessment"]["status"], "review_required")
        finally:
            db.close(); engine.dispose()
            backend_main.ORIGINAL_DIR, backend_main.PROCESSED_DIR, backend_main.ML_RESULTS_DIR = old_dirs


    @unittest.skipUnless(EXPLAINABILITY_AVAILABLE, "PyTorch is not installed in this local environment.")
    def test_gradcam_requires_checkpoint(self):
        with patch.object(explainability, "load_classifier", return_value=None):
            with self.assertRaises(explainability.ExplainabilityUnavailable):
                explainability.generate_gradcam(Image.fromarray(np.zeros((32, 32, 3), dtype=np.uint8)))

    @unittest.skipUnless(EXPLAINABILITY_AVAILABLE, "PyTorch is not installed in this local environment.")
    def test_gradcam_plus_plus_and_saliency_return_source_aligned_actual_visualizations(self):
        class TinyClassifier(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.features = torch.nn.Sequential(torch.nn.Conv2d(3, 2, 1), torch.nn.ReLU())
                self.head = torch.nn.Linear(2, 2)
            def forward(self, image_tensor):
                features = self.features(image_tensor)
                return self.head(features.mean(dim=(2, 3)))

        image = Image.fromarray(np.random.default_rng(5).integers(0, 256, (48, 72, 3), dtype=np.uint8))
        model = TinyClassifier().eval()
        pp = explainability.generate_gradcam_pp(image, model=model)
        saliency = explainability.generate_saliency(image, model=model)
        for result in (pp, saliency):
            self.assertEqual(result["width"], 72)
            self.assertEqual(result["height"], 48)
            self.assertEqual(result["heatmap"].size, image.size)
            self.assertEqual(result["overlay"].size, image.size)
            self.assertGreaterEqual(result["confidence"], 0.0)
            self.assertLessEqual(result["confidence"], 1.0)
        self.assertEqual(pp["target_layer"], "features[-1]")
        self.assertIn("gradient", saliency["method"])

    @unittest.skipUnless(EXPLAINABILITY_AVAILABLE, "PyTorch is not installed in this local environment.")
    def test_existing_checkpoint_roundtrip_and_class_mapping(self):
        model = classification.load_classifier()
        self.assertIsNotNone(model)
        self.assertEqual(classification.CLASS_NAMES, ["Uncracked", "Cracked"])
        buffer = io.BytesIO()
        torch.save(model.state_dict(), buffer)
        buffer.seek(0)
        restored = classification.build_classifier_model(pretrained=False)
        restored.load_state_dict(torch.load(buffer, map_location="cpu", weights_only=True), strict=True)
        restored.eval()
        sample = torch.zeros((1, 3, 224, 224))
        with torch.inference_mode():
            self.assertTrue(torch.equal(model(sample), restored(sample)))


    def test_notebooks_have_valid_code_and_fair_split(self):
        root = Path(__file__).resolve().parents[1] / "colab"
        for name in ("04_advanced_classification_comparison.ipynb", "05_optional_segformer_crackforest.ipynb"):
            notebook = json.loads((root / name).read_text(encoding="utf-8"))
            for cell in notebook["cells"]:
                if cell["cell_type"] != "code":
                    continue
                source = "".join(cell["source"])
                if source.lstrip().startswith("%pip"):
                    continue
                ast.parse(source)
        advanced = json.loads((root / "04_advanced_classification_comparison.ipynb").read_text(encoding="utf-8"))
        source = "\n".join("".join(c.get("source", [])) for c in advanced["cells"])
        self.assertIn("stratify=labels", source)
        self.assertIn("not (set(train_idx) & set(val_idx)", source)
        self.assertIn("test_loader", source)
        self.assertIn("best_state", source)
        self.assertIn("test_roc_auc", source)
