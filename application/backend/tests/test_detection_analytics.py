"""Unit checks for aggregating persisted YOLO labels without inventing classes."""

import sys
from pathlib import Path
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import _detection_category_counts


class DetectionAnalyticsTests(unittest.TestCase):
    def test_counts_only_available_results_and_keeps_unmapped_ids_explicit(self):
        rows = [
            {"detection": {"status": "available", "detections": [
                {"class_id": 0, "class_name": "Longitudinal Crack"},
                {"class_id": 3, "class_name": "Pothole"},
                {"class_id": 9, "class_name": "Damage_9"},
            ]}},
            {"detection": {"status": "unavailable", "count": None, "detections": []}},
        ]
        result = _detection_category_counts(rows)
        self.assertEqual(result["categories"], {
            "Longitudinal Crack": 1,
            "Pothole": 1,
            "Unmapped class (ID 9)": 1,
        })
        self.assertEqual(result["detection_total"], 3)
        self.assertEqual(result["available_inspections"], 1)
        self.assertEqual(result["unmapped_detections"], 1)

    def test_missing_detector_results_are_not_counted_as_zero_detections(self):
        self.assertEqual(_detection_category_counts([{"detection": {"status": "unavailable"}}]), {
            "categories": {}, "detection_total": 0, "available_inspections": 0, "unmapped_detections": 0,
        })


if __name__ == "__main__":
    unittest.main()
