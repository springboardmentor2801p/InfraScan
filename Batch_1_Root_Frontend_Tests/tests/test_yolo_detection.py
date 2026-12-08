"""
Unit and Integration Tests for YOLOv8 Bounding-Box Crack Detection
"""

import sys
from pathlib import Path
import cv2
import numpy as np

backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from ultralytics import YOLO


def test_yolo_model_loading():
    weights_path = backend_dir / "app" / "ai" / "weights" / "experimental_crack_yolov8n_baseline.pt"
    assert weights_path.exists(), f"YOLO checkpoint not found at {weights_path}"
    model = YOLO(str(weights_path))
    assert model is not None
    assert 0 in model.names
    assert model.names[0] == "crack"
    print(f"[PASS] YOLOv8 Model Loaded: Checkpoint={weights_path.name}, Classes={model.names}")


def test_yolo_inference_on_real_samples():
    weights_path = backend_dir / "app" / "ai" / "weights" / "experimental_crack_yolov8n_baseline.pt"
    model = YOLO(str(weights_path))

    sample_dir = Path(__file__).resolve().parent.parent / "src" / "assets" / "images"
    sample_files = list(sample_dir.glob("*.jpg"))
    assert len(sample_files) > 0, "No sample images found in assets"

    for img_path in sample_files[:3]:
        results = model.predict(source=str(img_path), conf=0.01, verbose=False)[0]
        assert results is not None
        assert results.orig_shape[0] > 0 and results.orig_shape[1] > 0
        boxes = results.boxes
        print(f"[PASS] YOLOv8 Forward Pass on {img_path.name}: Shape={results.orig_shape}, Detections={len(boxes) if boxes is not None else 0}")


if __name__ == "__main__":
    test_yolo_model_loading()
    test_yolo_inference_on_real_samples()
    print("\nALL YOLO DETECTION TESTS PASSED (100% SUCCESS)")
