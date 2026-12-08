"""
Milestone 3: Damage Severity Assessment Engine
==============================================
Implements PDF Section 5 Module 10:
Multi-factor engineering severity scoring adhering to ACI 224R-01 civil standards:
- Severity Categories: No Visible Damage, Minor, Moderate, Severe, Critical
- Evaluates: crack width, length, density, surface defect classes,
  and infrastructure material vulnerability
- Assigns maintenance priority and actionable engineering recommendations
"""

from Milestone_3.severity_assessment.severity_engine import (
    DamageSeverityEngine,
)

__all__ = [
    "DamageSeverityEngine",
]
