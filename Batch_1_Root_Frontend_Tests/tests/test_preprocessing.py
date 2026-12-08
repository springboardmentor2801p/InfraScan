"""
Unit and Integration Tests for InfraScan Image Preprocessing Pipeline
"""

import sys
from pathlib import Path
import cv2
import numpy as np

backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.ai.preprocessing import ImagePreprocessingPipeline


def test_contrast_enhancement_clahe():
    pipeline = ImagePreprocessingPipeline()
    # Create low contrast gradient
    gradient = np.tile(np.linspace(80, 120, 256, dtype=np.uint8), (256, 1))
    bgr = cv2.cvtColor(gradient, cv2.COLOR_GRAY2BGR)
    
    enhanced = pipeline.enhance_contrast(bgr)
    assert enhanced.shape == bgr.shape
    assert np.std(enhanced) > np.std(bgr), "CLAHE should increase dynamic range/contrast standard deviation"
    print("[PASS] CLAHE Contrast Enhancement: std before =", round(float(np.std(bgr)), 2), "std after =", round(float(np.std(enhanced)), 2))


def test_denoise_and_sharpening():
    pipeline = ImagePreprocessingPipeline()
    img = np.random.randint(100, 180, (200, 200, 3), dtype=np.uint8)
    denoised = pipeline.denoise_edge_preserving(img)
    sharpened = pipeline.sharpen_edges(denoised)
    assert denoised.shape == img.shape
    assert sharpened.shape == img.shape
    print("[PASS] Denoising and Edge Sharpening executed cleanly.")


def test_classifier_tensor_preparation():
    pipeline = ImagePreprocessingPipeline()
    rgb = np.random.randint(0, 255, (400, 600, 3), dtype=np.uint8)
    tensor = pipeline.prepare_classifier_tensor(rgb, target_size=(128, 128))
    assert tensor.shape == (1, 3, 128, 128)
    assert tensor.dtype == np.float32
    assert tensor.max() <= 1.0 and tensor.min() >= 0.0
    print("[PASS] Classifier Tensor Preparation: Shape =", tensor.shape, "Dtype =", tensor.dtype)


def test_unet_tensor_preparation():
    pipeline = ImagePreprocessingPipeline()
    rgb = np.random.randint(0, 255, (400, 600, 3), dtype=np.uint8)
    tensor = pipeline.prepare_unet_tensor(rgb, target_size=(256, 256))
    assert tensor.shape == (1, 3, 256, 256)
    assert tensor.dtype == np.float32
    assert tensor.max() <= 1.0 and tensor.min() >= 0.0
    print("[PASS] U-Net Tensor Preparation: Shape =", tensor.shape, "Dtype =", tensor.dtype)


def test_mask_artifact_suppression():
    pipeline = ImagePreprocessingPipeline()
    # Mask with JPEG compression artifacts (values around 40-80 that are not real cracks)
    synthetic_mask = np.full((100, 100), 50, dtype=np.uint8)
    synthetic_mask[40:60, 40:60] = 220 # True crack region
    cleaned = pipeline.clean_segmentation_mask(synthetic_mask, threshold_t=128)
    assert cleaned.shape == (100, 100)
    assert np.all(cleaned[0:30, 0:30] == 0), "Artifacts below threshold T=128 must be zeroed"
    assert np.all(cleaned[45:55, 45:55] == 255), "True crack pixels must be 255"
    print("[PASS] Mask Artifact Suppression: DCT ringing below T=128 stripped successfully.")


def test_full_preprocessing_pipeline_non_destructive():
    sample_path = Path(__file__).resolve().parent.parent / "src" / "assets" / "images" / "crack_concrete_wall_1792329009233.jpg"
    bgr_orig = cv2.imread(str(sample_path))
    bgr_copy = bgr_orig.copy()
    
    pipeline = ImagePreprocessingPipeline()
    res = pipeline.preprocess_full_pipeline(bgr_orig, save_visual=True, file_prefix="test_proc")
    
    # Verify original array was not mutated
    assert np.array_equal(bgr_orig, bgr_copy), "Original image must not be mutated destructively"
    assert res["processed_url"] is not None and res["processed_url"].startswith("/uploads/processed/")
    assert Path(res["processed_path"]).exists(), "Visual enhancement image must persist to disk"
    print(f"[PASS] Full Preprocessing Non-Destructive Test: Visual saved to {res['processed_url']}")


if __name__ == "__main__":
    test_contrast_enhancement_clahe()
    test_denoise_and_sharpening()
    test_classifier_tensor_preparation()
    test_unet_tensor_preparation()
    test_mask_artifact_suppression()
    test_full_preprocessing_pipeline_non_destructive()
    print("\nALL 6 PREPROCESSING PIPELINE TESTS PASSED (100% SUCCESS)")
