import csv
import hashlib
import io
import json
import math
import os
import sys
import time
import uuid
from collections import deque
from datetime import datetime
from functools import wraps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from flask_sqlalchemy import SQLAlchemy
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as ReportImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy import inspect as sa_inspect, or_, text
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

# --------------------------------------------------
# PROJECT MODULE IMPORTS
# --------------------------------------------------

from auth_utils import (
    ALL_ROLES,
    ALLOWED_ROLES,
    ASSET_CONDITIONS,
    ASSIGNMENT_STATUSES,
    INFRASTRUCTURE_TYPES,
    INSPECTION_STATUSES,
    MAINTENANCE_APPROVAL_STATUSES,
    MAINTENANCE_PRIORITIES,
    MAINTENANCE_STATUSES,
    ROLE_ADMIN,
    ROLE_CIVIL_ENGINEER,
    ROLE_INSPECTOR,
    ROLE_MAINTENANCE,
    ROLE_MANAGER,
    ROLE_PERMISSIONS,
    create_jwt_token,
    get_dashboard_endpoint,
    get_role_label,
    verify_jwt_token,
)
from geometry_extraction.crack_geometry import extract_crack_geometry
from infrastructure_mapping import (
    load_damage_locations,
    resolve_coordinates,
    save_damage_location,
)
from model_training.crack_type_classifier import classify_damage_regions
from model_training.damage_severity import assess_damage_severity
from model_training.explainable_ai import generate_explainability
from model_training.unet_segmenter import segment_cracks
from model_training.yolo_detector import detect_cracks
from preprocessing.preprocess import preprocess_image
from quality_assessment.image_quality import assess_image_quality


# --------------------------------------------------
# FLASK APPLICATION CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

app.config["SECRET_KEY"] = os.environ.get(
    "INFRASCAN_SECRET_KEY",
    "dev-only-change-this-secret",
)

INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
os.makedirs(INSTANCE_DIR, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "INFRASCAN_DATABASE_URI",
    "sqlite:///" + os.path.join(INSTANCE_DIR, "infrascan.db"),
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# --------------------------------------------------
# UPLOAD & STORAGE CONFIGURATION
# --------------------------------------------------

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
PROCESSED_FOLDER = os.path.join(BASE_DIR, "processed_images")
REPAIR_PHOTOS_FOLDER = os.path.join(BASE_DIR, "repair_photos")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)
os.makedirs(REPAIR_PHOTOS_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["REPAIR_PHOTOS_FOLDER"] = REPAIR_PHOTOS_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


# --------------------------------------------------
# RUNTIME API PERFORMANCE & SYSTEM HEALTH METRICS
# --------------------------------------------------

APP_START_TIME = time.time()
REQUEST_METRICS = deque(maxlen=500)
TOTAL_REQUEST_COUNT = 0
API_REQUEST_COUNT = 0
ERROR_REQUEST_COUNT = 0


@app.before_request
def _track_request_start():
    g._req_start = time.perf_counter()


@app.after_request
def _track_request_end(response):
    global TOTAL_REQUEST_COUNT, API_REQUEST_COUNT, ERROR_REQUEST_COUNT
    start = getattr(g, "_req_start", None)
    if start is not None:
        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
        TOTAL_REQUEST_COUNT += 1
        if request.path.startswith("/api/"):
            API_REQUEST_COUNT += 1
        if response.status_code >= 400:
            ERROR_REQUEST_COUNT += 1
        REQUEST_METRICS.append({
            "path": request.path,
            "method": request.method,
            "status": response.status_code,
            "duration_ms": duration_ms,
            "is_api": request.path.startswith("/api/"),
        })
    return response


# --------------------------------------------------
# DATABASE AND LOGIN CONFIGURATION
# --------------------------------------------------

db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"


# --------------------------------------------------
# DATABASE MODELS
# --------------------------------------------------

class User(UserMixin, db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(40), nullable=False, default=ROLE_INSPECTOR)
    full_name = db.Column(db.String(120), default="")
    email = db.Column(db.String(120), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login_at = db.Column(db.DateTime, nullable=True)

    @property
    def active(self):
        return bool(self.is_active)

    def get_id(self):
        return str(self.id)

    def display_name(self):
        return self.full_name.strip() if self.full_name and self.full_name.strip() else self.username


class InfrastructureAsset(db.Model):
    __tablename__ = "infrastructure_asset"

    id = db.Column(db.Integer, primary_key=True)
    asset_name = db.Column(db.String(120), nullable=False)
    asset_type = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    condition = db.Column(db.String(20), nullable=False, default="Good")
    description = db.Column(db.Text, default="")
    created_by = db.Column(db.String(80), nullable=False)
    construction_year = db.Column(db.Integer, nullable=True)
    material_type = db.Column(db.String(80), default="")
    department = db.Column(db.String(120), default="")
    inspection_frequency = db.Column(db.String(50), default="Quarterly")
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class InspectionAssignment(db.Model):
    __tablename__ = "inspection_assignment"

    id = db.Column(db.Integer, primary_key=True)
    asset_id = db.Column(db.Integer, db.ForeignKey("infrastructure_asset.id"), nullable=True)
    infrastructure_type = db.Column(db.String(50), default="Road")
    location_name = db.Column(db.String(200), default="")
    inspector_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    assigned_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    priority = db.Column(db.String(30), default="Medium")
    due_date = db.Column(db.DateTime, nullable=True)
    instructions = db.Column(db.Text, default="")
    status = db.Column(db.String(30), nullable=False, default="Assigned")
    completed_inspection_id = db.Column(db.Integer, db.ForeignKey("inspection_history.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    asset = db.relationship("InfrastructureAsset", foreign_keys=[asset_id], lazy="joined")
    inspector = db.relationship("User", foreign_keys=[inspector_id], lazy="joined")
    assigned_by = db.relationship("User", foreign_keys=[assigned_by_id], lazy="joined")


class InspectionHistory(db.Model):
    __tablename__ = "inspection_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    asset_id = db.Column(db.Integer, db.ForeignKey("infrastructure_asset.id"), nullable=True)
    assignment_id = db.Column(db.Integer, nullable=True)
    infrastructure_type = db.Column(db.String(50), default="Road")
    location_name = db.Column(db.String(200), default="")
    filename = db.Column(db.String(255), nullable=False)
    image_hash = db.Column(db.String(64), nullable=True)
    inspected_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    detection_count = db.Column(db.Integer, nullable=False, default=0)
    detections_json = db.Column(db.Text, default="[]")
    classifications_json = db.Column(db.Text, default="[]")
    severity = db.Column(db.String(50), default="Not Assessed")
    coverage_percent = db.Column(db.Float, nullable=True)
    geometry_json = db.Column(db.Text, default="{}")
    quality_json = db.Column(db.Text, default="{}")
    preprocessing_json = db.Column(db.Text, default="{}")
    segmentation_json = db.Column(db.Text, default="{}")
    explainability_json = db.Column(db.Text, default="{}")
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    coordinate_source = db.Column(db.String(50), nullable=True)
    analysis_status = db.Column(db.String(30), default="Completed")
    model_version = db.Column(
        db.String(100),
        default="v3.0 Multi-Model (YOLO11n + U-Net + ResNet18)",
    )

    # Workflow & role collaboration fields
    inspector_notes = db.Column(db.Text, default="")
    workflow_status = db.Column(db.String(40), nullable=False, default="Submitted")
    submitted_at = db.Column(db.DateTime, nullable=True)
    assigned_engineer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    engineer_comments = db.Column(db.Text, default="")
    structural_assessment = db.Column(db.Text, default="")
    repair_recommendation = db.Column(db.Text, default="")
    priority_level = db.Column(db.String(40), nullable=True)
    manager_review_notes = db.Column(db.Text, default="")

    inspector = db.relationship("User", foreign_keys=[user_id], lazy="joined")
    assigned_engineer = db.relationship("User", foreign_keys=[assigned_engineer_id], lazy="joined")
    reviewed_by = db.relationship("User", foreign_keys=[reviewed_by_id], lazy="joined")
    asset = db.relationship("InfrastructureAsset", foreign_keys=[asset_id], lazy="joined")

    __table_args__ = (
        db.Index("idx_inspection_user_date", "user_id", "inspected_at"),
        db.Index("idx_inspection_user_id", "user_id", "id"),
    )


class MaintenanceTask(db.Model):
    __tablename__ = "maintenance_task"

    id = db.Column(db.Integer, primary_key=True)
    inspection_id = db.Column(
        db.Integer,
        db.ForeignKey("inspection_history.id"),
        nullable=False,
        unique=True,
    )
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    asset_id = db.Column(db.Integer, db.ForeignKey("infrastructure_asset.id"), nullable=True)
    assigned_to_user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    assigned_by_user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    priority = db.Column(db.String(40), nullable=False)
    recommendation = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Pending")
    assigned_to = db.Column(db.String(100), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    repair_details = db.Column(db.Text, default="")
    materials_used = db.Column(db.Text, default="")
    equipment_used = db.Column(db.Text, default="")
    estimated_cost = db.Column(db.Float, nullable=True)
    actual_cost = db.Column(db.Float, nullable=True)
    scheduled_date = db.Column(db.DateTime, nullable=True)
    due_date = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    repair_photos_json = db.Column(db.Text, default="[]")

    # Manager approval & completion verification
    approval_status = db.Column(db.String(40), nullable=False, default="Pending Approval")
    approved_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    approved_at = db.Column(db.DateTime, nullable=True)
    manager_notes = db.Column(db.Text, default="")
    completion_verified = db.Column(db.Boolean, nullable=False, default=False)
    verified_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    verified_at = db.Column(db.DateTime, nullable=True)
    verification_notes = db.Column(db.Text, default="")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    inspection = db.relationship("InspectionHistory", foreign_keys=[inspection_id], lazy="joined")
    assignee = db.relationship("User", foreign_keys=[assigned_to_user_id], lazy="joined")
    assigner = db.relationship("User", foreign_keys=[assigned_by_user_id], lazy="joined")
    approver = db.relationship("User", foreign_keys=[approved_by_id], lazy="joined")
    verifier = db.relationship("User", foreign_keys=[verified_by_id], lazy="joined")
    asset = db.relationship("InfrastructureAsset", foreign_keys=[asset_id], lazy="joined")

    __table_args__ = (
        db.Index("idx_maintenance_user", "user_id"),
    )


class Notification(db.Model):
    __tablename__ = "notification"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.Index(
            "idx_notification_user_read_date",
            "user_id",
            "is_read",
            "created_at",
        ),
    )


class AuditLog(db.Model):
    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    username = db.Column(db.String(80), default="anonymous")
    user_role = db.Column(db.String(40), default="unknown")
    action = db.Column(db.String(80), nullable=False)
    resource_type = db.Column(db.String(60), default="")
    resource_id = db.Column(db.String(60), default="")
    details = db.Column(db.Text, default="")
    ip_address = db.Column(db.String(64), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class AIModelRecord(db.Model):
    __tablename__ = "ai_model_record"

    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.String(40), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    task_type = db.Column(db.String(60), nullable=False)
    architecture = db.Column(db.String(80), nullable=False)
    dataset = db.Column(db.String(80), nullable=False)
    metrics_json = db.Column(db.Text, default="{}")
    status = db.Column(db.String(20), nullable=False, default="Active")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class SystemConfig(db.Model):
    __tablename__ = "system_config"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), unique=True, nullable=False)
    value = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, default="")
    updated_by = db.Column(db.String(80), default="system")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# --------------------------------------------------
# DATABASE SCHEMA MIGRATION & SEEDING
# --------------------------------------------------

def _ensure_column(table_name, column_name, ddl_type):
    inspector = sa_inspect(db.engine)
    existing = {col["name"] for col in inspector.get_columns(table_name)}
    if column_name not in existing:
        preparer = db.engine.dialect.identifier_preparer
        quoted_table = preparer.quote(table_name)
        quoted_col = preparer.quote(column_name)
        effective_ddl = ddl_type
        if db.engine.dialect.name == "postgresql":
            effective_ddl = (
                effective_ddl
                .replace("DATETIME", "TIMESTAMP")
                .replace("BOOLEAN NOT NULL DEFAULT 1", "BOOLEAN NOT NULL DEFAULT true")
                .replace("BOOLEAN NOT NULL DEFAULT 0", "BOOLEAN NOT NULL DEFAULT false")
            )
        db.session.execute(
            text(f"ALTER TABLE {quoted_table} ADD COLUMN {quoted_col} {effective_ddl}")
        )


def migrate_existing_schema():
    """Safely add new columns to existing SQLite tables without losing data."""
    db.create_all()

    user_cols = [
        ("full_name", "VARCHAR(120) DEFAULT ''"),
        ("email", "VARCHAR(120)"),
        ("is_active", "BOOLEAN NOT NULL DEFAULT 1"),
        ("created_at", "DATETIME"),
        ("last_login_at", "DATETIME"),
    ]
    for col, ddl in user_cols:
        _ensure_column("user", col, ddl)

    asset_cols = [
        ("construction_year", "INTEGER"),
        ("material_type", "VARCHAR(80) DEFAULT ''"),
        ("department", "VARCHAR(120) DEFAULT ''"),
        ("inspection_frequency", "VARCHAR(50) DEFAULT 'Quarterly'"),
        ("latitude", "FLOAT"),
        ("longitude", "FLOAT"),
        ("created_at", "DATETIME"),
    ]
    for col, ddl in asset_cols:
        _ensure_column("infrastructure_asset", col, ddl)

    inspection_cols = [
        ("asset_id", "INTEGER"),
        ("assignment_id", "INTEGER"),
        ("infrastructure_type", "VARCHAR(50) DEFAULT 'Road'"),
        ("location_name", "VARCHAR(200) DEFAULT ''"),
        ("image_hash", "VARCHAR(64)"),
        ("quality_json", "TEXT DEFAULT '{}'"),
        ("preprocessing_json", "TEXT DEFAULT '{}'"),
        ("segmentation_json", "TEXT DEFAULT '{}'"),
        ("explainability_json", "TEXT DEFAULT '{}'"),
        ("model_version", "VARCHAR(100) DEFAULT 'v3.0 Multi-Model (YOLO11n + U-Net + ResNet18)'"),
        ("inspector_notes", "TEXT DEFAULT ''"),
        ("workflow_status", "VARCHAR(40) NOT NULL DEFAULT 'Submitted'"),
        ("submitted_at", "DATETIME"),
        ("assigned_engineer_id", "INTEGER"),
        ("reviewed_by_id", "INTEGER"),
        ("reviewed_at", "DATETIME"),
        ("engineer_comments", "TEXT DEFAULT ''"),
        ("structural_assessment", "TEXT DEFAULT ''"),
        ("repair_recommendation", "TEXT DEFAULT ''"),
        ("priority_level", "VARCHAR(40)"),
        ("manager_review_notes", "TEXT DEFAULT ''"),
    ]
    for col, ddl in inspection_cols:
        _ensure_column("inspection_history", col, ddl)

    task_cols = [
        ("asset_id", "INTEGER"),
        ("assigned_to_user_id", "INTEGER"),
        ("assigned_by_user_id", "INTEGER"),
        ("repair_details", "TEXT DEFAULT ''"),
        ("materials_used", "TEXT DEFAULT ''"),
        ("equipment_used", "TEXT DEFAULT ''"),
        ("estimated_cost", "FLOAT"),
        ("actual_cost", "FLOAT"),
        ("scheduled_date", "DATETIME"),
        ("due_date", "DATETIME"),
        ("completed_at", "DATETIME"),
        ("repair_photos_json", "TEXT DEFAULT '[]'"),
        ("approval_status", "VARCHAR(40) NOT NULL DEFAULT 'Approved'"),
        ("approved_by_id", "INTEGER"),
        ("approved_at", "DATETIME"),
        ("manager_notes", "TEXT DEFAULT ''"),
        ("completion_verified", "BOOLEAN NOT NULL DEFAULT 0"),
        ("verified_by_id", "INTEGER"),
        ("verified_at", "DATETIME"),
        ("verification_notes", "TEXT DEFAULT ''"),
    ]
    for col, ddl in task_cols:
        _ensure_column("maintenance_task", col, ddl)

    db.session.commit()

    # Normalize any legacy 'user' role rows to infrastructure_inspector
    legacy_users = User.query.filter(User.role == "user").all()
    if legacy_users:
        for u in legacy_users:
            u.role = ROLE_INSPECTOR
        db.session.commit()

    # Backfill workflow_status on inspections that already have maintenance tasks
    tasks = MaintenanceTask.query.all()
    changed = False
    for task in tasks:
        insp = db.session.get(InspectionHistory, task.inspection_id)
        if insp and insp.workflow_status in ("Submitted", "Draft", None, ""):
            insp.workflow_status = "Completed" if task.status == "Completed" else "Maintenance Assigned"
            changed = True
    if changed:
        db.session.commit()

    # Seed AIModelRecord entries from project evaluation reports if empty
    if AIModelRecord.query.count() == 0:
        seed_models = [
            AIModelRecord(
                version="v1.0",
                name="ResNet18 Crack Type Classifier",
                task_type="Damage Classification",
                architecture="ResNet18",
                dataset="RDD2022 (8,724 test crops)",
                metrics_json=json.dumps({
                    "accuracy": "83.16%",
                    "macro_precision": "81.73%",
                    "macro_recall": "84.41%",
                    "macro_f1": "82.53%",
                }),
                status="Active",
                notes="Classifies Longitudinal Crack, Transverse Crack, Alligator Crack, and Pothole.",
            ),
            AIModelRecord(
                version="v1.1",
                name="YOLO11n Crack & Damage Detector",
                task_type="Object Detection",
                architecture="YOLO11n",
                dataset="RDD2022 (273 test images)",
                metrics_json=json.dumps({
                    "precision": "30.56%",
                    "recall": "27.68%",
                    "mAP50": "20.97%",
                    "mAP50_95": "8.66%",
                }),
                status="Active",
                notes="Selected best-performing detector in Milestone 3 Task 2 comparison.",
            ),
            AIModelRecord(
                version="v2.0",
                name="U-Net Crack Segmentation",
                task_type="Semantic Segmentation",
                architecture="U-Net (16 base channels)",
                dataset="Crack500 (1,124 test images)",
                metrics_json=json.dumps({
                    "micro_dice": "68.50%",
                    "micro_iou": "52.09%",
                    "pixel_accuracy": "95.79%",
                    "pixel_recall": "81.83%",
                }),
                status="Active",
                notes="Generates binary crack masks for geometry extraction and severity estimation.",
            ),
            AIModelRecord(
                version="v1.2-exp",
                name="YOLO11s Road Damage Detector",
                task_type="Object Detection",
                architecture="YOLO11s",
                dataset="RDD2022_YOLO_small",
                metrics_json=json.dumps({
                    "precision": "20.20%",
                    "recall": "19.68%",
                    "mAP50": "12.62%",
                }),
                status="Archived",
                notes="Evaluated in Milestone 3 comparison; outperformed by YOLO11n.",
            ),
            AIModelRecord(
                version="v1.3-exp",
                name="RT-DETR-L Transformer Detector",
                task_type="Object Detection",
                architecture="RT-DETR-L",
                dataset="RDD2022_YOLO_small",
                metrics_json=json.dumps({
                    "precision": "1.03%",
                    "recall": "4.64%",
                    "mAP50": "0.47%",
                }),
                status="Archived",
                notes="Transformer candidate evaluated for 3 CPU epochs; requires further training.",
            ),
        ]
        db.session.add_all(seed_models)
        db.session.commit()

    # Seed SystemConfig defaults if missing
    default_configs = [
        ("allow_self_registration", "true", "Allow public registration of Inspector accounts (true/false)"),
        ("yolo_confidence_threshold", "0.25", "Confidence threshold for YOLO11n crack detection (0.05 to 0.95)"),
        ("high_severity_auto_alert", "true", "Automatically notify Civil Engineers and Managers on High/Critical severity"),
        ("max_upload_mb", "5", "Maximum image upload size in megabytes"),
        ("jwt_expiry_hours", "24", "JWT API token expiration duration in hours"),
        ("default_inspection_frequency", "Quarterly", "Default inspection schedule frequency for new assets"),
    ]
    for key, val, desc in default_configs:
        if not SystemConfig.query.filter_by(key=key).first():
            db.session.add(SystemConfig(key=key, value=val, description=desc, updated_by="system"))
    db.session.commit()


# --------------------------------------------------
# HELPER FUNCTIONS (CONFIG, HEALTH, NOTIFICATIONS, AUDIT, ACCESS)
# --------------------------------------------------

def get_config_value(key, default=""):
    row = SystemConfig.query.filter_by(key=key).first()
    return row.value if row else default


def get_system_health_metrics():
    """Collect real-time system health, database latency, and API performance metrics."""
    db_ok = True
    db_latency_ms = 0.0
    t0 = time.perf_counter()
    try:
        db.session.execute(text("SELECT 1"))
        db_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    except Exception:
        db_ok = False

    durations = sorted(m["duration_ms"] for m in REQUEST_METRICS)
    avg_ms = round(sum(durations) / len(durations), 2) if durations else 0.0
    p95_idx = int(0.95 * (len(durations) - 1)) if durations else 0
    p95_ms = durations[p95_idx] if durations else 0.0
    error_rate = round((ERROR_REQUEST_COUNT / TOTAL_REQUEST_COUNT) * 100.0, 2) if TOTAL_REQUEST_COUNT else 0.0
    uptime_seconds = int(time.time() - APP_START_TIME)

    upload_files = len(os.listdir(UPLOAD_FOLDER)) if os.path.isdir(UPLOAD_FOLDER) else 0
    processed_files = len(os.listdir(PROCESSED_FOLDER)) if os.path.isdir(PROCESSED_FOLDER) else 0
    repair_files = len(os.listdir(REPAIR_PHOTOS_FOLDER)) if os.path.isdir(REPAIR_PHOTOS_FOLDER) else 0

    return {
        "status": "Healthy" if db_ok else "Degraded",
        "database_connected": db_ok,
        "db_latency_ms": db_latency_ms,
        "uptime_seconds": uptime_seconds,
        "total_requests": TOTAL_REQUEST_COUNT,
        "api_requests": API_REQUEST_COUNT,
        "error_requests": ERROR_REQUEST_COUNT,
        "error_rate_percent": error_rate,
        "avg_response_ms": avg_ms,
        "p95_response_ms": p95_ms,
        "stored_uploads": upload_files,
        "stored_processed": processed_files,
        "stored_repair_photos": repair_files,
    }


def log_audit(action, resource_type="", resource_id="", details="", user=None):
    """Record an audit log entry safely."""
    try:
        actor = user
        if actor is None and current_user and getattr(current_user, "is_authenticated", False):
            actor = current_user
        entry = AuditLog(
            user_id=actor.id if actor else None,
            username=actor.username if actor else "anonymous",
            user_role=actor.role if actor else "anonymous",
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else "",
            details=details,
            ip_address=request.remote_addr or "" if request else "",
        )
        db.session.add(entry)
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        print("Audit log failed:", str(exc), flush=True)


def create_notification(user_id, title, message, category):
    try:
        notification = Notification(
            user_id=user_id,
            title=title,
            message=message,
            category=category,
        )
        db.session.add(notification)
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        print("Notification creation failed:", str(exc), flush=True)


def notify_users_by_role(roles, title, message, category, exclude_user_id=None):
    """Send a notification to all active users holding any of the given roles."""
    try:
        recipients = User.query.filter(
            User.role.in_(list(roles)),
            User.is_active.is_(True),
        ).all()
        for recipient in recipients:
            if exclude_user_id is not None and recipient.id == exclude_user_id:
                continue
            db.session.add(
                Notification(
                    user_id=recipient.id,
                    title=title,
                    message=message,
                    category=category,
                )
            )
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        print("Role notification failed:", str(exc), flush=True)


def calculate_maintenance_priority(inspection):
    """Return an initial rule-based maintenance priority and recommendation."""
    coverage = inspection.coverage_percent or 0
    damage_count = inspection.detection_count or 0
    severity = (inspection.severity or "").strip().lower()
    infra_type = (inspection.infrastructure_type or "infrastructure").lower()

    if severity in {"high", "critical"} or coverage > 5:
        return (
            "Critical",
            f"Arrange an urgent field inspection and have the affected {infra_type} "
            "section assessed for immediate repair needs.",
        )

    if severity == "moderate" or coverage >= 1:
        return (
            "High",
            f"Schedule a field inspection and plan maintenance for the affected {infra_type} section.",
        )

    if damage_count > 0:
        return (
            "Medium",
            "Plan preventive maintenance and monitor the affected area during the next inspection.",
        )

    return (
        "Low",
        "No damage was detected in this inspection. Continue routine monitoring and periodic inspections.",
    )


def can_access_inspection(user, inspection):
    """Check whether `user` is authorized to view `inspection`."""
    if not user or not user.is_authenticated or inspection is None:
        return False
    role = user.role
    if role in (ROLE_ADMIN, ROLE_MANAGER):
        return True
    if role == ROLE_INSPECTOR:
        return inspection.user_id == user.id
    if role == ROLE_CIVIL_ENGINEER:
        return (
            inspection.workflow_status != "Draft"
            or inspection.user_id == user.id
            or inspection.assigned_engineer_id == user.id
        )
    if role == ROLE_MAINTENANCE:
        if inspection.workflow_status in ("Validated", "Maintenance Assigned", "Completed"):
            return True
        linked_task = MaintenanceTask.query.filter_by(inspection_id=inspection.id).first()
        return linked_task is not None
    return False


def get_accessible_inspections_query(user):
    """Return a SQLAlchemy query for InspectionHistory scoped by the user's role."""
    role = user.role
    if role in (ROLE_ADMIN, ROLE_MANAGER):
        return InspectionHistory.query
    if role == ROLE_INSPECTOR:
        return InspectionHistory.query.filter(InspectionHistory.user_id == user.id)
    if role == ROLE_CIVIL_ENGINEER:
        return InspectionHistory.query.filter(
            or_(
                InspectionHistory.workflow_status != "Draft",
                InspectionHistory.user_id == user.id,
                InspectionHistory.assigned_engineer_id == user.id,
            )
        )
    if role == ROLE_MAINTENANCE:
        task_inspection_ids = [
            row[0] for row in db.session.query(MaintenanceTask.inspection_id).all()
        ]
        return InspectionHistory.query.filter(
            or_(
                InspectionHistory.workflow_status.in_(
                    ["Validated", "Maintenance Assigned", "Completed"]
                ),
                InspectionHistory.id.in_(task_inspection_ids) if task_inspection_ids else False,
            )
        )
    return InspectionHistory.query.filter(InspectionHistory.id == -1)


def get_accessible_tasks_query(user):
    """Return MaintenanceTask query scoped to the user's role."""
    if user.role in (ROLE_ADMIN, ROLE_MANAGER, ROLE_CIVIL_ENGINEER):
        return MaintenanceTask.query
    if user.role == ROLE_MAINTENANCE:
        return MaintenanceTask.query.filter(
            or_(
                MaintenanceTask.assigned_to_user_id == user.id,
                MaintenanceTask.assigned_to_user_id.is_(None),
                MaintenanceTask.assigned_to == user.username,
                MaintenanceTask.user_id == user.id,
            )
        )
    return MaintenanceTask.query.filter(MaintenanceTask.id == -1)


def safe_json_load(raw_value, default):
    try:
        if raw_value is None:
            return default
        parsed = json.loads(raw_value)
        return parsed if parsed is not None else default
    except (ValueError, TypeError):
        return default


# --------------------------------------------------
# LOGIN MANAGER & AUTHORIZATION DECORATORS
# --------------------------------------------------

@login_manager.user_loader
def load_user(user_id):
    user = db.session.get(User, int(user_id))
    if user and not user.is_active:
        return None
    return user


@login_manager.request_loader
def load_user_from_request(req):
    auth_header = req.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        payload = verify_jwt_token(token, app.config["SECRET_KEY"])
        if payload and payload.get("sub"):
            try:
                user = db.session.get(User, int(payload["sub"]))
                if user and user.is_active:
                    return user
            except (TypeError, ValueError):
                return None
    return None


@login_manager.unauthorized_handler
def unauthorized():
    if request.path.startswith("/api/") or request.is_json:
        return jsonify({"status": "error", "message": "Authentication required."}), 401
    flash("Please sign in to access this page.")
    return redirect(url_for("login"))


def _forbidden_response(allowed_roles):
    if request.path.startswith("/api/") or request.is_json:
        return jsonify({
            "status": "error",
            "message": "Forbidden: you do not have permission to perform this action.",
        }), 403
    return render_template(
        "403.html",
        required_roles=[get_role_label(r) for r in allowed_roles],
        dashboard_url=url_for(get_dashboard_endpoint(current_user.role)),
    ), 403


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_active:
            logout_user()
            return redirect(url_for("login"))
        if current_user.role != ROLE_ADMIN:
            log_audit(
                "unauthorized_access",
                resource_type="route",
                resource_id=request.path,
                details="Admin access required.",
            )
            return _forbidden_response([ROLE_ADMIN])
        return view(*args, **kwargs)

    return wrapped


def roles_required(*allowed_roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not current_user.is_active:
                logout_user()
                return redirect(url_for("login"))
            if current_user.role == ROLE_ADMIN:
                return view(*args, **kwargs)
            if current_user.role not in allowed_roles:
                log_audit(
                    "unauthorized_access",
                    resource_type="route",
                    resource_id=request.path,
                    details=f"Role {current_user.role} attempted to access {request.path}.",
                )
                return _forbidden_response(allowed_roles)
            return view(*args, **kwargs)

        return wrapped

    return decorator


# --------------------------------------------------
# CONTEXT PROCESSOR FOR ROLE-AWARE NAVIGATION
# --------------------------------------------------

@app.context_processor
def inject_role_navigation():
    if not current_user or not getattr(current_user, "is_authenticated", False):
        return {
            "get_role_label": get_role_label,
            "role_dashboard_url": url_for("login"),
            "nav_items": [],
            "unread_notifications_count": 0,
            "all_roles": ALL_ROLES,
            "role_permissions": ROLE_PERMISSIONS,
            "infrastructure_types": INFRASTRUCTURE_TYPES,
            "asset_conditions": ASSET_CONDITIONS,
            "safe_json_load": safe_json_load,
        }

    role = current_user.role
    dashboard_url = url_for(get_dashboard_endpoint(role))

    nav_items = [
        {
            "label": "Dashboard",
            "endpoint": get_dashboard_endpoint(role),
            "url": dashboard_url,
            "icon": "dashboard",
        }
    ]

    if role in (ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_ADMIN):
        nav_items.append({
            "label": "Upload & AI Scan",
            "endpoint": "upload_image",
            "url": url_for("upload_image"),
            "icon": "upload",
        })

    if role in (ROLE_INSPECTOR, ROLE_MANAGER, ROLE_ADMIN):
        nav_items.append({
            "label": "Inspection Tasks",
            "endpoint": "inspection_assignments",
            "url": url_for("inspection_assignments"),
            "icon": "tasks",
        })

    nav_items.append({
        "label": "Infrastructure Assets",
        "endpoint": "assets",
        "url": url_for("assets"),
        "icon": "assets",
    })

    if role in (ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN):
        nav_items.append({
            "label": "Inspection History",
            "endpoint": "inspection_history",
            "url": url_for("inspection_history"),
            "icon": "history",
        })
        nav_items.append({
            "label": "Inspection Dashboard",
            "endpoint": "inspection_dashboard",
            "url": url_for("inspection_dashboard"),
            "icon": "chart",
        })

    if role in (ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN):
        nav_items.append({
            "label": "Damage Analytics",
            "endpoint": "damage_analytics",
            "url": url_for("damage_analytics"),
            "icon": "analytics",
        })
        nav_items.append({
            "label": "Compare Inspections",
            "endpoint": "inspection_comparison",
            "url": url_for("inspection_comparison"),
            "icon": "compare",
        })

    if role in (ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN):
        nav_items.append({
            "label": "Maintenance Dashboard",
            "endpoint": "maintenance_dashboard",
            "url": url_for("maintenance_dashboard"),
            "icon": "maintenance",
        })
        nav_items.append({
            "label": "Work Orders & Repairs",
            "endpoint": "maintenance_prioritization",
            "url": url_for("maintenance_prioritization"),
            "icon": "tasks",
        })

    if role in (ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_MAINTENANCE, ROLE_ADMIN):
        nav_items.append({
            "label": "Infrastructure Damage Map",
            "endpoint": "infrastructure_damage_map",
            "url": url_for("infrastructure_damage_map"),
            "icon": "map",
        })

    nav_items.append({
        "label": "Notifications",
        "endpoint": "notifications",
        "url": url_for("notifications"),
        "icon": "notifications",
    })

    if role == ROLE_ADMIN:
        nav_items.append({
            "label": "Users & Permissions",
            "endpoint": "admin",
            "url": url_for("admin"),
            "icon": "users",
        })
        nav_items.append({
            "label": "System, Models & Config",
            "endpoint": "admin_system",
            "url": url_for("admin_system"),
            "icon": "system",
        })

    nav_items.append({
        "label": "My Profile",
        "endpoint": "profile",
        "url": url_for("profile"),
        "icon": "profile",
    })

    unread_count = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False,
    ).count()

    return {
        "get_role_label": get_role_label,
        "role_dashboard_url": dashboard_url,
        "nav_items": nav_items,
        "unread_notifications_count": unread_count,
        "all_roles": ALL_ROLES,
        "role_permissions": ROLE_PERMISSIONS,
        "infrastructure_types": INFRASTRUCTURE_TYPES,
        "asset_conditions": ASSET_CONDITIONS,
        "safe_json_load": safe_json_load,
    }


# --------------------------------------------------
# CALIBRATION VALIDATION
# --------------------------------------------------

def read_calibration_values():
    reference_mm_text = request.form.get("reference_mm", "").strip()
    reference_pixels_text = request.form.get("reference_pixels", "").strip()

    if bool(reference_mm_text) != bool(reference_pixels_text):
        raise ValueError("Enter both calibration values, or leave both fields empty.")

    if not reference_mm_text:
        return None, None

    try:
        reference_mm = float(reference_mm_text)
        reference_pixels = float(reference_pixels_text)
    except (TypeError, ValueError):
        raise ValueError("Calibration values must be valid numbers.")

    if (
        not math.isfinite(reference_mm)
        or not math.isfinite(reference_pixels)
        or reference_mm <= 0
        or reference_pixels <= 0
    ):
        raise ValueError("Calibration values must be positive finite numbers.")

    return reference_mm, reference_pixels


# --------------------------------------------------
# HEALTH & HOME
# --------------------------------------------------

@app.route("/health")
def health_check():
    return jsonify({"status": "healthy", "service": "InfraScan"}), 200


@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for(get_dashboard_endpoint(current_user.role)))
    return redirect(url_for("login"))


# --------------------------------------------------
# AUTHENTICATION: REGISTER, LOGIN, LOGOUT, PROFILE, JWT API
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if get_config_value("allow_self_registration", "true").lower() != "true":
        flash("Public self-registration is disabled by the Administrator.")
        return redirect(url_for("login"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip() or None

        if len(username) < 3 or len(password) < 8:
            flash("Username must have 3+ characters and password 8+.")
            return render_template("register.html")

        if User.query.filter_by(username=username).first():
            flash("Username already exists.")
            return render_template("register.html")

        user = User(
            username=username,
            password_hash=generate_password_hash(password),
            role=ROLE_INSPECTOR,
            full_name=full_name,
            email=email,
            is_active=True,
        )
        db.session.add(user)
        db.session.commit()

        log_audit("user_registered", "user", user.id, f"Registered as {user.role}.", user=user)
        flash("Registration successful. Please log in.")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(get_dashboard_endpoint(current_user.role)))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and not user.is_active:
            log_audit("login_blocked_inactive", "user", user.id, "Deactivated account attempted login.", user=user)
            flash("This account has been deactivated. Contact an administrator.")
            return render_template("login.html"), 403

        if user and check_password_hash(user.password_hash, password):
            if user.role not in ALLOWED_ROLES:
                user.role = ROLE_INSPECTOR
            user.last_login_at = datetime.utcnow()
            db.session.commit()

            login_user(user)
            log_audit("login_success", "user", user.id, f"Logged in with role {user.role}.", user=user)
            return redirect(url_for(get_dashboard_endpoint(user.role)))

        log_audit("login_failed", "user", "", f"Failed login attempt for username '{username}'.")
        flash("Invalid username or password.")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    log_audit("logout", "user", current_user.id, "User logged out.")
    logout_user()
    flash("You have logged out.")
    return redirect(url_for("login"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        action = request.form.get("action", "profile")

        if action == "profile":
            current_user.full_name = request.form.get("full_name", "").strip()
            email_val = request.form.get("email", "").strip()
            current_user.email = email_val or None
            db.session.commit()
            log_audit("profile_updated", "user", current_user.id, "Updated profile details.")
            flash("Profile updated successfully.")

        elif action == "password":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")

            if not check_password_hash(current_user.password_hash, current_pw):
                flash("Current password is incorrect.")
            elif len(new_pw) < 8:
                flash("New password must be at least 8 characters.")
            elif new_pw != confirm_pw:
                flash("New passwords do not match.")
            else:
                current_user.password_hash = generate_password_hash(new_pw)
                db.session.commit()
                log_audit("password_changed", "user", current_user.id, "Password updated.")
                flash("Password changed successfully.")

        return redirect(url_for("profile"))

    return render_template("profile.html")


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    user = User.query.filter_by(username=username).first()
    if user and not user.is_active:
        return jsonify({"status": "error", "message": "Account is deactivated."}), 403

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"status": "error", "message": "Invalid credentials."}), 401

    try:
        hours = int(get_config_value("jwt_expiry_hours", "24"))
    except ValueError:
        hours = 24
    token = create_jwt_token(
        user_id=user.id,
        username=user.username,
        role=user.role,
        secret_key=app.config["SECRET_KEY"],
        expires_in=max(1, hours) * 3600,
    )
    log_audit("api_jwt_login", "user", user.id, "Issued JWT token.", user=user)
    return jsonify({
        "status": "success",
        "token": token,
        "token_type": "Bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.display_name(),
            "role": user.role,
            "role_label": get_role_label(user.role),
            "permissions": ROLE_PERMISSIONS.get(user.role, []),
            "dashboard_url": url_for(get_dashboard_endpoint(user.role)),
        },
    }), 200


@app.route("/api/auth/me", methods=["GET"])
@login_required
def api_me():
    return jsonify({
        "status": "success",
        "user": {
            "id": current_user.id,
            "username": current_user.username,
            "full_name": current_user.display_name(),
            "email": current_user.email,
            "role": current_user.role,
            "role_label": get_role_label(current_user.role),
            "permissions": ROLE_PERMISSIONS.get(current_user.role, []),
            "is_active": bool(current_user.is_active),
        },
    }), 200


# --------------------------------------------------
# ROLE-BASED DASHBOARDS
# --------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role not in ALLOWED_ROLES:
        current_user.role = ROLE_INSPECTOR
        db.session.commit()
    return redirect(url_for(get_dashboard_endpoint(current_user.role)))


@app.route("/inspector/dashboard")
@roles_required(ROLE_INSPECTOR)
def inspector_dashboard():
    my_inspections = (
        InspectionHistory.query.filter_by(user_id=current_user.id)
        .order_by(InspectionHistory.inspected_at.desc(), InspectionHistory.id.desc())
        .all()
    )
    my_assignments = (
        InspectionAssignment.query.filter(
            InspectionAssignment.inspector_id == current_user.id,
            InspectionAssignment.status.in_(["Assigned", "In Progress"]),
        )
        .order_by(InspectionAssignment.due_date.asc(), InspectionAssignment.id.desc())
        .all()
    )
    total_inspections = len(my_inspections)
    draft_count = sum(1 for i in my_inspections if i.workflow_status == "Draft")
    submitted_count = sum(1 for i in my_inspections if i.workflow_status in ("Submitted", "Under Review"))
    validated_count = sum(1 for i in my_inspections if i.workflow_status in ("Validated", "Maintenance Assigned", "Completed"))
    total_assets = InfrastructureAsset.query.count()

    return render_template(
        "dashboard.html",
        dashboard_role=ROLE_INSPECTOR,
        page_title="Inspector Dashboard",
        crumb_label="Inspector Workspace",
        hero_kicker="Field Inspection, Asset Registration & AI Assessment",
        hero_title="Register assets, manage assigned inspections, and run AI damage scans.",
        hero_subtitle="Register infrastructure assets, upload field images, verify image quality, record GPS coordinates, review AI results, and submit inspection reports.",
        primary_cta={"label": "＋ Capture / Upload Image", "url": url_for("upload_image")},
        secondary_cta={"label": "Register Infrastructure Asset →", "url": url_for("add_asset")},
        kpi_cards=[
            {"label": "Assigned Inspections", "value": len(my_assignments), "foot": "Active inspection tasks assigned to you", "badge": "Task queue", "icon": "blue"},
            {"label": "My Submitted Reports", "value": total_inspections, "foot": f"{submitted_count} pending review · {draft_count} draft(s)", "badge": "AI assessed", "icon": "teal"},
            {"label": "Validated & Assets", "value": validated_count, "foot": f"{total_assets} registered infrastructure assets", "badge": "Approved", "icon": "purple"},
        ],
        recent_inspections=my_inspections[:6],
        my_assignments=my_assignments[:6],
    )


@app.route("/engineer/dashboard")
@roles_required(ROLE_CIVIL_ENGINEER)
def engineer_dashboard():
    accessible = (
        get_accessible_inspections_query(current_user)
        .order_by(InspectionHistory.inspected_at.desc(), InspectionHistory.id.desc())
        .all()
    )
    pending_review = [
        i for i in accessible if i.workflow_status in ("Submitted", "Under Review")
    ]
    assigned_to_me = [
        i for i in pending_review if i.assigned_engineer_id == current_user.id
    ]
    validated_count = sum(1 for i in accessible if i.workflow_status in ("Validated", "Maintenance Assigned", "Completed"))
    rejected_count = sum(1 for i in accessible if i.workflow_status == "Rejected")
    high_count = sum(1 for i in accessible if (i.severity or "").strip().lower() in ("high", "critical"))

    return render_template(
        "dashboard.html",
        dashboard_role=ROLE_CIVIL_ENGINEER,
        page_title="Civil Engineer Dashboard",
        crumb_label="Civil Engineering Review",
        hero_kicker="AI Damage Analysis & Technical Validation",
        hero_title="Analyze crack geometry, validate assessments, and issue repair guidance.",
        hero_subtitle="Review YOLO11n crack detections, U-Net segmentation masks, geometry measurements, and Explainable AI heatmaps to validate findings and generate engineering reports.",
        primary_cta={"label": "Review Pending Reports", "url": url_for("inspection_history", status="Submitted")},
        secondary_cta={"label": "Open Damage Analytics →", "url": url_for("damage_analytics")},
        kpi_cards=[
            {"label": "Awaiting Engineering Review", "value": len(pending_review), "foot": f"{len(assigned_to_me)} directly assigned to you", "badge": "Review queue", "icon": "blue"},
            {"label": "Validated Assessments", "value": validated_count, "foot": f"{rejected_count} rejected / returned", "badge": "Validated", "icon": "teal"},
            {"label": "High / Critical Findings", "value": high_count, "foot": f"Across {len(accessible)} engineering records", "badge": "Priority watch", "icon": "purple"},
        ],
        review_queue=pending_review[:8],
        recent_inspections=accessible[:8],
    )


@app.route("/manager/dashboard")
@roles_required(ROLE_MANAGER)
def manager_dashboard():
    all_assets = InfrastructureAsset.query.all()
    all_inspections = (
        InspectionHistory.query
        .order_by(InspectionHistory.inspected_at.desc(), InspectionHistory.id.desc())
        .all()
    )
    all_tasks = MaintenanceTask.query.order_by(MaintenanceTask.created_at.desc()).all()
    active_assignments = InspectionAssignment.query.filter(
        InspectionAssignment.status.in_(["Assigned", "In Progress"])
    ).count()

    damaged_assets = sum(1 for a in all_assets if a.condition in ("Poor", "Critical"))
    pending_approvals = [t for t in all_tasks if t.approval_status == "Pending Approval"]
    completed_tasks = sum(1 for t in all_tasks if t.status == "Completed")
    completion_pct = round((completed_tasks / len(all_tasks)) * 100, 1) if all_tasks else 0

    inspectors = User.query.filter_by(role=ROLE_INSPECTOR, is_active=True).all()
    maint_engineers = User.query.filter_by(role=ROLE_MAINTENANCE, is_active=True).all()
    team_summary = []
    for member in inspectors:
        assigned_cnt = InspectionAssignment.query.filter_by(inspector_id=member.id).count()
        completed_cnt = InspectionHistory.query.filter_by(user_id=member.id).count()
        team_summary.append({
            "name": member.display_name(),
            "role": "Inspector",
            "detail": f"{completed_cnt} inspections · {assigned_cnt} task assignments",
        })
    for member in maint_engineers:
        task_cnt = MaintenanceTask.query.filter_by(assigned_to_user_id=member.id).count()
        done_cnt = MaintenanceTask.query.filter_by(assigned_to_user_id=member.id, status="Completed").count()
        team_summary.append({
            "name": member.display_name(),
            "role": "Maintenance",
            "detail": f"{done_cnt} / {task_cnt} work orders completed",
        })

    workflow_summary = {
        "Submitted / Review": sum(1 for i in all_inspections if i.workflow_status in ("Submitted", "Under Review")),
        "Validated by Engineer": sum(1 for i in all_inspections if i.workflow_status == "Validated"),
        "Maintenance Assigned": sum(1 for i in all_inspections if i.workflow_status == "Maintenance Assigned"),
        "Completed": sum(1 for i in all_inspections if i.workflow_status == "Completed"),
    }

    return render_template(
        "dashboard.html",
        dashboard_role=ROLE_MANAGER,
        page_title="Infrastructure Manager Dashboard",
        crumb_label="Management & Oversight",
        hero_kicker="Asset Monitoring, Team Coordination & Plan Approval",
        hero_title="Monitor infrastructure assets, assign inspections, and approve maintenance plans.",
        hero_subtitle="Review Civil Engineer assessments, monitor inspection and repair teams, approve work-order budgets and plans, and generate executive management reports.",
        primary_cta={"label": "Assign Inspection Tasks", "url": url_for("inspection_assignments")},
        secondary_cta={"label": "Download Management Report (PDF) →", "url": url_for("download_management_report")},
        kpi_cards=[
            {"label": "Monitored Assets", "value": len(all_assets), "foot": f"{damaged_assets} Poor/Critical · {active_assignments} active inspection tasks", "badge": "Asset registry", "icon": "blue"},
            {"label": "Pending Plan Approvals", "value": len(pending_approvals), "foot": f"{len(all_tasks)} total work orders · {completion_pct}% done", "badge": "Approval queue", "icon": "teal"},
            {"label": "Inspections & Reports", "value": len(all_inspections), "foot": "Engineering assessments & analytics", "badge": "Reports ready", "icon": "purple"},
        ],
        workflow_summary=workflow_summary,
        pending_approvals=pending_approvals[:6],
        team_summary=team_summary[:8],
        recent_inspections=all_inspections[:8],
    )


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    total_assets = InfrastructureAsset.query.count()
    total_inspections = InspectionHistory.query.count()
    total_tasks = MaintenanceTask.query.count()
    completed_tasks = MaintenanceTask.query.filter_by(status="Completed").count()
    active_models = AIModelRecord.query.filter_by(status="Active").count()
    health = get_system_health_metrics()
    recent_logs = AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(6).all()

    role_counts = {
        get_role_label(r): User.query.filter_by(role=r).count()
        for r in ALL_ROLES
    }

    return render_template(
        "dashboard.html",
        dashboard_role=ROLE_ADMIN,
        page_title="Administrator Dashboard",
        crumb_label="System Administration",
        hero_kicker="Users, Roles, AI Models, Security & System Config",
        hero_title="Control accounts, role permissions, AI models, and platform health.",
        hero_subtitle="Manage all five user roles and permissions, govern infrastructure data, monitor API latency and system health, broadcast notifications, and update configurations.",
        primary_cta={"label": "Manage Users & Permissions", "url": url_for("admin")},
        secondary_cta={"label": "System Health, Models & Config →", "url": url_for("admin_system")},
        kpi_cards=[
            {"label": "User Accounts", "value": total_users, "foot": f"{active_users} active across 5 roles", "badge": "RBAC active", "icon": "blue"},
            {"label": "AI Models & Data", "value": f"{active_models} Active", "foot": f"{total_assets} assets · {total_inspections} inspections · {total_tasks} work orders", "badge": f"{completed_tasks} repairs done", "icon": "teal"},
            {"label": "System & API Health", "value": health["status"], "foot": f"Avg latency {health['avg_response_ms']} ms · DB {health['db_latency_ms']} ms", "badge": f"{health['total_requests']} reqs", "icon": "purple"},
        ],
        role_counts=role_counts,
        recent_logs=recent_logs,
    )


# --------------------------------------------------
# ADMIN: USERS, ROLES, PERMISSIONS, CONFIG, HEALTH & NOTIFICATIONS
# --------------------------------------------------

@app.route("/admin")
@admin_required
def admin():
    users = User.query.order_by(User.id.asc()).all()
    return render_template("admin.html", users=users)


@app.route("/admin/users/create", methods=["POST"])
@admin_required
def admin_create_user():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip() or None
    role = request.form.get("role", "").strip()

    if len(username) < 3:
        flash("Username must contain at least 3 characters.")
        return redirect(url_for("admin"))
    if len(password) < 8:
        flash("Password must contain at least 8 characters.")
        return redirect(url_for("admin"))
    if role not in ALLOWED_ROLES:
        flash("Invalid role selected.")
        return redirect(url_for("admin"))
    if User.query.filter_by(username=username).first():
        flash("Username already exists.")
        return redirect(url_for("admin"))

    new_user = User(
        username=username,
        password_hash=generate_password_hash(password),
        role=role,
        full_name=full_name,
        email=email,
        is_active=True,
    )
    db.session.add(new_user)
    db.session.commit()

    log_audit("admin_user_created", "user", new_user.id, f"Created user '{username}' with role '{role}'.")
    flash(f"User '{username}' ({get_role_label(role)}) created successfully.")
    return redirect(url_for("admin"))


@app.route("/admin/users/<int:user_id>/role", methods=["POST"])
@admin_required
def update_user_role(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        flash("User not found.")
        return redirect(url_for("admin"))

    new_role = request.form.get("role", "").strip()
    if new_role not in ALLOWED_ROLES:
        flash("Invalid role selected.")
        return redirect(url_for("admin"))

    if user.id == current_user.id:
        flash("You cannot change your own role.")
        return redirect(url_for("admin"))

    if user.role == ROLE_ADMIN and new_role != ROLE_ADMIN:
        admin_count = User.query.filter_by(role=ROLE_ADMIN, is_active=True).count()
        if admin_count <= 1:
            flash("At least one active administrator must remain.")
            return redirect(url_for("admin"))

    old_role = user.role
    user.role = new_role

    try:
        db.session.commit()
        log_audit("admin_role_updated", "user", user.id, f"{old_role} -> {new_role}")
        flash(f"Role updated for {user.username}: {get_role_label(old_role)} -> {get_role_label(new_role)}")
    except Exception:
        db.session.rollback()
        flash("Unable to update role. Please try again.")

    return redirect(url_for("admin"))


@app.route("/admin/users/<int:user_id>/update", methods=["POST"])
@admin_required
def admin_update_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        flash("User not found.")
        return redirect(url_for("admin"))

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip() or None
    new_password = request.form.get("new_password", "")

    user.full_name = full_name
    user.email = email
    if new_password:
        if len(new_password) < 8:
            flash("New password must be at least 8 characters.")
            return redirect(url_for("admin"))
        user.password_hash = generate_password_hash(new_password)

    db.session.commit()
    log_audit("admin_user_updated", "user", user.id, f"Updated account details for {user.username}.")
    flash(f"Account details updated for {user.username}.")
    return redirect(url_for("admin"))


@app.route("/admin/users/<int:user_id>/toggle-active", methods=["POST"])
@admin_required
def admin_toggle_user_active(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        flash("User not found.")
        return redirect(url_for("admin"))

    if user.id == current_user.id:
        flash("You cannot deactivate your own account.")
        return redirect(url_for("admin"))

    if user.is_active and user.role == ROLE_ADMIN:
        active_admins = User.query.filter_by(role=ROLE_ADMIN, is_active=True).count()
        if active_admins <= 1:
            flash("Cannot deactivate the last active administrator.")
            return redirect(url_for("admin"))

    user.is_active = not bool(user.is_active)
    db.session.commit()
    state_str = "activated" if user.is_active else "deactivated"
    log_audit("admin_user_status_changed", "user", user.id, f"User {user.username} {state_str}.")
    flash(f"User '{user.username}' has been {state_str}.")
    return redirect(url_for("admin"))


@app.route("/admin/system")
@admin_required
def admin_system():
    models = AIModelRecord.query.order_by(AIModelRecord.id.asc()).all()
    model_rows = [
        {"model": m, "metrics": safe_json_load(m.metrics_json, {})}
        for m in models
    ]
    logs = AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(100).all()
    configs = SystemConfig.query.order_by(SystemConfig.key.asc()).all()
    health = get_system_health_metrics()
    recent_notifications = Notification.query.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(20).all()

    stats = {
        "users": User.query.count(),
        "active_users": User.query.filter_by(is_active=True).count(),
        "assets": InfrastructureAsset.query.count(),
        "inspections": InspectionHistory.query.count(),
        "assignments": InspectionAssignment.query.count(),
        "tasks": MaintenanceTask.query.count(),
        "completed_tasks": MaintenanceTask.query.filter_by(status="Completed").count(),
        "notifications": Notification.query.count(),
        "audit_logs": AuditLog.query.count(),
        "db_path": app.config["SQLALCHEMY_DATABASE_URI"],
    }
    return render_template(
        "admin_system.html",
        model_rows=model_rows,
        logs=logs,
        configs=configs,
        health=health,
        stats=stats,
        recent_notifications=recent_notifications,
    )


@app.route("/admin/config", methods=["POST"])
@admin_required
def admin_update_config():
    configs = SystemConfig.query.all()
    updated = 0
    for cfg in configs:
        field_name = f"cfg_{cfg.key}"
        if field_name in request.form:
            new_val = request.form.get(field_name, "").strip()
            if new_val and new_val != cfg.value:
                cfg.value = new_val
                cfg.updated_by = current_user.username
                updated += 1
    db.session.commit()
    log_audit("admin_config_updated", "system_config", "", f"Updated {updated} configuration setting(s).")
    flash(f"System configuration saved ({updated} setting(s) updated).")
    return redirect(url_for("admin_system"))


@app.route("/admin/notifications/broadcast", methods=["POST"])
@admin_required
def admin_broadcast_notification():
    target_role = request.form.get("target_role", "all").strip()
    title = request.form.get("title", "").strip()
    message = request.form.get("message", "").strip()
    category = request.form.get("category", "System Alert").strip() or "System Alert"

    if not title or not message:
        flash("Please enter both a notification title and message.")
        return redirect(url_for("admin_system"))

    if target_role == "all":
        roles_to_notify = list(ALLOWED_ROLES)
    elif target_role in ALLOWED_ROLES:
        roles_to_notify = [target_role]
    else:
        flash("Invalid target role for broadcast.")
        return redirect(url_for("admin_system"))

    notify_users_by_role(roles_to_notify, title, message, category)
    log_audit("admin_notification_broadcast", "notification", target_role, f"Broadcast '{title}' to {target_role}.")
    flash(f"System notification '{title}' sent.")
    return redirect(url_for("admin_system"))


@app.route("/admin/models/create", methods=["POST"])
@admin_required
def admin_create_model():
    version = request.form.get("version", "").strip()
    name = request.form.get("name", "").strip()
    task_type = request.form.get("task_type", "").strip()
    architecture = request.form.get("architecture", "").strip()
    dataset = request.form.get("dataset", "").strip()
    notes = request.form.get("notes", "").strip()
    metrics_raw = request.form.get("metrics_json", "{}").strip() or "{}"

    if not version or not name or not task_type or not architecture or not dataset:
        flash("Please complete all required model fields.")
        return redirect(url_for("admin_system"))

    try:
        parsed_metrics = json.loads(metrics_raw)
        if not isinstance(parsed_metrics, dict):
            raise ValueError("Metrics must be a JSON object.")
    except Exception:
        parsed_metrics = {"summary": metrics_raw}

    record = AIModelRecord(
        version=version,
        name=name,
        task_type=task_type,
        architecture=architecture,
        dataset=dataset,
        metrics_json=json.dumps(parsed_metrics),
        status="Active",
        notes=notes,
    )
    db.session.add(record)
    db.session.commit()
    log_audit("ai_model_registered", "ai_model", record.id, f"Registered {version} - {name}")
    flash(f"AI Model '{name}' ({version}) registered.")
    return redirect(url_for("admin_system"))


@app.route("/admin/models/<int:model_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_model(model_id):
    record = db.get_or_404(AIModelRecord, model_id)
    record.status = "Archived" if record.status == "Active" else "Active"
    db.session.commit()
    log_audit("ai_model_toggled", "ai_model", record.id, f"Status set to {record.status}")
    flash(f"Model {record.name} status updated to {record.status}.")
    return redirect(url_for("admin_system"))


@app.route("/api/system/health", methods=["GET"])
@admin_required
def api_system_health():
    return jsonify({
        "status": "success",
        "health": get_system_health_metrics(),
    }), 200


# --------------------------------------------------
# INFRASTRUCTURE ASSETS
# --------------------------------------------------

@app.route("/assets")
@login_required
def assets():
    all_assets = InfrastructureAsset.query.order_by(InfrastructureAsset.id.desc()).all()
    inspection_counts = dict(
        db.session.query(InspectionHistory.asset_id, db.func.count(InspectionHistory.id))
        .filter(InspectionHistory.asset_id.isnot(None))
        .group_by(InspectionHistory.asset_id)
        .all()
    )
    return render_template(
        "assets.html",
        assets=all_assets,
        inspection_counts=inspection_counts,
    )


def _parse_asset_form():
    asset_name = request.form.get("asset_name", "").strip()
    asset_type = request.form.get("asset_type", "").strip()
    location = request.form.get("location", "").strip()
    condition = request.form.get("condition", "").strip()
    description = request.form.get("description", "").strip()
    material_type = request.form.get("material_type", "").strip()
    department = request.form.get("department", "").strip()
    default_freq = get_config_value("default_inspection_frequency", "Quarterly")
    inspection_frequency = request.form.get("inspection_frequency", default_freq).strip() or default_freq

    year_text = request.form.get("construction_year", "").strip()
    construction_year = None
    if year_text:
        try:
            construction_year = int(year_text)
        except ValueError:
            raise ValueError("Construction year must be a valid integer.")

    if not asset_name or not asset_type or not location:
        raise ValueError("Please fill in all required fields.")
    if asset_type not in INFRASTRUCTURE_TYPES:
        raise ValueError("Please select a valid asset type.")
    if condition not in ASSET_CONDITIONS:
        raise ValueError("Please select a valid condition.")

    return {
        "asset_name": asset_name,
        "asset_type": asset_type,
        "location": location,
        "condition": condition,
        "description": description,
        "material_type": material_type,
        "department": department,
        "inspection_frequency": inspection_frequency,
        "construction_year": construction_year,
    }


@app.route("/assets/add", methods=["GET", "POST"])
@roles_required(ROLE_ADMIN, ROLE_MANAGER, ROLE_INSPECTOR)
def add_asset():
    if request.method == "POST":
        try:
            data = _parse_asset_form()
            asset = InfrastructureAsset(
                **data,
                created_by=current_user.username,
            )
            db.session.add(asset)
            db.session.commit()
            log_audit("asset_created", "asset", asset.id, f"Added asset '{asset.asset_name}'.")
            flash("Infrastructure asset added successfully.")
            return redirect(url_for("assets"))
        except ValueError as err:
            flash(str(err))

    return render_template("asset_form.html", asset=None)


@app.route("/assets/edit/<int:asset_id>", methods=["GET", "POST"])
@roles_required(ROLE_ADMIN, ROLE_MANAGER)
def edit_asset(asset_id):
    asset = db.get_or_404(InfrastructureAsset, asset_id)

    if request.method == "POST":
        try:
            data = _parse_asset_form()
            for key, value in data.items():
                setattr(asset, key, value)
            db.session.commit()
            log_audit("asset_updated", "asset", asset.id, f"Updated asset '{asset.asset_name}'.")
            flash("Asset updated successfully.")
            return redirect(url_for("assets"))
        except ValueError as err:
            flash(str(err))

    return render_template("asset_form.html", asset=asset)


@app.route("/assets/delete/<int:asset_id>", methods=["POST"])
@admin_required
def delete_asset(asset_id):
    asset = db.get_or_404(InfrastructureAsset, asset_id)
    InspectionHistory.query.filter_by(asset_id=asset.id).update({"asset_id": None})
    MaintenanceTask.query.filter_by(asset_id=asset.id).update({"asset_id": None})
    InspectionAssignment.query.filter_by(asset_id=asset.id).update({"asset_id": None})
    asset_name = asset.asset_name
    db.session.delete(asset)
    db.session.commit()
    log_audit("asset_deleted", "asset", asset_id, f"Deleted asset '{asset_name}'.")
    flash("Asset deleted successfully.")
    return redirect(url_for("assets"))


# --------------------------------------------------
# INSPECTION TASK ASSIGNMENTS (MANAGER -> INSPECTOR)
# --------------------------------------------------

@app.route("/inspection-assignments", methods=["GET", "POST"])
@roles_required(ROLE_MANAGER, ROLE_INSPECTOR)
def inspection_assignments():
    if request.method == "POST":
        action = request.form.get("action", "")

        if action == "create":
            if current_user.role not in (ROLE_MANAGER, ROLE_ADMIN):
                return _forbidden_response([ROLE_MANAGER, ROLE_ADMIN])

            inspector_id = request.form.get("inspector_id", type=int)
            inspector = User.query.filter_by(
                id=inspector_id, role=ROLE_INSPECTOR, is_active=True
            ).first()
            if not inspector:
                flash("Please select an active Infrastructure Inspector.")
                return redirect(url_for("inspection_assignments"))

            asset_id = request.form.get("asset_id", type=int)
            asset = db.session.get(InfrastructureAsset, asset_id) if asset_id else None

            infra_type = request.form.get("infrastructure_type", "").strip()
            if not infra_type and asset:
                infra_type = asset.asset_type
            if infra_type not in INFRASTRUCTURE_TYPES:
                infra_type = "Road"

            location_name = request.form.get("location_name", "").strip()
            if not location_name and asset:
                location_name = asset.location

            priority = request.form.get("priority", "Medium").strip()
            if priority not in ("Low", "Medium", "High", "Critical"):
                priority = "Medium"

            instructions = request.form.get("instructions", "").strip()
            due_date = None
            due_str = request.form.get("due_date", "").strip()
            if due_str:
                try:
                    due_date = datetime.strptime(due_str, "%Y-%m-%d")
                except ValueError:
                    flash("Invalid due date format ignored.")

            assignment = InspectionAssignment(
                asset_id=asset.id if asset else None,
                infrastructure_type=infra_type,
                location_name=location_name,
                inspector_id=inspector.id,
                assigned_by_id=current_user.id,
                priority=priority,
                due_date=due_date,
                instructions=instructions,
                status="Assigned",
            )
            db.session.add(assignment)
            db.session.commit()

            log_audit(
                "inspection_task_assigned",
                "inspection_assignment",
                assignment.id,
                f"Assigned to {inspector.username} ({infra_type}).",
            )
            create_notification(
                inspector.id,
                "New Inspection Task Assigned",
                f"Inspection Task #{assignment.id} ({infra_type} - {location_name or 'Unspecified'}) was assigned to you by {current_user.display_name()}.",
                "Inspection Assignment",
            )
            flash(f"Inspection Task #{assignment.id} assigned to {inspector.display_name()}.")

        elif action == "update_status":
            assignment_id = request.form.get("assignment_id", type=int)
            new_status = request.form.get("status", "").strip()
            if new_status not in ASSIGNMENT_STATUSES:
                flash("Invalid assignment status.")
                return redirect(url_for("inspection_assignments"))

            assignment = db.get_or_404(InspectionAssignment, assignment_id)
            if current_user.role == ROLE_INSPECTOR and assignment.inspector_id != current_user.id:
                return _forbidden_response([ROLE_INSPECTOR])
            if current_user.role == ROLE_INSPECTOR and new_status == "Cancelled":
                return _forbidden_response([ROLE_MANAGER, ROLE_ADMIN])

            assignment.status = new_status
            db.session.commit()
            log_audit(
                "inspection_assignment_updated",
                "inspection_assignment",
                assignment.id,
                f"Status updated to {new_status}.",
            )
            flash(f"Inspection Task #{assignment.id} updated to {new_status}.")

        return redirect(url_for("inspection_assignments"))

    if current_user.role in (ROLE_MANAGER, ROLE_ADMIN):
        assignments = InspectionAssignment.query.order_by(InspectionAssignment.id.desc()).all()
    else:
        assignments = (
            InspectionAssignment.query.filter_by(inspector_id=current_user.id)
            .order_by(InspectionAssignment.id.desc())
            .all()
        )

    assets_list = InfrastructureAsset.query.order_by(InfrastructureAsset.asset_name.asc()).all()
    inspectors = User.query.filter_by(role=ROLE_INSPECTOR, is_active=True).order_by(User.username.asc()).all()

    return render_template(
        "inspection_assignments.html",
        assignments=assignments,
        assets=assets_list,
        inspectors=inspectors,
        assignment_statuses=ASSIGNMENT_STATUSES,
    )


# --------------------------------------------------
# IMAGE UPLOAD AND AI DAMAGE ASSESSMENT
# --------------------------------------------------

def _compute_file_sha256(file_path):
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


@app.route("/upload", methods=["GET", "POST"])
@roles_required(ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER)
def upload_image():
    assets_list = InfrastructureAsset.query.order_by(InfrastructureAsset.asset_name.asc()).all()
    engineers_list = User.query.filter_by(role=ROLE_CIVIL_ENGINEER, is_active=True).order_by(User.username.asc()).all()

    assignment_id = request.args.get("assignment_id", type=int) or request.form.get("assignment_id", type=int)
    active_assignment = db.session.get(InspectionAssignment, assignment_id) if assignment_id else None
    if active_assignment and current_user.role == ROLE_INSPECTOR and active_assignment.inspector_id != current_user.id:
        active_assignment = None

    if request.method == "POST":
        try:
            reference_mm, reference_pixels = read_calibration_values()
        except ValueError as error:
            flash(str(error))
            return redirect(url_for("upload_image"))

        asset_id = request.form.get("asset_id", type=int)
        selected_asset = db.session.get(InfrastructureAsset, asset_id) if asset_id else None

        infrastructure_type = request.form.get("infrastructure_type", "").strip()
        if not infrastructure_type:
            infrastructure_type = selected_asset.asset_type if selected_asset else "Road"
        if infrastructure_type not in INFRASTRUCTURE_TYPES:
            infrastructure_type = "Road"

        location_name = request.form.get("location_name", "").strip()
        if not location_name and selected_asset:
            location_name = selected_asset.location

        inspector_notes = request.form.get("inspector_notes", "").strip()
        assigned_engineer_id = request.form.get("assigned_engineer_id", type=int)
        if assigned_engineer_id:
            assigned_eng = User.query.filter_by(
                id=assigned_engineer_id, role=ROLE_CIVIL_ENGINEER, is_active=True
            ).first()
            if assigned_eng is None:
                assigned_engineer_id = None

        submit_mode = request.form.get("submit_mode", "submit").strip().lower()
        workflow_status = "Draft" if submit_mode == "draft" else "Submitted"

        if "image" not in request.files:
            flash("Please select an image.")
            return redirect(url_for("upload_image"))

        image = request.files["image"]
        if not image.filename:
            flash("No image selected.")
            return redirect(url_for("upload_image"))

        filename = secure_filename(image.filename)
        if not filename or "." not in filename:
            flash("Invalid filename.")
            return redirect(url_for("upload_image"))

        extension = filename.rsplit(".", 1)[1].lower()
        if extension not in ALLOWED_EXTENSIONS:
            flash("Upload PNG, JPG, JPEG, or WEBP images only.")
            return redirect(url_for("upload_image"))

        unique_name = f"{uuid.uuid4().hex}.{extension}"
        image_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
        image.save(image_path)

        image_hash = _compute_file_sha256(image_path)
        duplicate_existing = InspectionHistory.query.filter_by(image_hash=image_hash).first()
        if duplicate_existing:
            flash(
                f"Notice: An identical image was previously inspected in Inspection #{duplicate_existing.id}."
            )

        # STEP 1: IMAGE QUALITY ASSESSMENT
        try:
            quality_result = assess_image_quality(image_path)
        except Exception as error:
            quality_result = {"status": "Failed", "error": str(error)}

        # STEP 2: IMAGE PREPROCESSING
        preprocessing_result = {
            "status": "Success",
            "processed_image": None,
            "normalized_array": None,
            "error": None,
        }
        try:
            preprocess_image(image_path, PROCESSED_FOLDER)
            image_stem = os.path.splitext(unique_name)[0]
            preprocessing_result["processed_image"] = f"{image_stem}_processed.png"
            preprocessing_result["normalized_array"] = f"{image_stem}_normalized.npy"
        except Exception as error:
            preprocessing_result["status"] = "Failed"
            preprocessing_result["error"] = str(error)
            flash("Image uploaded, but preprocessing failed.")

        # STEP 3: YOLO DAMAGE DETECTION
        try:
            yolo_conf = float(get_config_value("yolo_confidence_threshold", "0.25"))
            yolo_conf = min(max(yolo_conf, 0.05), 0.95)
        except ValueError:
            yolo_conf = 0.25

        detection_result = {
            "status": "Pending",
            "detections": [],
            "detection_count": 0,
            "annotated_image": None,
            "error": None,
            "classification_status": "Pending",
            "classification_results": [],
            "classification_error": None,
        }
        try:
            yolo_result = detect_cracks(image_path, confidence=yolo_conf)
            annotated_path = yolo_result.get("annotated_path")
            detection_result.update({
                "status": "Success",
                "detections": yolo_result.get("detections", []),
                "detection_count": yolo_result.get("detection_count", 0),
                "annotated_image": os.path.basename(annotated_path) if annotated_path else None,
            })
        except Exception as error:
            detection_result["status"] = "Failed"
            detection_result["error"] = str(error)
            flash("Image uploaded, but YOLO detection failed.")

        # STEP 3B: RESNET18 CLASSIFICATION
        if detection_result["status"] == "Success":
            try:
                classification_results = classify_damage_regions(
                    image_path, detection_result["detections"]
                )
                detection_result.update({
                    "classification_status": "Success",
                    "classification_results": classification_results,
                })
            except Exception as error:
                detection_result.update({
                    "classification_status": "Failed",
                    "classification_results": [],
                    "classification_error": str(error),
                })

        # STEP 4: U-NET SEGMENTATION
        segmentation_result = {
            "status": "Pending",
            "mask_image": None,
            "crack_pixels": 0,
            "total_pixels": 0,
            "crack_percentage": 0,
            "threshold": 0.5,
            "model": "U-Net",
            "error": None,
        }
        try:
            segmentation_output = segment_cracks(image_path)
            segmentation_result.update(segmentation_output)
        except Exception as error:
            segmentation_result["status"] = "Failed"
            segmentation_result["error"] = str(error)
            flash("Image uploaded, but U-Net segmentation failed.")

        # STEP 4B: EXPLAINABLE AI VISUALIZATIONS
        explainability_result = {
            "status": "Pending",
            "overlay_image": None,
            "gradcam_results": [],
            "captum_results": [],
            "error": None,
        }
        try:
            explainability_result = generate_explainability(
                image_path=image_path,
                segmentation_result=segmentation_result,
                detection_result=detection_result,
                output_dir=PROCESSED_FOLDER,
            )
        except Exception as error:
            explainability_result["status"] = "Failed"
            explainability_result["error"] = str(error)

        # STEP 5: CRACK GEOMETRY EXTRACTION
        geometry_result = {
            "status": "Pending",
            "image": None,
            "area_pixels": 0,
            "perimeter_pixels": 0.0,
            "length_pixels": 0.0,
            "average_width_pixels": 0.0,
            "maximum_width_pixels": 0.0,
            "length_mm": None,
            "average_width_mm": None,
            "maximum_width_mm": None,
            "scale_mm_per_pixel": None,
            "calibration_status": "Not Calibrated",
            "orientation_degrees": None,
            "connected_components": 0,
            "coverage_percent": 0.0,
            "error": None,
        }
        if segmentation_result.get("status") == "Success" and segmentation_result.get("mask_image"):
            try:
                mask_path = os.path.join(PROCESSED_FOLDER, segmentation_result["mask_image"])
                geometry_output = extract_crack_geometry(
                    mask_path,
                    known_distance_mm=reference_mm,
                    reference_distance_pixels=reference_pixels,
                )
                geometry_result.update(geometry_output)
                if geometry_result.get("status") != "Success":
                    flash(
                        "Crack geometry extraction failed: "
                        + str(geometry_result.get("error", "Unknown error"))
                    )
            except Exception as error:
                geometry_result["status"] = "Failed"
                geometry_result["error"] = str(error)
                flash("Image uploaded, but geometry extraction failed.")
        else:
            geometry_result["status"] = "Skipped"
            geometry_result["error"] = "Geometry extraction skipped because U-Net segmentation was unsuccessful."

        # STEP 5B: DAMAGE SEVERITY ASSESSMENT
        severity_result = {
            "status": "Pending",
            "severity": "Not Assessed",
            "coverage_percent": None,
            "detection_count": 0,
            "basis": None,
            "explanation": None,
            "limitations": "Prototype rule-based estimate. Not a structural safety assessment.",
        }
        try:
            severity_result = assess_damage_severity(
                detection_result, segmentation_result, geometry_result
            )
        except Exception as error:
            severity_result["status"] = "Failed"
            severity_result["explanation"] = str(error)

        # STEP 5C: INFRASTRUCTURE DAMAGE MAPPING
        mapping_result = {
            "status": "Not Mapped",
            "latitude": None,
            "longitude": None,
            "source": None,
            "error": None,
        }
        try:
            manual_latitude = request.form.get("latitude", "").strip()
            manual_longitude = request.form.get("longitude", "").strip()
            coordinates = resolve_coordinates(
                image_path=image_path,
                manual_latitude=manual_latitude,
                manual_longitude=manual_longitude,
            )
            if coordinates:
                record = save_damage_location(
                    filename=os.path.basename(image_path),
                    coordinates=coordinates,
                    damage_type=f"{infrastructure_type} damage detected",
                    severity=severity_result.get("severity", "Not Assessed"),
                    user_id=current_user.id,
                )
                mapping_result = {
                    "status": "Success",
                    "latitude": record["latitude"],
                    "longitude": record["longitude"],
                    "source": record["source"],
                    "error": None,
                }
                flash("Damage location saved successfully.")
            else:
                mapping_result["status"] = "Not Mapped"
                mapping_result["error"] = (
                    "No GPS metadata found. Please enter latitude and longitude manually."
                )
        except Exception as error:
            mapping_result["status"] = "Failed"
            mapping_result["error"] = str(error)
            flash("Damage mapping failed: " + str(error))

        # STEP 5D: SAVE HISTORICAL INSPECTION
        saved_inspection = None
        try:
            saved_inspection = InspectionHistory(
                user_id=current_user.id,
                asset_id=selected_asset.id if selected_asset else None,
                assignment_id=active_assignment.id if active_assignment else None,
                infrastructure_type=infrastructure_type,
                location_name=location_name,
                filename=unique_name,
                image_hash=image_hash,
                detection_count=detection_result.get("detection_count", 0),
                detections_json=json.dumps(detection_result.get("detections", []), default=str),
                classifications_json=json.dumps(detection_result.get("classification_results", []), default=str),
                severity=severity_result.get("severity", "Not Assessed"),
                coverage_percent=severity_result.get("coverage_percent"),
                geometry_json=json.dumps(geometry_result, default=str),
                quality_json=json.dumps(quality_result, default=str),
                preprocessing_json=json.dumps(preprocessing_result, default=str),
                segmentation_json=json.dumps(segmentation_result, default=str),
                explainability_json=json.dumps(explainability_result, default=str),
                latitude=mapping_result.get("latitude"),
                longitude=mapping_result.get("longitude"),
                coordinate_source=mapping_result.get("source"),
                analysis_status="Completed" if detection_result.get("status") == "Success" else "Partial",
                inspector_notes=inspector_notes,
                workflow_status=workflow_status,
                submitted_at=datetime.utcnow() if workflow_status == "Submitted" else None,
                assigned_engineer_id=assigned_engineer_id,
            )
            db.session.add(saved_inspection)
            db.session.commit()

            if active_assignment:
                active_assignment.status = "Completed"
                active_assignment.completed_inspection_id = saved_inspection.id
                db.session.commit()

            log_audit(
                "inspection_created",
                "inspection",
                saved_inspection.id,
                f"Type={infrastructure_type}, Status={workflow_status}, Severity={saved_inspection.severity}",
            )

            create_notification(
                current_user.id,
                "Inspection Completed",
                f"Inspection #{saved_inspection.id} analysis completed ({workflow_status}).",
                "Inspection",
            )

            if workflow_status == "Submitted":
                if assigned_engineer_id:
                    create_notification(
                        assigned_engineer_id,
                        "Inspection Assigned for Review",
                        f"Inspection #{saved_inspection.id} ({infrastructure_type}) was submitted by {current_user.username} for engineering review.",
                        "Engineering Review",
                    )
                else:
                    notify_users_by_role(
                        [ROLE_CIVIL_ENGINEER],
                        "New Inspection Submitted",
                        f"Inspection #{saved_inspection.id} ({infrastructure_type}) awaits engineering review.",
                        "Engineering Review",
                        exclude_user_id=current_user.id,
                    )
                notify_users_by_role(
                    [ROLE_MANAGER],
                    "New Inspection Recorded",
                    f"Inspection #{saved_inspection.id} ({infrastructure_type}, Severity: {saved_inspection.severity}) was submitted.",
                    "Inspection",
                    exclude_user_id=current_user.id,
                )

            if (
                get_config_value("high_severity_auto_alert", "true").lower() == "true"
                and str(saved_inspection.severity).strip().lower() in ("high", "critical")
            ):
                notify_users_by_role(
                    [ROLE_CIVIL_ENGINEER, ROLE_MANAGER],
                    "High Damage Alert",
                    f"Inspection #{saved_inspection.id} reported {saved_inspection.severity} damage requiring engineering review.",
                    "Damage Alert",
                )

        except Exception:
            db.session.rollback()
            app.logger.exception("Failed to save inspection history.")
            flash("Analysis completed, but inspection history could not be saved.")

        if quality_result.get("status") == "Poor":
            flash("Image uploaded, but its quality is poor. Please check the image.")
        elif quality_result.get("status") == "Warning":
            flash("Image uploaded with some quality warnings.")
        else:
            flash("Image uploaded successfully. Quality assessment completed.")

        return render_template(
            "upload.html",
            assets=assets_list,
            engineers=engineers_list,
            active_assignment=active_assignment,
            inspection=saved_inspection,
            uploaded_image=unique_name,
            quality_result=quality_result,
            preprocessing_result=preprocessing_result,
            detection_result=detection_result,
            segmentation_result=segmentation_result,
            geometry_result=geometry_result,
            severity_result=severity_result,
            explainability_result=explainability_result,
            mapping_result=mapping_result,
        )

    return render_template(
        "upload.html",
        assets=assets_list,
        engineers=engineers_list,
        active_assignment=active_assignment,
        inspection=None,
        uploaded_image=None,
        quality_result=None,
        preprocessing_result=None,
        detection_result=None,
        segmentation_result=None,
        geometry_result=None,
        severity_result=None,
        explainability_result=None,
        mapping_result=None,
    )


# --------------------------------------------------
# INSPECTION DETAIL & WORKFLOW ACTIONS
# --------------------------------------------------

@app.route("/inspection/<int:inspection_id>")
@login_required
def inspection_detail(inspection_id):
    inspection = db.get_or_404(InspectionHistory, inspection_id)
    if not can_access_inspection(current_user, inspection):
        return _forbidden_response([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN])

    detections = safe_json_load(inspection.detections_json, [])
    classifications = safe_json_load(inspection.classifications_json, [])
    geometry = safe_json_load(inspection.geometry_json, {})
    quality = safe_json_load(inspection.quality_json, {})
    preprocessing = safe_json_load(inspection.preprocessing_json, {})
    segmentation = safe_json_load(inspection.segmentation_json, {})
    explainability = safe_json_load(inspection.explainability_json, {})

    stem = os.path.splitext(inspection.filename)[0]
    yolo_annotated = f"{stem}_yolo_detection.jpg"
    if not os.path.isfile(os.path.join(PROCESSED_FOLDER, yolo_annotated)):
        yolo_annotated = None
    if not preprocessing.get("processed_image"):
        candidate = f"{stem}_processed.png"
        if os.path.isfile(os.path.join(PROCESSED_FOLDER, candidate)):
            preprocessing["processed_image"] = candidate
            preprocessing["status"] = "Success"
    if not segmentation.get("mask_image"):
        candidate = f"{stem}_unet_mask.png"
        if os.path.isfile(os.path.join(PROCESSED_FOLDER, candidate)):
            segmentation["mask_image"] = candidate
            segmentation["status"] = "Success"
    if not explainability.get("overlay_image"):
        candidate = f"{stem}_crack_overlay.png"
        if os.path.isfile(os.path.join(PROCESSED_FOLDER, candidate)):
            explainability["overlay_image"] = candidate

    maintenance_task = MaintenanceTask.query.filter_by(inspection_id=inspection.id).first()
    repair_photos = safe_json_load(maintenance_task.repair_photos_json, []) if maintenance_task else []
    assets_list = InfrastructureAsset.query.order_by(InfrastructureAsset.asset_name.asc()).all()
    engineers_list = User.query.filter_by(role=ROLE_CIVIL_ENGINEER, is_active=True).order_by(User.username.asc()).all()
    maintenance_users = User.query.filter_by(role=ROLE_MAINTENANCE, is_active=True).order_by(User.username.asc()).all()

    return render_template(
        "inspection_detail.html",
        inspection=inspection,
        detections=detections,
        classifications=classifications,
        geometry=geometry,
        quality=quality,
        preprocessing=preprocessing,
        segmentation=segmentation,
        explainability=explainability,
        yolo_annotated=yolo_annotated,
        maintenance_task=maintenance_task,
        repair_photos=repair_photos,
        assets=assets_list,
        engineers=engineers_list,
        maintenance_users=maintenance_users,
        maintenance_priorities=MAINTENANCE_PRIORITIES,
    )


@app.route("/inspection/<int:inspection_id>/observe", methods=["POST"])
@roles_required(ROLE_INSPECTOR)
def update_inspection_observations(inspection_id):
    inspection = db.get_or_404(InspectionHistory, inspection_id)
    if current_user.role != ROLE_ADMIN and inspection.user_id != current_user.id:
        return _forbidden_response([ROLE_INSPECTOR])

    asset_id = request.form.get("asset_id", type=int)
    inspection.asset_id = asset_id if asset_id and db.session.get(InfrastructureAsset, asset_id) else None
    infra_type = request.form.get("infrastructure_type", "").strip()
    if infra_type in INFRASTRUCTURE_TYPES:
        inspection.infrastructure_type = infra_type
    inspection.location_name = request.form.get("location_name", "").strip()
    inspection.inspector_notes = request.form.get("inspector_notes", "").strip()

    assigned_engineer_id = request.form.get("assigned_engineer_id", type=int)
    if assigned_engineer_id:
        eng = User.query.filter_by(id=assigned_engineer_id, role=ROLE_CIVIL_ENGINEER, is_active=True).first()
        inspection.assigned_engineer_id = eng.id if eng else None
    else:
        inspection.assigned_engineer_id = None

    action = request.form.get("action", "save")
    if action == "submit":
        inspection.workflow_status = "Submitted"
        inspection.submitted_at = datetime.utcnow()
        db.session.commit()
        log_audit("inspection_submitted", "inspection", inspection.id, "Inspector submitted report for review.")
        if inspection.assigned_engineer_id:
            create_notification(
                inspection.assigned_engineer_id,
                "Inspection Submitted for Review",
                f"Inspection #{inspection.id} was submitted by {current_user.username} for your technical review.",
                "Engineering Review",
            )
        else:
            notify_users_by_role(
                [ROLE_CIVIL_ENGINEER],
                "Inspection Submitted for Review",
                f"Inspection #{inspection.id} ({inspection.infrastructure_type}) is awaiting engineering review.",
                "Engineering Review",
                exclude_user_id=current_user.id,
            )
        flash(f"Inspection #{inspection.id} submitted for Civil Engineer review.")
    else:
        db.session.commit()
        log_audit("inspection_observations_updated", "inspection", inspection.id, "Inspector updated observations.")
        flash("Inspection observations saved.")

    return redirect(url_for("inspection_detail", inspection_id=inspection.id))


@app.route("/inspection/<int:inspection_id>/submit", methods=["POST"])
@roles_required(ROLE_INSPECTOR)
def submit_inspection(inspection_id):
    inspection = db.get_or_404(InspectionHistory, inspection_id)
    if current_user.role != ROLE_ADMIN and inspection.user_id != current_user.id:
        return _forbidden_response([ROLE_INSPECTOR])

    inspection.workflow_status = "Submitted"
    inspection.submitted_at = datetime.utcnow()
    db.session.commit()
    log_audit("inspection_submitted", "inspection", inspection.id, "Submitted for engineering review.")
    notify_users_by_role(
        [ROLE_CIVIL_ENGINEER],
        "Inspection Submitted for Review",
        f"Inspection #{inspection.id} ({inspection.infrastructure_type}) is ready for engineering review.",
        "Engineering Review",
        exclude_user_id=current_user.id,
    )
    flash(f"Inspection #{inspection.id} submitted for review.")
    return redirect(url_for("inspection_detail", inspection_id=inspection.id))


@app.route("/inspection/<int:inspection_id>/review", methods=["POST"])
@roles_required(ROLE_CIVIL_ENGINEER)
def review_inspection(inspection_id):
    inspection = db.get_or_404(InspectionHistory, inspection_id)
    decision = request.form.get("workflow_status", "").strip()
    allowed_decisions = {"Under Review", "Validated", "Rejected"}

    if decision not in allowed_decisions:
        flash("Select a valid review decision (Under Review, Validated, or Rejected).")
        return redirect(url_for("inspection_detail", inspection_id=inspection.id))

    engineer_comments = request.form.get("engineer_comments", "").strip()
    structural_assessment = request.form.get("structural_assessment", "").strip()
    repair_recommendation = request.form.get("repair_recommendation", "").strip()
    severity_override = request.form.get("severity", "").strip()
    priority_level = request.form.get("priority_level", "").strip()

    if decision in ("Validated", "Rejected") and not (engineer_comments or structural_assessment or repair_recommendation):
        flash("Please provide technical comments, structural assessment, or repair recommendations when validating or rejecting.")
        return redirect(url_for("inspection_detail", inspection_id=inspection.id))

    inspection.workflow_status = decision
    inspection.reviewed_by_id = current_user.id
    inspection.reviewed_at = datetime.utcnow()
    inspection.engineer_comments = engineer_comments
    inspection.structural_assessment = structural_assessment
    inspection.repair_recommendation = repair_recommendation

    if severity_override in ("No Damage Detected", "Low", "Moderate", "High", "Critical"):
        inspection.severity = severity_override

    if priority_level in MAINTENANCE_PRIORITIES:
        inspection.priority_level = priority_level

    db.session.commit()

    log_audit(
        "inspection_reviewed",
        "inspection",
        inspection.id,
        f"Civil Engineer {current_user.username} marked as {decision}.",
    )

    create_notification(
        inspection.user_id,
        f"Inspection #{inspection.id} {decision}",
        f"Civil Engineer {current_user.username} marked Inspection #{inspection.id} as {decision}.",
        "Engineering Review",
    )

    if decision == "Validated":
        notify_users_by_role(
            [ROLE_MANAGER, ROLE_MAINTENANCE],
            "Inspection Validated",
            f"Inspection #{inspection.id} was validated by Civil Engineer {current_user.username} and is ready for maintenance work order planning.",
            "Maintenance",
            exclude_user_id=current_user.id,
        )

    flash(f"Inspection #{inspection.id} review saved ({decision}).")
    return redirect(url_for("inspection_detail", inspection_id=inspection.id))


@app.route("/inspection/<int:inspection_id>/manager-review", methods=["POST"])
@roles_required(ROLE_MANAGER)
def manager_review_inspection(inspection_id):
    inspection = db.get_or_404(InspectionHistory, inspection_id)
    inspection.manager_review_notes = request.form.get("manager_review_notes", "").strip()
    db.session.commit()
    log_audit(
        "manager_assessment_reviewed",
        "inspection",
        inspection.id,
        f"Manager {current_user.username} reviewed engineering assessment.",
    )
    flash("Management review note saved.")
    return redirect(url_for("inspection_detail", inspection_id=inspection.id))


# --------------------------------------------------
# SECURELY SERVE UPLOADED, PROCESSED & REPAIR PHOTO IMAGES
# --------------------------------------------------

@app.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    requested_name = os.path.basename(filename)
    if current_user.role == ROLE_ADMIN:
        return send_from_directory(app.config["UPLOAD_FOLDER"], requested_name)

    inspection = InspectionHistory.query.filter_by(filename=requested_name).first()
    if inspection is None or not can_access_inspection(current_user, inspection):
        abort(403 if inspection else 404)

    return send_from_directory(app.config["UPLOAD_FOLDER"], requested_name)


@app.route("/processed/<path:filename>")
@login_required
def processed_file(filename):
    requested_name = os.path.basename(filename)
    if current_user.role == ROLE_ADMIN:
        return send_from_directory(PROCESSED_FOLDER, requested_name)

    inspections = get_accessible_inspections_query(current_user).all()
    for inspection in inspections:
        original_stem = os.path.splitext(inspection.filename)[0]
        if requested_name.startswith(original_stem + "_"):
            return send_from_directory(PROCESSED_FOLDER, requested_name)

    abort(403)


@app.route("/repair-photos/<path:filename>")
@login_required
def repair_photo_file(filename):
    requested_name = os.path.basename(filename)
    if current_user.role in (ROLE_ADMIN, ROLE_MANAGER, ROLE_MAINTENANCE, ROLE_CIVIL_ENGINEER, ROLE_INSPECTOR):
        file_path = os.path.join(REPAIR_PHOTOS_FOLDER, requested_name)
        if not os.path.isfile(file_path):
            abort(404)
        return send_from_directory(REPAIR_PHOTOS_FOLDER, requested_name)
    abort(403)


# --------------------------------------------------
# TASK 6: INFRASTRUCTURE DAMAGE MAP & API
# --------------------------------------------------

@app.route("/api/damage-locations")
@login_required
def damage_locations_api():
    try:
        locations = load_damage_locations()
        if current_user.role in (ROLE_ADMIN, ROLE_MANAGER, ROLE_CIVIL_ENGINEER):
            return jsonify(locations)

        accessible_filenames = {
            insp.filename for insp in get_accessible_inspections_query(current_user).all()
        }
        filtered = [
            record
            for record in locations
            if record.get("user_id") == current_user.id or record.get("filename") in accessible_filenames
        ]
        return jsonify(filtered)
    except Exception as error:
        app.logger.exception("Could not load damage locations.")
        return jsonify({"status": "error", "message": str(error)}), 500


@app.route("/infrastructure-damage-map")
@roles_required(ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_MAINTENANCE)
def infrastructure_damage_map():
    inspections = (
        get_accessible_inspections_query(current_user)
        .order_by(InspectionHistory.inspected_at.desc(), InspectionHistory.id.desc())
        .all()
    )

    map_points = []
    severity_counts = {"High": 0, "Moderate": 0, "Low": 0, "Not Assessed": 0}

    for inspection in inspections:
        severity = (inspection.severity or "Not Assessed").strip().title()
        severity_counts[severity] = severity_counts.get(severity, 0) + 1

        if inspection.latitude is None or inspection.longitude is None:
            continue

        try:
            latitude = float(inspection.latitude)
            longitude = float(inspection.longitude)
            if not (
                math.isfinite(latitude)
                and math.isfinite(longitude)
                and -90 <= latitude <= 90
                and -180 <= longitude <= 180
            ):
                continue

            detections = safe_json_load(inspection.detections_json, [])
            if isinstance(detections, dict):
                detections = detections.get("detections", [])

            categories = []
            if isinstance(detections, list):
                for detection in detections:
                    if isinstance(detection, dict):
                        name = (
                            detection.get("class_name")
                            or detection.get("name")
                            or detection.get("label")
                        )
                        if not name:
                            class_id = detection.get("class_id", detection.get("class"))
                            if class_id is not None:
                                name = f"Class {class_id}"
                        if name:
                            categories.append(str(name))
                    elif isinstance(detection, str):
                        categories.append(detection)

            category = ", ".join(sorted(set(categories))) if categories else f"{inspection.infrastructure_type or 'Infrastructure'} damage"

            map_points.append({
                "id": inspection.id,
                "filename": inspection.filename,
                "latitude": latitude,
                "longitude": longitude,
                "severity": severity,
                "category": category,
                "infrastructure_type": inspection.infrastructure_type or "Road",
                "workflow_status": inspection.workflow_status,
                "detection_count": inspection.detection_count or 0,
                "coverage": round(inspection.coverage_percent, 2) if inspection.coverage_percent is not None else None,
                "coordinate_source": inspection.coordinate_source or "Unknown",
                "inspected_at": inspection.inspected_at.strftime("%d-%m-%Y %I:%M %p") if inspection.inspected_at else "N/A",
                "image_url": url_for("uploaded_file", filename=inspection.filename),
                "report_url": url_for("download_inspection_report", inspection_id=inspection.id),
                "detail_url": url_for("inspection_detail", inspection_id=inspection.id),
            })
        except (ValueError, TypeError):
            app.logger.warning("Skipping invalid map coordinates for inspection %s", inspection.id)

    return render_template(
        "infrastructure_damage_map.html",
        map_points=map_points,
        total_inspections=len(inspections),
        mapped_count=len(map_points),
        unmapped_count=len(inspections) - len(map_points),
        severity_counts=severity_counts,
    )


# --------------------------------------------------
# INSPECTION HISTORY
# --------------------------------------------------

@app.route("/inspection-history")
@roles_required(ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_MAINTENANCE)
def inspection_history():
    page = request.args.get("page", 1, type=int)
    status_filter = request.args.get("status", "").strip()

    query = get_accessible_inspections_query(current_user)
    if status_filter and status_filter in INSPECTION_STATUSES:
        query = query.filter(InspectionHistory.workflow_status == status_filter)

    pagination = query.order_by(
        InspectionHistory.inspected_at.desc(),
        InspectionHistory.id.desc(),
    ).paginate(page=page, per_page=10, error_out=False)

    return render_template(
        "inspection_history.html",
        inspections=pagination.items,
        pagination=pagination,
        status_filter=status_filter,
        inspection_statuses=INSPECTION_STATUSES,
    )


# --------------------------------------------------
# MAINTENANCE WORK ORDERS, SCHEDULING, COSTS, REPAIR PHOTOS & APPROVALS
# --------------------------------------------------

def _parse_float_optional(text_val):
    cleaned = (text_val or "").strip()
    if not cleaned:
        return None
    try:
        val = float(cleaned)
        return val if math.isfinite(val) and val >= 0 else None
    except ValueError:
        return None


def _parse_date_optional(text_val):
    cleaned = (text_val or "").strip()
    if not cleaned:
        return None
    try:
        return datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError:
        return None


def _save_repair_photos(files_list):
    saved_names = []
    for f in files_list:
        if not f or not f.filename:
            continue
        safe = secure_filename(f.filename)
        if not safe or "." not in safe:
            continue
        ext = safe.rsplit(".", 1)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            continue
        unique_name = f"repair_{uuid.uuid4().hex}.{ext}"
        f.save(os.path.join(REPAIR_PHOTOS_FOLDER, unique_name))
        saved_names.append(unique_name)
    return saved_names


@app.route("/maintenance-prioritization", methods=["GET", "POST"])
@roles_required(ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_CIVIL_ENGINEER)
def maintenance_prioritization():
    if request.method == "POST":
        action = request.form.get("action", "")

        if action == "create":
            inspection_id = request.form.get("inspection_id", type=int)
            if not inspection_id:
                flash("Please select a valid inspection.")
                return redirect(url_for("maintenance_prioritization"))

            inspection = db.get_or_404(InspectionHistory, inspection_id)
            task = MaintenanceTask.query.filter_by(inspection_id=inspection.id).first()

            default_priority, default_rec = calculate_maintenance_priority(inspection)
            chosen_priority = request.form.get("priority", "").strip()
            priority = chosen_priority if chosen_priority in MAINTENANCE_PRIORITIES else (
                inspection.priority_level or default_priority
            )

            recommendation = request.form.get("recommendation", "").strip()
            if not recommendation:
                recommendation = inspection.repair_recommendation or default_rec

            assigned_to_user_id = request.form.get("assigned_to_user_id", type=int)
            assigned_to_text = request.form.get("assigned_to", "").strip() or None
            if assigned_to_user_id:
                assignee = User.query.filter_by(
                    id=assigned_to_user_id, role=ROLE_MAINTENANCE, is_active=True
                ).first()
                if assignee:
                    assigned_to_text = assignee.display_name()
                else:
                    assigned_to_user_id = None
            elif current_user.role == ROLE_MAINTENANCE and not assigned_to_text:
                assigned_to_user_id = current_user.id
                assigned_to_text = current_user.display_name()

            scheduled_date = _parse_date_optional(request.form.get("scheduled_date"))
            due_date = _parse_date_optional(request.form.get("due_date"))
            materials_used = request.form.get("materials_used", "").strip()
            equipment_used = request.form.get("equipment_used", "").strip()
            estimated_cost = _parse_float_optional(request.form.get("estimated_cost"))

            initial_status = "Scheduled" if scheduled_date else "Pending"
            is_manager_or_admin = current_user.role in (ROLE_MANAGER, ROLE_ADMIN)
            approval_status = "Approved" if is_manager_or_admin else "Pending Approval"

            created_new_task = task is None
            if task is None:
                task = MaintenanceTask(
                    inspection_id=inspection.id,
                    user_id=inspection.user_id,
                    asset_id=inspection.asset_id,
                    assigned_to_user_id=assigned_to_user_id,
                    assigned_by_user_id=current_user.id,
                    priority=priority,
                    recommendation=recommendation,
                    status=initial_status,
                    assigned_to=assigned_to_text,
                    materials_used=materials_used,
                    equipment_used=equipment_used,
                    estimated_cost=estimated_cost,
                    scheduled_date=scheduled_date,
                    due_date=due_date,
                    approval_status=approval_status,
                    approved_by_id=current_user.id if is_manager_or_admin else None,
                    approved_at=datetime.utcnow() if is_manager_or_admin else None,
                )
                db.session.add(task)
            else:
                task.priority = priority
                task.recommendation = recommendation
                if assigned_to_user_id is not None:
                    task.assigned_to_user_id = assigned_to_user_id
                if assigned_to_text:
                    task.assigned_to = assigned_to_text
                if materials_used:
                    task.materials_used = materials_used
                if equipment_used:
                    task.equipment_used = equipment_used
                if estimated_cost is not None:
                    task.estimated_cost = estimated_cost
                if scheduled_date is not None:
                    task.scheduled_date = scheduled_date
                if due_date is not None:
                    task.due_date = due_date

            if inspection.workflow_status in ("Submitted", "Under Review", "Validated"):
                inspection.workflow_status = "Maintenance Assigned"

            db.session.commit()
            log_audit(
                "maintenance_work_order_created" if created_new_task else "maintenance_work_order_updated",
                "maintenance_task",
                task.id,
                f"Inspection #{inspection.id}, Priority={priority}, Approval={task.approval_status}",
            )

            if not is_manager_or_admin:
                notify_users_by_role(
                    [ROLE_MANAGER],
                    "Maintenance Plan Approval Requested",
                    f"Work Order #{task.id} for Inspection #{inspection.id} was created by {current_user.display_name()} and awaits approval.",
                    "Maintenance Approval",
                )
            elif assigned_to_user_id:
                create_notification(
                    assigned_to_user_id,
                    "Maintenance Work Order Assigned",
                    f"Work Order #{task.id} ({priority}) for Inspection #{inspection.id} has been assigned to you.",
                    "Maintenance",
                )

            flash("Maintenance work order saved successfully.")

        elif action == "update":
            if current_user.role not in (ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN):
                return _forbidden_response([ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN])

            task_id = request.form.get("task_id", type=int)
            new_status = request.form.get("status", "").strip()
            if new_status not in set(MAINTENANCE_STATUSES):
                flash("Please select a valid maintenance status.")
                return redirect(url_for("maintenance_prioritization"))

            task = db.get_or_404(MaintenanceTask, task_id)
            if current_user.role == ROLE_MAINTENANCE and task.assigned_to_user_id not in (None, current_user.id):
                if task.assigned_to not in (current_user.username, current_user.display_name()):
                    return _forbidden_response([ROLE_MAINTENANCE])

            task.status = new_status
            task.notes = request.form.get("notes", "").strip() or None
            task.repair_details = request.form.get("repair_details", "").strip()
            task.materials_used = request.form.get("materials_used", "").strip()
            task.equipment_used = request.form.get("equipment_used", "").strip()

            est_cost = _parse_float_optional(request.form.get("estimated_cost"))
            act_cost = _parse_float_optional(request.form.get("actual_cost"))
            if est_cost is not None:
                task.estimated_cost = est_cost
            if act_cost is not None:
                task.actual_cost = act_cost

            sched = _parse_date_optional(request.form.get("scheduled_date"))
            if sched is not None:
                task.scheduled_date = sched
            due = _parse_date_optional(request.form.get("due_date"))
            if due is not None:
                task.due_date = due

            # Schedule / assign repair activity (both Maintenance Engineer and Manager/Admin)
            assigned_to_user_id = request.form.get("assigned_to_user_id", type=int)
            assigned_to_text = request.form.get("assigned_to", "").strip()
            if assigned_to_user_id:
                assignee = User.query.filter_by(id=assigned_to_user_id, role=ROLE_MAINTENANCE, is_active=True).first()
                if assignee:
                    task.assigned_to_user_id = assignee.id
                    task.assigned_to = assignee.display_name()
            elif assigned_to_text:
                task.assigned_to = assigned_to_text

            if current_user.role in (ROLE_MANAGER, ROLE_ADMIN):
                new_priority = request.form.get("priority", "").strip()
                if new_priority in MAINTENANCE_PRIORITIES:
                    task.priority = new_priority

            # Handle repair photo upload(s)
            uploaded_photos = _save_repair_photos(request.files.getlist("repair_photos"))
            if uploaded_photos:
                existing_photos = safe_json_load(task.repair_photos_json, [])
                existing_photos.extend(uploaded_photos)
                task.repair_photos_json = json.dumps(existing_photos)

            # Handle completion verification
            verify_flag = request.form.get("completion_verified") == "on"
            verification_notes = request.form.get("verification_notes", "").strip()
            if verification_notes:
                task.verification_notes = verification_notes

            insp = db.session.get(InspectionHistory, task.inspection_id)
            if new_status == "Completed":
                task.completed_at = datetime.utcnow()
                if verify_flag or task.completion_verified:
                    task.completion_verified = True
                    task.verified_by_id = current_user.id
                    task.verified_at = datetime.utcnow()
                if insp:
                    insp.workflow_status = "Completed"
                notify_users_by_role(
                    [ROLE_MANAGER],
                    "Maintenance Work Order Completed",
                    f"Work Order #{task.id} (Inspection #{task.inspection_id}) was marked Completed by {current_user.display_name()}.",
                    "Maintenance",
                )
                if insp:
                    create_notification(
                        insp.user_id,
                        "Repair Completed",
                        f"Maintenance for Inspection #{insp.id} has been completed.",
                        "Maintenance",
                    )
            else:
                task.completed_at = None
                if insp and insp.workflow_status == "Completed":
                    insp.workflow_status = "Maintenance Assigned"

            db.session.commit()
            log_audit(
                "maintenance_task_progress",
                "maintenance_task",
                task.id,
                f"Status={new_status}, Cost={task.actual_cost}, Photos={len(uploaded_photos)}, Verified={task.completion_verified}",
            )
            flash("Maintenance work order updated successfully.")

        elif action == "approve":
            if current_user.role not in (ROLE_MANAGER, ROLE_ADMIN):
                return _forbidden_response([ROLE_MANAGER, ROLE_ADMIN])

            task_id = request.form.get("task_id", type=int)
            approval_decision = request.form.get("approval_status", "").strip()
            if approval_decision not in MAINTENANCE_APPROVAL_STATUSES:
                flash("Select a valid approval status.")
                return redirect(url_for("maintenance_prioritization"))

            task = db.get_or_404(MaintenanceTask, task_id)
            task.approval_status = approval_decision
            task.approved_by_id = current_user.id
            task.approved_at = datetime.utcnow()
            task.manager_notes = request.form.get("manager_notes", "").strip()
            db.session.commit()

            log_audit(
                "maintenance_plan_approval",
                "maintenance_task",
                task.id,
                f"Manager {current_user.username} set approval_status={approval_decision}.",
            )
            if task.assigned_to_user_id:
                create_notification(
                    task.assigned_to_user_id,
                    f"Maintenance Plan {approval_decision}",
                    f"Work Order #{task.id} was marked '{approval_decision}' by {current_user.display_name()}.",
                    "Maintenance Approval",
                )
            else:
                notify_users_by_role(
                    [ROLE_MAINTENANCE],
                    f"Maintenance Plan {approval_decision}",
                    f"Work Order #{task.id} was marked '{approval_decision}'.",
                    "Maintenance Approval",
                )
            flash(f"Work Order #{task.id} approval status set to {approval_decision}.")

        elif action == "verify":
            if current_user.role not in (ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN):
                return _forbidden_response([ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN])

            task_id = request.form.get("task_id", type=int)
            task = db.get_or_404(MaintenanceTask, task_id)
            task.completion_verified = True
            task.verified_by_id = current_user.id
            task.verified_at = datetime.utcnow()
            task.verification_notes = request.form.get("verification_notes", "").strip() or "Repair completion verified."
            task.status = "Completed"
            if not task.completed_at:
                task.completed_at = datetime.utcnow()
            insp = db.session.get(InspectionHistory, task.inspection_id)
            if insp:
                insp.workflow_status = "Completed"
            db.session.commit()
            log_audit(
                "maintenance_completion_verified",
                "maintenance_task",
                task.id,
                f"Verified by {current_user.username}.",
            )
            flash(f"Repair completion verified for Work Order #{task.id}.")

        else:
            flash("Invalid maintenance action.")

        return redirect(url_for("maintenance_prioritization"))

    inspections = (
        get_accessible_inspections_query(current_user)
        .order_by(InspectionHistory.inspected_at.desc(), InspectionHistory.id.desc())
        .all()
    )
    tasks = get_accessible_tasks_query(current_user).all()
    all_task_insp_ids = {row[0] for row in db.session.query(MaintenanceTask.inspection_id).all()}

    pending_inspections = [
        item for item in inspections
        if item.id not in all_task_insp_ids and item.workflow_status in ("Validated", "Submitted", "Under Review")
    ]

    priority_order = {
        "Urgent Engineering Review": 0,
        "Critical": 1,
        "High": 2,
        "Medium": 3,
        "Low": 4,
        "Routine Monitoring": 5,
    }
    tasks.sort(key=lambda t: (priority_order.get(t.priority, 6), -t.id))

    maintenance_users = User.query.filter_by(role=ROLE_MAINTENANCE, is_active=True).order_by(User.username.asc()).all()

    task_photos = {
        t.id: safe_json_load(t.repair_photos_json, [])
        for t in tasks
    }

    return render_template(
        "maintenance_prioritization.html",
        inspections=pending_inspections,
        tasks=tasks,
        task_photos=task_photos,
        maintenance_users=maintenance_users,
        maintenance_statuses=MAINTENANCE_STATUSES,
        maintenance_priorities=MAINTENANCE_PRIORITIES,
        maintenance_approval_statuses=MAINTENANCE_APPROVAL_STATUSES,
        calculate_maintenance_priority=calculate_maintenance_priority,
    )


# --------------------------------------------------
# NOTIFICATIONS
# --------------------------------------------------

@app.route("/notifications")
@login_required
def notifications():
    user_notifications = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(50)
        .all()
    )
    unread_count = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False,
    ).count()
    return render_template(
        "notifications.html",
        notifications=user_notifications,
        unread_count=unread_count,
    )


@app.route("/notifications/read/<int:notification_id>", methods=["POST"])
@login_required
def mark_notification_read(notification_id):
    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=current_user.id,
    ).first_or_404()
    notification.is_read = True
    db.session.commit()
    flash("Notification marked as read.")
    return redirect(url_for("notifications"))


@app.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_all_notifications_read():
    Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False,
    ).update({"is_read": True}, synchronize_session=False)
    db.session.commit()
    flash("All notifications marked as read.")
    return redirect(url_for("notifications"))


# --------------------------------------------------
# INFRASTRUCTURE INSPECTION DASHBOARD AND ANALYTICS
# --------------------------------------------------

@app.route("/inspection-dashboard")
@roles_required(ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER)
def inspection_dashboard():
    inspections = (
        get_accessible_inspections_query(current_user)
        .order_by(InspectionHistory.inspected_at.asc(), InspectionHistory.id.asc())
        .all()
    )

    total_inspections = len(inspections)
    total_detections = sum(inspection.detection_count or 0 for inspection in inspections)

    severity_counts = {"High": 0, "Moderate": 0, "Low": 0}
    status_counts = {"Completed": 0, "Partial": 0}
    damage_categories = {}
    monthly_counts = {}
    coverage_records = []
    available_coverages = []

    class_id_mapping = {
        0: "Longitudinal Crack",
        1: "Transverse Crack",
        2: "Alligator Crack",
        3: "Pothole",
    }

    for inspection in inspections:
        severity = (inspection.severity or "").strip().title()
        if severity in severity_counts:
            severity_counts[severity] += 1

        status = inspection.analysis_status or "Partial"
        if status in status_counts:
            status_counts[status] += 1

        if inspection.inspected_at:
            month_key = inspection.inspected_at.strftime("%Y-%m")
            month_label = inspection.inspected_at.strftime("%b %Y")
            if month_key not in monthly_counts:
                monthly_counts[month_key] = {"label": month_label, "count": 0}
            monthly_counts[month_key]["count"] += 1

        if inspection.coverage_percent is not None:
            available_coverages.append(inspection.coverage_percent)
            coverage_records.append({
                "label": f"Inspection {inspection.id}",
                "coverage": round(inspection.coverage_percent, 2),
            })

        detections = safe_json_load(inspection.detections_json, [])
        if isinstance(detections, list):
            for detection in detections:
                if isinstance(detection, dict):
                    category = (
                        detection.get("class_name")
                        or detection.get("class")
                        or detection.get("name")
                        or detection.get("label")
                    )
                    if not category:
                        class_id = detection.get("class_id", detection.get("class"))
                        if isinstance(class_id, int):
                            category = class_id_mapping.get(class_id, f"Class {class_id}")
                    if not category:
                        category = "Unknown"
                else:
                    category = str(detection)

                category = str(category).strip().title()
                damage_categories[category] = damage_categories.get(category, 0) + 1

    average_coverage = (
        round(sum(available_coverages) / len(available_coverages), 2)
        if available_coverages
        else 0
    )

    sorted_months = sorted(monthly_counts.keys())
    trend_labels = [monthly_counts[m]["label"] for m in sorted_months]
    trend_values = [monthly_counts[m]["count"] for m in sorted_months]

    recent_coverage = coverage_records[-10:]
    coverage_labels = [item["label"] for item in recent_coverage]
    coverage_values = [item["coverage"] for item in recent_coverage]

    sorted_categories = sorted(damage_categories.items(), key=lambda x: x[1], reverse=True)
    damage_labels = [item[0] for item in sorted_categories]
    damage_values = [item[1] for item in sorted_categories]

    recent_inspections = inspections[::-1][:10]

    return render_template(
        "inspection_dashboard.html",
        total_inspections=total_inspections,
        total_detections=total_detections,
        severity_counts=severity_counts,
        status_counts=status_counts,
        average_coverage=average_coverage,
        severity_labels=list(severity_counts.keys()),
        severity_values=list(severity_counts.values()),
        damage_labels=damage_labels,
        damage_values=damage_values,
        trend_labels=trend_labels,
        trend_values=trend_values,
        coverage_labels=coverage_labels,
        coverage_values=coverage_values,
        recent_inspections=recent_inspections,
    )


# --------------------------------------------------
# DAMAGE ANALYTICS & EXPORTS
# --------------------------------------------------

def get_damage_category(detection):
    if isinstance(detection, dict):
        for key in ("class_name", "name", "label", "class"):
            value = detection.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip().title()
            if isinstance(value, int):
                return f"Class {value}"
        class_id = detection.get("class_id")
        if isinstance(class_id, int):
            return f"Class {class_id}"
        return "Unknown"
    if isinstance(detection, str) and detection.strip():
        return detection.strip().title()
    if isinstance(detection, int):
        return f"Class {detection}"
    return "Unknown"


@app.route("/damage-analytics")
@roles_required(ROLE_CIVIL_ENGINEER, ROLE_MANAGER)
def damage_analytics():
    inspections = (
        get_accessible_inspections_query(current_user)
        .order_by(InspectionHistory.inspected_at.asc(), InspectionHistory.id.asc())
        .all()
    )

    total_inspections = len(inspections)
    total_detections = sum(i.detection_count or 0 for i in inspections)
    coverages = [i.coverage_percent for i in inspections if i.coverage_percent is not None]
    average_coverage = round(sum(coverages) / len(coverages), 2) if coverages else 0

    severity_counts = {"High": 0, "Moderate": 0, "Low": 0, "Not Assessed": 0}
    damage_categories = {}
    monthly_counts = {}
    coverage_records = []

    for inspection in inspections:
        severity = (inspection.severity or "Not Assessed").strip().title()
        severity_counts[severity] = severity_counts.get(severity, 0) + 1

        if inspection.inspected_at:
            month_key = inspection.inspected_at.strftime("%Y-%m")
            month_label = inspection.inspected_at.strftime("%b %Y")
            if month_key not in monthly_counts:
                monthly_counts[month_key] = {"label": month_label, "count": 0}
            monthly_counts[month_key]["count"] += 1

        if inspection.coverage_percent is not None:
            coverage_records.append({
                "label": f"Inspection {inspection.id}",
                "coverage": round(inspection.coverage_percent, 2),
            })

        detections = safe_json_load(inspection.detections_json, [])
        if isinstance(detections, dict):
            detections = detections.get("detections", [])
        if isinstance(detections, list):
            for detection in detections:
                category = get_damage_category(detection)
                damage_categories[category] = damage_categories.get(category, 0) + 1

    top_category = max(damage_categories, key=damage_categories.get) if damage_categories else "Labels unavailable"
    sorted_categories = sorted(damage_categories.items(), key=lambda x: x[1], reverse=True)
    sorted_months = sorted(monthly_counts.keys())
    recent_coverage = coverage_records[-10:]

    return render_template(
        "damage_analytics.html",
        total_inspections=total_inspections,
        total_detections=total_detections,
        average_coverage=average_coverage,
        top_category=top_category,
        damage_labels=[item[0] for item in sorted_categories],
        damage_values=[item[1] for item in sorted_categories],
        severity_labels=list(severity_counts.keys()),
        severity_values=list(severity_counts.values()),
        trend_labels=[monthly_counts[m]["label"] for m in sorted_months],
        trend_values=[monthly_counts[m]["count"] for m in sorted_months],
        coverage_labels=[item["label"] for item in recent_coverage],
        coverage_values=[item["coverage"] for item in recent_coverage],
        recent_inspections=inspections[::-1][:10],
    )


@app.route("/download-damage-analytics")
@roles_required(ROLE_CIVIL_ENGINEER, ROLE_MANAGER)
def download_damage_analytics():
    inspections = (
        get_accessible_inspections_query(current_user)
        .order_by(InspectionHistory.inspected_at.desc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Inspection ID",
        "Inspection Date",
        "Infrastructure Type",
        "Location",
        "Workflow Status",
        "Image Filename",
        "Damage Count",
        "Severity",
        "Coverage Percentage",
        "Analysis Status",
        "Latitude",
        "Longitude",
    ])

    for inspection in inspections:
        inspection_date = (
            inspection.inspected_at.strftime("%d-%m-%Y %I:%M %p")
            if inspection.inspected_at
            else "N/A"
        )
        writer.writerow([
            inspection.id,
            inspection_date,
            inspection.infrastructure_type or "Road",
            inspection.location_name or (inspection.asset.location if inspection.asset else "N/A"),
            inspection.workflow_status,
            inspection.filename,
            inspection.detection_count or 0,
            inspection.severity or "Not Assessed",
            inspection.coverage_percent,
            inspection.analysis_status or "N/A",
            inspection.latitude,
            inspection.longitude,
        ])

    buffer = io.BytesIO(output.getvalue().encode("utf-8-sig"))
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="InfraScan_Damage_Analytics.csv",
        mimetype="text/csv",
    )


@app.route("/download-damage-analytics-excel")
@roles_required(ROLE_CIVIL_ENGINEER, ROLE_MANAGER)
def download_damage_analytics_excel():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    inspections = (
        get_accessible_inspections_query(current_user)
        .order_by(InspectionHistory.inspected_at.desc())
        .all()
    )

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Damage Analytics"

    headers = [
        "Inspection ID",
        "Inspection Date",
        "Infrastructure Type",
        "Location",
        "Workflow Status",
        "Image Filename",
        "Damage Count",
        "Severity",
        "Coverage Percentage",
        "Analysis Status",
        "Latitude",
        "Longitude",
    ]
    sheet.append(headers)

    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="24476B", end_color="24476B", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")

    for inspection in inspections:
        inspection_date = (
            inspection.inspected_at.strftime("%d-%m-%Y %I:%M %p")
            if inspection.inspected_at
            else "N/A"
        )
        sheet.append([
            inspection.id,
            inspection_date,
            inspection.infrastructure_type or "Road",
            inspection.location_name or (inspection.asset.location if inspection.asset else "N/A"),
            inspection.workflow_status,
            inspection.filename,
            inspection.detection_count or 0,
            inspection.severity or "Not Assessed",
            inspection.coverage_percent,
            inspection.analysis_status or "N/A",
            inspection.latitude,
            inspection.longitude,
        ])

    for column in sheet.columns:
        max_length = max(len(str(cell.value or "")) for cell in column)
        sheet.column_dimensions[column[0].column_letter].width = min(max_length + 3, 35)

    buffer = io.BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="InfraScan_Damage_Analytics.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


# --------------------------------------------------
# MANAGEMENT REPORTS (INFRASTRUCTURE MANAGER & ADMIN)
# --------------------------------------------------

@app.route("/download-management-report")
@roles_required(ROLE_MANAGER)
def download_management_report():
    assets_list = InfrastructureAsset.query.all()
    inspections = InspectionHistory.query.order_by(InspectionHistory.id.desc()).all()
    tasks = MaintenanceTask.query.order_by(MaintenanceTask.id.desc()).all()
    assignments = InspectionAssignment.query.all()

    total_est_cost = sum(t.estimated_cost or 0 for t in tasks)
    total_act_cost = sum(t.actual_cost or 0 for t in tasks)
    completed_tasks = sum(1 for t in tasks if t.status == "Completed")
    verified_tasks = sum(1 for t in tasks if t.completion_verified)
    approved_tasks = sum(1 for t in tasks if t.approval_status == "Approved")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("<b>InfraScan - Infrastructure Management Report</b>", styles["Title"]),
        Spacer(1, 14),
        Paragraph(
            f"Generated by: {current_user.display_name()} ({get_role_label(current_user.role)}) · "
            f"Date: {datetime.utcnow().strftime('%d-%m-%Y %H:%M UTC')}",
            styles["Normal"],
        ),
        Spacer(1, 16),
        Paragraph("<b>1. Executive Portfolio Summary</b>", styles["Heading2"]),
    ]

    summary_rows = [
        ["Metric", "Value"],
        ["Total Registered Infrastructure Assets", str(len(assets_list))],
        ["Poor / Critical Condition Assets", str(sum(1 for a in assets_list if a.condition in ("Poor", "Critical")))],
        ["Total Inspections Recorded", str(len(inspections))],
        ["Validated Engineering Assessments", str(sum(1 for i in inspections if i.workflow_status in ("Validated", "Maintenance Assigned", "Completed")))],
        ["Inspection Tasks Assigned", str(len(assignments))],
        ["Maintenance Work Orders (Approved / Total)", f"{approved_tasks} / {len(tasks)}"],
        ["Completed / Verified Repairs", f"{completed_tasks} / {verified_tasks} verified"],
        ["Total Estimated Maintenance Cost", f"${total_est_cost:,.2f}"],
        ["Total Actual Maintenance Cost", f"${total_act_cost:,.2f}"],
    ]
    tbl = Table(summary_rows, colWidths=[260, 200])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>2. Infrastructure Asset Conditions</b>", styles["Heading2"]))
    if assets_list:
        asset_rows = [["ID", "Asset Name", "Type", "Location", "Condition"]]
        for a in assets_list[:25]:
            asset_rows.append([f"#{a.id}", a.asset_name, a.asset_type, a.location, a.condition])
        atbl = Table(asset_rows, colWidths=[45, 130, 85, 130, 70])
        atbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(atbl)
    else:
        story.append(Paragraph("No assets registered.", styles["Normal"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>3. Maintenance Work Orders Summary</b>", styles["Heading2"]))
    if tasks:
        task_rows = [["WO #", "Inspection", "Priority", "Approval", "Status", "Cost (Est / Act)"]]
        for t in tasks[:25]:
            cost_txt = f"${t.estimated_cost or 0:,.0f} / ${t.actual_cost or 0:,.0f}"
            task_rows.append([f"#{t.id}", f"#{t.inspection_id}", t.priority, t.approval_status, t.status, cost_txt])
        ttbl = Table(task_rows, colWidths=[45, 65, 85, 95, 80, 90])
        ttbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(ttbl)
    else:
        story.append(Paragraph("No maintenance work orders created yet.", styles["Normal"]))

    doc.build(story)
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="InfraScan_Management_Report.pdf",
        mimetype="application/pdf",
    )


@app.route("/download-management-report/excel")
@roles_required(ROLE_MANAGER)
def download_management_report_excel():
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws_assets = wb.active
    ws_assets.title = "Assets"
    ws_assets.append(["ID", "Asset Name", "Type", "Location", "Condition", "Material", "Department", "Frequency"])
    for c in ws_assets[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill(start_color="24476B", end_color="24476B", fill_type="solid")
    for a in InfrastructureAsset.query.all():
        ws_assets.append([a.id, a.asset_name, a.asset_type, a.location, a.condition, a.material_type, a.department, a.inspection_frequency])

    ws_wo = wb.create_sheet("Work Orders")
    ws_wo.append(["Task ID", "Inspection ID", "Priority", "Approval Status", "Status", "Verified", "Assigned To", "Materials", "Equipment", "Estimated Cost", "Actual Cost"])
    for c in ws_wo[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill(start_color="24476B", end_color="24476B", fill_type="solid")
    for t in MaintenanceTask.query.all():
        ws_wo.append([t.id, t.inspection_id, t.priority, t.approval_status, t.status, "Yes" if t.completion_verified else "No", t.assigned_to or "", t.materials_used or "", t.equipment_used or "", t.estimated_cost, t.actual_cost])

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="InfraScan_Management_Report.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


# --------------------------------------------------
# MAINTENANCE DASHBOARD
# --------------------------------------------------

@app.route("/maintenance-dashboard")
@roles_required(ROLE_MAINTENANCE, ROLE_MANAGER)
def maintenance_dashboard():
    tasks = (
        get_accessible_tasks_query(current_user)
        .order_by(MaintenanceTask.created_at.desc(), MaintenanceTask.id.desc())
        .all()
    )

    total_tasks = len(tasks)
    status_counts = {
        "Pending": sum(1 for t in tasks if t.status == "Pending"),
        "Scheduled": sum(1 for t in tasks if t.status == "Scheduled"),
        "In Progress": sum(1 for t in tasks if t.status == "In Progress"),
        "Completed": sum(1 for t in tasks if t.status == "Completed"),
    }
    priority_counts = {
        "Critical": sum(1 for t in tasks if t.priority in ("Critical", "Urgent Engineering Review")),
        "High": sum(1 for t in tasks if t.priority == "High"),
        "Medium": sum(1 for t in tasks if t.priority == "Medium"),
        "Low": sum(1 for t in tasks if t.priority in ("Low", "Routine Monitoring")),
    }
    completion_percent = (
        round((status_counts["Completed"] / total_tasks) * 100, 1)
        if total_tasks
        else 0
    )
    total_estimated_cost = round(sum(t.estimated_cost or 0 for t in tasks), 2)
    total_actual_cost = round(sum(t.actual_cost or 0 for t in tasks), 2)
    verified_count = sum(1 for t in tasks if t.completion_verified)

    inspection_ids = [t.inspection_id for t in tasks]
    inspections = (
        InspectionHistory.query.filter(InspectionHistory.id.in_(inspection_ids)).all()
        if inspection_ids
        else []
    )
    inspection_lookup = {insp.id: insp for insp in inspections}
    task_rows = [
        {
            "task": task,
            "inspection": inspection_lookup.get(task.inspection_id),
            "photos": safe_json_load(task.repair_photos_json, []),
        }
        for task in tasks
    ]

    return render_template(
        "maintenance_dashboard.html",
        total_tasks=total_tasks,
        status_counts=status_counts,
        priority_counts=priority_counts,
        completion_percent=completion_percent,
        total_estimated_cost=total_estimated_cost,
        total_actual_cost=total_actual_cost,
        verified_count=verified_count,
        task_rows=task_rows,
    )


# --------------------------------------------------
# INSPECTION REPORTS (PDF, CSV, EXCEL)
# --------------------------------------------------

@app.route("/download-inspection-report/<int:inspection_id>")
@login_required
def download_inspection_report(inspection_id):
    inspection = db.get_or_404(InspectionHistory, inspection_id)
    if not can_access_inspection(current_user, inspection):
        return _forbidden_response([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN])

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("<b>InfraScan - Infrastructure Inspection &amp; Engineering Report</b>", styles["Title"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>1. Inspection &amp; Asset Information</b>", styles["Heading2"]))
    inspection_date = (
        inspection.inspected_at.strftime("%d-%m-%Y %I:%M %p")
        if inspection.inspected_at
        else "N/A"
    )
    inspector_name = inspection.inspector.display_name() if inspection.inspector else f"User #{inspection.user_id}"
    asset_label = (
        f"{inspection.asset.asset_name} ({inspection.asset.asset_type})"
        if inspection.asset
        else (inspection.infrastructure_type or "Road")
    )
    location_label = inspection.location_name or (inspection.asset.location if inspection.asset else "N/A")
    reviewer_label = inspection.reviewed_by.display_name() if inspection.reviewed_by else "Pending Review"

    details = [
        ["Inspection ID", str(inspection.id)],
        ["Infrastructure Asset / Type", asset_label],
        ["Location", location_label],
        ["Inspector", inspector_name],
        ["Inspection Date", inspection_date],
        ["Workflow Status", inspection.workflow_status or "Submitted"],
        ["Reviewed By", reviewer_label],
        ["Analysis Status", inspection.analysis_status or "N/A"],
        ["Model Version", inspection.model_version or "v3.0 Multi-Model"],
        ["Damage Count", str(inspection.detection_count or 0)],
        ["Severity", inspection.severity or "N/A"],
        ["Damage Coverage", f"{inspection.coverage_percent or 0:.4f}%"],
        ["Latitude / Longitude", f"{inspection.latitude or 'N/A'} , {inspection.longitude or 'N/A'}"],
        ["Coordinate Source", inspection.coordinate_source or "N/A"],
    ]

    details_table = Table(details, colWidths=[165, 295])
    details_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(details_table)
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>2. Inspection Image</b>", styles["Heading2"]))
    image_path = os.path.join(app.config["UPLOAD_FOLDER"], inspection.filename)
    if os.path.isfile(image_path):
        try:
            story.append(ReportImage(image_path, width=4.5 * inch, height=3 * inch, kind="proportional"))
        except Exception:
            story.append(Paragraph("Inspection image could not be embedded.", styles["Normal"]))
    else:
        story.append(Paragraph("Inspection image not found.", styles["Normal"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>3. YOLO Detection Results</b>", styles["Heading2"]))
    detections = safe_json_load(inspection.detections_json, [])
    if isinstance(detections, list) and detections:
        detection_rows = [["Damage", "Category", "Confidence"]]
        for index, detection in enumerate(detections, start=1):
            if isinstance(detection, dict):
                damage_name = (
                    detection.get("class_name")
                    or detection.get("class")
                    or detection.get("name")
                    or "Unknown"
                )
                conf = f"{detection.get('confidence', 'N/A')}%"
                detection_rows.append([f"Detection {index}", str(damage_name), conf])
            else:
                detection_rows.append([f"Detection {index}", str(detection), "N/A"])
        detection_table = Table(detection_rows, colWidths=[110, 240, 110])
        detection_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7),
        ]))
        story.append(detection_table)
    else:
        story.append(Paragraph("No detailed detection records available.", styles["Normal"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>4. ResNet18 Classification Results</b>", styles["Heading2"]))
    classifications = safe_json_load(inspection.classifications_json, [])
    if isinstance(classifications, list) and classifications:
        for index, result in enumerate(classifications, start=1):
            if isinstance(result, dict):
                story.append(
                    Paragraph(
                        f"Region {index}: {result.get('predicted_class_name', 'Unknown')} "
                        f"(Confidence: {result.get('classification_confidence', 'N/A')}%)",
                        styles["Normal"],
                    )
                )
            else:
                story.append(Paragraph(f"Result {index}: {result}", styles["Normal"]))
    else:
        story.append(Paragraph("No classification details available.", styles["Normal"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>5. Geometry Measurements</b>", styles["Heading2"]))
    geometry = safe_json_load(inspection.geometry_json, {})
    if isinstance(geometry, dict) and geometry:
        for key, value in geometry.items():
            story.append(Paragraph(f"<b>{key}:</b> {value}", styles["Normal"]))
    else:
        story.append(Paragraph("No geometry measurements available.", styles["Normal"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>6. Observations &amp; Engineering Assessment</b>", styles["Heading2"]))
    story.append(Paragraph(f"<b>Inspector Observations:</b> {inspection.inspector_notes or 'None recorded.'}", styles["Normal"]))
    story.append(Paragraph(f"<b>Engineer Comments:</b> {inspection.engineer_comments or 'Pending review.'}", styles["Normal"]))
    story.append(Paragraph(f"<b>Structural Assessment:</b> {inspection.structural_assessment or 'Pending review.'}", styles["Normal"]))
    story.append(Paragraph(f"<b>Repair Recommendations:</b> {inspection.repair_recommendation or 'Pending review.'}", styles["Normal"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>7. Report Disclaimer</b>", styles["Heading2"]))
    story.append(
        Paragraph(
            "This report contains AI-generated inspection results combined with engineering workflow records. "
            "Image-based severity and geometric estimates must be validated by qualified civil engineers before structural decisions.",
            styles["Normal"],
        )
    )

    doc.build(story)
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"InfraScan_Inspection_{inspection.id}.pdf",
        mimetype="application/pdf",
    )


@app.route("/download-inspection-report/<int:inspection_id>/csv")
@login_required
def download_inspection_report_csv(inspection_id):
    inspection = db.get_or_404(InspectionHistory, inspection_id)
    if not can_access_inspection(current_user, inspection):
        return _forbidden_response([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN])

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Field", "Value"])
    writer.writerow(["Inspection ID", inspection.id])
    writer.writerow(["Infrastructure Type", inspection.infrastructure_type or "Road"])
    writer.writerow(["Location", inspection.location_name or (inspection.asset.location if inspection.asset else "N/A")])
    writer.writerow(["Inspector", inspection.inspector.display_name() if inspection.inspector else inspection.user_id])
    writer.writerow(["Inspected At", inspection.inspected_at.isoformat() if inspection.inspected_at else "N/A"])
    writer.writerow(["Workflow Status", inspection.workflow_status])
    writer.writerow(["Severity", inspection.severity])
    writer.writerow(["Detection Count", inspection.detection_count])
    writer.writerow(["Coverage Percent", inspection.coverage_percent])
    writer.writerow(["Inspector Observations", inspection.inspector_notes or ""])
    writer.writerow(["Engineer Comments", inspection.engineer_comments or ""])
    writer.writerow(["Structural Assessment", inspection.structural_assessment or ""])
    writer.writerow(["Repair Recommendation", inspection.repair_recommendation or ""])

    buffer = io.BytesIO(output.getvalue().encode("utf-8-sig"))
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"InfraScan_Inspection_{inspection.id}.csv",
        mimetype="text/csv",
    )


@app.route("/download-inspection-report/<int:inspection_id>/excel")
@login_required
def download_inspection_report_excel(inspection_id):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    inspection = db.get_or_404(InspectionHistory, inspection_id)
    if not can_access_inspection(current_user, inspection):
        return _forbidden_response([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN])

    wb = Workbook()
    ws = wb.active
    ws.title = f"Inspection_{inspection.id}"
    ws.append(["Field", "Value"])
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="24476B", end_color="24476B", fill_type="solid")

    rows = [
        ("Inspection ID", inspection.id),
        ("Infrastructure Type", inspection.infrastructure_type or "Road"),
        ("Location", inspection.location_name or (inspection.asset.location if inspection.asset else "N/A")),
        ("Inspector", inspection.inspector.display_name() if inspection.inspector else inspection.user_id),
        ("Inspected At", inspection.inspected_at.strftime("%d-%m-%Y %I:%M %p") if inspection.inspected_at else "N/A"),
        ("Workflow Status", inspection.workflow_status),
        ("Severity", inspection.severity),
        ("Detection Count", inspection.detection_count),
        ("Coverage Percent", inspection.coverage_percent),
        ("Inspector Observations", inspection.inspector_notes or ""),
        ("Engineer Comments", inspection.engineer_comments or ""),
        ("Structural Assessment", inspection.structural_assessment or ""),
        ("Repair Recommendation", inspection.repair_recommendation or ""),
    ]
    for r in rows:
        ws.append(list(r))

    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 60)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"InfraScan_Inspection_{inspection.id}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


# --------------------------------------------------
# HISTORICAL INSPECTION COMPARISON
# --------------------------------------------------

@app.route("/inspection-comparison", methods=["GET"])
@roles_required(ROLE_CIVIL_ENGINEER, ROLE_MANAGER)
def inspection_comparison():
    inspections = (
        get_accessible_inspections_query(current_user)
        .order_by(InspectionHistory.inspected_at.asc(), InspectionHistory.id.asc())
        .all()
    )

    older_id = request.args.get("older_id", type=int)
    newer_id = request.args.get("newer_id", type=int)

    older_inspection = None
    newer_inspection = None

    if len(inspections) >= 2:
        older_inspection = next((i for i in inspections if i.id == older_id), inspections[0])
        newer_inspection = next((i for i in inspections if i.id == newer_id), inspections[-1])
        if older_inspection.id == newer_inspection.id:
            older_inspection = inspections[0]
            newer_inspection = inspections[-1]

    damage_count_change = None
    coverage_change = None
    severity_change = None
    trend = None

    if older_inspection and newer_inspection:
        damage_count_change = (newer_inspection.detection_count or 0) - (older_inspection.detection_count or 0)
        old_coverage = older_inspection.coverage_percent or 0
        new_coverage = newer_inspection.coverage_percent or 0
        coverage_change = round(new_coverage - old_coverage, 4)
        severity_change = f"{older_inspection.severity or 'N/A'} -> {newer_inspection.severity or 'N/A'}"

        if coverage_change > 0.01:
            trend = "Increased Damage"
        elif coverage_change < -0.01:
            trend = "Decreased Damage"
        else:
            trend = "No Significant Change"

    return render_template(
        "inspection_comparison.html",
        inspections=inspections,
        older_inspection=older_inspection,
        newer_inspection=newer_inspection,
        damage_count_change=damage_count_change,
        coverage_change=coverage_change,
        severity_change=severity_change,
        trend=trend,
    )


# --------------------------------------------------
# BACKEND JSON APIs
# --------------------------------------------------

@app.route("/api/test", methods=["GET"])
def test_api():
    return jsonify({
        "status": "success",
        "message": "InfraScan backend API is working.",
    }), 200


@app.route("/api/assets", methods=["GET"])
@login_required
def api_list_assets():
    assets_list = InfrastructureAsset.query.order_by(InfrastructureAsset.id.desc()).all()
    return jsonify({
        "status": "success",
        "count": len(assets_list),
        "assets": [
            {
                "id": a.id,
                "asset_name": a.asset_name,
                "asset_type": a.asset_type,
                "location": a.location,
                "condition": a.condition,
                "material_type": a.material_type,
                "department": a.department,
                "construction_year": a.construction_year,
                "inspection_frequency": a.inspection_frequency,
            }
            for a in assets_list
        ],
    }), 200


@app.route("/api/inspections", methods=["GET"])
@login_required
def api_list_inspections():
    inspections = (
        get_accessible_inspections_query(current_user)
        .order_by(InspectionHistory.inspected_at.desc(), InspectionHistory.id.desc())
        .all()
    )
    return jsonify({
        "status": "success",
        "count": len(inspections),
        "inspections": [
            {
                "id": i.id,
                "filename": i.filename,
                "infrastructure_type": i.infrastructure_type,
                "location_name": i.location_name,
                "workflow_status": i.workflow_status,
                "severity": i.severity,
                "detection_count": i.detection_count,
                "coverage_percent": i.coverage_percent,
                "inspected_at": i.inspected_at.isoformat() if i.inspected_at else None,
            }
            for i in inspections
        ],
    }), 200


@app.route("/api/maintenance-tasks", methods=["GET"])
@roles_required(ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_CIVIL_ENGINEER)
def api_list_maintenance_tasks():
    tasks = (
        get_accessible_tasks_query(current_user)
        .order_by(MaintenanceTask.created_at.desc())
        .all()
    )
    return jsonify({
        "status": "success",
        "count": len(tasks),
        "tasks": [
            {
                "id": t.id,
                "inspection_id": t.inspection_id,
                "priority": t.priority,
                "approval_status": t.approval_status,
                "status": t.status,
                "completion_verified": bool(t.completion_verified),
                "assigned_to": t.assigned_to,
                "assigned_to_user_id": t.assigned_to_user_id,
                "materials_used": t.materials_used,
                "equipment_used": t.equipment_used,
                "estimated_cost": t.estimated_cost,
                "actual_cost": t.actual_cost,
                "recommendation": t.recommendation,
                "repair_details": t.repair_details,
                "notes": t.notes,
                "repair_photos": safe_json_load(t.repair_photos_json, []),
            }
            for t in tasks
        ],
    }), 200


@app.route("/api/inspection/<int:inspection_id>", methods=["GET"])
@login_required
def inspection_result_api(inspection_id):
    inspection = db.session.get(InspectionHistory, inspection_id)
    if inspection is None:
        return jsonify({"status": "error", "message": "Inspection not found."}), 404
    if not can_access_inspection(current_user, inspection):
        return jsonify({"status": "error", "message": "Forbidden: insufficient role permissions."}), 403

    return jsonify({
        "status": "success",
        "inspection_id": inspection.id,
        "filename": inspection.filename,
        "infrastructure_type": inspection.infrastructure_type,
        "location_name": inspection.location_name,
        "workflow_status": inspection.workflow_status,
        "inspector_notes": inspection.inspector_notes,
        "engineer_review": {
            "reviewed_by": inspection.reviewed_by.display_name() if inspection.reviewed_by else None,
            "reviewed_at": inspection.reviewed_at.isoformat() if inspection.reviewed_at else None,
            "engineer_comments": inspection.engineer_comments,
            "structural_assessment": inspection.structural_assessment,
            "repair_recommendation": inspection.repair_recommendation,
            "priority_level": inspection.priority_level,
            "manager_review_notes": inspection.manager_review_notes,
        },
        "inspected_at": inspection.inspected_at.isoformat() if inspection.inspected_at else None,
        "yolo": {
            "detection_count": inspection.detection_count or 0,
            "detections": safe_json_load(inspection.detections_json, []),
        },
        "resnet18": {
            "classifications": safe_json_load(inspection.classifications_json, []),
        },
        "severity": {
            "level": inspection.severity or "Not Assessed",
            "coverage_percent": inspection.coverage_percent,
        },
        "geometry": safe_json_load(inspection.geometry_json, {}),
        "quality": safe_json_load(inspection.quality_json, {}),
        "mapping": {
            "latitude": inspection.latitude,
            "longitude": inspection.longitude,
            "coordinate_source": inspection.coordinate_source,
        },
        "analysis_status": inspection.analysis_status,
        "model_version": inspection.model_version,
    }), 200


# --------------------------------------------------
# INITIALIZE DATABASE TABLES & INDEXES
# --------------------------------------------------

with app.app_context():
    migrate_existing_schema()
    for model in [InspectionHistory, MaintenanceTask, Notification]:
        for index in model.__table__.indexes:
            index.create(bind=db.engine, checkfirst=True)


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
