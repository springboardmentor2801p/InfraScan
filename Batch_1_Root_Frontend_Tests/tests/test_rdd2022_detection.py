"""
Unit and Integration Tests for RDD2022 Multi-Class Damage Detection
Validates:
1. RDD2022 YOLOv8n production checkpoint loading (5 damage classes)
2. 5-Class verified schema: D00, D10, D20, D44, D40
3. Forward pass inference on real road & infrastructure images
4. Structured evaluation report metrics integrity
5. Integration into the central InfraScanInferenceEngine
"""

import sys
import json
from pathlib import Path
import cv2
import numpy as np

backend_dir = Path(__file__).resolve().parent.parent / "backend"
project_root = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from ultralytics import YOLO

WEIGHTS_PATH = backend_dir / "app" / "ai" / "weights" / "rdd2022_yolov8n_production.pt"
REPORT_PATH = backend_dir / "app" / "ai" / "reports" / "rdd2022_evaluation_report.json"
EXPECTED_CLASSES = {
    0: "Longitudinal Crack (D00)",
    1: "Transverse Crack (D10)",
    2: "Alligator Crack (D20)",
    3: "Other Corruption (D44)",
    4: "Pothole (D40)"
}


def test_rdd2022_model_loading():
    print("\n--- 1. Testing RDD2022 Multi-Class Model Loading ---")
    assert WEIGHTS_PATH.exists(), f"RDD2022 checkpoint not found at {WEIGHTS_PATH}"
    file_size_mb = WEIGHTS_PATH.stat().st_size / (1024 * 1024)
    assert file_size_mb > 1.0, f"Checkpoint file suspiciously small: {file_size_mb:.2f} MB"

    model = YOLO(str(WEIGHTS_PATH))
    assert model is not None, "YOLO instance failed to initialize"
    assert len(model.names) == 5, f"Expected 5 classes, found {len(model.names)}: {model.names}"

    for cls_id, cls_name in EXPECTED_CLASSES.items():
        assert cls_id in model.names, f"Class ID {cls_id} missing from model names"
        assert cls_name in model.names[cls_id] or model.names[cls_id] in cls_name, (
            f"Class name mismatch at {cls_id}: expected '{cls_name}', got '{model.names[cls_id]}'"
        )

    print(f"[PASS] 1. RDD2022 Model Loaded: Checkpoint={WEIGHTS_PATH.name} ({file_size_mb:.2f} MB)")
    print(f"       Verified 5 Classes: {model.names}")


def test_rdd2022_forward_pass_on_real_samples():
    print("\n--- 2. Testing RDD2022 Forward Pass on Real Samples ---")
    model = YOLO(str(WEIGHTS_PATH))
    sample_dir = project_root / "src" / "assets" / "images"
    sample_files = list(sample_dir.glob("*.jpg"))
    assert len(sample_files) > 0, "No sample images found in assets"

    for img_path in sample_files[:3]:
        bgr = cv2.imread(str(img_path))
        assert bgr is not None, f"Failed to load image from {img_path}"
        results = model.predict(source=bgr, conf=0.01, verbose=False)[0]

        assert results is not None
        assert results.orig_shape == bgr.shape[:2]
        boxes = results.boxes
        box_count = len(boxes) if boxes is not None else 0
        print(f"[PASS] 2. Inference on {img_path.name}: Shape={results.orig_shape}, Candidate Boxes={box_count}")


def test_rdd2022_evaluation_report_integrity():
    print("\n--- 3. Testing RDD2022 Evaluation Report Integrity ---")
    assert REPORT_PATH.exists(), f"Evaluation report not found at {REPORT_PATH}"

    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        report = json.load(f)

    assert report["model_key"] == "rdd2022_yolov8n_detector"
    assert "evaluation_metrics" in report
    metrics = report["evaluation_metrics"]
    assert "precision" in metrics
    assert "recall" in metrics
    assert "mAP50" in metrics
    assert "mAP50_95" in metrics
    assert "per_class" in metrics

    print(f"[PASS] 3. Empirical Metrics Verified: Precision={metrics['precision']}, Recall={metrics['recall']}, "
          f"mAP@50={metrics['mAP50']}, mAP@50:95={metrics['mAP50_95']}")


def test_inference_pipeline_integration():
    print("\n--- 4. Testing Central Inference Pipeline Integration ---")
    from app.ai.inference_pipeline import InfraScanInferenceEngine

    engine = InfraScanInferenceEngine.get_instance()
    engine.reload_weights()

    assert engine.rdd_model is not None, "InfraScanInferenceEngine failed to load RDD2022 model"

    sample_img_path = project_root / "src" / "assets" / "images" / "crack_concrete_wall_1792329009233.jpg"
    assert sample_img_path.exists(), f"Sample image {sample_img_path} not found"

    results = engine.infer(str(sample_img_path), pixel_scale_mm=0.25)
    assert "rdd_detections" in results, "rdd_detections key missing from infer() output"
    assert isinstance(results["rdd_detections"], list)
    assert "model_version" in results
    assert "bounding_boxes" in results

    print(f"[PASS] 4. Inference Engine Executed: ModelVersion='{results['model_version']}', "
          f"Defect={results['has_defect']}, RDD Detections Count={len(results['rdd_detections'])}, "
          f"Total BBoxes={len(results['bounding_boxes'])}")


if __name__ == "__main__":
    test_rdd2022_model_loading()
    test_rdd2022_forward_pass_on_real_samples()
    test_rdd2022_evaluation_report_integrity()
    test_inference_pipeline_integration()
    print("\n" + "=" * 80)
    print("ALL RDD2022 MULTI-CLASS DETECTION TESTS PASSED (100% SUCCESS)")
    print("=" * 80)
