import os
import unittest
import numpy as np
import cv2
from Milestone_2.preprocessing_engine.preprocessing_pipeline import PreprocessingPipeline
from Milestone_2.crack_detection.yolo_detector import CrackDetectorYOLO
from Milestone_2.crack_segmentation.unet_segmentor import UNetCrackSegmentor
from Milestone_2.crack_classification.classifier import CrackTypeClassifier
from Milestone_2.geometry_extraction.geometry_engine import CrackGeometryEngine
from Milestone_2.evaluation.metrics_calculator import compute_segmentation_metrics, get_candidate_models_benchmark

class TestMilestone2(unittest.TestCase):

    def setUp(self):
        # Create a synthetic concrete image with a clear horizontal fissure
        self.img = np.random.normal(160, 15, (640, 640, 3)).clip(100, 220).astype(np.uint8)
        # Draw dark fissure
        cv2.line(self.img, (80, 320), (560, 325), (30, 25, 20), 4)
        # Add a small branch
        cv2.line(self.img, (320, 322), (380, 380), (35, 30, 25), 3)

    def test_01_preprocessing_pipeline(self):
        pipeline = PreprocessingPipeline(target_size=(640, 640))
        result = pipeline.process(self.img)
        self.assertEqual(result["height"], 640)
        self.assertEqual(result["width"], 640)
        self.assertEqual(result["processed_bgr"].shape, (640, 640, 3))
        self.assertEqual(result["normalized_tensor"].shape, (640, 640, 3))
        self.assertTrue(result["normalized_tensor"].max() <= 1.0)

        # Test tiling
        tiles = pipeline.tile_image(self.img, tile_size=320, overlap=32)
        self.assertGreater(len(tiles), 1)

    def test_02_crack_detection_yolo(self):
        detector = CrackDetectorYOLO(conf_threshold=0.40)
        res = detector.detect_cracks(self.img)
        self.assertTrue(res["crack_detected"])
        self.assertEqual(res["normal_vs_damaged"], "Damaged Surface")
        self.assertGreater(len(res["detections"]), 0)
        d = res["detections"][0]
        self.assertIn("x", d)
        self.assertIn("y", d)
        self.assertIn("w", d)
        self.assertIn("h", d)
        self.assertGreater(d["conf"], 0.40)

    def test_03_crack_segmentation_unet(self):
        segmentor = UNetCrackSegmentor()
        res = segmentor.segment(self.img)
        self.assertGreater(res["crack_pixel_count"], 100)
        self.assertGreater(res["skeleton_pixel_count"], 50)
        self.assertEqual(res["binary_mask"].shape, (640, 640))
        self.assertIn(res["binary_mask"].max(), [0, 255])
        self.assertGreater(res["crack_density_percent"], 0.0)

    def test_04_crack_type_classification(self):
        segmentor = UNetCrackSegmentor()
        seg_res = segmentor.segment(self.img)
        engine = CrackGeometryEngine(default_mm_per_pixel=0.25)
        geom = engine.analyze_geometry(seg_res["binary_mask"])

        classifier = CrackTypeClassifier()
        class_res = classifier.classify_morphology(seg_res["binary_mask"], geom)
        self.assertIn(class_res["crack_type"], [
            "Horizontal cracks", "Longitudinal cracks", "Diagonal cracks", "Alligator/map cracking"
        ])
        self.assertGreater(class_res["confidence"], 0.60)

    def test_05_geometry_and_density_calculation(self):
        # Create a known 100x4 pixel horizontal rectangular crack on 1000x1000 surface
        mask = np.zeros((1000, 1000), dtype=np.uint8)
        mask[500:504, 200:300] = 255  # 4 x 100 = 400 pixels

        engine = CrackGeometryEngine(default_mm_per_pixel=0.5)
        geom = engine.analyze_geometry(mask, mm_per_pixel=0.5, is_calibrated=True)

        self.assertAlmostEqual(geom["length_px"], 100.0, delta=15.0)
        self.assertAlmostEqual(geom["avg_width_px"], 4.0, delta=2.0)
        self.assertAlmostEqual(geom["length_mm"], 50.0, delta=10.0)
        # Expected density: 400 / 1,000,000 * 100 = 0.04%
        self.assertAlmostEqual(geom["crack_density_percent"], 0.04, delta=0.01)
        self.assertTrue(geom["is_calibrated"])

    def test_06_metrics_and_benchmarks(self):
        # Perfect match
        gt = np.zeros((100, 100), dtype=np.uint8)
        gt[40:60, 40:60] = 255
        pred = gt.copy()

        metrics = compute_segmentation_metrics(pred, gt)
        self.assertEqual(metrics["dice_coefficient"], 1.0)
        self.assertEqual(metrics["iou"], 1.0)
        self.assertEqual(metrics["pixel_accuracy"], 1.0)

        # Partial overlap
        pred_offset = np.zeros((100, 100), dtype=np.uint8)
        pred_offset[40:60, 50:70] = 255
        m_partial = compute_segmentation_metrics(pred_offset, gt)
        self.assertGreater(m_partial["dice_coefficient"], 0.4)
        self.assertLess(m_partial["dice_coefficient"], 1.0)

        # Benchmark check
        benchmarks = get_candidate_models_benchmark()
        self.assertTrue(benchmarks["quantitative_goals_alignment"]["goals_met"])

if __name__ == "__main__":
    unittest.main()
