from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, Enum
)
from sqlalchemy.orm import relationship
from shared.database.db import Base

def utc_now():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    # Roles: Civil Engineer, Infrastructure Inspector, Maintenance Engineer, Infrastructure Manager, Administrator
    role = Column(String(50), nullable=False, default="Infrastructure Inspector")
    department = Column(String(100), default="Structural Integrity")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    inspections_conducted = relationship("Inspection", foreign_keys="Inspection.inspector_id", back_populates="inspector")
    inspections_reviewed = relationship("Inspection", foreign_keys="Inspection.reviewed_by_id", back_populates="reviewer")
    assigned_tasks = relationship("MaintenanceTask", foreign_keys="MaintenanceTask.assigned_to_id", back_populates="assigned_to")
    notifications = relationship("Notification", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")


class InfrastructureAsset(Base):
    __tablename__ = "infrastructure_assets"

    id = Column(Integer, primary_key=True, index=True)
    asset_uid = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    # Types: Buildings, Bridges, Roads, Tunnels, Dams, Concrete structures, Retaining walls, Industrial structures
    asset_type = Column(String(50), nullable=False)
    location_name = Column(String(200), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    construction_year = Column(Integer, nullable=False)
    material_type = Column(String(100), nullable=False)
    responsible_department = Column(String(100), nullable=False)
    inspection_frequency_months = Column(Integer, default=6)
    maintenance_history = Column(Text, default="Asset initialized in good condition.")
    condition_score = Column(Float, default=100.0)  # 0 to 100
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    inspections = relationship("Inspection", back_populates="asset", cascade="all, delete-orphan")
    maintenance_tasks = relationship("MaintenanceTask", back_populates="asset", cascade="all, delete-orphan")


class Inspection(Base):
    __tablename__ = "inspections"

    id = Column(Integer, primary_key=True, index=True)
    inspection_uid = Column(String(50), unique=True, index=True, nullable=False)
    asset_id = Column(Integer, ForeignKey("infrastructure_assets.id"), nullable=False)
    inspector_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    inspection_date = Column(DateTime, default=utc_now)
    # Status: Scheduled, In Progress, Completed, Under Review
    status = Column(String(50), default="Completed")
    notes = Column(Text, default="")
    weather_conditions = Column(String(100), default="Clear / Dry")
    # Review Status: Pending, Approved, Needs Engineering Review
    review_status = Column(String(50), default="Pending")
    reviewed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    asset = relationship("InfrastructureAsset", back_populates="inspections")
    inspector = relationship("User", foreign_keys=[inspector_id], back_populates="inspections_conducted")
    reviewer = relationship("User", foreign_keys=[reviewed_by_id], back_populates="inspections_reviewed")
    images = relationship("InspectionImage", back_populates="inspection", cascade="all, delete-orphan")
    maintenance_tasks = relationship("MaintenanceTask", back_populates="inspection")
    reports = relationship("InspectionReport", back_populates="inspection", cascade="all, delete-orphan")


class InspectionImage(Base):
    __tablename__ = "inspection_images"

    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), nullable=False)
    file_path = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    # Sources: Mobile Camera, Digital Camera, Drone Imagery, Gallery Selection, Public Dataset
    image_source = Column(String(50), default="Mobile Camera")
    file_size_kb = Column(Float, default=0.0)
    width = Column(Integer, default=0)
    height = Column(Integer, default=0)
    # Validation & Quality Assessment
    blur_score = Column(Float, default=0.0)  # Laplacian variance
    is_blurry = Column(Boolean, default=False)
    brightness_score = Column(Float, default=0.0)  # Mean luminance
    is_low_light = Column(Boolean, default=False)
    quality_assessment_passed = Column(Boolean, default=True)
    validation_errors = Column(Text, default="")
    is_calibrated = Column(Boolean, default=False)
    mm_per_pixel = Column(Float, nullable=True)
    calibration_reference_mm = Column(Float, nullable=True)
    captured_at = Column(DateTime, default=utc_now)
    uploaded_at = Column(DateTime, default=utc_now)

    # Relationships
    inspection = relationship("Inspection", back_populates="images")
    analysis_result = relationship("AnalysisResult", back_populates="image", uselist=False, cascade="all, delete-orphan")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    image_id = Column(Integer, ForeignKey("inspection_images.id"), nullable=False, unique=True)
    crack_detected = Column(Boolean, default=False)
    confidence_score = Column(Float, default=0.0)
    normal_vs_damaged = Column(String(50), default="Normal Surface")  # Normal vs Damaged
    preprocessed_image_path = Column(String(255), nullable=True)
    mask_image_path = Column(String(255), nullable=True)
    overlay_image_path = Column(String(255), nullable=True)
    gradcam_image_path = Column(String(255), nullable=True)
    heatmap_image_path = Column(String(255), nullable=True)
    model_version_id = Column(Integer, ForeignKey("model_versions.id"), nullable=True)
    execution_time_ms = Column(Float, default=0.0)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    image = relationship("InspectionImage", back_populates="analysis_result")
    model_version = relationship("ModelVersion")
    detected_cracks = relationship("DetectedCrack", back_populates="analysis", cascade="all, delete-orphan")
    surface_defects = relationship("SurfaceDamageDefect", back_populates="analysis", cascade="all, delete-orphan")
    severity_assessment = relationship("DamageSeverityAssessment", back_populates="analysis", uselist=False, cascade="all, delete-orphan")

    @property
    def original_image_path(self) -> Optional[str]:
        return self.image.file_path if self.image else None


class DetectedCrack(Base):
    __tablename__ = "detected_cracks"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analysis_results.id"), nullable=False)
    # Bounding Box
    bbox_x = Column(Integer, nullable=False)
    bbox_y = Column(Integer, nullable=False)
    bbox_w = Column(Integer, nullable=False)
    bbox_h = Column(Integer, nullable=False)
    # Types: Longitudinal, Transverse, Diagonal, Vertical, Horizontal, Alligator/map cracking, Hairline, Random/irregular
    crack_type = Column(String(50), default="Longitudinal cracks")
    confidence = Column(Float, default=0.0)
    # Pixel Dimensions
    length_px = Column(Float, default=0.0)
    max_width_px = Column(Float, default=0.0)
    avg_width_px = Column(Float, default=0.0)
    # Calibrated Physical Dimensions (mm)
    length_mm = Column(Float, default=0.0)
    max_width_mm = Column(Float, default=0.0)
    avg_width_mm = Column(Float, default=0.0)
    # Morphology
    orientation_deg = Column(Float, default=0.0)
    orientation_class = Column(String(50), default="Horizontal")
    branching_points_count = Column(Integer, default=0)
    is_calibrated = Column(Boolean, default=False)

    # Relationships
    analysis = relationship("AnalysisResult", back_populates="detected_cracks")


class SurfaceDamageDefect(Base):
    __tablename__ = "surface_damage_defects"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analysis_results.id"), nullable=False)
    # Defects: Concrete spalling, Surface corrosion, Exposed reinforcement, Potholes, Surface deformation, Delamination indicators, Water leakage/staining, Surface deterioration, Material erosion
    defect_category = Column(String(100), nullable=False)
    bbox_x = Column(Integer, nullable=False)
    bbox_y = Column(Integer, nullable=False)
    bbox_w = Column(Integer, nullable=False)
    bbox_h = Column(Integer, nullable=False)
    confidence = Column(Float, default=0.0)
    severity_level = Column(String(50), default="Moderate")
    area_px = Column(Float, default=0.0)
    area_cm2 = Column(Float, default=0.0)

    # Relationships
    analysis = relationship("AnalysisResult", back_populates="surface_defects")


class DamageSeverityAssessment(Base):
    __tablename__ = "damage_severity_assessments"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analysis_results.id"), nullable=False, unique=True)
    # Categories: No Visible Damage, Minor, Moderate, Severe, Critical
    overall_severity = Column(String(50), nullable=False, default="Minor")
    # Crack Density = (Total Crack Area / Inspected Surface Area) * 100
    crack_density_percent = Column(Float, default=0.0)
    total_crack_area_px = Column(Float, default=0.0)
    inspected_surface_area_px = Column(Float, default=0.0)
    damage_score = Column(Float, default=0.0)  # 0 to 100
    # Priority: Routine Monitoring, Low Priority, Medium Priority, High Priority, Urgent Engineering Review
    priority_category = Column(String(50), nullable=False, default="Routine Monitoring")
    engineering_recommendation = Column(Text, default="")
    rationale = Column(Text, default="")
    assessed_at = Column(DateTime, default=utc_now)

    # Relationships
    analysis = relationship("AnalysisResult", back_populates="severity_assessment")


class MaintenanceTask(Base):
    __tablename__ = "maintenance_tasks"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("infrastructure_assets.id"), nullable=False)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), nullable=True)
    analysis_id = Column(Integer, ForeignKey("analysis_results.id"), nullable=True)
    task_title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    # Priority: Routine Monitoring, Low, Medium, High, Urgent Engineering Review
    priority = Column(String(50), default="Medium")
    # Status: Pending, Assigned, In Progress, Completed, Cancelled
    status = Column(String(50), default="Pending")
    assigned_to_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    deadline = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    asset = relationship("InfrastructureAsset", back_populates="maintenance_tasks")
    inspection = relationship("Inspection", back_populates="maintenance_tasks")
    assigned_to = relationship("User", foreign_keys=[assigned_to_id], back_populates="assigned_tasks")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(150), nullable=False)
    message = Column(Text, nullable=False)
    # Alert levels: Informational, Low, Medium, High, Critical
    alert_level = Column(String(50), default="Informational")
    event_type = Column(String(100), nullable=False)
    is_read = Column(Boolean, default=False)
    related_entity_type = Column(String(50), nullable=True)
    related_entity_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    user = relationship("User", back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    username = Column(String(50), nullable=False)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(Integer, nullable=True)
    details_json = Column(Text, nullable=True)
    ip_address = Column(String(50), default="127.0.0.1")
    timestamp = Column(DateTime, default=utc_now)

    # Relationships
    user = relationship("User", back_populates="audit_logs")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False)
    model_task = Column(String(50), nullable=False)  # Detection, Segmentation, Classification
    version_string = Column(String(20), nullable=False)
    framework = Column(String(50), default="PyTorch")
    architecture = Column(String(100), nullable=False)
    weights_path = Column(String(255), default="models/weights")
    mAP_50 = Column(Float, nullable=True)
    dice_coeff = Column(Float, nullable=True)
    iou = Column(Float, nullable=True)
    accuracy = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)
    registered_at = Column(DateTime, default=utc_now)


class InspectionReport(Base):
    __tablename__ = "inspection_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_uid = Column(String(100), unique=True, index=True, nullable=False)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), index=True, nullable=False)
    report_type = Column(String(20), nullable=False)  # PDF, CSV, EXCEL, JSON
    file_path = Column(String(255), nullable=False)
    file_size_kb = Column(Float, default=0.0)
    generated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    overall_severity = Column(String(50), nullable=True)
    maintenance_priority = Column(String(50), nullable=True)
    summary_notes = Column(Text, nullable=True)
    generated_at = Column(DateTime, default=utc_now)

    # Relationships
    inspection = relationship("Inspection", back_populates="reports")
    generated_by = relationship("User")


class RolePermission(Base):
    __tablename__ = "role_permissions"

    id = Column(Integer, primary_key=True, index=True)
    role_name = Column(String(50), unique=True, index=True, nullable=False)
    allowed_modules_json = Column(Text, nullable=False)  # JSON list of permitted UI tabs/modules
    can_create_assets = Column(Boolean, default=False)
    can_delete_assets = Column(Boolean, default=False)
    can_create_inspections = Column(Boolean, default=False)
    can_review_inspections = Column(Boolean, default=False)
    can_manage_maintenance = Column(Boolean, default=False)
    can_manage_users = Column(Boolean, default=False)
    can_manage_models = Column(Boolean, default=False)
    can_view_audit_logs = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


