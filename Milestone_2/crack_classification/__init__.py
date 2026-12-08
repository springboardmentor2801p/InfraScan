"""
Milestone 2: Crack Type Classification Engine
=============================================
Implements PDF Section 5 Module 7:
Classifies cracks into the 8 civil engineering morphology categories:
- Longitudinal cracks
- Transverse cracks
- Diagonal cracks
- Vertical cracks
- Horizontal cracks
- Alligator/map cracking
- Hairline cracks
- Random/irregular cracks
"""

from Milestone_2.crack_classification.classifier import (
    CrackTypeClassifier,
    CRACK_CATEGORIES,
)

__all__ = [
    "CrackTypeClassifier",
    "CRACK_CATEGORIES",
]
