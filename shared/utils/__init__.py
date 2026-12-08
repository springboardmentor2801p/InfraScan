"""
Shared Utilities Package for InfraScan
======================================
Computer vision and signal processing utilities for civil infrastructure imagery:
- Quality assessment: Laplacian blur variance, mean luminance, duplicate hash check
- Image enhancements: CLAHE contrast, bilateral smoothing, unsharp masking
- Morphology: 1-pixel morphological thinning skeleton extraction
- Quantitative Geometry: crack length, width, orientation, branching, density
- Visual Overlays: detection bounding boxes, segmentations, and Grad-CAM overlays
"""

from shared.utils.image_utils import (
    compute_image_hash,
    assess_image_quality,
    apply_clahe_enhancement,
    apply_image_sharpening,
    reduce_noise_bilateral,
    preprocess_infrastructure_image,
    extract_skeleton_morphology,
    calculate_crack_geometry,
    generate_overlay_visualizations,
)

__all__ = [
    "compute_image_hash",
    "assess_image_quality",
    "apply_clahe_enhancement",
    "apply_image_sharpening",
    "reduce_noise_bilateral",
    "preprocess_infrastructure_image",
    "extract_skeleton_morphology",
    "calculate_crack_geometry",
    "generate_overlay_visualizations",
]
