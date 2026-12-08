import os
import hashlib
from typing import Dict, Any, List
from typing import Optional
import cv2
import numpy as np
from sqlalchemy.orm import Session
from shared.config.settings import settings
from shared.database.models import InspectionImage

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}

def validate_image_file(
    file_bytes: bytes,
    filename: str,
    db: Session = None,
    allow_duplicates: bool = False
) -> Dict[str, Any]:
    """
    Module 3 Image Validation:
    - Supported format validation
    - File size validation
    - Resolution validation
    - Blur detection (Laplacian variance)
    - Low-light detection (Mean luminance)
    - Duplicate image detection
    """
    errors: List[str] = []
    warnings: List[str] = []

    # 1. Format check
    ext = os.path.splitext(filename.lower())[1]
    if ext not in SUPPORTED_EXTENSIONS:
        errors.append(f"Unsupported file format '{ext}'. Must be one of: {list(SUPPORTED_EXTENSIONS)}")

    # 2. File size check
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > settings.MAX_IMAGE_SIZE_MB:
        errors.append(f"File size ({size_mb:.2f} MB) exceeds maximum allowed {settings.MAX_IMAGE_SIZE_MB} MB")

    # 3. Decode image
    nparr = np.frombuffer(file_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        errors.append("Invalid or corrupted image stream.")
        return {
            "is_valid": False,
            "errors": errors,
            "warnings": warnings,
            "blur_score": 0.0,
            "is_blurry": False,
            "brightness_score": 0.0,
            "is_low_light": False,
            "width": 0,
            "height": 0,
            "file_size_kb": len(file_bytes) / 1024.0
        }

    h, w = img.shape[:2]

    # 4. Resolution check
    if w < settings.MIN_IMAGE_DIMENSION or h < settings.MIN_IMAGE_DIMENSION:
        errors.append(f"Image resolution {w}x{h} is below minimum requirement {settings.MIN_IMAGE_DIMENSION}x{settings.MIN_IMAGE_DIMENSION}px")

    # 5. Blur detection (Laplacian variance)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    is_blurry = blur_score < settings.BLUR_THRESHOLD
    if is_blurry:
        warnings.append(f"Image may be blurry (Laplacian score {blur_score:.1f} < threshold {settings.BLUR_THRESHOLD})")

    # 6. Low-light detection (Mean luminance)
    brightness_score = float(np.mean(gray))
    is_low_light = brightness_score < settings.LOW_LIGHT_THRESHOLD
    if is_low_light:
        warnings.append(f"Image exhibits low-light conditions (Mean luminance {brightness_score:.1f} < threshold {settings.LOW_LIGHT_THRESHOLD})")

    # 7. Duplicate image detection
    file_hash = hashlib.md5(file_bytes).hexdigest()
    is_duplicate = False
    if db and not allow_duplicates:
        # Check against existing filenames or hash
        match = db.query(InspectionImage).filter(InspectionImage.original_filename == filename).first()
        if match:
            warnings.append(f"Potential duplicate upload detected: '{filename}' previously uploaded.")
            is_duplicate = True

    is_valid = len(errors) == 0

    return {
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "blur_score": round(blur_score, 2),
        "is_blurry": is_blurry,
        "brightness_score": round(brightness_score, 2),
        "is_low_light": is_low_light,
        "is_duplicate": is_duplicate,
        "width": w,
        "height": h,
        "file_size_kb": round(len(file_bytes) / 1024.0, 2),
        "image_hash": file_hash
    }


def assess_image_quality(
    img_bgr: np.ndarray,
    filename: str = "image.jpg",
    file_size_bytes: Optional[int] = None
) -> Dict[str, Any]:
    """
    Evaluates comprehensive optical quality before AI model inference:
    - Format and byte footprint
    - Resolution and aspect ratio
    - Blur (Laplacian variance)
    - Brightness (Mean luminance)
    - Contrast (Standard deviation / RMS contrast)
    - Noise (High-frequency MAD noise estimation)
    - Inspection usability rating (Accepted, Marginal, Unsuitable)
    """
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY) if len(img_bgr.shape) == 3 else img_bgr

    ext = os.path.splitext(filename.lower())[1] or ".jpg"
    format_name = ext.replace(".", "").upper()

    # 1. Format check
    format_pass = ext in SUPPORTED_EXTENSIONS
    format_result = f"{format_name} – Pass" if format_pass else f"{format_name} – Unsupported"

    # 2. File size
    size_kb = (file_size_bytes / 1024.0) if file_size_bytes else (w * h * 3) / (1024.0 * 8.0)
    size_mb = size_kb / 1024.0
    size_pass = size_mb <= settings.MAX_IMAGE_SIZE_MB
    size_result = f"{size_kb:.1f} KB – Pass" if size_pass else f"{size_mb:.2f} MB – Exceeds Limit"

    # 3. Resolution
    min_dim = min(h, w)
    if min_dim >= 1080:
        res_result = f"{w}x{h} (High-Def) – Pass"
        res_status = "Pass"
    elif min_dim >= settings.MIN_IMAGE_DIMENSION:
        res_result = f"{w}x{h} – Acceptable"
        res_status = "Pass"
    else:
        res_result = f"{w}x{h} – Low Resolution (Min {settings.MIN_IMAGE_DIMENSION}px)"
        res_status = "Fail"

    # 4. Blur evaluation (Laplacian variance)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if blur_score >= settings.BLUR_THRESHOLD * 1.5:
        blur_result = f"Score {blur_score:.1f} – Sharp / Pass"
        blur_status = "Pass"
    elif blur_score >= settings.BLUR_THRESHOLD:
        blur_result = f"Score {blur_score:.1f} – Acceptable"
        blur_status = "Pass"
    elif blur_score >= settings.BLUR_THRESHOLD * 0.6:
        blur_result = f"Score {blur_score:.1f} – Moderate Blur"
        blur_status = "Warning"
    else:
        blur_result = f"Score {blur_score:.1f} – Severe Blur / Fail"
        blur_status = "Fail"

    # 5. Brightness evaluation (Mean luminance)
    mean_lum = float(np.mean(gray))
    if 70.0 <= mean_lum <= 200.0:
        bright_result = f"{mean_lum:.1f} / 255 – Optimal / Pass"
        bright_status = "Pass"
    elif 45.0 <= mean_lum < 70.0:
        bright_result = f"{mean_lum:.1f} / 255 – Low Light / Caution"
        bright_status = "Warning"
    elif mean_lum > 200.0:
        bright_result = f"{mean_lum:.1f} / 255 – High Exposure / Caution"
        bright_status = "Warning"
    else:
        bright_result = f"{mean_lum:.1f} / 255 – Severe Underexposure"
        bright_status = "Fail"

    # 6. Contrast evaluation (Standard deviation of luminance)
    contrast_score = float(np.std(gray))
    if contrast_score >= 45.0:
        contrast_result = f"RMS {contrast_score:.1f} – High Contrast / Pass"
        contrast_status = "Pass"
    elif contrast_score >= 28.0:
        contrast_result = f"RMS {contrast_score:.1f} – Acceptable"
        contrast_status = "Pass"
    else:
        contrast_result = f"RMS {contrast_score:.1f} – Low Contrast / Warning"
        contrast_status = "Warning"

    # 7. High-frequency noise estimation (Median Absolute Deviation of Laplacian)
    lap = cv2.Laplacian(gray, cv2.CV_32F)
    noise_sigma = float(np.median(np.abs(lap - np.median(lap))) / 0.6745)
    if noise_sigma < 18.0:
        noise_result = f"\u03c3 = {noise_sigma:.1f} – Low Noise / Pass"
        noise_status = "Pass"
    elif noise_sigma < 35.0:
        noise_result = f"\u03c3 = {noise_sigma:.1f} – Moderate Noise"
        noise_status = "Warning"
    else:
        noise_result = f"\u03c3 = {noise_sigma:.1f} – High Sensor Noise"
        noise_status = "Warning"

    # 8. Overall inspection usability calculation
    fail_count = sum(1 for s in [format_pass, size_pass, res_status == "Pass", blur_status != "Fail", bright_status != "Fail"] if not s)
    warning_count = sum(1 for s in [blur_status, bright_status, contrast_status, noise_status] if s == "Warning")

    if fail_count > 0:
        usability = "Unsuitable for Reliable Inspection"
        badge_color = "rose"
        recommendation = "Image quality fails minimum optical requirements. Re-capture with adequate lighting and camera stabilization."
        accepted = False
    elif warning_count >= 2:
        usability = "Marginal Quality – Inspection Allowed with Caution"
        badge_color = "amber"
        recommendation = "Optical degradations detected; preprocessing enhancements (CLAHE & Bilateral filtering) will be heavily utilized."
        accepted = True
    else:
        usability = "Accepted – Optimal Inspection Quality"
        badge_color = "emerald"
        recommendation = "Image meets all civil engineering visual inspection quality benchmarks."
        accepted = True

    checks = [
        {"check": "File Format", "value": ext.upper(), "result": format_result, "status": "Pass" if format_pass else "Fail"},
        {"check": "File Size", "value": f"{size_kb:.1f} KB", "result": size_result, "status": "Pass" if size_pass else "Fail"},
        {"check": "Resolution", "value": f"{w} \u00d7 {h} px", "result": res_result, "status": res_status},
        {"check": "Blur Check", "value": f"\u03c3\u00b2 = {blur_score:.1f}", "result": blur_result, "status": blur_status},
        {"check": "Brightness", "value": f"\u03bc = {mean_lum:.1f}", "result": bright_result, "status": bright_status},
        {"check": "Contrast", "value": f"RMS = {contrast_score:.1f}", "result": contrast_result, "status": contrast_status},
        {"check": "Sensor Noise", "value": f"\u03c3 = {noise_sigma:.1f}", "result": noise_result, "status": noise_status},
        {"check": "Overall Usability", "value": "Civil NDE Ready" if accepted else "Quality Alert", "result": usability, "status": "Pass" if accepted else "Fail"}
    ]

    return {
        "overall_accepted": accepted,
        "overall_quality": usability,
        "badge_color": badge_color,
        "recommendation": recommendation,
        "scores": {
            "blur_score": round(blur_score, 1),
            "brightness_mean": round(mean_lum, 1),
            "contrast_std": round(contrast_score, 1),
            "noise_sigma": round(noise_sigma, 1),
            "width": w,
            "height": h
        },
        "checks_table": checks
    }
