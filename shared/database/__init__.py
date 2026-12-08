"""
Shared Database Package for InfraScan
=====================================
Provides SQLAlchemy session lifecycle, base model, and relational entities:
- User (Role-Based Access Control)
- InfrastructureAsset (8 civil infrastructure categories)
- Inspection & InspectionImage (Field capture & validation telemetry)
- AnalysisResult, DetectedCrack, SurfaceDamageDefect
- DamageSeverityAssessment, MaintenanceTask, Notification, AuditLog, ModelVersion
"""

from shared.database.db import (
    Base,
    engine,
    SessionLocal,
    get_db,
    init_db,
)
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
    utc_now,
)

__all__ = [
    "Base",
    "engine",
    "SessionLocal",
    "get_db",
    "init_db",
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
    "utc_now",
]
