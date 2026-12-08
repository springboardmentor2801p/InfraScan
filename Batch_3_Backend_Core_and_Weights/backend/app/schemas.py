from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

# ----------------- User Schemas -----------------
class UserRegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=72)
    role: str = "INSPECTOR"
    department: Optional[str] = "Civil Infrastructure Inspection"
    license_number: Optional[str] = None
    avatar_url: Optional[str] = None
    agency_auth_key: Optional[str] = None

class UserLoginIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str

class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    department: str
    license_number: Optional[str] = None
    avatar_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class AdminUserCreateIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=72)
    role: str
    department: Optional[str] = "Civil Infrastructure Inspection"
    license_number: Optional[str] = None

class AdminUserRoleUpdateIn(BaseModel):
    role: str
    department: Optional[str] = None
    license_number: Optional[str] = None

# ----------------- Asset Schemas -----------------
class AssetIn(BaseModel):
    code: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=2, max_length=180)
    infrastructure_type: str
    location_name: str
    latitude: float = Field(ge=-90.0, le=90.0, description="GPS Latitude [-90.0, 90.0]")
    longitude: float = Field(ge=-180.0, le=180.0, description="GPS Longitude [-180.0, 180.0]")
    construction_year: Optional[int] = None
    material_type: str = "Reinforced Concrete"
    responsible_department: str = "Transportation Authority"
    inspection_frequency_months: int = 6
    last_inspected_date: Optional[str] = None
    next_inspection_due: Optional[str] = None
    current_condition: str = "Good"
    health_index: int = Field(ge=0, le=100, default=80)
    image_url: Optional[str] = None
    description: Optional[str] = None
    criticality_tier: str = "Tier 2 - Major"

class AssetUpdateIn(BaseModel):
    name: Optional[str] = None
    infrastructure_type: Optional[str] = None
    location_name: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0, description="GPS Latitude [-90.0, 90.0]")
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0, description="GPS Longitude [-180.0, 180.0]")
    construction_year: Optional[int] = None
    material_type: Optional[str] = None
    responsible_department: Optional[str] = None
    inspection_frequency_months: Optional[int] = None
    last_inspected_date: Optional[str] = None
    next_inspection_due: Optional[str] = None
    current_condition: Optional[str] = None
    health_index: Optional[int] = None
    image_url: Optional[str] = None
    description: Optional[str] = None
    criticality_tier: Optional[str] = None

class AssetOut(BaseModel):
    id: int
    code: str
    name: str
    infrastructure_type: str
    location_name: str
    latitude: float = Field(ge=-90.0, le=90.0, description="GPS Latitude [-90.0, 90.0]")
    longitude: float = Field(ge=-180.0, le=180.0, description="GPS Longitude [-180.0, 180.0]")
    construction_year: Optional[int] = None
    material_type: str
    responsible_department: str
    inspection_frequency_months: int
    last_inspected_date: Optional[str] = None
    next_inspection_due: Optional[str] = None
    current_condition: str
    health_index: int
    image_url: Optional[str] = None
    description: Optional[str] = None
    criticality_tier: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ----------------- Inspection & Defect Schemas -----------------
class DefectFindingSchema(BaseModel):
    label: str = "Crack Finding"
    defect_type: str = "Crack"
    crack_type: Optional[str] = None
    surface_damage_type: Optional[str] = None
    confidence: float = 0.9
    bbox_x: float = 0.0
    bbox_y: float = 0.0
    bbox_width: float = 0.0
    bbox_height: float = 0.0
    is_demo_seed: bool = False

    class Config:
        from_attributes = True

class DefectMeasurementSchema(BaseModel):
    crack_length_px: float
    crack_length_mm: Optional[float] = None
    average_width_px: float
    average_width_mm: Optional[float] = None
    max_width_px: float
    max_width_mm: Optional[float] = None
    crack_area_px: float
    crack_density_pct: float
    orientation_deg: float
    branching_count: int
    is_calibrated: bool = False
    calibration_scale_mm_per_px: Optional[float] = None
    uncertainty_estimate_pct: float = 12.0

    class Config:
        from_attributes = True

class InspectionImageOut(BaseModel):
    id: int
    inspection_id: Optional[int] = None
    asset_id: int
    title: str
    structural_component: Optional[str] = None
    original_name: str
    stored_name: str
    processed_name: Optional[str] = None
    image_url: str
    processed_url: Optional[str] = None
    width: int
    height: int
    blur_variance: Optional[float] = None
    is_blurry: bool
    average_luminance: Optional[float] = None
    is_low_light: bool
    quality_status: str
    quality_summary: Optional[str] = None
    uploaded_at: datetime
    findings: List[DefectFindingSchema] = []
    measurements: List[DefectMeasurementSchema] = []

    class Config:
        from_attributes = True

class InspectionImageCreateIn(BaseModel):
    title: str = "Structural Inspection Image"
    structural_component: Optional[str] = None
    original_name: str
    stored_name: str
    processed_name: Optional[str] = None
    image_url: str
    processed_url: Optional[str] = None
    width: int = 1600
    height: int = 1200
    blur_variance: Optional[float] = None
    is_blurry: bool = False
    average_luminance: Optional[float] = None
    is_low_light: bool = False
    quality_status: str = "PASSED"
    quality_summary: Optional[str] = None
    findings: List[DefectFindingSchema] = []
    measurements: List[DefectMeasurementSchema] = []

class InspectionIn(BaseModel):
    asset_id: int
    asset_name: Optional[str] = None
    inspection_date: str
    status: str = "Review-Required"
    notes: Optional[str] = None
    weather_condition: Optional[str] = None
    overall_severity: str = "Moderate Damage"
    maintenance_priority: str = "Medium Priority"
    engineer_review_status: str = "Pending Review"
    engineer_review_notes: Optional[str] = None
    gps_latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    gps_longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    due_date: Optional[str] = None
    assigned_by: Optional[str] = None
    is_demo_seed: bool = False
    images: Optional[List[InspectionImageCreateIn]] = None

class InspectionAssignIn(BaseModel):
    asset_id: int
    inspector_id: int
    due_date: str
    notes: Optional[str] = None
    priority: str = "Medium Priority"

class InspectionReviewIn(BaseModel):
    engineer_review_status: str
    engineer_review_notes: str
    overall_severity: Optional[str] = None
    maintenance_priority: Optional[str] = None

class InspectionOut(BaseModel):
    id: int
    asset_id: int
    asset_name: str
    inspector_id: Optional[int] = None
    inspector_name: str
    inspection_date: str
    status: str
    notes: Optional[str] = None
    weather_condition: Optional[str] = None
    overall_severity: str
    maintenance_priority: str
    engineer_review_status: str
    engineer_review_notes: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[str] = None
    gps_latitude: Optional[float] = None
    gps_longitude: Optional[float] = None
    due_date: Optional[str] = None
    assigned_by: Optional[str] = None
    is_demo_seed: bool
    created_at: datetime
    updated_at: datetime
    images: List[InspectionImageOut] = []

    class Config:
        from_attributes = True

# ----------------- Maintenance Schemas -----------------
class MaintenanceTaskIn(BaseModel):
    code: str
    asset_id: int
    inspection_id: Optional[int] = None
    asset_name: str
    title: str
    description: str
    priority: str = "High Priority"
    status: str = "Scheduled"
    assigned_to_name: str
    assigned_to_role: str
    target_deadline: str
    recommended_action: str
    estimated_cost_usd: float
    actual_cost_usd: Optional[float] = None
    materials_used: Optional[str] = None
    equipment_used: Optional[str] = None
    repair_photo_url: Optional[str] = None
    repair_notes: Optional[str] = None
    engineer_sign_off: bool = False
    created_date: Optional[str] = None
    completed_date: Optional[str] = None

class MaintenanceTaskUpdateIn(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    assigned_to_name: Optional[str] = None
    assigned_to_role: Optional[str] = None
    target_deadline: Optional[str] = None
    recommended_action: Optional[str] = None
    estimated_cost_usd: Optional[float] = None
    actual_cost_usd: Optional[float] = None
    materials_used: Optional[str] = None
    equipment_used: Optional[str] = None
    repair_photo_url: Optional[str] = None
    repair_notes: Optional[str] = None
    engineer_sign_off: Optional[bool] = None
    completed_date: Optional[str] = None

class MaintenanceTaskOut(BaseModel):
    id: int
    code: str
    asset_id: int
    inspection_id: Optional[int] = None
    asset_name: str
    title: str
    description: str
    priority: str
    status: str
    assigned_to_name: str
    assigned_to_role: str
    target_deadline: str
    recommended_action: str
    estimated_cost_usd: float
    actual_cost_usd: Optional[float] = None
    materials_used: Optional[str] = None
    equipment_used: Optional[str] = None
    repair_photo_url: Optional[str] = None
    repair_notes: Optional[str] = None
    engineer_sign_off: bool
    created_date: str
    completed_date: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Audit & Notification Schemas -----------------
class AuditLogEntryIn(BaseModel):
    user_id: str
    user_name: str
    user_role: str
    action: str
    entity_type: str
    entity_id: str
    details: str

class AuditLogEntryOut(BaseModel):
    id: int
    timestamp: str
    user_id: str
    user_name: str
    user_role: str
    action: str
    entity_type: str
    entity_id: str
    details: str

    class Config:
        from_attributes = True

class NotificationIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    message: str = Field(min_length=2)
    type: str = "info"
    link_tab: Optional[str] = None

class NotificationOut(BaseModel):
    id: int
    timestamp: str
    title: str
    message: str
    type: str
    read: bool
    link_tab: Optional[str] = None

    class Config:
        from_attributes = True

class AIModelOut(BaseModel):
    id: int
    model_key: str
    name: str
    version: str
    architecture: str
    task: str
    training_dataset: str
    m_ap50: float
    dice_score: float
    f1_score: float
    inference_time_ms: int
    status: str
    description: str
    is_benchmark_reference: bool

    class Config:
        from_attributes = True

# ----------------- Password Reset & AI Schemas -----------------
class ForgotPasswordIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)

class ResetPasswordIn(BaseModel):
    token: str
    new_password: str

class AIInferRequest(BaseModel):
    image_url: Optional[str] = None
    pixel_scale_mm: float = 0.25
    asset_id: Optional[str] = None
    infrastructure_type: Optional[str] = None

class ImageQualityResponse(BaseModel):
    is_valid: bool
    quality_status: str
    quality_score: float
    width: int
    height: int
    aspect_ratio: float
    resolution: str
    channels: int
    file_size_bytes: int
    blur_variance: float
    is_blurry: bool
    average_luminance: float
    is_low_light: bool
    is_overexposed: bool
    contrast_score: float
    warnings: List[str] = []
    rejection_reasons: List[str] = []
    recommendation: str

class AIInferResponse(BaseModel):
    has_defect: bool
    defect_type: str
    crack_pattern: str
    confidence_score: float
    severity: str
    mask_url: str
    mask_storage_key: str
    orig_width: Optional[int] = None
    orig_height: Optional[int] = None
    asset_id: Optional[str] = None
    infrastructure_type: Optional[str] = None
    active_detection_model: Optional[str] = None
    active_detection_checkpoint: Optional[str] = None
    active_segmentation_model: Optional[str] = None
    active_segmentation_checkpoint: Optional[str] = None
    active_classifier_model: Optional[str] = None
    active_classifier_checkpoint: Optional[str] = None
    yolo_count: Optional[int] = 0
    mask_pixel_count: Optional[int] = 0
    mask_density_pct: Optional[float] = 0.0
    is_mask_reliable: Optional[bool] = True
    mask_warning: Optional[str] = None
    measurements: Dict[str, Any]
    bounding_boxes: List[Dict[str, Any]]
    yolo_detections: Optional[List[Dict[str, Any]]] = []
    rdd_detections: Optional[List[Dict[str, Any]]] = []
    segmentation_regions: Optional[List[Dict[str, Any]]] = []
    quality_assessment: Optional[Dict[str, Any]] = None
    preprocessing_info: Optional[Dict[str, Any]] = None
    explainability: Optional[Dict[str, Any]] = None
    classifier_result: Optional[Dict[str, Any]] = None
    damage_capabilities: Optional[List[Dict[str, Any]]] = None
    tiles_info: Optional[Dict[str, Any]] = None
    model_version: str
    inference_time_ms: float

class GradCAMResponse(BaseModel):
    heatmap_url: Optional[str] = None
    target_class: int
    class_name: str
    confidence: float
    peak_coords: List[int]
    focus_region: str
    salient_area_pct: float
    layer_name: str
    attribution_summary: str

class ModelRollbackIn(BaseModel):
    target_version: str

class ModelTrainingLogOut(BaseModel):
    id: int
    model_key: str
    epoch: int
    train_loss: float
    val_loss: float
    metric_score: float
    created_at: datetime

    class Config:
        from_attributes = True

