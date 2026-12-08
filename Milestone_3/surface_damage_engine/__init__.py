"""
Milestone 3: Surface Damage Detection Engine
============================================
Implements PDF Section 5 Module 8:
Detects multi-class civil infrastructure defects beyond cracks:
- Concrete spalling
- Surface corrosion
- Exposed reinforcement
- Potholes
- Surface deformation
- Delamination indicators
- Water leakage / staining
- Surface deterioration
- Material erosion
"""

from Milestone_3.surface_damage_engine.defect_detector import (
    SurfaceDamageDetector,
    SURFACE_DEFECT_CLASSES,
)

__all__ = [
    "SurfaceDamageDetector",
    "SURFACE_DEFECT_CLASSES",
]
