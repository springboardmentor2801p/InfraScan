"""
Shared Core Framework for InfraScan
===================================
Exports common configuration, database models, schemas, and computer vision utilities.
"""

from shared.config.settings import settings
from shared.database.db import get_db, init_db, SessionLocal
from shared.database.models import (
    User,
    InfrastructureAsset,
    Inspection,
    InspectionImage,
    AnalysisResult,
    DetectedCrack,
    SurfaceDamageDefect,
    DamageSeverityAssessment,
    MaintenanceTask,
    Notification,
    AuditLog,
    ModelVersion,
)

__all__ = [
    "settings",
    "get_db",
    "init_db",
    "SessionLocal",
    "User",
    "InfrastructureAsset",
    "Inspection",
    "InspectionImage",
    "AnalysisResult",
    "DetectedCrack",
    "SurfaceDamageDefect",
    "DamageSeverityAssessment",
    "MaintenanceTask",
    "Notification",
    "AuditLog",
    "ModelVersion",
]
