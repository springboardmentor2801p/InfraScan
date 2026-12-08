from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, Float, Boolean, UniqueConstraint
from sqlalchemy.sql import func
from database import Base


class Asset(Base):
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)
    location = Column(String(200), nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    # Nullable for legacy rows whose last update time is unknown.
    updated_at = Column(DateTime(timezone=True), nullable=True)


class UploadedImage(Base):
    __tablename__ = "uploaded_images"

    id = Column(Integer, primary_key=True, index=True)

    asset_id = Column(
        Integer,
        ForeignKey("assets.id"),
        nullable=False,
        index=True
    )
    parent_inspection_id = Column(Integer, ForeignKey("uploaded_images.id", ondelete="SET NULL"), nullable=True, index=True)

    image_id = Column(String(36), unique=True, nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    original_path = Column(String(500), nullable=False)
    processed_path = Column(String(500), nullable=False)

    original_format = Column(String(20), nullable=False)
    processed_format = Column(String(20), nullable=False, default="JPEG")

    processed_width = Column(Integer, nullable=False)
    processed_height = Column(Integer, nullable=False)

    uploaded_by_id = Column(Integer, nullable=True)

    # Keep inspection output with its uploaded image. Nullable so existing
    # rows remain valid and older file-backed analyses can still be read.
    analysis_json = Column(JSON, nullable=True)

    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )


class AssetAssignment(Base):
    __tablename__ = "asset_assignments"
    __table_args__ = (
        UniqueConstraint("asset_id", "inspector_user_id", name="uq_asset_assignment_inspector"),
    )

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True)
    inspector_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assigned_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class InspectionAssignment(Base):
    __tablename__ = "inspection_assignments"
    __table_args__ = (
        UniqueConstraint("inspection_id", name="uq_inspection_assignment_inspection"),
    )

    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("uploaded_images.id", ondelete="CASCADE"), nullable=False, index=True)
    inspector_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assigned_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class EngineeringReview(Base):
    __tablename__ = "engineering_reviews"

    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("uploaded_images.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    decision = Column(String(24), nullable=False)
    comments = Column(String(4000), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"
    __table_args__ = (
        UniqueConstraint("asset_id", "inspection_id", name="uq_maintenance_asset_inspection"),
    )

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False, index=True)
    inspection_id = Column(Integer, ForeignKey("uploaded_images.id"), nullable=True, index=True)
    assignee_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    follow_up_inspection_id = Column(Integer, ForeignKey("uploaded_images.id", ondelete="SET NULL"), nullable=True, index=True)
    priority = Column(String(32), nullable=False)
    priority_score = Column(Integer, nullable=True)
    priority_reasons = Column(JSON, nullable=True)
    provisional = Column(Boolean, nullable=False, default=True)
    recommendation = Column(String(500), nullable=False)
    status = Column(String(20), nullable=False, default="Pending", index=True)
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(String(2000), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
