import json
import unittest

from analysis_result import ANALYSIS_SCHEMA_VERSION, build_analysis_result


class AnalysisResultContractTests(unittest.TestCase):
    def test_optional_model_stages_keep_status_and_missing_values(self):
        result = build_analysis_result(
            image_id="inspection-1",
            asset_id=7,
            filename="bridge.jpg",
            quality_assessment={"status": "PASSED", "is_valid": True},
            classification={"status": "available", "prediction": "Cracked", "confidence": 0.8},
            detection={"status": "unavailable", "detections": [], "count": None},
            segmentation={"status": "unavailable", "mask_url": None},
            geometry={"status": "unavailable", "crack_length_mm": None},
            severity_assessment={"status": "insufficient_data", "category": None, "score": None},
            explainability={"status": "unavailable", "heatmap_url": None},
            model_availability={"classification": "available", "detection": "unavailable", "segmentation": "unavailable"},
            inspection_status="partial",
            annotated_url=None,
            inspected_at=None,
        )

        self.assertEqual(result["schema_version"], ANALYSIS_SCHEMA_VERSION)
        self.assertEqual(result["classification"]["task"], "crack_presence")
        self.assertEqual(result["classification"]["model_name"], "MobileNetV2")
        self.assertEqual(result["detection"]["status"], "unavailable")
        self.assertEqual(result["segmentation"]["status"], "unavailable")
        self.assertIsNone(result["geometry"]["crack_length_mm"])
        self.assertIsNone(result["severity_assessment"]["score"])
        json.dumps(result)

    def test_factory_does_not_mutate_caller_model_result(self):
        classification = {"status": "available", "prediction": "Uncracked", "confidence": 0.7}
        build_analysis_result(
            image_id="inspection-2", asset_id=8, filename="road.png",
            quality_assessment={}, classification=classification,
            detection={"status": "unavailable"}, segmentation={"status": "unavailable"},
            geometry={}, severity_assessment={}, explainability={}, model_availability={},
            inspection_status="partial", annotated_url=None, inspected_at=None,
        )
        self.assertNotIn("task", classification)


if __name__ == "__main__":
    unittest.main()
