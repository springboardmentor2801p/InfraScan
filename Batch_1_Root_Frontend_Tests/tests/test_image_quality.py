"""
Unit and Integration Tests for InfraScan Image Quality Assessment Module
"""

import sys
from pathlib import Path
import numpy as np

# Ensure backend is on sys.path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.ai.quality_assessment import ImageQualityAssessment


def test_quality_normal_image():
    # Normal textured image
    img = np.random.randint(40, 220, (500, 500, 3), dtype=np.uint8)
    res = ImageQualityAssessment.evaluate(img)
    assert res["is_valid"] is True
    assert res["quality_status"] in ["EXCELLENT", "ACCEPTABLE"]
    assert res["quality_score"] > 60.0
    assert res["width"] == 500
    assert res["height"] == 500
    assert res["channels"] == 3
    assert len(res["rejection_reasons"]) == 0
    print("[PASS] Normal Image Quality Test: score =", res["quality_score"])


def test_quality_dark_image_rejection():
    # Completely dark/underexposed image
    dark_img = np.zeros((300, 300, 3), dtype=np.uint8)
    res = ImageQualityAssessment.evaluate(dark_img)
    assert res["is_valid"] is False
    assert res["quality_status"] == "REJECTED"
    assert res["is_low_light"] is True
    assert any("underexposure" in r.lower() or "darkness" in r.lower() for r in res["rejection_reasons"])
    print("[PASS] Dark Image Rejection Test: correctly rejected with reasons:", res["rejection_reasons"])


def test_quality_blurry_image_detection():
    # Highly smoothed / blurry image (zero high frequency content)
    uniform_img = np.full((300, 300, 3), 128, dtype=np.uint8)
    res = ImageQualityAssessment.evaluate(uniform_img)
    assert res["is_blurry"] is True
    assert res["blur_variance"] < ImageQualityAssessment.BLUR_CRITICAL_THRESHOLD
    print("[PASS] Blurry Image Detection Test: blur_variance =", res["blur_variance"])


def test_quality_low_resolution_rejection():
    # Image below minimum resolution
    tiny_img = np.random.randint(0, 255, (50, 50, 3), dtype=np.uint8)
    res = ImageQualityAssessment.evaluate(tiny_img)
    assert res["is_valid"] is False
    assert res["quality_status"] == "REJECTED"
    assert any("below minimum requirement" in r for r in res["rejection_reasons"])
    print("[PASS] Low Resolution Rejection Test: rejected 50x50px capture")


def test_quality_corrupted_input_handling():
    # Invalid corrupted byte sequence
    corrupt_bytes = b"NOT_A_VALID_JPEG_OR_PNG_HEADER_CORRUPTED_STREAM"
    res = ImageQualityAssessment.evaluate(corrupt_bytes)
    assert res["is_valid"] is False
    assert res["quality_status"] == "REJECTED"
    assert len(res["rejection_reasons"]) > 0
    print("[PASS] Corrupted Input Test: handled safely without crashing")


def test_quality_real_infrastructure_sample():
    sample_path = Path(__file__).resolve().parent.parent / "src" / "assets" / "images" / "crack_concrete_wall_1792329009233.jpg"
    assert sample_path.exists(), f"Sample image {sample_path} not found"
    res = ImageQualityAssessment.evaluate(sample_path)
    assert res["is_valid"] is True
    assert res["quality_status"] == "EXCELLENT"
    assert res["width"] == 1200
    assert res["height"] == 896
    print(f"[PASS] Real Sample Image Test: status={res['quality_status']}, score={res['quality_score']}, blurVar={res['blur_variance']}")


if __name__ == "__main__":
    test_quality_normal_image()
    test_quality_dark_image_rejection()
    test_quality_blurry_image_detection()
    test_quality_low_resolution_rejection()
    test_quality_corrupted_input_handling()
    test_quality_real_infrastructure_sample()
    print("\nALL 6 IMAGE QUALITY ASSESSMENT TESTS PASSED (100% SUCCESS)")
