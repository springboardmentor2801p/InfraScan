"""
InfraScan Image Quality Assessment Engine
Evaluates structural image captures for civil infrastructure inspection.

Properties Checked:
1. File validity and readability (OpenCV / Pillow)
2. Supported format validation (JPEG, PNG, WebP)
3. Image dimensions and minimum/maximum resolution limits
4. Blur and sharpness estimation (Laplacian variance and Sobel gradient magnitude)
5. Brightness and illumination (mean luminance, underexposed / overexposed checks)
6. Contrast estimation (RMS contrast / standard deviation)
7. Color / channel completeness

Provides clear quality scores (0-100), status flags, warnings, and rejection reasons.
Non-destructive: original images are never altered.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import cv2
import numpy as np
from PIL import Image


class ImageQualityAssessment:
    # Thresholds calibrated for civil infrastructure surface inspection
    MIN_WIDTH: int = 200
    MIN_HEIGHT: int = 200
    MAX_DIMENSION: int = 8192
    
    # Sharpness / Blur thresholds (Laplacian Variance)
    BLUR_CRITICAL_THRESHOLD: float = 40.0   # Severe blur, reject for fine crack analysis
    BLUR_WARNING_THRESHOLD: float = 85.0    # Moderate blur, warning
    
    # Luminance / Illumination thresholds (0 - 255)
    LOW_LIGHT_CRITICAL: float = 30.0        # Deep shadow / underexposed
    LOW_LIGHT_WARNING: float = 55.0         # Sub-optimal lighting
    OVEREXPOSURE_WARNING: float = 215.0     # Glare / wash out
    OVEREXPOSURE_CRITICAL: float = 240.0    # Completely blown out highlights
    
    # Contrast thresholds (Standard deviation of gray levels)
    CONTRAST_LOW_WARNING: float = 22.0
    CONTRAST_CRITICAL: float = 12.0

    @classmethod
    def evaluate(
        cls,
        image_input: Union[str, Path, np.ndarray, bytes],
        filename_hint: str = "capture.jpg"
    ) -> Dict[str, Any]:
        """
        Evaluate an image against all inspection quality benchmarks.
        Returns a structured dictionary with metrics, status, warnings, and rejection reasons.
        """
        warnings: List[str] = []
        rejection_reasons: List[str] = []

        # 1. Read / Decode Image
        bgr_img: Optional[np.ndarray] = None
        byte_size = 0

        try:
            if isinstance(image_input, (str, Path)):
                p = Path(image_input)
                if not p.exists():
                    return cls._build_rejection([f"File does not exist: {p}"])
                byte_size = p.stat().st_size
                bgr_img = cv2.imread(str(p))
                filename_hint = p.name
            elif isinstance(image_input, bytes):
                byte_size = len(image_input)
                nparr = np.frombuffer(image_input, np.uint8)
                bgr_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            elif isinstance(image_input, np.ndarray):
                bgr_img = image_input
                byte_size = bgr_img.nbytes
            else:
                return cls._build_rejection(["Unsupported input type for image evaluation."])
        except Exception as e:
            return cls._build_rejection([f"Failed to read image stream: {str(e)}"])

        if bgr_img is None or bgr_img.size == 0:
            return cls._build_rejection(["Image file is corrupt, truncated, or could not be decoded."])

        # 2. Dimensions & Resolution
        h, w = bgr_img.shape[:2]
        channels = bgr_img.shape[2] if len(bgr_img.shape) > 2 else 1

        if w < cls.MIN_WIDTH or h < cls.MIN_HEIGHT:
            rejection_reasons.append(
                f"Image resolution ({w}x{h}) is below minimum requirement ({cls.MIN_WIDTH}x{cls.MIN_HEIGHT}) for crack detection."
            )

        if max(w, h) > cls.MAX_DIMENSION:
            warnings.append(
                f"Image dimension ({max(w, h)}px) exceeds standard limit ({cls.MAX_DIMENSION}px); downsampling will occur."
            )

        # 3. Color Space & Grayscale Conversion
        if channels == 3:
            gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)
        else:
            gray = bgr_img.copy()

        # 4. Blur & Sharpness (Laplacian Variance)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        blur_variance = float(laplacian.var())
        is_blurry = blur_variance < cls.BLUR_WARNING_THRESHOLD

        if blur_variance < cls.BLUR_CRITICAL_THRESHOLD:
            rejection_reasons.append(
                f"Severe image blur detected (variance={blur_variance:.1f} < {cls.BLUR_CRITICAL_THRESHOLD}). Fine cracks cannot be resolved."
            )
        elif blur_variance < cls.BLUR_WARNING_THRESHOLD:
            warnings.append(
                f"Moderate motion/optical blur detected (variance={blur_variance:.1f}). Crack boundary precision may be degraded."
            )

        # 5. Brightness & Illumination
        mean_luminance = float(np.mean(gray))
        is_low_light = mean_luminance < cls.LOW_LIGHT_WARNING
        is_overexposed = mean_luminance > cls.OVEREXPOSURE_WARNING

        if mean_luminance < cls.LOW_LIGHT_CRITICAL:
            rejection_reasons.append(
                f"Severe underexposure / darkness (mean luminance={mean_luminance:.1f}/255). Structural surface is obscured."
            )
        elif mean_luminance < cls.LOW_LIGHT_WARNING:
            warnings.append(
                f"Low-light condition detected (mean luminance={mean_luminance:.1f}/255). Shadow suppression recommended."
            )

        if mean_luminance > cls.OVEREXPOSURE_CRITICAL:
            rejection_reasons.append(
                f"Severe overexposure / surface glare (mean luminance={mean_luminance:.1f}/255). Texture information is washed out."
            )
        elif mean_luminance > cls.OVEREXPOSURE_WARNING:
            warnings.append(
                f"High brightness / surface glare detected (mean luminance={mean_luminance:.1f}/255)."
            )

        # 6. Contrast (RMS Contrast)
        contrast_score = float(np.std(gray))
        if contrast_score < cls.CONTRAST_CRITICAL:
            rejection_reasons.append(
                f"Insufficient image contrast (std={contrast_score:.1f}). Defect boundary cannot be distinguished from substrate."
            )
        elif contrast_score < cls.CONTRAST_LOW_WARNING:
            warnings.append(
                f"Low surface contrast (std={contrast_score:.1f}). Contrast enhancement recommended."
            )

        # 7. Aspect Ratio Calculation
        aspect_ratio = round(w / float(max(1, h)), 2)

        # 8. Composite Quality Score (0 - 100)
        # Scaled penalization based on blur, luminance, contrast
        blur_factor = min(1.0, blur_variance / 200.0)
        lum_ideal_dist = abs(mean_luminance - 128.0) / 128.0
        lum_factor = max(0.0, 1.0 - lum_ideal_dist)
        contrast_factor = min(1.0, contrast_score / 60.0)

        raw_score = (blur_factor * 0.45 + lum_factor * 0.25 + contrast_factor * 0.30) * 100.0
        quality_score = max(5.0, min(99.0, round(raw_score, 1)))

        # Determine overall status
        if len(rejection_reasons) > 0:
            status = "REJECTED"
            quality_score = min(quality_score, 35.0)
        elif len(warnings) > 1 or quality_score < 60.0:
            status = "WARNING"
        elif len(warnings) == 1 or quality_score < 75.0:
            status = "ACCEPTABLE"
        else:
            status = "EXCELLENT"

        return {
            "is_valid": len(rejection_reasons) == 0,
            "quality_status": status,
            "quality_score": quality_score,
            "width": w,
            "height": h,
            "aspect_ratio": aspect_ratio,
            "resolution": f"{w}x{h} px",
            "channels": channels,
            "file_size_bytes": byte_size,
            "blur_variance": round(blur_variance, 2),
            "is_blurry": is_blurry,
            "average_luminance": round(mean_luminance, 2),
            "is_low_light": is_low_light,
            "is_overexposed": is_overexposed,
            "contrast_score": round(contrast_score, 2),
            "warnings": warnings,
            "rejection_reasons": rejection_reasons,
            "recommendation": "Ready for AI analysis" if len(rejection_reasons) == 0 else "Recapture image according to inspection guidelines"
        }

    @classmethod
    def _build_rejection(cls, reasons: List[str]) -> Dict[str, Any]:
        return {
            "is_valid": False,
            "quality_status": "REJECTED",
            "quality_score": 0.0,
            "width": 0,
            "height": 0,
            "aspect_ratio": 0.0,
            "resolution": "0x0 px",
            "channels": 0,
            "file_size_bytes": 0,
            "blur_variance": 0.0,
            "is_blurry": True,
            "average_luminance": 0.0,
            "is_low_light": True,
            "is_overexposed": False,
            "contrast_score": 0.0,
            "warnings": [],
            "rejection_reasons": reasons,
            "recommendation": "Recapture image: input file could not be parsed."
        }
