from sqlalchemy import Column, String, Float, Text, DateTime, Date, Integer, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID, ENUM
from datetime import datetime, date
import uuid
from database import Base

infrastructure_type_enum = ENUM(
    'Bridge',
    'Road',
    'Building',
    'Tunnel',
    'Retaining_Wall',
    name='infrastructure_type',
    create_type=False
)

user_role_enum = ENUM(
    'Civil_Engineer',
    'Infrastructure_Inspector',
    'Maintenance_Engineer',
    'Infrastructure_Manager',
    'Administrator',
    name='user_role',
    create_type=False
)

inspection_status_enum = ENUM(
    'Scheduled',
    'In_Progress',
    'Completed',
    name='inspection_status',
    create_type=False
)
defect_class_enum = ENUM(
    'D00_Longitudinal_Crack',
    'D10_Transverse_Crack',
    'D20_Alligator_Crack',
    'D40_Pothole',
    'General_Concrete_Crack',
    name='defect_class',
    create_type=False
)

severity_level_enum = ENUM(
    'Minor',
    'Moderate',
    'Severe',
    'Critical',
    name='severity_level',
    create_type=False
)

class InfrastructureAsset(Base):
    __tablename__ = "infrastructure_assets"

    asset_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_code = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    asset_type = Column(infrastructure_type_enum, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    address_text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=False)
    role = Column(user_role_enum, nullable=False)
    department = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    is_approved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Inspection(Base):
    __tablename__ = "inspections"

    inspection_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("infrastructure_assets.asset_id", ondelete="CASCADE"), nullable=False)
    inspector_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    scheduled_date = Column(Date, default=date.today, nullable=False)
    status = Column(inspection_status_enum, default='In_Progress')
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class InspectionImage(Base):
    __tablename__ = "inspection_images"

    image_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    inspection_id = Column(UUID(as_uuid=True), ForeignKey("inspections.inspection_id", ondelete="CASCADE"), nullable=False)
    image_path = Column(String(500), nullable=False)
    filename = Column(String(255), nullable=False)
    image_width = Column(Integer, nullable=False)
    image_height = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)



class DefectDetection(Base):
    __tablename__ = "defect_detections"

    detection_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    image_id = Column(UUID(as_uuid=True), ForeignKey("inspection_images.image_id", ondelete="CASCADE"), nullable=False)
    defect_type = Column(defect_class_enum, nullable=False)
    confidence_score = Column(Float, nullable=False)
    bbox_xmin = Column(Float, nullable=False)
    bbox_ymin = Column(Float, nullable=False)
    bbox_xmax = Column(Float, nullable=False)
    bbox_ymax = Column(Float, nullable=False)
    severity = Column(severity_level_enum, default='Minor')
    severity_score = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)