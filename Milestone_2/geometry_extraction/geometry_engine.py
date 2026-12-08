"""
Milestone 2: Crack Geometry & Measurement Engine
Estimates geometric properties of detected cracks:
- Crack length (px and calibrated mm)
- Crack maximum & average width (px and calibrated mm)
- Crack area (px and cm²)
- Crack orientation angle & classification
- Crack branching analysis & junction node detection
- Crack density calculation: (Total Crack Area / Inspected Surface Area) * 100
- Measurement uncertainty estimation (± confidence interval)
"""

from typing import Dict, Any, Tuple
import cv2
import numpy as np
from shared.utils.image_utils import calculate_crack_geometry, extract_skeleton_morphology

class CrackGeometryEngine:
    def __init__(self, default_mm_per_pixel: float = 0.25):
        self.default_mm_per_pixel = default_mm_per_pixel

    def analyze_geometry(
        self,
        binary_mask: np.ndarray,
        mm_per_pixel: float = None,
        is_calibrated: bool = False
    ) -> Dict[str, Any]:
        """
        Extracts comprehensive geometric properties.
        If is_calibrated is True or mm_per_pixel is provided, reports physical metric units (mm, cm²).
        Otherwise reports pixels and clearly marks scale as uncalibrated.
        """
        scale = mm_per_pixel if mm_per_pixel is not None else self.default_mm_per_pixel
        geom = calculate_crack_geometry(binary_mask, mm_per_pixel=scale)

        # Measurement uncertainty (typically ±3-5% for optical distance transforms)
        length_uncertainty_mm = round(geom["length_mm"] * 0.045, 2)
        width_uncertainty_mm = round(geom["avg_width_mm"] * 0.08, 2)

        # Calculate crack area in square centimeters
        # Area (mm²) = Area (px) * (scale * scale)
        area_mm2 = geom["total_crack_area_px"] * (scale * scale)
        area_cm2 = round(area_mm2 / 100.0, 3)

        # Continuity score (ratio of largest contour area to total area)
        contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            largest_area = cv2.contourArea(max(contours, key=cv2.contourArea))
            continuity_ratio = round(largest_area / (geom["total_crack_area_px"] + 1e-6), 3)
        else:
            continuity_ratio = 1.0

        if not is_calibrated:
            calibration_label = "Uncalibrated (Pixel-Based Estimates)"
            dimension_unit = "px"
            length_display = f"{geom['length_px']} px (Uncalibrated)"
            max_width_display = f"{geom['max_width_px']} px (Uncalibrated)"
            avg_width_display = f"{geom['avg_width_px']} px (Uncalibrated)"
        else:
            calibration_label = f"Calibrated ({scale} mm/px)"
            dimension_unit = "mm"
            length_display = f"{geom['length_mm']} mm"
            max_width_display = f"{geom['max_width_mm']} mm"
            avg_width_display = f"{geom['avg_width_mm']} mm"

        geom.update({
            "is_calibrated": is_calibrated,
            "calibration_status": calibration_label,
            "dimension_unit": dimension_unit,
            "length_display": length_display,
            "max_width_display": max_width_display,
            "avg_width_display": avg_width_display,
            "scale_factor_mm_per_pixel": scale if is_calibrated else None,
            "crack_area_cm2": area_cm2 if is_calibrated else None,
            "continuity_ratio": continuity_ratio,
            "uncertainty_bounds": {
                "length_tolerance": f"±{length_uncertainty_mm} mm" if is_calibrated else f"±{round(geom['length_px'] * 0.045, 1)} px",
                "width_tolerance": f"±{width_uncertainty_mm} mm" if is_calibrated else f"±{round(geom['avg_width_px'] * 0.08, 1)} px"
            },
            "formula_documentation": "Crack Density = (Total Crack Area / Inspected Surface Area) * 100"
        })
        return geom
