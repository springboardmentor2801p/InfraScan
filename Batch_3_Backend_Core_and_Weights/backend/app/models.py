from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy import (
    String, Integer, Float, Boolean, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

def utcnow() -> datetime:
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="INSPECTOR", nullable=False)
    department: Mapped[str] = mapped_column(String(160), default="Civil Infrastructure Inspection")
    license_number: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class InfrastructureAsset(Base):
    __tablename__ = "infrastructure_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(180), index=True, nullable=False)
    infrastructure_type: Mapped[str] = mapped_column(String(60), nullable=False)
    location_name: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    construction_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    material_type: Mapped[str] = mapped_column(String(80), default="Reinforced Concrete")
    responsible_department: Mapped[str] = mapped_column(String(160), default="Transportation Authority")
    inspection_frequency_months: Mapped[int] = mapped_column(Integer, default=6)
    last_inspected_date: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    next_inspection_due: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    current_condition: Mapped[str] = mapped_column(String(40), default="Good")
    health_index: Mapped[int] = mapped_column(Integer, default=80)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    criticality_tier: Mapped[str] = mapped_column(String(50), default="Tier 2 - Major")
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relationships
    inspections: Mapped[List["Inspection"]] = relationship("Inspection", back_populates="asset", cascade="all, delete-orphan")
    images: Mapped[List["InspectionImage"]] = relationship("InspectionImage", back_populates="asset", cascade="all, delete-orphan")
    tasks: Mapped[List["MaintenanceTask"]] = relationship("MaintenanceTask", back_populates="asset", cascade="all, delete-orphan")


class Inspection(Base):
    __tablename__ = "inspections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("infrastructure_assets.id"), index=True, nullable=False)
    asset_name: Mapped[str] = mapped_column(String(180), nullable=False)
    inspector_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    inspector_name: Mapped[str] = mapped_column(String(120), nullable=False)
    inspection_date: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="Review-Required")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    weather_condition: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    overall_severity: Mapped[str] = mapped_column(String(80), default="Moderate Damage")
    maintenance_priority: Mapped[str] = mapped_column(String(60), default="Medium Priority")
    engineer_review_status: Mapped[str] = mapped_column(String(40), default="Pending Review")
    engineer_review_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    reviewed_at: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    gps_latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    gps_longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    due_date: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    assigned_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_demo_seed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relationships
    asset: Mapped["InfrastructureAsset"] = relationship("InfrastructureAsset", back_populates="inspections")
    images: Mapped[List["InspectionImage"]] = relationship("InspectionImage", back_populates="inspection", cascade="all, delete-orphan")


class InspectionImage(Base):
    __tablename__ = "inspection_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inspection_id: Mapped[Optional[int]] = mapped_column(ForeignKey("inspections.id"), index=True, nullable=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("infrastructure_assets.id"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), default="Structural Inspection Image")
    structural_component: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    processed_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    processed_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    width: Mapped[int] = mapped_column(Integer, default=1600)
    height: Mapped[int] = mapped_column(Integer, default=1200)
    blur_variance: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_blurry: Mapped[bool] = mapped_column(Boolean, default=False)
    average_luminance: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_low_light: Mapped[bool] = mapped_column(Boolean, default=False)
    quality_status: Mapped[str] = mapped_column(String(30), default="PASSED")
    quality_summary: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    uploaded_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    # Relationships
    inspection: Mapped[Optional["Inspection"]] = relationship("Inspection", back_populates="images")
    asset: Mapped["InfrastructureAsset"] = relationship("InfrastructureAsset", back_populates="images")
    findings: Mapped[List["DefectFinding"]] = relationship("DefectFinding", back_populates="image", cascade="all, delete-orphan")
    measurements: Mapped[List["DefectMeasurement"]] = relationship("DefectMeasurement", back_populates="image", cascade="all, delete-orphan")


class DefectFinding(Base):
    __tablename__ = "defect_findings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    image_id: Mapped[int] = mapped_column(ForeignKey("inspection_images.id"), index=True, nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    defect_type: Mapped[str] = mapped_column(String(80), default="Crack")
    crack_type: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    surface_damage_type: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.90)
    bbox_x: Mapped[float] = mapped_column(Float, default=0.0)
    bbox_y: Mapped[float] = mapped_column(Float, default=0.0)
    bbox_width: Mapped[float] = mapped_column(Float, default=0.0)
    bbox_height: Mapped[float] = mapped_column(Float, default=0.0)
    is_demo_seed: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    image: Mapped["InspectionImage"] = relationship("InspectionImage", back_populates="findings")


class DefectMeasurement(Base):
    __tablename__ = "defect_measurements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    finding_id: Mapped[Optional[int]] = mapped_column(ForeignKey("defect_findings.id"), nullable=True)
    image_id: Mapped[int] = mapped_column(ForeignKey("inspection_images.id"), index=True, nullable=False)
    crack_length_px: Mapped[float] = mapped_column(Float, default=0.0)
    crack_length_mm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    average_width_px: Mapped[float] = mapped_column(Float, default=0.0)
    average_width_mm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_width_px: Mapped[float] = mapped_column(Float, default=0.0)
    max_width_mm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    crack_area_px: Mapped[float] = mapped_column(Float, default=0.0)
    crack_density_pct: Mapped[float] = mapped_column(Float, default=0.0)
    orientation_deg: Mapped[float] = mapped_column(Float, default=0.0)
    branching_count: Mapped[int] = mapped_column(Integer, default=0)
    is_calibrated: Mapped[bool] = mapped_column(Boolean, default=False)
    calibration_scale_mm_per_px: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    uncertainty_estimate_pct: Mapped[float] = mapped_column(Float, default=12.0)

    # Relationships
    image: Mapped["InspectionImage"] = relationship("InspectionImage", back_populates="measurements")


class MaintenanceTask(Base):
    __tablename__ = "maintenance_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    asset_id: Mapped[int] = mapped_column(ForeignKey("infrastructure_assets.id"), index=True, nullable=False)
    inspection_id: Mapped[Optional[int]] = mapped_column(ForeignKey("inspections.id"), nullable=True)
    asset_name: Mapped[str] = mapped_column(String(180), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(60), default="High Priority")
    status: Mapped[str] = mapped_column(String(40), default="Scheduled")
    assigned_to_name: Mapped[str] = mapped_column(String(120), default="Carlos Rodriguez")
    assigned_to_role: Mapped[str] = mapped_column(String(120), default="Maintenance Engineer")
    target_deadline: Mapped[str] = mapped_column(String(30), nullable=False)
    recommended_action: Mapped[str] = mapped_column(String(200), default="Structural Epoxy Pressure Injection")
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=10000.0)
    actual_cost_usd: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    materials_used: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    equipment_used: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    repair_photo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    repair_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    engineer_sign_off: Mapped[bool] = mapped_column(Boolean, default=False)
    created_date: Mapped[str] = mapped_column(String(30), nullable=False)
    completed_date: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    # Relationships
    asset: Mapped["InfrastructureAsset"] = relationship("InfrastructureAsset", back_populates="tasks")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    timestamp: Mapped[str] = mapped_column(String(40), nullable=False)
    user_id: Mapped[str] = mapped_column(String(80), nullable=False)
    user_name: Mapped[str] = mapped_column(String(120), nullable=False)
    user_role: Mapped[str] = mapped_column(String(60), nullable=False)
    action: Mapped[str] = mapped_column(String(160), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(120), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)


class NotificationItem(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    timestamp: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(String(40), default="info")
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    link_tab: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)


class AIModelRecord(Base):
    __tablename__ = "ai_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    model_key: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    architecture: Mapped[str] = mapped_column(String(120), nullable=False)
    task: Mapped[str] = mapped_column(String(80), nullable=False)
    training_dataset: Mapped[str] = mapped_column(String(160), nullable=False)
    m_ap50: Mapped[float] = mapped_column(Float, default=0.0)
    dice_score: Mapped[float] = mapped_column(Float, default=0.0)
    f1_score: Mapped[float] = mapped_column(Float, default=0.0)
    inference_time_ms: Mapped[int] = mapped_column(Integer, default=50)
    status: Mapped[str] = mapped_column(String(40), default="Candidate")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_benchmark_reference: Mapped[bool] = mapped_column(Boolean, default=True)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    token: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ModelTrainingLog(Base):
    __tablename__ = "model_training_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    model_key: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    epoch: Mapped[int] = mapped_column(Integer, nullable=False)
    train_loss: Mapped[float] = mapped_column(Float, nullable=False)
    val_loss: Mapped[float] = mapped_column(Float, nullable=False)
    metric_score: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

