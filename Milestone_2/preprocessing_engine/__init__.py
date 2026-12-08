"""
Milestone 2: Infrastructure Image Preprocessing Engine
======================================================
Implements PDF Section 5 Module 4:
- Resolution standardization & aspect ratio handling
- Bilateral filtering for surface texture preservation
- CLAHE (Contrast Limited Adaptive Histogram Equalization)
- Unsharp mask sharpening for micro-crack boundary enhancement
- Shadow suppression & illumination compensation
- Region-of-interest (ROI) extraction and high-resolution patch tiling
"""

from Milestone_2.preprocessing_engine.preprocessing_pipeline import (
    PreprocessingPipeline,
)

__all__ = [
    "PreprocessingPipeline",
]
