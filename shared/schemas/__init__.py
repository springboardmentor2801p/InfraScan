"""
Shared Pydantic Schemas Package for InfraScan
============================================
Defines request and response Data Transfer Objects (DTOs) for API contracts:
- Authentication & Users
- Infrastructure Assets & Inspections
- Image Ingestion & Quality Diagnostics
- Crack & Surface Defect Detections
- Quantitative Geometry & Severity Assessments
- Maintenance Tasks & Notifications
- System Telemetry & Model Zoo
"""

from shared.schemas.schemas import (
    UserBase,
    UserCreate,
    UserLogin,
    UserOut,
    Token,
    TokenData,
    InfrastructureAssetBase,
    InfrastructureAssetCreate,
    InfrastructureAssetUpdate,
    InfrastructureAssetOut,
    InspectionBase,
    InspectionCreate,
    InspectionUpdate,
    InspectionOut,
    InspectionImageOut,
    DetectedCrackOut,
    SurfaceDamageDefectOut,
    DamageSeverityAssessmentOut,
    AnalysisResultOut,
    MaintenanceTaskBase,
    MaintenanceTaskCreate,
    MaintenanceTaskUpdate,
    MaintenanceTaskOut,
    NotificationOut,
    AuditLogOut,
    ModelVersionOut,
)

__all__ = [
    "UserBase",
    "UserCreate",
    "UserLogin",
    "UserOut",
    "Token",
    "TokenData",
    "InfrastructureAssetBase",
    "InfrastructureAssetCreate",
    "InfrastructureAssetUpdate",
    "InfrastructureAssetOut",
    "InspectionBase",
    "InspectionCreate",
    "InspectionUpdate",
    "InspectionOut",
    "InspectionImageOut",
    "DetectedCrackOut",
    "SurfaceDamageDefectOut",
    "DamageSeverityAssessmentOut",
    "AnalysisResultOut",
    "MaintenanceTaskBase",
    "MaintenanceTaskCreate",
    "MaintenanceTaskUpdate",
    "MaintenanceTaskOut",
    "NotificationOut",
    "AuditLogOut",
    "ModelVersionOut",
]
