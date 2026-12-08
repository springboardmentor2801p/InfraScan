from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field

# User & Auth
class UserBase(BaseModel):
    username: str
    email: str
    full_name: str
    role: str = "Infrastructure Inspector"
    department: str = "Structural Integrity"

class UserCreate(UserBase):
    password: str

class UserAdminUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    is_active: Optional[bool] = None

class RolePermissionOut(BaseModel):
    id: int
    role_name: str
    allowed_modules: List[str] = []
    can_create_assets: bool
    can_delete_assets: bool
    can_create_inspections: bool
    can_review_inspections: bool
    can_manage_maintenance: bool
    can_manage_users: bool
    can_manage_models: bool
    can_view_audit_logs: bool

class RolePermissionUpdate(BaseModel):
    allowed_modules: Optional[List[str]] = None
    can_create_assets: Optional[bool] = None
    can_delete_assets: Optional[bool] = None
    can_create_inspections: Optional[bool] = None
    can_review_inspections: Optional[bool] = None
    can_manage_maintenance: Optional[bool] = None
    can_manage_users: Optional[bool] = None
    can_manage_models: Optional[bool] = None
    can_view_audit_logs: Optional[bool] = None

class InspectionReviewRequest(BaseModel):
    review_status: str
    review_notes: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class UserOut(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserOut

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None


# Infrastructure Asset
class InfrastructureAssetBase(BaseModel):
    asset_uid: str
    name: str
    asset_type: str
    location_name: str
    latitude: float
    longitude: float
    construction_year: int
    material_type: str
    responsible_department: str
    inspection_frequency_months: int = 6
    maintenance_history: Optional[str] = "Asset initialized in good condition."
    condition_score: float = 100.0

class InfrastructureAssetCreate(InfrastructureAssetBase):
    pass

class InfrastructureAssetUpdate(BaseModel):
    name: Optional[str] = None
    asset_type: Optional[str] = None
    location_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    construction_year: Optional[int] = None
    material_type: Optional[str] = None
    responsible_department: Optional[str] = None
    inspection_frequency_months: Optional[int] = None
    maintenance_history: Optional[str] = None
    condition_score: Optional[float] = None

class InfrastructureAssetOut(InfrastructureAssetBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Inspection
class InspectionBase(BaseModel):
    asset_id: int
    inspection_date: Optional[datetime] = None
    notes: Optional[str] = ""
    weather_conditions: Optional[str] = "Clear / Dry"

class InspectionCreate(InspectionBase):
    inspection_uid: Optional[str] = None
    inspector_id: Optional[int] = None

class InspectionUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    weather_conditions: Optional[str] = None
    review_status: Optional[str] = None

class InspectionOut(BaseModel):
    id: int
    inspection_uid: str
    asset_id: int
    inspector_id: int
    inspection_date: datetime
    status: str
    notes: str
    weather_conditions: str
    review_status: str
    reviewed_by_id: Optional[int]
    reviewed_at: Optional[datetime]
    created_at: datetime
    asset: Optional[InfrastructureAssetOut] = None

    class Config:
        from_attributes = True


# Inspection Image
class InspectionImageOut(BaseModel):
    id: int
    inspection_id: int
    file_path: str
    original_filename: str
    image_source: str
    file_size_kb: float
    width: int
    height: int
    blur_score: float
    is_blurry: bool
    brightness_score: float
    is_low_light: bool
    quality_assessment_passed: bool
    validation_errors: str
    uploaded_at: datetime

    class Config:
        from_attributes = True


# AI Crack & Defect Analysis
class DetectedCrackOut(BaseModel):
    id: int
    bbox_x: int
    bbox_y: int
    bbox_w: int
    bbox_h: int
    crack_type: str
    confidence: float
    length_px: float
    max_width_px: float
    avg_width_px: float
    length_mm: float
    max_width_mm: float
    avg_width_mm: float
    orientation_deg: float
    orientation_class: str
    branching_points_count: int
    is_calibrated: Optional[bool] = False

    class Config:
        from_attributes = True

class SurfaceDamageDefectOut(BaseModel):
    id: int
    defect_category: str
    bbox_x: int
    bbox_y: int
    bbox_w: int
    bbox_h: int
    confidence: float
    severity_level: str
    area_px: float
    area_cm2: float

    class Config:
        from_attributes = True

class DamageSeverityAssessmentOut(BaseModel):
    id: int
    overall_severity: str
    crack_density_percent: float
    total_crack_area_px: float
    inspected_surface_area_px: float
    damage_score: float
    priority_category: str
    engineering_recommendation: str
    rationale: str
    assessed_at: datetime

    class Config:
        from_attributes = True

class AnalysisResultOut(BaseModel):
    id: int
    image_id: int
    crack_detected: bool
    confidence_score: float
    normal_vs_damaged: str
    original_image_path: Optional[str] = None
    preprocessed_image_path: Optional[str]
    mask_image_path: Optional[str]
    overlay_image_path: Optional[str]
    gradcam_image_path: Optional[str]
    heatmap_image_path: Optional[str] = None
    execution_time_ms: float
    created_at: datetime
    detected_cracks: List[DetectedCrackOut] = []
    surface_defects: List[SurfaceDamageDefectOut] = []
    severity_assessment: Optional[DamageSeverityAssessmentOut] = None

    class Config:
        from_attributes = True


# Maintenance
class MaintenanceTaskBase(BaseModel):
    asset_id: int
    task_title: str
    description: str
    priority: str = "Medium"
    deadline: Optional[datetime] = None

class MaintenanceTaskCreate(MaintenanceTaskBase):
    inspection_id: Optional[int] = None
    analysis_id: Optional[int] = None
    assigned_to_id: Optional[int] = None

class MaintenanceTaskUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_to_id: Optional[int] = None
    resolution_notes: Optional[str] = None
    deadline: Optional[datetime] = None

class MaintenanceTaskOut(MaintenanceTaskBase):
    id: int
    inspection_id: Optional[int]
    analysis_id: Optional[int]
    status: str
    assigned_to_id: Optional[int]
    created_by_id: int
    resolution_notes: Optional[str]
    resolved_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


# Notifications
class NotificationOut(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    alert_level: str
    event_type: str
    is_read: bool
    related_entity_type: Optional[str]
    related_entity_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# Audit Log
class AuditLogOut(BaseModel):
    id: int
    user_id: Optional[int]
    username: str
    action: str
    entity_type: str
    entity_id: Optional[int]
    details_json: Optional[str]
    ip_address: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


# Model Versions
class ModelVersionOut(BaseModel):
    id: int
    model_name: str
    model_task: str
    version_string: str
    framework: str
    architecture: str
    mAP_50: Optional[float]
    dice_coeff: Optional[float]
    iou: Optional[float]
    accuracy: Optional[float]
    f1_score: Optional[float]
    is_active: bool
    registered_at: datetime

    class Config:
        from_attributes = True


# Inspection Report Schema
class InspectionReportOut(BaseModel):
    id: int
    report_uid: str
    inspection_id: int
    report_type: str
    file_path: str
    file_size_kb: float
    generated_by_id: Optional[int]
    overall_severity: Optional[str]
    maintenance_priority: Optional[str]
    summary_notes: Optional[str]
    generated_at: datetime

    class Config:
        from_attributes = True

