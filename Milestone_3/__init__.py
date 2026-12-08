"""
Milestone 3: Damage Assessment, Advanced AI & Analytics
=======================================================
Implements all Week 5 & 6 deliverables from the faculty specification:
- Surface Damage Detection Engine (Module 8)
- Damage Severity Assessment Engine (Module 10)
- Advanced Deep Learning Intelligence Engine (Module 11)
- Explainable AI Visualizations Module (Module 12)
- Infrastructure Damage Mapping Module (Module 14)
- Damage Progression & Historical Analysis Module (Module 15)
- Maintenance Prioritization & Recommendation Engine (Module 16)
"""

from Milestone_3.surface_damage_engine import SurfaceDamageDetector, SURFACE_DEFECT_CLASSES
from Milestone_3.severity_assessment import DamageSeverityEngine
from Milestone_3.explainable_ai import ExplainableAIEngine
from Milestone_3.damage_mapping import generate_geospatial_geojson, calculate_damage_hotspots
from Milestone_3.historical_progression import DamageProgressionAnalyzer
from Milestone_3.maintenance_prioritization import create_maintenance_task_from_assessment, PRIORITY_DEADLINES_DAYS

__all__ = [
    "SurfaceDamageDetector",
    "SURFACE_DEFECT_CLASSES",
    "DamageSeverityEngine",
    "ExplainableAIEngine",
    "generate_geospatial_geojson",
    "calculate_damage_hotspots",
    "DamageProgressionAnalyzer",
    "create_maintenance_task_from_assessment",
    "PRIORITY_DEADLINES_DAYS",
]
