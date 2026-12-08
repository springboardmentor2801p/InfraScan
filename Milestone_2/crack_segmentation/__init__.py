"""
Milestone 2: Crack Segmentation Engine
======================================
Implements PDF Section 5 Module 6:
- Pixel-level identification of crack regions
- Binary crack mask generation (0 or 255)
- Thin crack boundary detection and background separation
- 1-pixel wide morphological crack skeleton extraction
- Semi-transparent colored mask overlay generation
"""

from Milestone_2.crack_segmentation.unet_segmentor import (
    UNetCrackSegmentor,
)

__all__ = [
    "UNetCrackSegmentor",
]
