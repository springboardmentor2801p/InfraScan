"""Focused image-quality, preprocessing, and geometry validation cases."""

import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, UnidentifiedImageError
from unittest.mock import patch

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from classification import get_transforms
from geometry import extract_crack_geometry
from preprocessing import letterbox_image, preprocess_for_classification, preprocess_for_unet, preprocess_image_and_mask
import quality_assessment
from quality_assessment import assess_image_quality
from segmentation import (CrackSegmentationDataset, SegmentationModelUnavailable,
                          calculate_segmentation_metrics, segment_crack)


def clear_texture():
    image = Image.new("L", (128, 128), 128)
    draw = ImageDraw.Draw(image)
    for x in range(0, 128, 8):
        draw.rectangle((x, 0, x + 3, 127), fill=230 if x % 16 == 0 else 30)
    return image.convert("RGB")


def encode_image(image, fmt):
    stream = io.BytesIO()
    image.save(stream, format=fmt)
    return stream.getvalue()


class ImageQualityValidationTests(unittest.TestCase):
    def test_clear_blurred_dark_bright_low_contrast_low_resolution_and_noise(self):
        clear = clear_texture()
        bright = Image.new("RGB", (128, 128), (255, 255, 255))
        draw = ImageDraw.Draw(bright)
        draw.rectangle((0, 0, 8, 15), fill=(0, 0, 0))
        cases = {
            "clear": (clear, "PASSED", True),
            "blurred": (clear.filter(ImageFilter.GaussianBlur(8)), "WARNING", True),
            "dark": (ImageEnhance.Brightness(clear).enhance(0.03), "WARNING", True),
            "overexposed": (bright, "WARNING", True),
            "low contrast": (Image.new("RGB", (128, 128), (128, 128, 128)), "WARNING", True),
            "low resolution": (
                Image.fromarray(np.random.default_rng(7).integers(0, 256, (16, 16, 3), dtype=np.uint8)),
                "REJECTED",
                False,
            ),
        }
        for label, (image, expected_status, expected_valid) in cases.items():
            with self.subTest(image=label):
                result = assess_image_quality(image, min_size_bytes=1)
                self.assertEqual(result["status"], expected_status)
                self.assertEqual(result["is_valid"], expected_valid)
                if expected_valid:
                    self.assertIn("quality_score", result)
                    self.assertTrue(0 <= result["quality_score"] <= 100)
                    self.assertIn("warnings", result)
                    self.assertIn(result["recommendation"], {"proceed", "proceed_with_caution", "recapture"})
        # There is no noise metric in the current implementation: a textured noise field is readable.
        noise = Image.fromarray(np.random.default_rng(8).integers(0, 256, (128, 128, 3), dtype=np.uint8))
        self.assertEqual(assess_image_quality(noise, min_size_bytes=1)["status"], "PASSED")

    def test_decodes_jpeg_png_and_grayscale_and_rejects_corrupt_bytes(self):
        cases = [
            (encode_image(clear_texture(), "JPEG"), "JPEG", (128, 128)),
            (encode_image(clear_texture(), "PNG"), "PNG", (128, 128)),
            (encode_image(Image.new("L", (96, 64), 90), "PNG"), "PNG", (96, 64)),
        ]
        for content, expected_format, expected_size in cases:
            result = assess_image_quality(content, min_size_bytes=1)
            self.assertTrue(result["is_valid"])
            self.assertEqual(result["format"], expected_format)
            self.assertEqual((result["width"], result["height"]), expected_size)
        with patch.object(quality_assessment.Image, "open", side_effect=UnidentifiedImageError("invalid image")):
            rejected = assess_image_quality(b"not an image", min_size_bytes=1)
        self.assertFalse(rejected["is_valid"])
        self.assertEqual(rejected["status"], "REJECTED")

    def test_missing_optional_image_decoder_dependency_is_rejected_cleanly(self):
        with patch.object(quality_assessment.Image, "open", side_effect=ModuleNotFoundError("optional decoder")):
            result = assess_image_quality(b"image bytes", min_size_bytes=1)
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["status"], "REJECTED")
        self.assertIn("decoder dependency unavailable", result["reason"])


class PreprocessingValidationTests(unittest.TestCase):
    def test_classification_rgb_tensor_dimensions_normalization_and_source_preservation(self):
        source = Image.new("RGB", (120, 60), (255, 0, 0))
        before = np.asarray(source).copy()
        processed = preprocess_for_classification(source)
        _, evaluation_transform = get_transforms()
        tensor = evaluation_transform(source)
        self.assertEqual((processed.mode, processed.size), ("RGB", (224, 224)))
        self.assertEqual(tuple(tensor.shape), (3, 224, 224))
        self.assertEqual(tensor.dtype, __import__("torch").float32)
        self.assertAlmostEqual(float(tensor[0, 0, 0]), (1.0 - 0.485) / 0.229, places=4)
        self.assertAlmostEqual(float(tensor[1, 0, 0]), (0.0 - 0.456) / 0.224, places=4)
        np.testing.assert_array_equal(np.asarray(source), before)

    def test_grayscale_non_square_letterbox_and_binary_aligned_mask(self):
        source = Image.new("L", (120, 60), 100)
        source_before = np.asarray(source).copy()
        letterboxed, scale, pad = letterbox_image(source, (640, 640))
        self.assertEqual((letterboxed.mode, letterboxed.size), ("RGB", (640, 640)))
        self.assertAlmostEqual(scale, 640 / 120)
        self.assertEqual(pad, (0, 160))
        self.assertEqual(letterboxed.getpixel((0, 0)), (114, 114, 114))
        mask = np.zeros((60, 120), dtype=np.uint8)
        mask[10:20, 20:45] = 255
        mask_before = mask.copy()
        processed_image, processed_mask = preprocess_image_and_mask(source, mask)
        self.assertEqual(processed_image.size, (256, 256))
        self.assertEqual(processed_mask.shape, (256, 256))
        self.assertEqual(processed_mask.dtype, np.uint8)
        self.assertEqual(set(np.unique(processed_mask)), {0, 1})
        np.testing.assert_array_equal(np.asarray(source), source_before)
        np.testing.assert_array_equal(mask, mask_before)

    def test_model_specific_unet_normalization(self):
        tensor = preprocess_for_unet(Image.new("RGB", (20, 10), (255, 0, 0)), (16, 16))
        self.assertEqual(tuple(tensor.shape), (3, 16, 16))
        self.assertAlmostEqual(float(tensor[0, 0, 0]), (1.0 - 0.485) / 0.229, places=4)
        self.assertAlmostEqual(float(tensor[1, 0, 0]), (0.0 - 0.456) / 0.224, places=4)


class SegmentationMetricValidationTests(unittest.TestCase):
    def test_missing_unet_checkpoint_is_reported_as_unavailable(self):
        with patch("segmentation.load_segmentation_model", side_effect=SegmentationModelUnavailable("checkpoint missing")):
            with self.assertRaisesRegex(SegmentationModelUnavailable, "checkpoint missing"):
                segment_crack(Image.new("RGB", (32, 32)))

    def test_metrics_and_empty_mask_conventions(self):
        truth = np.array([[1, 1], [0, 0]], dtype=np.uint8)
        pred = np.array([[1, 0], [1, 0]], dtype=np.uint8)
        metrics = calculate_segmentation_metrics(pred, truth)
        self.assertEqual(metrics["confusion_matrix"], {"tp": 1, "fp": 1, "fn": 1, "tn": 1})
        self.assertEqual((metrics["iou"], metrics["dice"], metrics["precision"], metrics["recall"], metrics["f1"]),
                         (0.3333, 0.5, 0.5, 0.5, 0.5))
        empty = calculate_segmentation_metrics(np.zeros((2, 2)), np.zeros((2, 2)))
        self.assertEqual((empty["iou"], empty["dice"], empty["precision"], empty["recall"]), (1.0, 1.0, 1.0, 1.0))

    def test_unet_dataset_tensor_and_mask_shapes(self):
        with TemporaryDirectory(prefix="infrascan-preprocess-") as tmp:
            root = Path(tmp)
            image_path, mask_path = root / "rect.jpg", root / "rect.png"
            Image.new("L", (120, 60), 100).save(image_path)
            mask = np.zeros((60, 120), dtype=np.uint8)
            mask[10:20, 20:45] = 255
            Image.fromarray(mask).save(mask_path)
            image_tensor, mask_tensor, name = CrackSegmentationDataset([(image_path, mask_path)])[0]
            self.assertEqual(name, "rect")
            self.assertEqual(tuple(image_tensor.shape), (3, 256, 256))
            self.assertEqual(tuple(mask_tensor.shape), (1, 256, 256))
            self.assertEqual(mask_tensor.dtype, __import__("torch").float32)
            self.assertEqual(set(mask_tensor.unique().tolist()), {0.0, 1.0})


class GeometryValidationTests(unittest.TestCase):
    def test_empty_thin_thick_branch_and_disconnected_masks(self):
        empty = extract_crack_geometry(np.zeros((128, 128), dtype=np.uint8))
        self.assertEqual((empty["crack_pixel_area"], empty["connected_region_count"]), (0, 0))
        self.assertIsNone(empty["crack_length_mm"])

        thin = np.zeros((128, 128), dtype=np.uint8)
        thin[63, 10:110] = 1
        thin_result = extract_crack_geometry(thin)
        self.assertEqual(thin_result["skeleton_length_px"], 100.0)
        self.assertEqual(thin_result["connected_region_count"], 1)

        thick = np.zeros((128, 128), dtype=np.uint8)
        thick[55:73, 10:110] = 1
        thick_result = extract_crack_geometry(thick)
        self.assertGreater(thick_result["mean_width_px"], thin_result["mean_width_px"])

        branched = np.zeros((128, 128), dtype=np.uint8)
        branched[10:110, 20] = 1
        branched[60, 20:100] = 1
        self.assertGreater(extract_crack_geometry(branched)["num_branches"], 0)

        disconnected = np.zeros((128, 128), dtype=np.uint8)
        disconnected[20:40, 20:40] = 1
        disconnected[80:100, 80:100] = 1
        self.assertEqual(extract_crack_geometry(disconnected)["connected_region_count"], 2)

    def test_calibrated_conversion_and_invalid_or_missing_scale(self):
        mask = np.zeros((64, 64), dtype=np.uint8)
        mask[31, 5:55] = 1
        uncalibrated = extract_crack_geometry(mask)
        self.assertIsNone(uncalibrated["crack_length_mm"])
        calibrated = extract_crack_geometry(mask, {"method": "reference_object", "reference_pixels": 100, "reference_mm": 10})
        self.assertEqual(calibrated["calibration"]["mm_per_pixel"], 0.1)
        self.assertAlmostEqual(calibrated["crack_length_mm"], calibrated["skeleton_length_px"] * 0.1, places=3)
        invalid = extract_crack_geometry(mask, {"method": "reference_object", "reference_pixels": 0, "reference_mm": 10})
        self.assertEqual(invalid["calibration"]["status"], "invalid")
        self.assertIsNone(invalid["crack_length_mm"])


if __name__ == "__main__":
    unittest.main()
