import enum
from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Enum, Text, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geography
from app.core.db import Base

class Role(str, enum.Enum):
    civil_engineer = "civil_engineer"
    inspector = "inspector"
    maintenance_engineer = "maintenance_engineer"
    manager = "manager"
    admin = "admin"

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255))
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.inspector)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Asset(Base):
    __tablename__ = "assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    type: Mapped[str] = mapped_column(String(50))
    material: Mapped[str | None] = mapped_column(String(50))
    construction_year: Mapped[int | None] = mapped_column(Integer)
    department: Mapped[str | None] = mapped_column(String(255))
    inspection_frequency_days: Mapped[int | None] = mapped_column(Integer)
    importance: Mapped[int] = mapped_column(Integer, default=3)
    location = mapped_column(String(100), nullable=True)
    maintenance_history: Mapped[str | None] = mapped_column(Text)
    inspections = relationship("Inspection", back_populates="asset")

class Inspection(Base):
    __tablename__ = "inspections"
    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"))
    inspector_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    inspection_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    asset = relationship("Asset", back_populates="inspections")
    images = relationship("InspectionImage", back_populates="inspection")

class InspectionImage(Base):
    __tablename__ = "inspection_images"
    id: Mapped[int] = mapped_column(primary_key=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id"))
    storage_key: Mapped[str] = mapped_column(String(500))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    blur_score: Mapped[float] = mapped_column(Float)
    brightness: Mapped[float] = mapped_column(Float)
    px_per_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    gps = mapped_column(String(100), nullable=True)
    inspection = relationship("Inspection", back_populates="images")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(100))
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
class DamageDetection(Base):
    __tablename__ = "damage_detections"

    id: Mapped[int] = mapped_column(primary_key=True)

    inspection_image_id: Mapped[int] = mapped_column(
        ForeignKey("inspection_images.id"),
        index=True,
    )

    class_id: Mapped[int] = mapped_column(Integer)
    class_code: Mapped[str] = mapped_column(String(20))

    confidence: Mapped[float] = mapped_column(Float)

    x1: Mapped[float] = mapped_column(Float)
    y1: Mapped[float] = mapped_column(Float)
    x2: Mapped[float] = mapped_column(Float)
    y2: Mapped[float] = mapped_column(Float)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
    )

    image = relationship("InspectionImage")

