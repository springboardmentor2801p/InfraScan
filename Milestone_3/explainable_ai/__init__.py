"""
Milestone 3: Explainable AI Module
==================================
Implements PDF Section 5 Module 12:
- Saliency attention activation heatmaps
- Grad-CAM / Grad-CAM++ feature gradient responses
- Multi-layer visual composition: Original + BBoxes + Segmentation Mask + Heatmap
- Robust resolution alignment and coordinate mapping for arbitrary aspect ratios
"""

from Milestone_3.explainable_ai.gradcam_engine import (
    ExplainableAIEngine,
)

__all__ = [
    "ExplainableAIEngine",
]
