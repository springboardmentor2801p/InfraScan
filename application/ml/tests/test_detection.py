"""YOLO inference contract tests; no model download or training is performed."""

from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import torch
from PIL import Image

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

import detection


class DetectorInferenceTests(unittest.TestCase):
    def test_detect_returns_box_label_confidence_and_visualization(self):
        boxes = [SimpleNamespace(
            xyxy=[torch.tensor([2.0, 3.0, 20.0, 25.0])],
            conf=[torch.tensor(0.875)],
            cls=[torch.tensor(1.0)],
        ), SimpleNamespace(
            xyxy=[torch.tensor([4.0, 5.0, 28.0, 30.0])],
            conf=[torch.tensor(0.75)],
            cls=[torch.tensor(3.0)],
        )]
        model = SimpleNamespace(predict=lambda **kwargs: [SimpleNamespace(boxes=boxes)])
        with patch.object(detection, "load_detector", return_value=model):
            result = detection.detect_damage(Image.new("RGB", (32, 32), "white"))
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["detections"][0], {
            "class_id": 1,
            "class_name": "Transverse Crack",
            "confidence": 0.875,
            "bbox": [2, 3, 20, 25],
        })
        self.assertEqual(result["detections"][1]["class_name"], "Pothole")
        self.assertEqual(result["detections"][1]["bbox"], [4, 5, 28, 30])
        self.assertEqual(result["annotated_image"].size, (32, 32))

    def test_unknown_model_class_is_explicit_and_not_mislabelled(self):
        box = SimpleNamespace(
            xyxy=[torch.tensor([1.0, 1.0, 12.0, 12.0])],
            conf=[torch.tensor(0.5)], cls=[torch.tensor(99.0)],
        )
        model = SimpleNamespace(predict=lambda **kwargs: [SimpleNamespace(boxes=[box])])
        with patch.object(detection, "load_detector", return_value=model):
            result = detection.detect_damage(Image.new("RGB", (16, 16)))
        self.assertEqual(result["detections"][0]["class_id"], 99)
        self.assertEqual(result["detections"][0]["class_name"], "Damage_99")

    def test_missing_optional_detector_does_not_claim_no_damage(self):
        with patch.object(detection, "load_detector", return_value=None), \
             patch.object(detection, "_DETECTOR_LOAD_ERROR", "checkpoint unavailable"):
            result = detection.detect_damage(Image.new("RGB", (32, 32)))
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["count"])
        self.assertIn("checkpoint unavailable", result["error"])


if __name__ == "__main__":
    unittest.main()
