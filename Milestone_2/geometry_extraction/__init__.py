"""
Milestone 2: Crack Geometry & Measurement Engine
================================================
Implements PDF Section 5 Module 9:
Estimates geometric structural parameters from binary segmentation masks:
- Crack length (pixels and calibrated mm)
- Maximum and average crack width (from distance transform)
- Crack area (px and cm²)
- Crack orientation angle (degrees) and alignment class
- Branching junction nodes detection via 8-neighbor skeleton kernel
- Crack Density calculation: (Total Crack Area / Inspected Surface Area) * 100
- Measurement uncertainty intervals
"""

from Milestone_2.geometry_extraction.geometry_engine import (
    CrackGeometryEngine,
)

__all__ = [
    "CrackGeometryEngine",
]
