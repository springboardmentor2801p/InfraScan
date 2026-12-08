"""
Milestone 3: Damage Progression & Historical Analysis Module
============================================================
Implements PDF Section 5 Module 15:
- Multi-temporal inspection comparison
- Growth rates: crack length increase, width expansion, and area increase
- Monthly progression rates (mm/month)
- Deterioration trend classification: Stable, Steady Progression,
  or Accelerating Deterioration
"""

from Milestone_3.historical_progression.progression_analyzer import (
    DamageProgressionAnalyzer,
)

__all__ = [
    "DamageProgressionAnalyzer",
]
