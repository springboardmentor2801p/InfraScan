"""
Milestone 2: Crack Detection Engine
===================================
Implements PDF Section 5 Module 5:
- Crack presence detection & localization
- Bounding box extraction with multi-scale fissure analysis
- Normal vs Damaged surface classification
- Non-Maximum Suppression (NMS) for overlapping candidate filtering
- Detection confidence scoring
"""

from Milestone_2.crack_detection.yolo_detector import (
    CrackDetectorYOLO,
)

__all__ = [
    "CrackDetectorYOLO",
]
