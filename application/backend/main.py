
from fastapi import (
    FastAPI, HTTPException, Depends, status, UploadFile, File, Form, Body, Query
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy.orm import Session
from sqlalchemy import or_, text
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from database import SessionLocal
from models import (
    Asset, UploadedImage, MaintenanceRecord, AssetAssignment,
    InspectionAssignment, EngineeringReview,
)
from user_models import User, AuditLog, Notification
from auth_routes import router as auth_router
from auth_dependencies import get_current_user, get_current_admin
from rbac import OFFICIAL_ROLES, PERMISSIONS, canonical_role, has_permission, permissions_for_role, require_permission

from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import date, datetime, time, timezone
from uuid import uuid4
from PIL import Image, ImageOps, UnidentifiedImageError
import numpy as np
import io
import sys
import os
import json
import math
import shutil
import tempfile
from collections import Counter, defaultdict
from contextlib import asynccontextmanager

# Add ML directory and project root to sys.path so ML pipeline modules can be imported
ML_DIR = Path(__file__).resolve().parent.parent / "ml"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
for p in (str(PROJECT_ROOT), str(ML_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from quality_assessment import assess_image_quality
    from classification import predict_crack
    from detection import detect_damage
    from segmentation import segment_crack
    from geometry import extract_crack_geometry, visualize_geometry
    from severity import assess_damage_severity
    from explainability import generate_gradcam, generate_gradcam_pp, generate_saliency, ExplainabilityUnavailable
    from evaluation import get_evaluation_summary
    from analysis_result import build_analysis_result
    HAS_ML = True
except ImportError as err:
    HAS_ML = False
    print(f"Warning: ML modules not fully loaded in backend: {err}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Do no database work on normal starts. A pending crash journal is the only
    # trigger for this guarded recovery read.
    results_dir = Path(__file__).resolve().parent / "uploads" / "ml_results"
    if results_dir.is_dir() and any(results_dir.glob(".*-backup-*")):
        import logging
        logger = logging.getLogger("infrascan")
        db = SessionLocal()
        try:
            result = recover_interrupted_inspections(db, results_dir)
            if result["unknown"]:
                raise RuntimeError("Inspection recovery found an unrecognized journal; startup stopped safely.")
            if result["restored"] or result["finalized"]:
                logger.info("Recovered interrupted inspection artifact journals: restored=%d finalized=%d", result["restored"], result["finalized"])
        finally:
            db.close()
    yield


app = FastAPI(title="InfraScan API", lifespan=lifespan)

app.include_router(auth_router)

# CORS origins: in Docker the nginx reverse-proxy sends same-origin requests
# (the browser talks to nginx, which forwards to the backend as a server-side
# call), so the browser itself never performs a cross-origin request.  During
# local development Vite runs on a different port, so we allow that origin.
# CORS_ORIGINS env var can be set to override for other environments.
_cors_origins_env = os.getenv("CORS_ORIGINS", "")
_cors_origins = [o.strip() for o in _cors_origins_env.split(",") if o.strip()] or ["http://localhost:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Accept", "Authorization", "Content-Type"],
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    # These headers protect API responses. Swagger's HTML shell uses inline
    # scripts, so leave its CSP to the documentation/deployment host.
    if request.url.path not in {"/docs", "/redoc", "/docs/oauth2-redirect"}:
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
        )
    # Do not advertise HSTS for local HTTP. A TLS terminator should emit HSTS
    # on the externally served HTTPS response.
    if request.url.scheme == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response


# ---------------- DATABASE ----------------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- REQUEST SCHEMA ----------------

class AssetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: str = Field(min_length=1, max_length=50)
    location: str = Field(min_length=1, max_length=200)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class MaintenanceCreate(BaseModel):
    asset_id: int = Field(gt=0)
    inspection_id: Optional[int] = Field(default=None, gt=0)
    priority: str = Field(pattern="^(Critical Priority|High Priority|Medium Priority|Low Priority|Requires Manual Review)$")
    priority_score: Optional[int] = Field(default=None, ge=0, le=100)
    priority_reasons: Optional[List[str]] = None
    provisional: bool = True
    recommendation: str = Field(min_length=1, max_length=500)
    scheduled_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=2000)


class MaintenanceUpdate(BaseModel):
    status: Optional[str] = Field(default=None, pattern="^(Pending|Scheduled|In Progress|Completed|Deferred)$")
    scheduled_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=2000)
    follow_up_inspection_id: Optional[int] = Field(default=None, gt=0)


class InspectorAssignmentRequest(BaseModel):
    inspector_user_id: int = Field(gt=0)


class EngineeringReviewCreate(BaseModel):
    decision: str = Field(pattern="^(Approved|Rejected|Requires Changes)$")
    comments: Optional[str] = Field(default=None, max_length=4000)


class MaintenanceAssignmentRequest(BaseModel):
    maintenance_engineer_user_id: int = Field(gt=0)


class AdminUserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str


class AdminUserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    role: Optional[str] = None


class AdminUserStatus(BaseModel):
    is_active: bool


def _validate_coordinates(latitude: Optional[float], longitude: Optional[float]) -> None:
    if (latitude is None) != (longitude is None):
        raise HTTPException(status_code=422, detail="Latitude and longitude must both be provided or both be empty")
    if latitude is not None and (not math.isfinite(latitude) or not math.isfinite(longitude)):
        raise HTTPException(status_code=422, detail="Coordinates must be finite numbers")
    if latitude is not None and not -90 <= latitude <= 90:
        raise HTTPException(status_code=422, detail="Latitude must be between -90 and 90")
    if longitude is not None and not -180 <= longitude <= 180:
        raise HTTPException(status_code=422, detail="Longitude must be between -180 and 180")


# ---------------- HEALTH CHECK ----------------

@app.get("/health", tags=["General"])
def health_check():
    return {"status": "healthy", "project": "InfraScan"}


@app.get("/admin/system/health", tags=["System Administration"])
def get_system_health(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system.health.view")),
):
    """Expose operational health details to administrators only."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database health check failed")
    return {
        "status": "healthy",
        "api": "healthy",
        "database": "healthy",
        "ml_pipeline_modules": "loaded" if HAS_ML else "unavailable",
    }


# ---------------- USER PROFILE ----------------

@app.get("/auth/me", tags=["Authentication"])
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "role": canonical_role(current_user.role) or current_user.role,
        "permissions": sorted(permissions_for_role(current_user.role)),
        "is_active": getattr(current_user, "is_active", True),
    }


@app.get("/notifications", tags=["Notifications"])
def list_notifications(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.query(Notification, UploadedImage.image_id).outerjoin(
        UploadedImage, Notification.inspection_id == UploadedImage.id
    ).filter(Notification.user_id == current_user.id).order_by(
        Notification.created_at.desc(), Notification.id.desc()
    ).limit(limit).all()
    unread = db.query(Notification).filter(Notification.user_id == current_user.id, Notification.read_at.is_(None)).count()
    items = []
    for notification, image_id in rows:
        target = f"/history?image_id={image_id}" if image_id else (f"/assets/{notification.asset_id}" if notification.asset_id else "/dashboard")
        items.append({"id": notification.id, "kind": notification.kind, "message": notification.message,
                      "asset_id": notification.asset_id, "inspection_id": notification.inspection_id,
                      "created_at": notification.created_at, "read": notification.read_at is not None, "url": target})
    return {"unread_count": unread, "items": items}


@app.patch("/notifications/{notification_id}/read", tags=["Notifications"])
def mark_notification_read(notification_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    row = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    if row.read_at is None:
        row.read_at = datetime.now(timezone.utc)
        db.commit()
    return {"read": True, "id": row.id}


@app.post("/notifications/read-all", tags=["Notifications"])
def mark_all_notifications_read(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.read_at.is_(None)).update({Notification.read_at: datetime.now(timezone.utc)}, synchronize_session=False)
    db.commit()
    return {"read_all": True}


def _user_admin_dict(user: User):
    return {"id": user.id, "name": user.name, "email": user.email,
            "role": canonical_role(user.role) or user.role,
            "stored_role": user.role, "is_active": getattr(user, "is_active", True),
            "created_at": user.created_at}


@app.get("/admin/roles", tags=["User Administration"])
def get_roles(current_user: User = Depends(require_permission("roles.manage"))):
    return {"roles": list(OFFICIAL_ROLES), "permissions": sorted(PERMISSIONS),
            "matrix": {role: sorted(permissions_for_role(role)) for role in OFFICIAL_ROLES}}


@app.get("/admin/users", tags=["User Administration"])
def list_users(db: Session = Depends(get_db), current_user: User = Depends(require_permission("users.view"))):
    return [_user_admin_dict(user) for user in db.query(User).order_by(User.id).all()]


@app.post("/admin/users", status_code=201, tags=["User Administration"])
def create_user(payload: AdminUserCreate, db: Session = Depends(get_db), current_user: User = Depends(require_permission("users.create"))):
    from auth_utils import hash_password
    role = canonical_role(payload.role)
    if role not in OFFICIAL_ROLES:
        raise HTTPException(status_code=422, detail="Choose one of the five official roles")
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email is already registered")
    user = User(name=payload.name.strip(), email=email, hashed_password=hash_password(payload.password), role=role, is_active=True)
    db.add(user)
    db.flush()
    db.add(AuditLog(actor_user_id=current_user.id, target_user_id=user.id, action="user.created", details={"role": role}))
    db.commit()
    db.refresh(user)
    return _user_admin_dict(user)


@app.patch("/admin/users/{user_id}", tags=["User Administration"])
def update_user(user_id: int, payload: AdminUserUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_permission("users.update"))):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    changes = {}
    if payload.role is not None:
        if user.id == current_user.id:
            raise HTTPException(status_code=403, detail="You cannot change your own role")
        if not has_permission(current_user, "roles.manage"):
            raise HTTPException(status_code=403, detail="Role management permission required")
        role = canonical_role(payload.role)
        if role not in OFFICIAL_ROLES:
            raise HTTPException(status_code=422, detail="Choose one of the five official roles")
        changes["role"] = {"from": user.role, "to": role}
        user.role = role
    if payload.name is not None:
        user.name = payload.name.strip()
        changes.setdefault("updated_fields", []).append("name")
    if payload.email is not None:
        email = payload.email.strip().lower()
        duplicate = db.query(User).filter(User.email == email, User.id != user.id).first()
        if duplicate:
            raise HTTPException(status_code=409, detail="Email is already registered")
        user.email = email
        changes.setdefault("updated_fields", []).append("email")
    db.add(AuditLog(actor_user_id=current_user.id, target_user_id=user.id, action="user.updated", details=changes))
    db.commit()
    db.refresh(user)
    return _user_admin_dict(user)


@app.patch("/admin/users/{user_id}/status", tags=["User Administration"])
def update_user_status(user_id: int, payload: AdminUserStatus, db: Session = Depends(get_db), current_user: User = Depends(require_permission("users.deactivate"))):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id and not payload.is_active:
        raise HTTPException(status_code=403, detail="You cannot deactivate your own account")
    if not payload.is_active and canonical_role(user.role) == "Administrator":
        other_admins = db.query(User).filter(User.id != user.id, User.is_active.is_(True)).all()
        if not any(canonical_role(item.role) == "Administrator" for item in other_admins):
            raise HTTPException(status_code=409, detail="Cannot deactivate the last active administrator")
    user.is_active = payload.is_active
    db.add(AuditLog(actor_user_id=current_user.id, target_user_id=user.id,
                    action="user.activated" if payload.is_active else "user.deactivated",
                    details={"is_active": payload.is_active}))
    db.commit()
    return _user_admin_dict(user)


@app.get("/admin/audit-logs", tags=["User Administration"])
def get_audit_logs(limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db), current_user: User = Depends(require_permission("audit_logs.view"))):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [{"id": row.id, "actor_user_id": row.actor_user_id, "target_user_id": row.target_user_id,
             "action": row.action, "details": row.details, "created_at": row.created_at} for row in rows]


def _is_inspector(user: User) -> bool:
    return canonical_role(user.role) == "Infrastructure Inspector"


def _is_maintenance_engineer(user: User) -> bool:
    return canonical_role(user.role) == "Maintenance Engineer"


def _assigned_maintenance_asset_ids(db: Session, engineer_id: int):
    return db.query(MaintenanceRecord.asset_id).filter(
        MaintenanceRecord.assignee_user_id == engineer_id
    ).distinct()


def _has_asset_access(db: Session, user: User, asset_id: int) -> bool:
    if _is_maintenance_engineer(user):
        return db.query(MaintenanceRecord.id).filter(
            MaintenanceRecord.asset_id == asset_id,
            MaintenanceRecord.assignee_user_id == user.id,
        ).first() is not None
    if not _is_inspector(user):
        return True
    direct = db.query(AssetAssignment.id).filter(
        AssetAssignment.asset_id == asset_id,
        AssetAssignment.inspector_user_id == user.id,
    ).first()
    if direct:
        return True
    through_inspection = (
        db.query(InspectionAssignment.id)
        .join(UploadedImage, InspectionAssignment.inspection_id == UploadedImage.id)
        .filter(UploadedImage.asset_id == asset_id, InspectionAssignment.inspector_user_id == user.id)
        .first()
    )
    return bool(through_inspection)


def _ensure_asset_access(db: Session, asset_id: int, user: User, *, upload: bool = False) -> None:
    if _is_maintenance_engineer(user):
        if not _has_asset_access(db, user, asset_id):
            raise HTTPException(status_code=403, detail="Asset is not associated with this Engineer's maintenance assignments")
        return
    if not _is_inspector(user):
        return
    assigned = db.query(AssetAssignment.id).filter(
        AssetAssignment.asset_id == asset_id,
        AssetAssignment.inspector_user_id == user.id,
    ).first()
    if not assigned:
        message = "Asset must be explicitly assigned before an Inspector can upload images" if upload else "Asset is not assigned to this Inspector"
        raise HTTPException(status_code=403, detail=message)


def _ensure_inspection_access(db: Session, record: UploadedImage, user: User) -> None:
    if _is_maintenance_engineer(user):
        if not _has_asset_access(db, user, record.asset_id):
            raise HTTPException(status_code=403, detail="Inspection is not associated with this Engineer's maintenance assignments")
        return
    if not _is_inspector(user):
        return
    assigned_inspection = db.query(InspectionAssignment.id).filter(
        InspectionAssignment.inspection_id == record.id,
        InspectionAssignment.inspector_user_id == user.id,
    ).first()
    assigned_asset = db.query(AssetAssignment.id).filter(
        AssetAssignment.asset_id == record.asset_id,
        AssetAssignment.inspector_user_id == user.id,
    ).first()
    if assigned_inspection or assigned_asset:
        return
    raise HTTPException(status_code=403, detail="Inspection is not assigned to this Inspector")


def _active_user_with_role(db: Session, user_id: int, role: str) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not getattr(user, "is_active", True):
        raise HTTPException(status_code=422, detail="Assigned user must be active")
    if canonical_role(user.role) != role:
        raise HTTPException(status_code=422, detail=f"Assigned user must have the {role} role")
    return user


def _audit(db: Session, actor: User, action: str, details: Dict[str, Any], target_user_id: Optional[int] = None) -> None:
    db.add(AuditLog(actor_user_id=actor.id, target_user_id=target_user_id, action=action, details=details))


def _assigned_asset_ids(db: Session, inspector_id: int):
    explicit_assets = db.query(AssetAssignment.asset_id).filter(AssetAssignment.inspector_user_id == inspector_id)
    inspection_assets = (
        db.query(UploadedImage.asset_id)
        .join(InspectionAssignment, InspectionAssignment.inspection_id == UploadedImage.id)
        .filter(InspectionAssignment.inspector_user_id == inspector_id)
    )
    return explicit_assets.union(inspection_assets)


@app.get("/assignable-users", tags=["Assignments"])
def list_assignable_users(role: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    canonical = canonical_role(role)
    if canonical == "Infrastructure Inspector":
        allowed = has_permission(current_user, "inspections.assign")
    elif canonical == "Maintenance Engineer":
        allowed = has_permission(current_user, "maintenance.assign")
    else:
        raise HTTPException(status_code=422, detail="Only Inspector or Maintenance Engineer assignments are supported")
    if not allowed:
        raise HTTPException(status_code=403, detail="Assignment permission required")
    users = db.query(User).filter(User.is_active.is_(True)).all()
    return [{"id": user.id, "name": user.name, "email": user.email, "role": canonical_role(user.role)}
            for user in users if canonical_role(user.role) == canonical]


@app.get("/assets/assigned", tags=["Assets"])
def get_assigned_assets(db: Session = Depends(get_db), current_user: User = Depends(require_permission("assets.view"))):
    if not _is_inspector(current_user):
        raise HTTPException(status_code=403, detail="This endpoint is for Inspectors")
    return db.query(Asset).filter(Asset.id.in_(_assigned_asset_ids(db, current_user.id))).order_by(Asset.name).all()


@app.get("/inspections/assigned", tags=["Inspections"])
def get_assigned_inspections(db: Session = Depends(get_db), current_user: User = Depends(require_permission("inspections.view"))):
    if not _is_inspector(current_user):
        raise HTTPException(status_code=403, detail="This endpoint is for Inspectors")
    rows = (
        db.query(UploadedImage, Asset)
        .join(InspectionAssignment, InspectionAssignment.inspection_id == UploadedImage.id)
        .join(Asset, Asset.id == UploadedImage.asset_id)
        .filter(InspectionAssignment.inspector_user_id == current_user.id)
        .order_by(UploadedImage.uploaded_at.desc())
        .all()
    )
    return [{
        "id": image.id, "image_id": image.image_id, "asset_id": asset.id,
        "asset_name": asset.name, "asset_location": asset.location,
        "original_filename": image.original_filename, "uploaded_at": image.uploaded_at,
        "inspection_status": _load_saved_analysis(image).get("inspection_status", "pending"),
    } for image, asset in rows]


@app.post("/assets/{asset_id}/assignments", status_code=201, tags=["Assignments"])
def assign_asset(asset_id: int, request: InspectorAssignmentRequest, db: Session = Depends(get_db),
                 current_user: User = Depends(require_permission("inspections.assign"))):
    if not db.query(Asset).filter(Asset.id == asset_id).first():
        raise HTTPException(status_code=404, detail="Asset not found")
    inspector = _active_user_with_role(db, request.inspector_user_id, "Infrastructure Inspector")
    assignment = db.query(AssetAssignment).filter_by(asset_id=asset_id, inspector_user_id=inspector.id).first()
    if assignment is None:
        assignment = AssetAssignment(asset_id=asset_id, inspector_user_id=inspector.id, assigned_by_user_id=current_user.id)
        db.add(assignment)
        _audit(db, current_user, "asset.assigned", {"asset_id": asset_id}, inspector.id)
        db.commit()
        db.refresh(assignment)
    return {"id": assignment.id, "asset_id": asset_id, "inspector_user_id": inspector.id, "assigned_at": assignment.assigned_at}


@app.get("/assets/{asset_id}/assignments", tags=["Assignments"])
def list_asset_assignments(asset_id: int, db: Session = Depends(get_db),
                           current_user: User = Depends(require_permission("inspections.assign"))):
    if not db.query(Asset).filter(Asset.id == asset_id).first():
        raise HTTPException(status_code=404, detail="Asset not found")
    rows = db.query(AssetAssignment, User).join(User, AssetAssignment.inspector_user_id == User.id).filter(AssetAssignment.asset_id == asset_id).all()
    return [{"id": row.id, "asset_id": asset_id, "inspector_user_id": user.id, "inspector_name": user.name,
             "email": user.email, "assigned_at": row.assigned_at} for row, user in rows]


@app.delete("/assets/{asset_id}/assignments/{inspector_user_id}", tags=["Assignments"])
def remove_asset_assignment(asset_id: int, inspector_user_id: int, db: Session = Depends(get_db),
                            current_user: User = Depends(require_permission("inspections.assign"))):
    assignment = db.query(AssetAssignment).filter_by(asset_id=asset_id, inspector_user_id=inspector_user_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Asset assignment not found")
    db.delete(assignment)
    _audit(db, current_user, "asset.assignment_removed", {"asset_id": asset_id}, inspector_user_id)
    db.commit()
    return {"removed": True, "asset_id": asset_id, "inspector_user_id": inspector_user_id}


@app.post("/inspections/{inspection_id}/assignment", status_code=201, tags=["Assignments"])
def assign_inspection(inspection_id: int, request: InspectorAssignmentRequest, db: Session = Depends(get_db),
                      current_user: User = Depends(require_permission("inspections.assign"))):
    inspection = db.query(UploadedImage).filter(UploadedImage.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    inspector = _active_user_with_role(db, request.inspector_user_id, "Infrastructure Inspector")
    assignment = db.query(InspectionAssignment).filter_by(inspection_id=inspection_id).first()
    previous_id = assignment.inspector_user_id if assignment else None
    if assignment is None:
        assignment = InspectionAssignment(inspection_id=inspection_id, inspector_user_id=inspector.id,
                                          assigned_by_user_id=current_user.id)
        db.add(assignment)
        action = "inspection.assigned"
    else:
        assignment.inspector_user_id = inspector.id
        assignment.assigned_by_user_id = current_user.id
        assignment.assigned_at = datetime.now(timezone.utc)
        action = "inspection.reassigned" if previous_id != inspector.id else "inspection.assignment_confirmed"
    _audit(db, current_user, action, {"inspection_id": inspection_id, "previous_inspector_user_id": previous_id}, inspector.id)
    db.commit()
    db.refresh(assignment)
    return {"inspection_id": inspection_id, "inspector_user_id": inspector.id, "assigned_at": assignment.assigned_at}


@app.delete("/inspections/{inspection_id}/assignment", tags=["Assignments"])
def remove_inspection_assignment(inspection_id: int, db: Session = Depends(get_db),
                                 current_user: User = Depends(require_permission("inspections.assign"))):
    assignment = db.query(InspectionAssignment).filter_by(inspection_id=inspection_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Inspection assignment not found")
    inspector_id = assignment.inspector_user_id
    db.delete(assignment)
    _audit(db, current_user, "inspection.assignment_removed", {"inspection_id": inspection_id}, inspector_id)
    db.commit()
    return {"removed": True, "inspection_id": inspection_id, "inspector_user_id": inspector_id}


@app.get("/inspections/{inspection_id}/assignment", tags=["Assignments"])
def get_inspection_assignment(inspection_id: int, db: Session = Depends(get_db),
                              current_user: User = Depends(require_permission("inspections.assign"))):
    assignment = db.query(InspectionAssignment).filter_by(inspection_id=inspection_id).first()
    if not assignment:
        return None
    inspector = db.query(User).filter(User.id == assignment.inspector_user_id).first()
    return {"inspection_id": inspection_id, "inspector_user_id": inspector.id if inspector else None,
            "inspector_name": inspector.name if inspector else None, "assigned_at": assignment.assigned_at}


# ---------------- VIEW ALL ASSETS ----------------

@app.get("/assets", tags=["Assets"])
def get_assets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("assets.view"))
):
    query = db.query(Asset)
    if _is_inspector(current_user):
        query = query.filter(Asset.id.in_(_assigned_asset_ids(db, current_user.id)))
    elif _is_maintenance_engineer(current_user):
        query = query.filter(Asset.id.in_(_assigned_maintenance_asset_ids(db, current_user.id)))
    return query.order_by(Asset.name.asc()).all()


# ---------------- VIEW ONE ASSET ----------------

@app.get("/assets/{asset_id}", tags=["Assets"])
def get_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("assets.view"))
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()

    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    _ensure_asset_access(db, asset_id, current_user)

    return asset


# ---------------- CREATE ASSET ----------------

@app.post(
    "/assets",
    status_code=status.HTTP_201_CREATED,
    tags=["Assets"]
)
def create_asset(
    new_asset: AssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("assets.create"))
):

    _validate_coordinates(new_asset.latitude, new_asset.longitude)

    asset = Asset(
        name=new_asset.name.strip(),
        type=new_asset.type.strip(),
        location=new_asset.location.strip(),
        latitude=new_asset.latitude,
        longitude=new_asset.longitude,
        updated_at=datetime.now(timezone.utc),
    )

    db.add(asset)
    db.flush()
    if _is_inspector(current_user):
        db.add(AssetAssignment(
            asset_id=asset.id,
            inspector_user_id=current_user.id,
            assigned_by_user_id=current_user.id,
        ))
    db.commit()
    db.refresh(asset)
    return asset


# ---------------- UPDATE ASSET ----------------

@app.put("/assets/{asset_id}", tags=["Assets"])
def update_asset(
    asset_id: int,
    updated_asset: AssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("assets.update"))
):

    asset = db.query(Asset).filter(Asset.id == asset_id).first()

    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    fields_set = getattr(updated_asset, "model_fields_set", None)
    if fields_set is None:
        fields_set = getattr(updated_asset, "__fields_set__", set())
    latitude = updated_asset.latitude if "latitude" in fields_set else asset.latitude
    longitude = updated_asset.longitude if "longitude" in fields_set else asset.longitude
    _validate_coordinates(latitude, longitude)

    asset.name = updated_asset.name.strip()
    asset.type = updated_asset.type.strip()
    asset.location = updated_asset.location.strip()
    asset.latitude = latitude
    asset.longitude = longitude
    asset.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(asset)
    return asset


# ---------------- DELETE ASSET ----------------

@app.delete("/assets/{asset_id}", tags=["Assets"])
def delete_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_permission("assets.delete"))
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()

    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    db.delete(asset)
    db.commit()

    return {"message": "Asset deleted successfully", "id": asset_id}


# ---------------- IMAGE DIRECTORIES ----------------

BASE_DIR = Path(__file__).resolve().parent
ORIGINAL_DIR = BASE_DIR / "uploads" / "originals"
PROCESSED_DIR = BASE_DIR / "uploads" / "processed"

ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png"}


# ---------------- IMAGE UPLOAD ----------------

@app.post(
    "/images/upload",
    status_code=status.HTTP_201_CREATED,
    tags=["Images"]
)
async def upload_image(
    asset_id: int = Form(...),
    inspection_id: Optional[int] = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("images.upload"))
):
    original_path = None
    processed_path = None
    files_created = False

    try:
        asset = db.query(Asset).filter(Asset.id == asset_id).first()
        if asset is None:
            raise HTTPException(status_code=404, detail="Asset not found")
        _ensure_asset_access(db, asset_id, current_user, upload=True)
        parent_inspection = None
        if inspection_id is not None:
            parent_inspection = db.query(UploadedImage).filter(UploadedImage.id == inspection_id).first()
            if parent_inspection is None:
                raise HTTPException(status_code=404, detail="Inspection not found")
            if parent_inspection.asset_id != asset_id:
                raise HTTPException(status_code=400, detail="Inspection does not belong to the selected asset")
            _ensure_inspection_access(db, parent_inspection, current_user)

        if file.content_type not in ALLOWED_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Only JPG and PNG images are allowed"
            )

        content = await file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(status_code=400, detail="Empty file")

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Image must be 10 MB or smaller"
            )

        # Validate using Image Quality Assessment module
        qa_data = None
        if HAS_ML:
            qa_res = assess_image_quality(content)
            if not qa_res.get("is_valid", False):
                raise HTTPException(
                    status_code=400,
                    detail=f"Image quality check failed: {qa_res.get('reason', 'Invalid image')}"
                )
            original_format = qa_res.get("format", "JPEG")
            qa_data = {
                "status": qa_res.get("status", "PASSED"),
                "reason": qa_res.get("reason", "Criteria met"),
                "brightness": qa_res.get("brightness", 0.0),
                "contrast": qa_res.get("contrast", 0.0),
                "sharpness": qa_res.get("sharpness", 0.0),
            }
        else:
            try:
                with Image.open(io.BytesIO(content)) as image:
                    if image.format not in {"JPEG", "PNG"}:
                        raise HTTPException(
                            status_code=400,
                            detail="File content must be a JPG or PNG image"
                        )
                    original_format = image.format
                    image.verify()
            except (UnidentifiedImageError, OSError, ValueError):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid or corrupted image"
                )

        image_id = uuid4().hex
        original_path = ORIGINAL_DIR / f"{image_id}.original"
        processed_path = PROCESSED_DIR / f"{image_id}.jpg"

        original_path.write_bytes(content)
        files_created = True

        try:
            with Image.open(io.BytesIO(content)) as source_image:
                expected_format = {"image/jpeg": "JPEG", "image/png": "PNG"}[file.content_type]
                if source_image.format != expected_format:
                    raise HTTPException(
                        status_code=400,
                        detail="Image content does not match the uploaded JPG or PNG format",
                    )
                image = ImageOps.exif_transpose(source_image).convert("RGB")
                image.thumbnail((1024, 1024))
                processed_width, processed_height = image.size
                image.save(processed_path, format="JPEG", quality=90)
        except HTTPException:
            raise
        except (UnidentifiedImageError, OSError, ValueError):
            raise HTTPException(
                status_code=400,
                detail="Unable to preprocess this image"
            )

        record = UploadedImage(
            asset_id=asset_id,
            parent_inspection_id=parent_inspection.id if parent_inspection else None,
            image_id=image_id,
            original_filename=Path(file.filename or "upload").name,
            original_path=str(original_path.relative_to(BASE_DIR)),
            processed_path=str(processed_path.relative_to(BASE_DIR)),
            original_format=original_format,
            processed_format="JPEG",
            processed_width=processed_width,
            processed_height=processed_height,
            uploaded_by_id=current_user.id
        )

        db.add(record)
        db.flush()
        if _is_inspector(current_user):
            db.add(InspectionAssignment(
                inspection_id=record.id,
                inspector_user_id=current_user.id,
                assigned_by_user_id=current_user.id,
            ))
            _audit(db, current_user, "inspection.created_assigned", {"inspection_id": record.id, "asset_id": asset_id}, current_user.id)
        db.commit()
        db.refresh(record)

        return {
            "message": "Image uploaded, preprocessed and saved successfully",
            "id": record.id,
            "asset_id": record.asset_id,
            "parent_inspection_id": record.parent_inspection_id,
            "image_id": record.image_id,
            "original_file": record.original_path,
            "processed_file": record.processed_path,
            "original_format": record.original_format,
            "processed_format": record.processed_format,
            "processed_width": record.processed_width,
            "processed_height": record.processed_height,
            "uploaded_by_id": record.uploaded_by_id,
            "uploaded_at": record.uploaded_at,
            "quality_assessment": qa_data if qa_data else {
                "status": "PASSED",
                "reason": "Basic validation passed"
            }
        }

    except HTTPException:
        db.rollback()
        if files_created:
            if original_path:
                original_path.unlink(missing_ok=True)
            if processed_path:
                processed_path.unlink(missing_ok=True)
        raise

    except SQLAlchemyError:
        db.rollback()
        if files_created:
            if original_path:
                original_path.unlink(missing_ok=True)
            if processed_path:
                processed_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to save image metadata in the database"
        )

    except OSError:
        db.rollback()
        if files_created:
            if original_path:
                original_path.unlink(missing_ok=True)
            if processed_path:
                processed_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to save or process image files"
        )

    finally:
        await file.close()


# ---------------- INSPECTION HISTORY ----------------

@app.get("/images/history", tags=["Images"])
def get_inspection_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("inspections.view"))
):
    query = db.query(UploadedImage, Asset)
    if canonical_role(current_user.role) == "Infrastructure Inspector":
        query = query.filter(or_(
            UploadedImage.id.in_(db.query(InspectionAssignment.inspection_id).filter(InspectionAssignment.inspector_user_id == current_user.id)),
            UploadedImage.asset_id.in_(db.query(AssetAssignment.asset_id).filter(AssetAssignment.inspector_user_id == current_user.id)),
        ))
    elif _is_maintenance_engineer(current_user):
        query = query.filter(Asset.id.in_(_assigned_maintenance_asset_ids(db, current_user.id)))
    records = (
        query
        .join(Asset, UploadedImage.asset_id == Asset.id)
        .order_by(UploadedImage.uploaded_at.desc())
        .all()
    )

    history = []
    for image, asset in records:
        analysis = _load_saved_analysis(image)
        completed = bool(analysis)
        classification = analysis.get("classification") if isinstance(analysis.get("classification"), dict) else {}
        severity = analysis.get("severity_assessment") if isinstance(analysis.get("severity_assessment"), dict) else {}
        segmentation = analysis.get("segmentation") if isinstance(analysis.get("segmentation"), dict) else {}
        detection = analysis.get("detection") if isinstance(analysis.get("detection"), dict) else {}
        detections = detection.get("detections") if isinstance(detection.get("detections"), list) else []
        detection_categories = Counter(
            str(item.get("class_name")) for item in detections
            if isinstance(item, dict) and item.get("class_name")
        )
        history.append({
            "id": image.id,
            "image_id": image.image_id,
            "asset_id": image.asset_id,
            "asset_name": asset.name,
            "asset_type": asset.type,
            "asset_location": asset.location,
            "original_filename": image.original_filename,
            "original_format": image.original_format,
            "processed_format": image.processed_format,
            "processed_width": image.processed_width,
            "processed_height": image.processed_height,
            "uploaded_by_id": image.uploaded_by_id,
            "uploaded_at": image.uploaded_at,
            "preview_url": f"/images/{image.image_id}/preview",
            "inspection_completed": completed,
            "inspection_status": analysis.get("inspection_status", "complete" if completed else "pending"),
            "detection_status": detection.get("status", "pending" if not completed else "unavailable"),
                "detection_result_state": _detection_result_state(detection, completed),
            "detection_count": (detection.get("count") if detection.get("count") is not None else len(detections)) if detection.get("status") == "available" else None,
            "detection_categories": dict(detection_categories) if detection.get("status") == "available" else {},
            "detection_confidence_mean": round(sum(float(item["confidence"]) for item in detections if isinstance(item, dict) and _finite_metric(item.get("confidence")) is not None) / max(1, sum(1 for item in detections if isinstance(item, dict) and _finite_metric(item.get("confidence")) is not None)), 4) if detection.get("status") == "available" and detections else None,
            "detection_reason": detection.get("reason") if detection.get("status") != "available" else None,
            "classification": classification.get("prediction"),
            "classification_confidence": _finite_metric(classification.get("confidence")),
            "severity": severity.get("category") or severity.get("status_label"),
            "segmentation_status": segmentation.get("status", "unavailable" if completed else "not_processed"),
        })
    return history


def _load_saved_analysis(record: UploadedImage) -> Dict[str, Any]:
    """Read the persisted snapshot, including the legacy JSON-file fallback."""
    if isinstance(record.analysis_json, dict) and record.analysis_json:
        return dict(record.analysis_json)

    analysis_file = ML_RESULTS_DIR / f"{record.image_id}_analysis.json"
    if analysis_file.is_file():
        try:
            with analysis_file.open("r", encoding="utf-8") as stream:
                data = json.load(stream)
            if isinstance(data, dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def _check_inspection_owner(db: Session, record: UploadedImage, current_user: User) -> None:
    _ensure_inspection_access(db, record, current_user)


def _finite_metric(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return number


def _comparison_metric(key: str, label: str, unit: str, older: Any, newer: Any) -> Dict[str, Any]:
    old_value = _finite_metric(older)
    new_value = _finite_metric(newer)
    delta = round(new_value - old_value, 3) if old_value is not None and new_value is not None else None
    percent_change = (
        round((delta / abs(old_value)) * 100, 2)
        if delta is not None and old_value not in (None, 0)
        else None
    )
    trend = "unavailable"
    if delta is not None:
        trend = "increased" if delta > 0 else "decreased" if delta < 0 else "unchanged"
    return {
        "key": key,
        "label": label,
        "unit": unit,
        "older_value": old_value,
        "newer_value": new_value,
        "change": delta,
        "percent_change": percent_change,
        "trend": trend,
    }


@app.get("/assets/{asset_id}/inspections/compare", tags=["ML Inspection"])
def compare_asset_inspections(
    asset_id: int,
    older_image_id: str,
    newer_image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("inspections.view")),
):
    """Compare saved results for two chronological inspections of one asset."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    if older_image_id == newer_image_id:
        raise HTTPException(status_code=400, detail="Choose two different inspection records")

    older_record = db.query(UploadedImage).filter(UploadedImage.image_id == older_image_id).first()
    newer_record = db.query(UploadedImage).filter(UploadedImage.image_id == newer_image_id).first()
    if older_record is None or newer_record is None:
        raise HTTPException(status_code=404, detail="One or both inspection records were not found")
    _ensure_inspection_access(db, older_record, current_user)
    _ensure_inspection_access(db, newer_record, current_user)
    if older_record.asset_id != asset_id or newer_record.asset_id != asset_id:
        raise HTTPException(status_code=400, detail="Both inspections must belong to the selected infrastructure asset")
    if older_record.uploaded_at is None or newer_record.uploaded_at is None or older_record.uploaded_at >= newer_record.uploaded_at:
        raise HTTPException(status_code=400, detail="The older inspection must precede the newer inspection")

    older_analysis = _load_saved_analysis(older_record)
    newer_analysis = _load_saved_analysis(newer_record)
    if not older_analysis or not newer_analysis:
        raise HTTPException(status_code=409, detail="Both inspections need saved analysis results before they can be compared")

    def value_at(data: Dict[str, Any], *keys: str) -> Any:
        value: Any = data
        for key in keys:
            if not isinstance(value, dict):
                return None
            value = value.get(key)
        return value

    metrics = [_comparison_metric(
        "severity_score", "Preliminary severity score", "/100",
        value_at(older_analysis, "severity_assessment", "score"),
        value_at(newer_analysis, "severity_assessment", "score"),
    )]
    severity_metric = metrics[0]
    severity_metric["comparability"] = "comparable" if severity_metric["older_value"] is not None and severity_metric["newer_value"] is not None else "partial"
    severity_metric["comparability_reason"] = "Both saved severity scores are available." if severity_metric["comparability"] == "comparable" else "Only one inspection has a saved severity score."
    if severity_metric["comparability"] != "comparable":
        severity_metric.update(change=None, percent_change=None, trend="unavailable")

    def geometry_validation(record: UploadedImage, analysis: Dict[str, Any]) -> tuple[bool, str]:
        segmentation = analysis.get("segmentation") if isinstance(analysis.get("segmentation"), dict) else {}
        geometry = analysis.get("geometry") if isinstance(analysis.get("geometry"), dict) else {}
        if segmentation.get("status") != "available":
            return False, "Segmentation is unavailable; saved geometry cannot be validated."
        if geometry.get("status") not in (None, "available"):
            return False, "Geometry stage is marked unavailable."
        expected = (record.processed_width, record.processed_height)
        dimensions = geometry.get("dimensions") or {}
        geometry_size = (dimensions.get("width_px"), dimensions.get("height_px"))
        mask_dimensions = segmentation.get("mask_dimensions")
        if geometry_size != expected:
            return False, "Geometry dimensions do not match the processed inspection image."
        if mask_dimensions is not None and tuple(mask_dimensions) != (expected[1], expected[0]):
            return False, "Segmentation mask dimensions do not match the processed inspection image."
        if not any(_finite_metric(geometry.get(key)) is not None for key in ("crack_pixel_area", "skeleton_length_px", "mean_width_px")):
            return False, "No valid geometry measurements were saved."
        return True, ""

    older_geometry_valid, older_geometry_reason = geometry_validation(older_record, older_analysis)
    newer_geometry_valid, newer_geometry_reason = geometry_validation(newer_record, newer_analysis)
    older_dimensions = (older_record.processed_width, older_record.processed_height)
    newer_dimensions = (newer_record.processed_width, newer_record.processed_height)
    pixel_geometry_comparable = older_geometry_valid and newer_geometry_valid and older_dimensions == newer_dimensions
    if not older_geometry_valid:
        geometry_comparability_reason = f"Previous inspection: {older_geometry_reason}"
    elif not newer_geometry_valid:
        geometry_comparability_reason = f"Latest inspection: {newer_geometry_reason}"
    elif older_dimensions != newer_dimensions:
        geometry_comparability_reason = "Processed image resolutions differ; raw pixel measurements are not directly comparable."
    else:
        geometry_comparability_reason = "Both inspections have valid segmentation geometry and matching image dimensions. Different viewpoints or framing can still affect pixel measurements."

    segmentation_comparable = older_geometry_valid and newer_geometry_valid
    for key, label, unit, path in (
        ("crack_coverage", "Crack coverage", "%", ("segmentation", "crack_coverage_percent")),
        ("crack_area_percent", "Crack area coverage", "%", ("geometry", "area_percentage")),
    ):
        old_value = value_at(older_analysis, *path) if older_geometry_valid else None
        new_value = value_at(newer_analysis, *path) if newer_geometry_valid else None
        metric = _comparison_metric(key, label, unit, old_value, new_value)
        metric["comparability"] = "comparable" if segmentation_comparable else "not_comparable"
        metric["comparability_reason"] = "Both saved segmentation masks are valid; coverage is image-relative." if segmentation_comparable else geometry_comparability_reason
        if not segmentation_comparable:
            metric.update(change=None, percent_change=None, trend="unavailable")
        metrics.append(metric)

    for key, label, unit, path in (
        ("crack_area_pixels", "Crack area", "px²", ("geometry", "crack_pixel_area")),
        ("crack_length_pixels", "Crack length", "px", ("geometry", "skeleton_length_px")),
        ("mean_width_pixels", "Mean crack width", "px", ("geometry", "mean_width_px")),
        ("min_width_pixels", "Minimum crack width", "px", ("geometry", "min_width_px")),
        ("max_width_pixels", "Maximum crack width", "px", ("geometry", "max_width_px")),
    ):
        metric = _comparison_metric(key, label, unit,
            value_at(older_analysis, *path) if older_geometry_valid else None,
            value_at(newer_analysis, *path) if newer_geometry_valid else None)
        metric["comparability"] = "comparable" if pixel_geometry_comparable else "not_comparable"
        metric["comparability_reason"] = geometry_comparability_reason
        if not pixel_geometry_comparable:
            metric.update(change=None, percent_change=None, trend="unavailable")
        metrics.append(metric)

    older_calibration = value_at(older_analysis, "geometry", "calibration") or {}
    newer_calibration = value_at(newer_analysis, "geometry", "calibration") or {}
    physical_comparable = (
        older_geometry_valid and newer_geometry_valid
        and older_calibration.get("status") == newer_calibration.get("status") == "calibrated"
        and _finite_metric(older_calibration.get("mm_per_pixel")) is not None
        and _finite_metric(newer_calibration.get("mm_per_pixel")) is not None
    )
    physical_reason_parts = []
    if not older_geometry_valid:
        physical_reason_parts.append(f"Previous inspection: {older_geometry_reason}")
    if not newer_geometry_valid:
        physical_reason_parts.append(f"Latest inspection: {newer_geometry_reason}")
    if older_calibration.get("status") != "calibrated" or _finite_metric(older_calibration.get("mm_per_pixel")) is None:
        physical_reason_parts.append("Previous inspection is uncalibrated.")
    if newer_calibration.get("status") != "calibrated" or _finite_metric(newer_calibration.get("mm_per_pixel")) is None:
        physical_reason_parts.append("Latest inspection is uncalibrated.")
    physical_comparability_reason = "Both inspections have valid mm/px calibration." if physical_comparable else " ".join(dict.fromkeys(physical_reason_parts))
    for key, label, path in (
        ("crack_length_mm", "Crack length", ("geometry", "crack_length_mm")),
        ("mean_width_mm", "Mean crack width", ("geometry", "mean_width_mm")),
        ("min_width_mm", "Minimum crack width", ("geometry", "min_width_mm")),
        ("max_width_mm", "Maximum crack width", ("geometry", "max_width_mm")),
    ):
        metric = _comparison_metric(key, label, "mm",
            value_at(older_analysis, *path) if older_geometry_valid and older_calibration.get("status") == "calibrated" else None,
            value_at(newer_analysis, *path) if newer_geometry_valid and newer_calibration.get("status") == "calibrated" else None)
        metric["comparability"] = "comparable" if physical_comparable else "not_comparable"
        metric["comparability_reason"] = physical_comparability_reason
        if not physical_comparable:
            metric.update(change=None, percent_change=None, trend="unavailable")
        metrics.append(metric)

    older_detection = older_analysis.get("detection") if isinstance(older_analysis.get("detection"), dict) else {}
    newer_detection = newer_analysis.get("detection") if isinstance(newer_analysis.get("detection"), dict) else {}
    def detection_counts(detection: Dict[str, Any]) -> Optional[Counter]:
        if detection.get("status") != "available":
            return None
        items = detection.get("detections")
        if not isinstance(items, list):
            return None
        return Counter(item.get("class_name") for item in items if isinstance(item, dict) and isinstance(item.get("class_name"), str))

    older_category_counts = detection_counts(older_detection)
    newer_category_counts = detection_counts(newer_detection)
    detection_status_metric = _comparison_metric(
        "detection_count", "Detected damage instances", "count",
        (older_detection.get("count") if older_detection.get("count") is not None else sum(older_category_counts.values())) if older_category_counts is not None else None,
        (newer_detection.get("count") if newer_detection.get("count") is not None else sum(newer_category_counts.values())) if newer_category_counts is not None else None,
    )
    detection_status_metric["comparability"] = "comparable" if older_category_counts is not None and newer_category_counts is not None else "not_comparable"
    detection_status_metric["comparability_reason"] = "Both saved detector runs completed." if older_category_counts is not None and newer_category_counts is not None else "At least one selected inspection has no completed YOLO result."
    metrics.append(detection_status_metric)
    if older_category_counts is not None and newer_category_counts is not None:
        for category in sorted(set(older_category_counts) | set(newer_category_counts)):
            metrics.append(_comparison_metric(
                f"detection_category_{category}", f"Detected {category} instances", "count",
                older_category_counts.get(category, 0), newer_category_counts.get(category, 0),
            ))

    def inspection_summary(record: UploadedImage, analysis: Dict[str, Any]) -> Dict[str, Any]:
        geometry = analysis.get("geometry") if isinstance(analysis.get("geometry"), dict) else {}
        severity = analysis.get("severity_assessment") if isinstance(analysis.get("severity_assessment"), dict) else {}
        classification = analysis.get("classification") if isinstance(analysis.get("classification"), dict) else {}
        segmentation = analysis.get("segmentation") if isinstance(analysis.get("segmentation"), dict) else {}
        detection = analysis.get("detection") if isinstance(analysis.get("detection"), dict) else {}
        categories = detection_counts(detection)
        detection_items = detection.get("detections") if isinstance(detection.get("detections"), list) else []
        confidence_values = [
            value for item in detection_items if isinstance(item, dict)
            for value in [_finite_metric(item.get("confidence"))]
            if value is not None and 0 <= value <= 1
        ] if detection.get("status") == "available" else []
        geometry_valid, geometry_reason = geometry_validation(record, analysis)
        return {
            "id": record.id,
            "image_id": record.image_id,
            "filename": record.original_filename,
            "uploaded_at": record.uploaded_at,
            "preview_url": f"/images/{record.image_id}/preview",
            "width": record.processed_width,
            "height": record.processed_height,
            "inspection_status": analysis.get("inspection_status", "partial"),
            "classification": classification.get("prediction"),
            "classification_confidence": _finite_metric(classification.get("confidence")),
            "severity_category": severity.get("category") or severity.get("status_label") or severity.get("status") or geometry.get("severity"),
            "calibration_status": value_at(analysis, "geometry", "calibration", "status") or "uncalibrated",
            "segmentation_status": segmentation.get("status", "unavailable"),
            "geometry_status": "available" if geometry_valid else "unavailable",
            "geometry_reason": None if geometry_valid else geometry_reason,
            "geometry": geometry if geometry_valid else {},
            "detection_status": detection.get("status", "unavailable"),
            "detection_result_state": _detection_result_state(detection),
            "detection_count": (detection.get("count") if detection.get("count") is not None else len(detection.get("detections", []))) if detection.get("status") == "available" else None,
            "detection_categories": dict(categories) if categories is not None else None,
            "detection_confidence_mean": round(sum(confidence_values) / len(confidence_values), 4) if confidence_values else None,
            "detection_confidence_max": max(confidence_values) if confidence_values else None,
            "detections": detection_items if detection.get("status") == "available" else None,
            "annotated_url": f"/images/{record.image_id}/annotated" if detection.get("status") == "available" or segmentation.get("status") == "available" else None,
            "detection_reason": detection.get("reason") if detection.get("status") != "available" else None,
            "detection_updated_at": detection.get("updated_at"),
        }

    older_summary = inspection_summary(older_record, older_analysis)
    newer_summary = inspection_summary(newer_record, newer_analysis)
    older_count = older_summary["detection_count"]
    newer_count = newer_summary["detection_count"]
    if older_category_counts is None or newer_category_counts is None:
        detection_change = "incomparable"
    elif newer_count > older_count:
        detection_change = "detection_count_increased"
    elif newer_count < older_count:
        detection_change = "detection_count_decreased"
    else:
        detection_change = "unchanged"
    newly_detected = sorted(set(newer_category_counts or {}) - set(older_category_counts or {})) if older_category_counts is not None and newer_category_counts is not None else []
    no_longer_detected = sorted(set(older_category_counts or {}) - set(newer_category_counts or {})) if older_category_counts is not None and newer_category_counts is not None else []
    yolo_comparison = {
        "previous_status": older_summary["detection_result_state"],
        "latest_status": newer_summary["detection_result_state"],
        "change": detection_change,
        "previous_count": older_count,
        "latest_count": newer_count,
        "count_change": newer_count - older_count if older_count is not None and newer_count is not None else None,
        "previous_categories": older_summary["detection_categories"],
        "latest_categories": newer_summary["detection_categories"],
        "class_wise_counts": {category: {"previous": older_category_counts.get(category, 0), "latest": newer_category_counts.get(category, 0)} for category in sorted(set(older_category_counts or {}) | set(newer_category_counts or {}))} if older_category_counts is not None and newer_category_counts is not None else None,
        "newly_detected_classes": newly_detected,
        "no_longer_detected_classes": no_longer_detected,
        "previous_confidence_mean": older_summary["detection_confidence_mean"],
        "latest_confidence_mean": newer_summary["detection_confidence_mean"],
        "previous_annotated_url": older_summary["annotated_url"] if older_detection.get("status") == "available" else None,
        "latest_annotated_url": newer_summary["annotated_url"] if newer_detection.get("status") == "available" else None,
        "note": "Class/count changes describe detector observations only. A class not detected in the latest image does not prove that a defect disappeared.",
    }
    inspection_rows = _inspection_rows(db, asset_id=asset.id)
    older_priority_rows = [row for row in inspection_rows if row["image"].uploaded_at and row["image"].uploaded_at <= older_record.uploaded_at]
    newer_priority_rows = [row for row in inspection_rows if row["image"].uploaded_at and row["image"].uploaded_at <= newer_record.uploaded_at]
    previous_maintenance = _maintenance_priority(asset, older_priority_rows)
    latest_maintenance = _maintenance_priority(asset, newer_priority_rows)
    maintenance_comparison = {
        "previous_priority": previous_maintenance["priority"],
        "latest_priority": latest_maintenance["priority"],
        "previous_recommendation": previous_maintenance["recommendation"],
        "latest_recommendation": latest_maintenance["recommendation"],
        "previous_score": previous_maintenance["score"],
        "latest_score": latest_maintenance["score"],
        "previous_reasons": previous_maintenance["reasons"],
        "latest_reasons": latest_maintenance["reasons"],
        "changed": previous_maintenance["priority"] != latest_maintenance["priority"] or previous_maintenance["score"] != latest_maintenance["score"],
    }

    return {
        "asset": {"id": asset.id, "name": asset.name, "type": asset.type, "location": asset.location},
        "older": older_summary,
        "newer": newer_summary,
        "metrics": metrics,
        "yolo_comparison": yolo_comparison,
        "geometry_comparison": {
            "pixel_measurements_comparable": pixel_geometry_comparable,
            "coverage_comparable": segmentation_comparable,
            "physical_measurements_comparable": physical_comparable,
            "reason": geometry_comparability_reason,
            "physical_reason": physical_comparability_reason,
            "limitations": ["Pixel geometry depends on image scale, camera angle, and framing.", "Physical measurements require valid calibration on both inspections.", "This is not an engineering safety assessment."],
        },
        "maintenance_comparison": maintenance_comparison,
        "comparison_note": "Comparisons use saved results. Different camera angles, image framing, calibration, and inspection conditions affect measurements; these values do not prove defect identity or structural safety.",
    }


@app.get("/assets/{asset_id}/inspections/compare/report.pdf", tags=["ML Inspection"])
def download_inspection_comparison_report(
    asset_id: int,
    older_image_id: str,
    newer_image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("reports.generate")),
):
    """Build a PDF from the same authorized saved comparison shown in the UI."""
    comparison = compare_asset_inspections(asset_id, older_image_id, newer_image_id, db, current_user)
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as PdfImage, KeepTogether
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="PDF export dependency is missing. Install backend/requirements-ml.txt and restart the API.") from exc

    from xml.sax.saxutils import escape
    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], alignment=TA_CENTER, textColor=colors.HexColor("#183153")))
    story = [Paragraph("InfraScan Inspection Comparison", styles["ReportTitle"]), Spacer(1, 10)]
    asset = comparison["asset"]
    story.append(Paragraph(f"<b>Asset:</b> {escape(str(asset['name']))} &nbsp; | &nbsp; <b>Type:</b> {escape(str(asset['type']))} &nbsp; | &nbsp; <b>Location:</b> {escape(str(asset['location']))}", styles["BodyText"]))
    story.append(Paragraph(f"<b>Previous:</b> {escape(str(comparison['older']['filename']))} ({comparison['older']['uploaded_at']}) &nbsp; | &nbsp; <b>Latest:</b> {escape(str(comparison['newer']['filename']))} ({comparison['newer']['uploaded_at']})", styles["BodyText"]))
    story.append(Paragraph(f"<b>Report generated:</b> {datetime.now(timezone.utc).astimezone().strftime('%d %b %Y, %H:%M %Z')}", styles["BodyText"]))
    story.append(Spacer(1, 10))

    def add_inspection_image(image_id: str, label: str, annotated: bool = False) -> None:
        image_record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
        if image_record is None:
            return
        candidate = (ML_RESULTS_DIR / f"{image_id}_annotated.jpg") if annotated else (BASE_DIR / image_record.processed_path).resolve()
        try:
            candidate.relative_to(ML_RESULTS_DIR.resolve() if annotated else PROCESSED_DIR.resolve())
        except ValueError:
            return
        if candidate.is_file():
            story.append(KeepTogether([
                Paragraph(escape(label), styles["Heading3"]),
                PdfImage(str(candidate), width=3.0*inch, height=2.3*inch, kind="bound"),
            ]))
            story.append(Spacer(1, 6))

    story.append(Paragraph("Inspection images", styles["Heading2"]))
    add_inspection_image(older_image_id, "Previous inspection")
    add_inspection_image(newer_image_id, "Latest inspection")
    if comparison["older"].get("detection_status") == "available":
        add_inspection_image(older_image_id, "Previous YOLO annotated image", annotated=True)
    if comparison["newer"].get("detection_status") == "available":
        add_inspection_image(newer_image_id, "Latest YOLO annotated image", annotated=True)
    story.append(Spacer(1, 10))
    story.append(Paragraph("Classification, severity, and segmentation", styles["Heading2"]))
    result_rows = [["Result", "Previous", "Latest"]]
    for label, key in (("Classification", "classification"), ("Classification confidence", "classification_confidence"), ("Preliminary severity", "severity_category"), ("Segmentation", "segmentation_status"), ("Calibration", "calibration_status")):
        result_rows.append([label, str(comparison["older"].get(key) or "Not available"), str(comparison["newer"].get(key) or "Not available")])
    story.append(Table(result_rows, repeatRows=1, colWidths=[2.4*inch, 2.0*inch, 2.0*inch], style=TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#eaf1fb")), ("GRID", (0,0), (-1,-1), .4, colors.HexColor("#d7e0eb")), ("FONTSIZE", (0,0), (-1,-1), 8), ("VALIGN", (0,0), (-1,-1), "TOP")])))
    story.append(Spacer(1, 14))
    rows = [["Measurement", "Previous", "Latest", "Change"]]
    for metric in comparison["metrics"]:
        old, new = metric["older_value"], metric["newer_value"]
        if metric.get("comparability") == "not_comparable":
            change = "Not directly comparable"
        elif metric.get("change") is None:
            change = "Not available"
        else:
            change = f"{metric['change']:+g} {metric['unit']}"
        rows.append([metric["label"], str(old) if old is not None else "Not available", str(new) if new is not None else "Not available", change])
    table = Table(rows, repeatRows=1, colWidths=[2.25*inch, 1.1*inch, 1.1*inch, 1.45*inch])
    table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#eaf1fb")), ("TEXTCOLOR", (0,0), (-1,0), colors.HexColor("#183153")), ("GRID", (0,0), (-1,-1), .4, colors.HexColor("#d7e0eb")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("FONTSIZE", (0,0), (-1,-1), 8), ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6), ("TOPPADDING", (0,0), (-1,-1), 6), ("BOTTOMPADDING", (0,0), (-1,-1), 6)]))
    story += [Paragraph("Crack geometry and severity", styles["Heading2"]), table, Spacer(1, 14)]
    yolo = comparison["yolo_comparison"]
    story.append(Paragraph("YOLO damage detection", styles["Heading2"]))
    story.append(Paragraph(f"Previous: {yolo['previous_status']} ({yolo['previous_count'] if yolo['previous_count'] is not None else 'unknown'} instances). Latest: {yolo['latest_status']} ({yolo['latest_count'] if yolo['latest_count'] is not None else 'unknown'} instances).", styles["BodyText"]))
    if yolo.get("class_wise_counts"):
        yolo_rows = [["Damage class", "Previous", "Latest"]] + [[escape(name), str(values["previous"]), str(values["latest"])] for name, values in yolo["class_wise_counts"].items()]
        story.append(Spacer(1, 6))
        story.append(Table(yolo_rows, repeatRows=1, colWidths=[3.5*inch, 1.2*inch, 1.2*inch], style=TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#eaf1fb")), ("GRID", (0,0), (-1,-1), .4, colors.HexColor("#d7e0eb")), ("FONTSIZE", (0,0), (-1,-1), 8)])))
    story.append(Paragraph(yolo["note"], styles["BodyText"]))
    story.append(Spacer(1, 12))
    maintenance = comparison["maintenance_comparison"]
    story.append(Paragraph("Maintenance priority", styles["Heading2"]))
    story.append(Paragraph(f"Previous: {maintenance['previous_priority']} (score {maintenance['previous_score']}). Latest: {maintenance['latest_priority']} (score {maintenance['latest_score']}).", styles["BodyText"]))
    story.append(Paragraph(f"Suggested action: {escape(str(maintenance['latest_recommendation']))}", styles["BodyText"]))
    for reason in maintenance["latest_reasons"]:
        story.append(Paragraph(escape(str(reason)), styles["BodyText"], bulletText="•"))
    story.extend([Spacer(1, 10), Paragraph(comparison["comparison_note"], styles["Italic"]), Paragraph("This report summarizes saved model outputs for review. It is not an engineering safety assessment.", styles["Italic"])])
    def draw_page_number(canvas, pdf_doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#718198"))
        canvas.drawRightString(letter[0] - 42, 24, f"Page {pdf_doc.page}")
        canvas.restoreState()
    doc.build(story, onFirstPage=draw_page_number, onLaterPages=draw_page_number)
    return Response(output.getvalue(), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="infrascan-{asset_id}-inspection-comparison.pdf"'})


def _review_dict(review: EngineeringReview, reviewer: User):
    return {
        "id": review.id, "inspection_id": review.inspection_id,
        "reviewer_id": reviewer.id, "reviewer_name": reviewer.name,
        "decision": review.decision, "comments": review.comments,
        "reviewed_at": review.reviewed_at,
    }


@app.get("/engineering-reviews/pending", tags=["Engineering Review"])
def get_pending_engineering_reviews(db: Session = Depends(get_db),
                                    current_user: User = Depends(require_permission("engineering_review.view"))):
    query = (
        db.query(UploadedImage, Asset)
        .join(Asset, Asset.id == UploadedImage.asset_id)
    )
    if _is_inspector(current_user):
        query = query.filter(or_(
            UploadedImage.id.in_(db.query(InspectionAssignment.inspection_id).filter(InspectionAssignment.inspector_user_id == current_user.id)),
            UploadedImage.asset_id.in_(db.query(AssetAssignment.asset_id).filter(AssetAssignment.inspector_user_id == current_user.id)),
        ))
    pending = []
    for image, asset in query.order_by(UploadedImage.uploaded_at.desc()).all():
        analysis = _load_saved_analysis(image)
        if not analysis:
            continue
        latest = db.query(EngineeringReview).filter_by(inspection_id=image.id).order_by(EngineeringReview.id.desc()).first()
        if latest and latest.decision != "Requires Changes":
            continue
        pending.append({
            "inspection_id": image.id, "image_id": image.image_id, "asset_id": asset.id,
            "asset_name": asset.name, "original_filename": image.original_filename,
            "uploaded_at": image.uploaded_at, "analysis": analysis,
        })
    return pending


@app.get("/engineering-reviews/{inspection_id}/history", tags=["Engineering Review"])
def get_engineering_review_history(inspection_id: int, db: Session = Depends(get_db),
                                   current_user: User = Depends(require_permission("engineering_review.view"))):
    inspection = db.query(UploadedImage).filter(UploadedImage.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    _ensure_inspection_access(db, inspection, current_user)
    rows = (
        db.query(EngineeringReview, User)
        .join(User, User.id == EngineeringReview.reviewer_user_id)
        .filter(EngineeringReview.inspection_id == inspection_id)
        .order_by(EngineeringReview.reviewed_at.desc(), EngineeringReview.id.desc())
        .all()
    )
    return [_review_dict(review, reviewer) for review, reviewer in rows]


@app.post("/engineering-reviews/{inspection_id}", status_code=201, tags=["Engineering Review"])
def submit_engineering_review(inspection_id: int, request: EngineeringReviewCreate,
                              db: Session = Depends(get_db),
                              current_user: User = Depends(require_permission("engineering_review.update"))):
    inspection = db.query(UploadedImage).filter(UploadedImage.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    _ensure_inspection_access(db, inspection, current_user)
    analysis = _load_saved_analysis(inspection)
    if not analysis:
        raise HTTPException(status_code=409, detail="Inspection analysis must be submitted before engineering review")
    review = EngineeringReview(
        inspection_id=inspection.id, reviewer_user_id=current_user.id,
        decision=request.decision, comments=request.comments,
    )
    db.add(review)
    db.flush()
    _audit(db, current_user, "engineering_review.recorded",
           {"inspection_id": inspection.id, "review_id": review.id, "decision": request.decision})
    db.commit()
    db.refresh(review)
    return _review_dict(review, current_user)


SEVERITY_CATEGORIES = {"Critical", "High", "Medium", "Low"}
MAINTENANCE_STATUSES = {"Pending", "Scheduled", "In Progress", "Completed", "Deferred"}
PRIORITY_RULES = {
    "severity_points": {"Critical": 70, "High": 50, "Medium": 30, "Low": 10, "No recorded damage": 0},
    "coverage_points": [(20.0, 15), (5.0, 10), (0.0, 5)],
    "progression_threshold_percentage_points": 1.0,
    "progression_points": 10,
    "repeat_damage_minimum_observations": 2,
    "repeat_damage_points": 5,
    "priority_thresholds": {"Critical Priority": 75, "High Priority": 50, "Medium Priority": 25},
}


def _inspection_context(image: UploadedImage, asset: Asset) -> Dict[str, Any]:
    analysis = _load_saved_analysis(image)
    classification = analysis.get("classification") if isinstance(analysis.get("classification"), dict) else {}
    geometry = analysis.get("geometry") if isinstance(analysis.get("geometry"), dict) else {}
    segmentation = analysis.get("segmentation") if isinstance(analysis.get("segmentation"), dict) else {}
    detection = analysis.get("detection") if isinstance(analysis.get("detection"), dict) else {}
    severity_assessment = analysis.get("severity_assessment") if isinstance(analysis.get("severity_assessment"), dict) else {}
    severity_status = str(severity_assessment.get("status") or "").casefold()
    status_label = str(severity_assessment.get("status_label") or "").casefold()
    classification_name = classification.get("prediction")
    if severity_status == "review_required" or "review required" in status_label:
        severity = "Review Required"
    else:
        category = severity_assessment.get("category")
        if category in SEVERITY_CATEGORIES:
            severity = category
        elif geometry.get("severity") in SEVERITY_CATEGORIES:
            severity = geometry.get("severity")
        elif (
            str(classification_name or "").casefold() == "uncracked"
            and not (geometry.get("crack_detected") is True or (_finite_metric(segmentation.get("crack_pixel_count")) or 0) > 0)
        ) or (
            geometry.get("crack_detected") is False
            and str(classification_name or "").casefold() != "cracked"
        ):
            severity = "No recorded damage"
        elif analysis:
            severity = "Severity unavailable"
        else:
            severity = None

    status_value = analysis.get("inspection_status") if analysis else "pending"
    review_required = severity == "Review Required"
    damage_observed = None
    if analysis:
        if str(classification_name or "").casefold() == "cracked" or geometry.get("crack_detected") is True:
            damage_observed = True
        elif severity == "No recorded damage":
            damage_observed = False

    return {
        "image": image,
        "asset": asset,
        "analysis": analysis,
        "has_analysis": bool(analysis),
        "classification": classification_name,
        "classification_confidence": _finite_metric(classification.get("confidence")),
        "severity": severity,
        "inspection_status": status_value,
        "review_required": review_required,
        "damage_observed": damage_observed,
        "geometry": geometry,
        "segmentation": segmentation,
        "detection": detection,
        "severity_assessment": severity_assessment,
    }


SUPPORTED_DAMAGE_DETECTION_LABELS = {
    "Longitudinal Crack", "Transverse Crack", "Alligator Crack", "Pothole",
}


def _detection_category_counts(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate only persisted, available YOLO outputs; keep unknown IDs explicit."""
    categories = Counter()
    available_inspections = 0
    detection_total = 0
    unmapped_total = 0
    for row in rows:
        result = row.get("detection") if isinstance(row.get("detection"), dict) else {}
        if result.get("status") != "available":
            continue
        available_inspections += 1
        detections = result.get("detections")
        if not isinstance(detections, list):
            continue
        for item in detections:
            if not isinstance(item, dict):
                continue
            detection_total += 1
            label = item.get("class_name")
            if label in SUPPORTED_DAMAGE_DETECTION_LABELS:
                categories[label] += 1
            else:
                class_id = item.get("class_id")
                safe_id = class_id if isinstance(class_id, int) and not isinstance(class_id, bool) else "unknown"
                categories[f"Unmapped class (ID {safe_id})"] += 1
                unmapped_total += 1
    return {
        "categories": dict(categories),
        "detection_total": detection_total,
        "available_inspections": available_inspections,
        "unmapped_detections": unmapped_total,
    }


def _inspection_rows(
    db: Session,
    asset_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    inspector_id: Optional[int] = None,
    maintenance_engineer_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    query = db.query(UploadedImage, Asset).join(Asset, UploadedImage.asset_id == Asset.id)
    if inspector_id is not None:
        query = query.filter(or_(
            UploadedImage.id.in_(db.query(InspectionAssignment.inspection_id).filter(InspectionAssignment.inspector_user_id == inspector_id)),
            UploadedImage.asset_id.in_(db.query(AssetAssignment.asset_id).filter(AssetAssignment.inspector_user_id == inspector_id)),
        ))
    if maintenance_engineer_id is not None:
        query = query.filter(Asset.id.in_(_assigned_maintenance_asset_ids(db, maintenance_engineer_id)))
    if asset_id is not None:
        query = query.filter(Asset.id == asset_id)
    if start_date is not None:
        query = query.filter(UploadedImage.uploaded_at >= datetime.combine(start_date, time.min, tzinfo=timezone.utc))
    if end_date is not None:
        query = query.filter(UploadedImage.uploaded_at <= datetime.combine(end_date, time.max, tzinfo=timezone.utc))
    return [_inspection_context(image, asset) for image, asset in query.order_by(UploadedImage.uploaded_at.desc(), UploadedImage.id.desc()).all()]


def _valid_asset_coordinates(asset: Asset) -> bool:
    return (
        _finite_metric(asset.latitude) is not None
        and _finite_metric(asset.longitude) is not None
        and -90 <= asset.latitude <= 90
        and -180 <= asset.longitude <= 180
    )


def _filter_inspection_rows(
    rows: List[Dict[str, Any]],
    classification: Optional[str] = None,
    severity: Optional[str] = None,
    inspection_status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    result = rows
    if classification:
        result = [row for row in result if str(row["classification"] or "").casefold() == classification.casefold()]
    if severity:
        result = [row for row in result if str(row["severity"] or "").casefold() == severity.casefold()]
    if inspection_status:
        wanted = inspection_status.casefold()
        if wanted == "no inspection available":
            result = [row for row in result if not row["has_analysis"]]
        else:
            result = [row for row in result if str(row["inspection_status"] or "").casefold() == wanted]
    return result


def _stored_geometry_is_valid(row: Dict[str, Any]) -> bool:
    image = row.get("image")
    segmentation = row.get("segmentation") if isinstance(row.get("segmentation"), dict) else {}
    geometry = row.get("geometry") if isinstance(row.get("geometry"), dict) else {}
    if image is None or segmentation.get("status") != "available" or geometry.get("status") not in (None, "available"):
        return False
    expected = (getattr(image, "processed_width", None), getattr(image, "processed_height", None))
    dimensions = geometry.get("dimensions") if isinstance(geometry.get("dimensions"), dict) else {}
    if (dimensions.get("width_px"), dimensions.get("height_px")) != expected:
        return False
    mask_dimensions = segmentation.get("mask_dimensions")
    if mask_dimensions is not None and tuple(mask_dimensions) != (expected[1], expected[0]):
        return False
    return any(_finite_metric(geometry.get(key)) is not None for key in ("crack_pixel_area", "skeleton_length_px", "mean_width_px"))


def _coverage_metric(row: Dict[str, Any]) -> tuple:
    geometry = row.get("geometry") or {}
    segmentation = row.get("segmentation") or {}
    if not _stored_geometry_is_valid(row):
        return None, None
    value = _finite_metric(geometry.get("area_percentage"))
    if value is not None:
        return "geometry.area_percentage", value
    value = _finite_metric(segmentation.get("crack_coverage_percent"))
    if value is not None:
        return "segmentation.crack_coverage_percent", value
    return None, None


def _maintenance_priority(asset: Asset, rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    analyzed = [row for row in rows if row["has_analysis"]]
    if not analyzed:
        return {
            "asset_id": asset.id, "asset_name": asset.name, "priority": "Requires Manual Review",
            "score": None, "provisional": True, "inspection_id": None,
            "recommendation": "Obtain and review an inspection before creating a maintenance priority.",
            "reasons": ["No saved inspection analysis is available."], "last_inspected_at": None,
        }

    latest = analyzed[0]
    previous = analyzed[1] if len(analyzed) > 1 else None
    severity = latest["severity"]
    reasons = []
    if severity == "Review Required":
        return {
            "asset_id": asset.id, "asset_name": asset.name, "priority": "Requires Manual Review",
            "score": None, "provisional": True, "inspection_id": latest["image"].id,
            "recommendation": "Route the model disagreement for qualified manual review; no confirmed severity is assigned.",
            "reasons": ["The latest saved assessment is marked Review Required."],
            "last_inspected_at": latest["image"].uploaded_at,
        }
    if severity not in SEVERITY_CATEGORIES and severity != "No recorded damage":
        return {
            "asset_id": asset.id, "asset_name": asset.name, "priority": "Requires Manual Review",
            "score": None, "provisional": True, "inspection_id": latest["image"].id,
            "recommendation": "Review the inspection and missing severity evidence before prioritizing work.",
            "reasons": ["No usable saved severity category is available."],
            "last_inspected_at": latest["image"].uploaded_at,
        }

    score = PRIORITY_RULES["severity_points"][severity]
    reasons.append(f"Latest saved severity category {severity}: +{score} points.")
    geometry = latest["geometry"]
    coverage_key, coverage = _coverage_metric(latest)
    if coverage is not None and coverage > 0:
        coverage_points = next(points for threshold, points in PRIORITY_RULES["coverage_points"] if coverage >= threshold)
        score += coverage_points
        reasons.append(f"Latest image-relative crack coverage {coverage:.2f}%: +{coverage_points} points.")
    else:
        reasons.append("Crack coverage measurement is unavailable or zero; no coverage points added.")

    if previous is not None and coverage_key:
        previous_key, previous_coverage = _coverage_metric(previous)
        if previous_key == coverage_key and previous_coverage is not None:
            increase = coverage - previous_coverage
            if increase >= PRIORITY_RULES["progression_threshold_percentage_points"]:
                score += PRIORITY_RULES["progression_points"]
                reasons.append(f"Saved coverage increased by {increase:.2f} percentage points from the prior inspection: +{PRIORITY_RULES['progression_points']} points.")
            else:
                reasons.append("No configured coverage-progression increase was observed between the latest two saved inspections.")
        else:
            reasons.append("Prior coverage is unavailable or uses a different stored metric; progression was not scored.")
    else:
        reasons.append("A prior comparable saved inspection is not available; progression was not scored.")

    repeat_count = sum(row["damage_observed"] is True for row in analyzed)
    if repeat_count >= PRIORITY_RULES["repeat_damage_minimum_observations"]:
        score += PRIORITY_RULES["repeat_damage_points"]
        reasons.append(f"Damage was recorded in {repeat_count} inspections: +{PRIORITY_RULES['repeat_damage_points']} points.")
    else:
        reasons.append("Repeated damage was not established from at least two saved inspections.")

    score = min(score, 100)
    thresholds = PRIORITY_RULES["priority_thresholds"]
    priority = "Critical Priority" if score >= thresholds["Critical Priority"] else "High Priority" if score >= thresholds["High Priority"] else "Medium Priority" if score >= thresholds["Medium Priority"] else "Low Priority"
    recommendations = {
        "Critical Priority": "Arrange prompt qualified review and maintenance planning.",
        "High Priority": "Schedule qualified inspection and remedial maintenance planning.",
        "Medium Priority": "Plan routine maintenance and monitor the next inspection.",
        "Low Priority": "Continue routine monitoring and retain the inspection record.",
    }
    if latest["analysis"].get("inspection_status") != "complete":
        reasons.append("The latest inspection is partial; this priority is provisional.")
    if (geometry.get("calibration") or {}).get("status") != "calibrated":
        reasons.append("Physical scale calibration is unavailable; pixel/image-relative measurements are provisional.")
    reasons.append("No asset-importance rating is stored; asset criticality was not scored.")
    return {
        "asset_id": asset.id, "asset_name": asset.name, "priority": priority,
        "score": score, "provisional": True, "inspection_id": latest["image"].id,
        "recommendation": recommendations[priority], "reasons": reasons,
        "last_inspected_at": latest["image"].uploaded_at,
    }


def _detection_result_state(detection: Dict[str, Any], inspection_processed: bool = True) -> str:
    status = detection.get("status")
    if status == "available":
        count = detection.get("count")
        if count is None:
            items = detection.get("detections")
            count = len(items) if isinstance(items, list) else None
        if count is not None:
            return "completed_with_detections" if count > 0 else "completed_zero_detections"
    if status in ("failed", "error"):
        return "failed"
    if status == "pending" or not inspection_processed:
        return "not_processed"
    return "unavailable"


def _maintenance_dict(record: MaintenanceRecord, asset: Asset, inspection: Optional[UploadedImage],
                      assignee: Optional[User] = None, follow_up: Optional[UploadedImage] = None) -> Dict[str, Any]:
    return {
        "id": record.id, "asset_id": asset.id, "asset_name": asset.name,
        "inspection_id": record.inspection_id,
        "inspection_image_id": inspection.image_id if inspection else None,
        "inspection_filename": inspection.original_filename if inspection else None,
        "assignee_user_id": record.assignee_user_id,
        "assignee_name": assignee.name if assignee else None,
        "follow_up_inspection_id": record.follow_up_inspection_id,
        "follow_up_image_id": follow_up.image_id if follow_up else None,
        "priority": record.priority, "priority_score": record.priority_score,
        "priority_reasons": record.priority_reasons or [], "provisional": record.provisional,
        "recommendation": record.recommendation, "status": record.status,
        "scheduled_at": record.scheduled_at, "completed_at": record.completed_at,
        "notes": record.notes, "created_at": record.created_at, "updated_at": record.updated_at,
    }


@app.get("/mapping/overview", tags=["Infrastructure Mapping"])
def get_mapping_overview(
    asset_id: Optional[int] = None,
    classification: Optional[str] = None,
    severity: Optional[str] = None,
    inspection_status: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mapping.view")),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must not be after end_date")
    assets_query = db.query(Asset)
    if _is_inspector(current_user):
        assets_query = assets_query.filter(Asset.id.in_(_assigned_asset_ids(db, current_user.id)))
    if asset_id is not None:
        assets_query = assets_query.filter(Asset.id == asset_id)
    assets = assets_query.order_by(Asset.name.asc()).all()
    if asset_id is not None and not assets:
        raise HTTPException(status_code=404, detail="Asset not found")
    inspector_id = current_user.id if _is_inspector(current_user) else None
    maintenance_engineer_id = current_user.id if _is_maintenance_engineer(current_user) else None
    all_rows = _inspection_rows(db, asset_id=asset_id, start_date=start_date, end_date=end_date, inspector_id=inspector_id, maintenance_engineer_id=maintenance_engineer_id)
    inspection_status_options = {str(row["inspection_status"] or "pending") for row in all_rows}
    if any(not row["has_analysis"] for row in all_rows) or len({row["asset"].id for row in all_rows}) < len(assets):
        inspection_status_options.add("No inspection available")
    filter_options = {
        "assets": [{"id": item.id, "name": item.name} for item in assets],
        "classifications": sorted({str(row["classification"]) for row in all_rows if row["classification"]}),
        "severities": sorted({str(row["severity"]) for row in all_rows if row["severity"]}),
        "inspection_statuses": sorted(inspection_status_options),
    }
    matched_rows = _filter_inspection_rows(all_rows, classification, severity, inspection_status)
    has_filter = any((classification, severity, inspection_status, start_date, end_date))
    rows_by_asset: Dict[int, List[Dict[str, Any]]] = {}
    for row in matched_rows:
        rows_by_asset.setdefault(row["asset"].id, []).append(row)

    markers, without_coordinates = [], []
    for asset in assets:
        rows = rows_by_asset.get(asset.id, [])
        has_asset_rows = any(row["asset"].id == asset.id for row in all_rows)
        if not rows and has_filter and not (inspection_status == "No inspection available" and not has_asset_rows and not classification and not severity):
            continue
        selected = rows[0] if rows else None
        entry = {
            "asset_id": asset.id, "asset_name": asset.name, "asset_type": asset.type,
            "location": asset.location, "latitude": asset.latitude, "longitude": asset.longitude,
            "inspection_count": sum(row["has_analysis"] for row in all_rows if row["asset"].id == asset.id),
            "inspection": None,
            "maintenance_priority": _maintenance_priority(asset, [row for row in all_rows if row["asset"].id == asset.id]),
        }
        if selected:
            image = selected["image"]
            entry["inspection"] = {
                "id": image.id, "image_id": image.image_id, "filename": image.original_filename,
                "uploaded_at": image.uploaded_at, "inspection_status": selected["inspection_status"],
                "classification": selected["classification"], "classification_confidence": selected["classification_confidence"], "severity": selected["severity"],
                "review_required": selected["review_required"], "damage_observed": selected["damage_observed"],
                "detection_status": selected["detection"].get("status", "unavailable"),
                "detection_result_state": _detection_result_state(selected["detection"], selected["has_analysis"]),
                "detection_count": (selected["detection"].get("count") if selected["detection"].get("count") is not None else len(selected["detection"].get("detections", []))) if selected["detection"].get("status") == "available" else None,
                "detection_categories": dict(Counter(item.get("class_name") for item in selected["detection"].get("detections", []) if isinstance(item, dict) and item.get("class_name"))) if selected["detection"].get("status") == "available" else {},
                "detections": [item for item in selected["detection"].get("detections", []) if isinstance(item, dict)] if selected["detection"].get("status") == "available" else None,
                "detection_confidence_mean": round(sum(_finite_metric(item.get("confidence")) for item in selected["detection"].get("detections", []) if isinstance(item, dict) and _finite_metric(item.get("confidence")) is not None) / max(1, len([item for item in selected["detection"].get("detections", []) if isinstance(item, dict) and _finite_metric(item.get("confidence")) is not None])), 4) if selected["detection"].get("status") == "available" and selected["detection"].get("detections") else None,
                "annotated_url": f"/images/{image.image_id}/annotated" if selected["detection"].get("status") == "available" else None,
                "geometry_available": selected["segmentation"].get("status") == "available" and selected["geometry"].get("status") == "available" and (selected["geometry"].get("dimensions") or {}).get("width_px") == image.processed_width and (selected["geometry"].get("dimensions") or {}).get("height_px") == image.processed_height,
                "geometry": selected["geometry"],
                "detail_url": f"/history?image_id={image.image_id}",
                "comparison_available": entry["inspection_count"] >= 2,
            }
        else:
            entry["inspection"] = {
                "inspection_status": "No inspection available", "severity": "No inspection available",
                "review_required": False, "damage_observed": None, "comparison_available": False,
            }
        if _valid_asset_coordinates(asset):
            markers.append(entry)
        else:
            without_coordinates.append(entry)
    return {
        "markers": markers, "without_coordinates": without_coordinates,
        "filter_options": filter_options,
        "counts": {"mapped_assets": len(markers), "assets_without_coordinates": len(without_coordinates)},
    }


@app.get("/maintenance/recommendations", tags=["Maintenance"])
def get_maintenance_recommendations(
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("maintenance.view"))
):
    assets_query = db.query(Asset)
    if _is_maintenance_engineer(current_user):
        assets_query = assets_query.filter(Asset.id.in_(_assigned_maintenance_asset_ids(db, current_user.id)))
    assets = assets_query.order_by(Asset.name.asc()).all()
    rows = [row for asset in assets for row in _inspection_rows(db, asset_id=asset.id)]
    grouped: Dict[int, List[Dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["asset"].id, []).append(row)
    return {
        "rule_version": "infrascan_triage_v1",
        "rules": PRIORITY_RULES,
        "disclaimer": "Rule-based maintenance triage only. It is provisional and is not an engineering safety assessment.",
        "recommendations": [_maintenance_priority(asset, grouped.get(asset.id, [])) for asset in assets],
    }


@app.get("/maintenance", tags=["Maintenance"])
def get_maintenance_records(
    status_filter: Optional[str] = None,
    asset_id: Optional[int] = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("maintenance.view")),
):
    query = db.query(MaintenanceRecord, Asset, UploadedImage).join(Asset, MaintenanceRecord.asset_id == Asset.id).outerjoin(UploadedImage, MaintenanceRecord.inspection_id == UploadedImage.id)
    if status_filter:
        if status_filter not in MAINTENANCE_STATUSES:
            raise HTTPException(status_code=422, detail="Invalid maintenance status")
        query = query.filter(MaintenanceRecord.status == status_filter)
    if asset_id is not None:
        query = query.filter(MaintenanceRecord.asset_id == asset_id)
    if canonical_role(current_user.role) == "Maintenance Engineer":
        query = query.filter(MaintenanceRecord.assignee_user_id == current_user.id)
    total = query.count()
    rows = query.order_by(MaintenanceRecord.created_at.desc(), MaintenanceRecord.id.desc()).offset(offset).limit(limit).all()
    items = []
    for record, asset, inspection in rows:
        assignee = db.query(User).filter(User.id == record.assignee_user_id).first() if record.assignee_user_id else None
        follow_up = db.query(UploadedImage).filter(UploadedImage.id == record.follow_up_inspection_id).first() if record.follow_up_inspection_id else None
        items.append(_maintenance_dict(record, asset, inspection, assignee, follow_up))
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@app.post("/maintenance", status_code=status.HTTP_201_CREATED, tags=["Maintenance"])
def create_maintenance_record(
    request: MaintenanceCreate,
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("maintenance.create")),
):
    asset = db.query(Asset).filter(Asset.id == request.asset_id).first()
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    if _is_maintenance_engineer(current_user):
        _ensure_asset_access(db, asset.id, current_user)
    inspection = None
    if request.inspection_id is not None:
        inspection = db.query(UploadedImage).filter(UploadedImage.id == request.inspection_id).first()
        if inspection is None:
            raise HTTPException(status_code=404, detail="Inspection not found")
        if inspection.asset_id != asset.id:
            raise HTTPException(status_code=400, detail="Related inspection does not belong to the selected asset")
        latest_rows = _inspection_rows(db, asset_id=asset.id)
        suggestion = _maintenance_priority(asset, latest_rows)
        if suggestion.get("inspection_id") != inspection.id:
            raise HTTPException(status_code=422, detail="Maintenance recommendations must be created from the latest inspection for this asset")
        if request.priority != suggestion["priority"]:
            raise HTTPException(status_code=422, detail="Priority does not match the current rule-based recommendation")
        if db.query(MaintenanceRecord).filter(MaintenanceRecord.asset_id == asset.id, MaintenanceRecord.inspection_id == inspection.id).first():
            raise HTTPException(status_code=409, detail="A maintenance record already exists for this asset and inspection")
    elif db.query(MaintenanceRecord).filter(
        MaintenanceRecord.asset_id == asset.id,
        MaintenanceRecord.inspection_id.is_(None),
        MaintenanceRecord.status.in_(("Pending", "Scheduled", "In Progress")),
    ).first():
        raise HTTPException(status_code=409, detail="An open maintenance plan without a linked inspection already exists for this asset")
    if request.priority == "Requires Manual Review" and not request.provisional:
        raise HTTPException(status_code=422, detail="Manual-review priority must remain provisional")
    record = MaintenanceRecord(
        asset_id=asset.id, inspection_id=inspection.id if inspection else None,
        assignee_user_id=current_user.id if canonical_role(current_user.role) == "Maintenance Engineer" else None,
        priority=request.priority, priority_score=suggestion["score"] if inspection else None,
        priority_reasons=suggestion["reasons"] if inspection else ["No linked inspection; manual review required"], provisional=True,
        recommendation=request.recommendation.strip(), status="Pending",
        scheduled_at=request.scheduled_at, notes=request.notes,
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A maintenance record already exists for this asset and inspection")
    db.refresh(record)
    return _maintenance_dict(record, asset, inspection)


@app.post("/maintenance/{maintenance_id}/assignment", status_code=201, tags=["Maintenance"])
def assign_maintenance_record(maintenance_id: int, request: MaintenanceAssignmentRequest,
                              db: Session = Depends(get_db),
                              current_user: User = Depends(require_permission("maintenance.assign"))):
    record = db.query(MaintenanceRecord).filter(MaintenanceRecord.id == maintenance_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    assignee = _active_user_with_role(db, request.maintenance_engineer_user_id, "Maintenance Engineer")
    previous_id = record.assignee_user_id
    record.assignee_user_id = assignee.id
    record.updated_at = datetime.now(timezone.utc)
    _audit(db, current_user, "maintenance.assigned", {
        "maintenance_id": record.id, "asset_id": record.asset_id,
        "previous_assignee_user_id": previous_id,
    }, assignee.id)
    db.commit()
    return {"maintenance_id": record.id, "assignee_user_id": assignee.id, "assignee_name": assignee.name}


@app.patch("/maintenance/{maintenance_id}", tags=["Maintenance"])
def update_maintenance_record(
    maintenance_id: int,
    request: MaintenanceUpdate,
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("maintenance.update")),
):
    record = db.query(MaintenanceRecord).filter(MaintenanceRecord.id == maintenance_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    if canonical_role(current_user.role) == "Maintenance Engineer" and record.assignee_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Maintenance task is not assigned to this Engineer")
    fields_set = getattr(request, "model_fields_set", None)
    if fields_set is None:
        fields_set = getattr(request, "__fields_set__", set())
    if "status" in fields_set and request.status is not None:
        record.status = request.status
        if request.status == "Completed" and request.completed_at is None and record.completed_at is None:
            record.completed_at = datetime.now(timezone.utc)
    if "scheduled_at" in fields_set:
        record.scheduled_at = request.scheduled_at
    if "completed_at" in fields_set:
        record.completed_at = request.completed_at
    if "notes" in fields_set:
        record.notes = request.notes
    if "follow_up_inspection_id" in fields_set:
        if request.follow_up_inspection_id is None:
            record.follow_up_inspection_id = None
        else:
            follow_up = db.query(UploadedImage).filter(UploadedImage.id == request.follow_up_inspection_id).first()
            if follow_up is None:
                raise HTTPException(status_code=404, detail="Follow-up inspection not found")
            if follow_up.asset_id != record.asset_id:
                raise HTTPException(status_code=400, detail="Follow-up inspection must belong to the same asset")
            if (request.status or record.status) != "Completed":
                raise HTTPException(status_code=422, detail="A follow-up inspection can be linked after the maintenance task is completed")
            record.follow_up_inspection_id = follow_up.id
    if record.status == "Scheduled" and record.scheduled_at is None:
        raise HTTPException(status_code=422, detail="A scheduled date is required for Scheduled maintenance")
    db.commit()
    db.refresh(record)
    asset = db.query(Asset).filter(Asset.id == record.asset_id).first()
    inspection = db.query(UploadedImage).filter(UploadedImage.id == record.inspection_id).first() if record.inspection_id else None
    assignee = db.query(User).filter(User.id == record.assignee_user_id).first() if record.assignee_user_id else None
    follow_up = db.query(UploadedImage).filter(UploadedImage.id == record.follow_up_inspection_id).first() if record.follow_up_inspection_id else None
    return _maintenance_dict(record, asset, inspection, assignee, follow_up)


@app.get("/dashboard/overview", tags=["Analytics"])
def get_dashboard_overview(
    start_date: Optional[date] = None, end_date: Optional[date] = None,
    asset_id: Optional[int] = None, classification: Optional[str] = None,
    severity: Optional[str] = None, inspection_status: Optional[str] = None,
    maintenance_status: Optional[str] = None,
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("dashboard.view")),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must not be after end_date")
    if maintenance_status and not has_permission(current_user, "maintenance.view"):
        raise HTTPException(status_code=403, detail="Permission required: maintenance.view")
    assets_query = db.query(Asset)
    if _is_inspector(current_user):
        assets_query = assets_query.filter(Asset.id.in_(_assigned_asset_ids(db, current_user.id)))
    elif _is_maintenance_engineer(current_user):
        assets_query = assets_query.filter(Asset.id.in_(_assigned_maintenance_asset_ids(db, current_user.id)))
    if asset_id is not None:
        assets_query = assets_query.filter(Asset.id == asset_id)
    assets = assets_query.all()
    if asset_id is not None and not assets:
        raise HTTPException(status_code=404, detail="Asset not found")
    asset_ids = {asset.id for asset in assets}
    inspector_id = current_user.id if _is_inspector(current_user) else None
    maintenance_engineer_id = current_user.id if _is_maintenance_engineer(current_user) else None
    all_filter_rows = _inspection_rows(db, inspector_id=inspector_id, maintenance_engineer_id=maintenance_engineer_id)
    maintenance_query = db.query(MaintenanceRecord, Asset).join(Asset, MaintenanceRecord.asset_id == Asset.id)
    if not has_permission(current_user, "maintenance.view"):
        # Dashboard access does not grant access to maintenance records. These
        # rows include recommendations, notes, assignees, and inspection links.
        maintenance_query = maintenance_query.filter(False)
    elif canonical_role(current_user.role) == "Maintenance Engineer":
        # Match the maintenance API: engineers can see only work assigned to them.
        maintenance_query = maintenance_query.filter(MaintenanceRecord.assignee_user_id == current_user.id)
    elif asset_ids:
        maintenance_query = maintenance_query.filter(MaintenanceRecord.asset_id.in_(asset_ids))
    if maintenance_status:
        if maintenance_status not in MAINTENANCE_STATUSES:
            raise HTTPException(status_code=422, detail="Invalid maintenance status")
        maintenance_query = maintenance_query.filter(MaintenanceRecord.status == maintenance_status)
    if start_date:
        maintenance_query = maintenance_query.filter(MaintenanceRecord.created_at >= datetime.combine(start_date, time.min, tzinfo=timezone.utc))
    if end_date:
        maintenance_query = maintenance_query.filter(MaintenanceRecord.created_at <= datetime.combine(end_date, time.max, tzinfo=timezone.utc))
    maintenance_pairs = maintenance_query.order_by(MaintenanceRecord.created_at.desc()).all()
    maintenance_asset_ids = {asset.id for _, asset in maintenance_pairs}
    rows = _inspection_rows(db, asset_id=asset_id, start_date=start_date, end_date=end_date, inspector_id=inspector_id, maintenance_engineer_id=maintenance_engineer_id)
    rows = _filter_inspection_rows(rows, classification, severity, inspection_status)
    filtered_asset_ids = {row["asset"].id for row in rows}
    if classification or severity or inspection_status:
        maintenance_pairs = [(record, asset) for record, asset in maintenance_pairs if asset.id in filtered_asset_ids]
    if maintenance_status:
        rows = [row for row in rows if row["asset"].id in maintenance_asset_ids]
        assets = [asset for asset in assets if asset.id in maintenance_asset_ids]
    analyzed = [row for row in rows if row["has_analysis"]]
    class_counts = Counter(str(row["classification"]) for row in analyzed if row["classification"])
    severity_counts = Counter(str(row["severity"]) if row["severity"] else "Unavailable" for row in analyzed)
    detection_counts = _detection_category_counts(analyzed)
    inspection_counts = Counter(str(row["inspection_status"] or "Unavailable") if row["has_analysis"] else "Pending" for row in rows)
    damaged_asset_ids = {row["asset"].id for row in analyzed if row["damage_observed"] is True}
    inspected_asset_ids = {row["asset"].id for row in analyzed}
    review_count = sum(row["review_required"] for row in analyzed)
    grouped: Dict[int, List[Dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["asset"].id, []).append(row)
    recommendations = [_maintenance_priority(asset, grouped.get(asset.id, [])) for asset in assets]
    priority_assets = {item["asset_id"] for item in recommendations if item["priority"] in {"Critical Priority", "High Priority"}}
    maint_counts = Counter(record.status for record, _ in maintenance_pairs)
    now = datetime.now(timezone.utc)
    overdue = 0
    for record, _ in maintenance_pairs:
        scheduled = record.scheduled_at
        if scheduled and scheduled.tzinfo is None:
            scheduled = scheduled.replace(tzinfo=timezone.utc)
        if record.status == "Scheduled" and scheduled is not None and scheduled < now:
            overdue += 1
    by_asset = []
    for asset in assets:
        group = [row for row in analyzed if row["asset"].id == asset.id]
        by_asset.append({"asset_id": asset.id, "asset_name": asset.name, "inspections": len(group), "damage_observations": sum(row["damage_observed"] is True for row in group), "review_required": sum(row["review_required"] for row in group)})
    recent = []
    for row in sorted(rows, key=lambda item: item["image"].uploaded_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)[:12]:
        image, asset = row["image"], row["asset"]
        recent.append({"id": image.id, "image_id": image.image_id, "asset_id": asset.id, "asset_name": asset.name, "filename": image.original_filename, "uploaded_at": image.uploaded_at, "inspection_status": row["inspection_status"] if row["has_analysis"] else "pending", "classification": row["classification"], "severity": row["severity"], "review_required": row["review_required"], "detail_url": f"/history?image_id={image.image_id}"})
    maintenance_activity = [_maintenance_dict(record, asset, db.query(UploadedImage).filter(UploadedImage.id == record.inspection_id).first() if record.inspection_id else None) for record, asset in maintenance_pairs[:8]]
    recent_assets = [
        {"asset_id": asset.id, "asset_name": asset.name, "updated_at": asset.updated_at}
        for asset in sorted((item for item in assets if item.updated_at is not None), key=lambda item: item.updated_at, reverse=True)[:8]
    ]
    return {
        "filters": {"asset_id": asset_id, "start_date": start_date, "end_date": end_date, "classification": classification, "severity": severity, "inspection_status": inspection_status, "maintenance_status": maintenance_status},
        "filter_options": {"assets": [{"id": asset.id, "name": asset.name} for asset in assets], "classifications": sorted({str(row["classification"]) for row in all_filter_rows if row["classification"]}), "severities": sorted({str(row["severity"]) for row in all_filter_rows if row["severity"]}), "inspection_statuses": sorted({str(row["inspection_status"] or "pending") for row in all_filter_rows})},
        "summary": {"total_assets": len(assets), "total_inspections": len(analyzed), "total_uploads": len(rows), "inspected_assets": len(inspected_asset_ids), "assets_with_recorded_damage": len(damaged_asset_ids), "critical_high_priority_assets": len(priority_assets), "review_required_inspections": review_count, "pending_maintenance": maint_counts.get("Pending", 0), "completed_maintenance": maint_counts.get("Completed", 0), "scheduled_maintenance": maint_counts.get("Scheduled", 0), "overdue_maintenance": overdue},
        "classification_distribution": dict(class_counts), "severity_distribution": dict(severity_counts), "inspection_status_distribution": dict(inspection_counts),
        "detection_category_distribution": detection_counts["categories"],
        "damage_by_asset": by_asset, "recent_inspections": recent, "recent_assets": recent_assets,
        "recent_maintenance": maintenance_activity,
    }


@app.get("/analytics/damage", tags=["Analytics"])
def get_damage_analytics(
    start_date: Optional[date] = None, end_date: Optional[date] = None,
    asset_id: Optional[int] = None, classification: Optional[str] = None,
    severity: Optional[str] = None, inspection_status: Optional[str] = None,
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("analytics.view")),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must not be after end_date")
    inspector_id = current_user.id if _is_inspector(current_user) else None
    all_filter_rows = _inspection_rows(db, inspector_id=inspector_id)
    rows = _filter_inspection_rows(_inspection_rows(db, asset_id, start_date, end_date, inspector_id), classification, severity, inspection_status)
    analyzed = [row for row in rows if row["has_analysis"]]
    classes = Counter(str(row["classification"]) for row in analyzed if row["classification"])
    severities = Counter(str(row["severity"]) if row["severity"] else "Unavailable" for row in analyzed)
    detection_counts = _detection_category_counts(analyzed)
    cracked = sum(str(row["classification"] or "").casefold() == "cracked" for row in analyzed)
    uncracked = sum(str(row["classification"] or "").casefold() == "uncracked" for row in analyzed)
    geometry_values: Dict[str, List[float]] = defaultdict(list)
    calibrated_values: Dict[str, List[float]] = defaultdict(list)
    pixel_values_by_dimensions: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    for row in analyzed:
        geometry = row["geometry"]
        segmentation = row["segmentation"]
        geometry_valid = _stored_geometry_is_valid(row)
        if geometry_valid:
            for key in ("crack_pixel_area", "skeleton_length_px", "mean_width_px", "min_width_px", "max_width_px", "area_percentage"):
                value = _finite_metric(geometry.get(key))
                if value is not None:
                    if key == "area_percentage":
                        geometry_values[key].append(value)
                    else:
                        dimensions = f"{row['image'].processed_width}x{row['image'].processed_height}"
                        pixel_values_by_dimensions[key][dimensions].append(value)
            coverage = _finite_metric(segmentation.get("crack_coverage_percent"))
            if coverage is not None:
                geometry_values["segmentation_coverage_percent"].append(coverage)
        calibration = geometry.get("calibration") if isinstance(geometry.get("calibration"), dict) else {}
        if geometry_valid and calibration.get("status") == "calibrated":
            for key in ("crack_length_mm", "mean_width_mm", "min_width_mm", "max_width_mm"):
                value = _finite_metric(geometry.get(key))
                if value is not None:
                    calibrated_values[key].append(value)

    def summarize(values: Dict[str, List[float]], units: Dict[str, str]) -> Dict[str, Any]:
        return {key: {"count": len(items), "mean": round(sum(items) / len(items), 3), "min": min(items), "max": max(items), "unit": units.get(key)} for key, items in values.items() if items}
    pixel_units = {"crack_pixel_area": "px²", "skeleton_length_px": "px", "mean_width_px": "px", "min_width_px": "px", "max_width_px": "px", "area_percentage": "%", "segmentation_coverage_percent": "%"}
    physical_units = {"crack_length_mm": "mm", "mean_width_mm": "mm", "min_width_mm": "mm", "max_width_mm": "mm"}
    image_space_summary = summarize(geometry_values, pixel_units)
    for key, dimension_groups in pixel_values_by_dimensions.items():
        image_space_summary[key] = {
            "unit": pixel_units.get(key),
            "by_dimensions": summarize(dimension_groups, {dimension: pixel_units.get(key) for dimension in dimension_groups}),
        }
    grouped: Dict[int, List[Dict[str, Any]]] = {}
    for row in analyzed:
        grouped.setdefault(row["asset"].id, []).append(row)
    asset_stats = []
    trend_rows = []
    for asset_id_value, asset_rows in grouped.items():
        asset_rows.sort(key=lambda row: row["image"].uploaded_at or datetime.min.replace(tzinfo=timezone.utc))
        asset = asset_rows[-1]["asset"]
        observations = sum(row["damage_observed"] is True for row in asset_rows)
        mean_coverage_values = [value for row in asset_rows for _, value in [_coverage_metric(row)] if value is not None]
        asset_stats.append({"asset_id": asset.id, "asset_name": asset.name, "inspections": len(asset_rows), "damage_observations": observations, "repeated_damage": observations >= 2, "mean_coverage_percent": round(sum(mean_coverage_values) / len(mean_coverage_values), 3) if mean_coverage_values else None, "latest_severity": asset_rows[-1]["severity"]})
        for older, newer in zip(asset_rows, asset_rows[1:]):
            changes = []
            old_key, old_coverage = _coverage_metric(older)
            new_key, new_coverage = _coverage_metric(newer)
            if old_key == new_key and old_coverage is not None and new_coverage is not None:
                changes.append({"metric": "Crack coverage", "older": old_coverage, "newer": new_coverage, "delta": round(new_coverage - old_coverage, 3), "unit": "%"})
            old_geometry, new_geometry = older["geometry"], newer["geometry"]
            old_geometry_valid = _stored_geometry_is_valid(older)
            new_geometry_valid = _stored_geometry_is_valid(newer)
            old_cal = old_geometry_valid and (old_geometry.get("calibration") or {}).get("status") == "calibrated"
            new_cal = new_geometry_valid and (new_geometry.get("calibration") or {}).get("status") == "calibrated"
            for key, label, unit, dimension_key in (("crack_length_mm", "Crack length", "mm", None), ("mean_width_mm", "Mean crack width", "mm", None), ("min_width_mm", "Minimum crack width", "mm", None), ("max_width_mm", "Maximum crack width", "mm", None)):
                a, b = _finite_metric(old_geometry.get(key)), _finite_metric(new_geometry.get(key))
                if old_cal and new_cal and a is not None and b is not None:
                    changes.append({"metric": label, "older": a, "newer": b, "delta": round(b - a, 3), "unit": unit})
            same_dimensions = (older["image"].processed_width, older["image"].processed_height) == (newer["image"].processed_width, newer["image"].processed_height)
            if same_dimensions and old_geometry_valid and new_geometry_valid:
                for key, label, unit in (("skeleton_length_px", "Crack length", "px"), ("mean_width_px", "Mean crack width", "px"), ("min_width_px", "Minimum crack width", "px"), ("max_width_px", "Maximum crack width", "px"), ("crack_pixel_area", "Crack area", "px²")):
                    a, b = _finite_metric(old_geometry.get(key)), _finite_metric(new_geometry.get(key))
                    if a is not None and b is not None:
                        changes.append({"metric": label, "older": a, "newer": b, "delta": round(b - a, 3), "unit": unit})
            old_score = _finite_metric(older["severity_assessment"].get("score"))
            new_score = _finite_metric(newer["severity_assessment"].get("score"))
            if old_score is not None and new_score is not None and not older["review_required"] and not newer["review_required"]:
                changes.append({"metric": "Preliminary severity score", "older": old_score, "newer": new_score, "delta": round(new_score - old_score, 3), "unit": "/100"})
            if changes:
                trend_rows.append({"asset_id": asset.id, "asset_name": asset.name, "older_image_id": older["image"].image_id, "newer_image_id": newer["image"].image_id, "older_date": older["image"].uploaded_at, "newer_date": newer["image"].uploaded_at, "changes": changes})

    infrastructure_type_distribution = Counter(str(row["asset"].type or "Unspecified") for row in analyzed)
    maintenance_priority_distribution = Counter()
    for asset_rows in grouped.values():
        priority_rows = sorted(
            asset_rows,
            key=lambda row: row["image"].uploaded_at or datetime.min.replace(tzinfo=timezone.utc),
            reverse=True,
        )
        maintenance_priority = _maintenance_priority(priority_rows[0]["asset"], priority_rows)
        maintenance_priority_distribution[maintenance_priority["priority"]] += 1

    by_day = Counter(row["image"].uploaded_at.date().isoformat() for row in analyzed if row["image"].uploaded_at)
    detection_by_day: Dict[str, Counter] = defaultdict(Counter)
    for row in analyzed:
        stamp = row["image"].uploaded_at
        detection = row.get("detection") if isinstance(row.get("detection"), dict) else {}
        items = detection.get("detections")
        if stamp is None or detection.get("status") != "available" or not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            name = item.get("class_name")
            if name in SUPPORTED_DAMAGE_DETECTION_LABELS:
                detection_by_day[stamp.date().isoformat()][name] += 1
            else:
                class_id = item.get("class_id")
                safe_id = class_id if isinstance(class_id, int) and not isinstance(class_id, bool) else "unknown"
                detection_by_day[stamp.date().isoformat()][f"Unmapped class (ID {safe_id})"] += 1
    by_asset_class = {}
    for row in analyzed:
        key = str(row["asset"].id)
        if key not in by_asset_class:
            by_asset_class[key] = {"asset_id": row["asset"].id, "asset_name": row["asset"].name, "classifications": Counter()}
        if row["classification"]:
            by_asset_class[key]["classifications"][str(row["classification"])] += 1
    return {
        "filters": {"start_date": start_date, "end_date": end_date, "asset_id": asset_id, "classification": classification, "severity": severity, "inspection_status": inspection_status},
        "totals": {"inspections": len(analyzed), "cracked": cracked, "uncracked": uncracked, "review_required": sum(row["review_required"] for row in analyzed), "unavailable_classification": sum(not row["classification"] for row in analyzed), "available_detector_inspections": detection_counts["available_inspections"], "detected_damage_instances": detection_counts["detection_total"], "unmapped_detection_instances": detection_counts["unmapped_detections"]},
        "classification_distribution": dict(classes), "severity_distribution": dict(severities),
        "detection_category_distribution": detection_counts["categories"],
        "infrastructure_type_distribution": dict(infrastructure_type_distribution),
        "maintenance_priority_distribution": dict(maintenance_priority_distribution),
        "inspection_status_distribution": dict(Counter(str(row["inspection_status"] or "Unavailable") for row in analyzed)),
        "damage_by_date": [{"date": day, "inspections": count} for day, count in sorted(by_day.items())],
        "detection_by_date": [{"date": day, "categories": dict(counts), "total": sum(counts.values())} for day, counts in sorted(detection_by_day.items())],
        "damage_by_asset": [{**item, "classifications": dict(item["classifications"])} for item in by_asset_class.values()],
        "asset_statistics": asset_stats, "historical_trends": trend_rows,
        "geometry": {"image_space": image_space_summary, "calibrated_physical": summarize(calibrated_values, physical_units), "note": "Pixel measurements are grouped by processed image dimensions; percentages are image-relative. Calibrated millimetre measurements are summarized separately."},
        "filter_options": {"assets": [{"id": a.id, "name": a.name} for a in db.query(Asset).order_by(Asset.name).all()], "classifications": sorted({str(row["classification"]) for row in all_filter_rows if row["classification"]}), "severities": sorted({str(row["severity"]) for row in all_filter_rows if row["severity"]}), "inspection_statuses": sorted({str(row["inspection_status"] or "pending") for row in all_filter_rows if row["has_analysis"]})},
    }


# ---------------- AUTHENTICATED IMAGE PREVIEW ----------------

@app.get("/images/{image_id}/preview", tags=["Images"])
def get_processed_image(
    image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("inspections.view"))
):
    record = db.query(UploadedImage).filter(
        UploadedImage.image_id == image_id
    ).first()

    if record is None:
        raise HTTPException(status_code=404, detail="Image not found")

    # Match history/detail permissions: an Inspector may preview media for an
    # explicitly assigned inspection or an inspection on an assigned asset.
    # Upload ownership alone is not the authorization boundary.
    _ensure_inspection_access(db, record, current_user)

    # Resolve the stored path and ensure it stays inside the processed folder.
    image_path = (BASE_DIR / record.processed_path).resolve()

    try:
        image_path.relative_to(PROCESSED_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid image path")

    if not image_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Processed image file not found"
        )

    return FileResponse(
        path=image_path,
        media_type="image/jpeg",
        filename=f"{record.image_id}.jpg"
    )


@app.get("/images/{image_id}/original", tags=["Images"])
def get_original_image(
    image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("inspections.view"))
):
    """Returns the untouched uploaded image through the authenticated API."""
    record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Image not found")
    _ensure_inspection_access(db, record, current_user)
    image_path = (BASE_DIR / record.original_path).resolve()
    try:
        image_path.relative_to(ORIGINAL_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid image path")
    if not image_path.is_file():
        raise HTTPException(status_code=404, detail="Original image file not found")
    media_type = "image/png" if str(record.original_format).upper() == "PNG" else "image/jpeg"
    return FileResponse(path=image_path, media_type=media_type, filename=record.original_filename)


# ---------------- ML INSPECTION & EVALUATION ENDPOINTS ----------------

ML_RESULTS_DIR = BASE_DIR / "uploads" / "ml_results"
ML_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# In-memory set to prevent concurrent duplicate inspection requests for the same image
_inspections_in_progress: set = set()


def _stage_inspection_artifacts(image_id: str, previous_analysis):
    """Journal and move prior outputs so failures and process crashes can recover."""
    if Path(image_id).name != image_id or image_id in {".", ".."}:
        raise ValueError("Invalid image identifier")
    ML_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    paths = [ML_RESULTS_DIR / f"{image_id}_{suffix}" for suffix in (
        "mask.png", "gradcam_heatmap.png", "gradcam_overlay.jpg",
        "gradcampp_heatmap.png", "gradcampp_overlay.jpg",
        "saliency_heatmap.png", "saliency_overlay.jpg", "annotated.jpg",
        "analysis.json",
    )]
    backup_dir = Path(tempfile.mkdtemp(prefix=f".{image_id}-backup-", dir=ML_RESULTS_DIR))
    backups = {}
    try:
        manifest = {
            "image_id": image_id,
            "previous_analysis_sha256": _analysis_digest(previous_analysis),
            "artifacts": [path.name for path in paths],
        }
        manifest_temp = backup_dir / ".recovery.tmp"
        with manifest_temp.open("x", encoding="utf-8") as handle:
            json.dump(manifest, handle, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(manifest_temp, backup_dir / "recovery.json")
        for path in paths:
            if path.is_file():
                backup = backup_dir / path.name
                os.replace(path, backup)
                backups[path] = backup
    except Exception:
        _restore_inspection_artifacts(paths, backups, backup_dir)
        raise
    return paths, backups, backup_dir


def _analysis_digest(value) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    import hashlib
    return hashlib.sha256(encoded).hexdigest()


def recover_interrupted_inspections(db: Session, results_dir: Path) -> dict[str, int]:
    """Resolve only well-formed journals by comparing their DB snapshot.

    If the row still has its pre-run analysis, discard partial outputs and
    restore the previous artifacts. If the committed analysis changed, keep
    the completed outputs and remove the stale backup. Unknown journals are
    left untouched for manual review.
    """
    recovered = {"restored": 0, "finalized": 0, "unknown": 0}
    candidates = list(results_dir.glob(".*-backup-*")) if results_dir.is_dir() else []
    if not candidates:
        return recovered
    import logging
    logger = logging.getLogger("infrascan")
    allowed_suffixes = {
        "mask.png", "gradcam_heatmap.png", "gradcam_overlay.jpg",
        "gradcampp_heatmap.png", "gradcampp_overlay.jpg", "saliency_heatmap.png",
        "saliency_overlay.jpg", "annotated.jpg", "analysis.json",
    }
    records = {row.image_id: row for row in db.query(UploadedImage).all()}
    for backup_dir in candidates:
        if not backup_dir.is_dir() or backup_dir.parent.resolve() != results_dir.resolve():
            continue
        try:
            manifest_path = backup_dir / "recovery.json"
            if not manifest_path.is_file():
                contents = {child.name for child in backup_dir.iterdir()}
                if contents <= {".recovery.tmp"}:
                    shutil.rmtree(backup_dir)
                    recovered["finalized"] += 1
                    continue
                raise ValueError("recovery manifest missing")
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            image_id = manifest["image_id"]
            expected_names = {f"{image_id}_{suffix}" for suffix in allowed_suffixes}
            if (not isinstance(image_id, str) or Path(image_id).name != image_id
                    or set(manifest.get("artifacts", [])) != expected_names
                    or not isinstance(manifest.get("previous_analysis_sha256"), str)
                    or len(manifest["previous_analysis_sha256"]) != 64):
                raise ValueError("invalid recovery manifest")
            record = records.get(image_id)
            if record is None:
                shutil.rmtree(backup_dir)
                recovered["finalized"] += 1
                continue
            if _analysis_digest(record.analysis_json) == manifest["previous_analysis_sha256"]:
                for name in expected_names:
                    backup = backup_dir / name
                    target = results_dir / name
                    if backup.is_file():
                        target.unlink(missing_ok=True)
                        os.replace(backup, target)
                recovered["restored"] += 1
            else:
                # The DB commit is authoritative. A process can die after the
                # commit but before the compatibility JSON cache is written;
                # rebuild that cache atomically before discarding the journal.
                _write_recovered_analysis_cache(
                    results_dir / f"{image_id}_analysis.json", record.analysis_json,
                )
                recovered["finalized"] += 1
            shutil.rmtree(backup_dir)
        except Exception as exc:
            recovered["unknown"] += 1
            logger.warning("Leaving an unrecognized inspection recovery journal (%s)", type(exc).__name__)
    return recovered


def _write_recovered_analysis_cache(path: Path, analysis: Any) -> None:
    if not isinstance(analysis, dict):
        raise ValueError("Committed inspection analysis is not a JSON object")
    cache_temp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent,
            prefix=f".{path.stem}-recovery-", suffix=".tmp", delete=False,
        ) as handle:
            cache_temp = Path(handle.name)
            json.dump(analysis, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(cache_temp, path)
    except Exception:
        if cache_temp:
            cache_temp.unlink(missing_ok=True)
        raise


def _restore_inspection_artifacts(paths, backups, backup_dir):
    """Discard partial outputs and restore artifacts from before the attempt."""
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
    for path, backup in backups.items():
        try:
            if backup.exists():
                os.replace(backup, path)
        except OSError:
            import logging
            logging.getLogger("infrascan").exception("Unable to restore a prior inspection artifact")
    if backup_dir:
        shutil.rmtree(backup_dir, ignore_errors=True)


@app.get("/ml/reports/summary", tags=["ML Inspection"])
def get_ml_evaluation_summary(
    current_user: User = Depends(require_permission("models.view"))
):
    """Returns aggregated Milestone 2 ML evaluation summary and metrics."""
    if not HAS_ML:
        raise HTTPException(status_code=503, detail="ML evaluation module unavailable")
    try:
        return get_evaluation_summary()
    except Exception as e:
        import logging
        logging.getLogger("infrascan").exception("Failed to load ML evaluation summary")
        raise HTTPException(status_code=500, detail="Failed to load model evaluation summary. Check server logs.")


@app.get("/ml/reports/milestone2/export", tags=["ML Inspection"])
def export_milestone2_report_bundle(
    current_user: User = Depends(require_permission("reports.generate")),
):
    """Download the current Milestone 2 report bundle for authorized report users."""
    report_bundle = ML_DIR / "outputs" / "milestone2_report_bundle.zip"
    if not report_bundle.is_file():
        raise HTTPException(status_code=404, detail="Milestone 2 report bundle is not available.")
    return FileResponse(
        path=report_bundle,
        media_type="application/zip",
        filename="infrascan_milestone2_reports.zip",
    )


@app.post("/images/{image_id}/inspect", tags=["ML Inspection"])
def run_ml_inspection(
    image_id: str,
    calibration: Optional[Dict[str, Any]] = Body(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("analysis.run"))
):
    """
    Runs the full multi-stage ML inspection pipeline:
    1. Quality assessment
    2. Concrete crack classification (MobileNetV2)
    3. YOLO damage detection (RDD road damages)
    4. Crack segmentation (Lightweight U-Net)
    5. Crack geometry extraction (pixel area, length, width, severity)
    """
    if not HAS_ML:
        raise HTTPException(status_code=503, detail="ML inspection services not loaded")

    # Prevent duplicate concurrent inspections for the same image
    if image_id in _inspections_in_progress:
        raise HTTPException(status_code=409, detail="An inspection is already running for this image. Please wait.")

    record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Image record not found")
    _check_inspection_owner(db, record, current_user)

    image_path = (BASE_DIR / record.processed_path).resolve()
    if not image_path.is_file():
        raise HTTPException(status_code=404, detail="Processed image file not found")

    geometry_calibration = calibration
    if (
        isinstance(calibration, dict)
        and calibration.get("method") == "reference_object"
        and calibration.get("pixel_space") == "original_uploaded"
    ):
        # The segmentation mask is measured on the resized, orientation-
        # corrected inspection image. Convert user-measured original pixels
        # into that coordinate space before deriving mm/px.
        try:
            original_path = (BASE_DIR / record.original_path).resolve()
            original_path.relative_to(ORIGINAL_DIR.resolve())
            with Image.open(original_path) as source:
                oriented = ImageOps.exif_transpose(source)
                source_width, source_height = oriented.size
            if source_width <= 0 or source_height <= 0:
                raise ValueError("Original image dimensions are invalid")
            scale_x = record.processed_width / source_width
            scale_y = record.processed_height / source_height
            processed_reference_pixels = float(calibration.get("reference_pixels")) * ((scale_x + scale_y) / 2.0)
            geometry_calibration = {
                **calibration,
                "reference_pixels": processed_reference_pixels,
                "input_reference_pixels": calibration.get("reference_pixels"),
                "input_pixel_space": "original_uploaded",
                "pixel_space": "processed_inspection_image",
                "resize_scale_x": scale_x,
                "resize_scale_y": scale_y,
            }
        except Exception:
            geometry_calibration = {"method": "unsupported_original_reference"}

    _inspections_in_progress.add(image_id)
    artifact_paths = []
    artifact_backups = {}
    artifact_backup_dir = None
    analysis_persisted = False
    try:
        artifact_paths, artifact_backups, artifact_backup_dir = _stage_inspection_artifacts(image_id, record.analysis_json)
        # 1. Image Quality Assessment
        qa = assess_image_quality(image_path)

        # Run each model independently so an unavailable YOLO/U-Net checkpoint
        # does not block a working classifier (and never appears as a negative).
        try:
            cls_result = predict_crack(image_path)
        except Exception:
            cls_result = {"class_id": -1, "prediction": None, "confidence": None,
                          "probabilities": {}, "status": "unavailable",
                          "error": "Classification model could not be loaded or run."}
        cls_available = cls_result.get("class_id") in (0, 1) and not cls_result.get("error")
        cls_result["status"] = "available" if cls_available else "unavailable"

        # The verified four-class model is used only when its matching reviewed
        # checkpoint is installed. The old five-class pilot is never loaded.
        try:
            det_result = detect_damage(image_path)
        except Exception as exc:
            det_result = {
                "status": "failed",
                "detections": [],
                "count": None,
                "error": f"YOLO detection could not run ({type(exc).__name__}).",
            }
        det_available = det_result.get("status") == "available" and not det_result.get("error")

        try:
            seg_result = segment_crack(image_path)
        except Exception as exc:
            seg_result = {"error": str(exc) or "Segmentation model could not be loaded or run."}
        seg_available = (
            not seg_result.get("error")
            and seg_result.get("mask_array") is not None
            and seg_result.get("mask_image") is not None
        )
        if seg_available:
            mask_shape = tuple(getattr(seg_result["mask_array"], "shape", ()))
            mask_size = tuple(getattr(seg_result["mask_image"], "size", ()))
            if mask_shape != (record.processed_height, record.processed_width) or mask_size != (record.processed_width, record.processed_height):
                seg_result["error"] = "Segmentation output dimensions do not match the processed inspection image."
                seg_available = False

        # 5. Geometry is meaningful only when a real segmentation mask exists.
        if seg_available:
            geo_result = extract_crack_geometry(seg_result["mask_array"], calibration=geometry_calibration)
            geo_result["status"] = "available"
            seg_result["mask_image"].save(ML_RESULTS_DIR / f"{image_id}_mask.png")
        else:
            geo_result = {
                "status": "unavailable", "reason": seg_result.get("error"),
                "calibration": {
                    "status": "uncalibrated", "method": None, "mm_per_pixel": None,
                    "reason": "Physical measurements require valid scale calibration."
                },
                "crack_length_mm": None, "mean_width_mm": None, "max_width_mm": None,
            }
            (ML_RESULTS_DIR / f"{image_id}_mask.png").unlink(missing_ok=True)

        severity_result = assess_damage_severity(cls_result, geo_result, qa)
        detection_items = det_result.get("detections") if isinstance(det_result.get("detections"), list) else []
        detection_labels = sorted({
            str(item.get("class_name")) for item in detection_items
            if isinstance(item, dict) and item.get("class_name")
        }) if det_available else []
        detection_confidences = [
            value for item in detection_items if isinstance(item, dict)
            for value in [_finite_metric(item.get("confidence"))]
            if value is not None and 0 <= value <= 1
        ] if det_available else []
        severity_result["detection_context"] = {
            "status": "available" if det_available else "unavailable",
            "detected_instances": det_result.get("count") if det_available else None,
            "damage_categories": detection_labels if det_available else None,
            "max_detection_confidence": max(detection_confidences) if detection_confidences else None,
            "score_contribution": 0.0,
            "note": "YOLO category/count evidence is shown for reviewer context; the provisional severity score remains geometry-based because class/location weightings have not been engineering validated.",
        }
        geo_result["severity"] = severity_result.get("category") or (
            "Insufficient data" if severity_result.get("status") == "insufficient_data" else "Unavailable"
        )

        explainability_result = {
            "status": "unavailable",
            "reason": "Grad-CAM explanation is unavailable for this inspection.",
            "explanation": "Grad-CAM highlights image regions that influenced the model's prediction. It helps interpret the model output but does not guarantee that the highlighted regions are correct.",
        }
        heatmap_path = ML_RESULTS_DIR / f"{image_id}_gradcam_heatmap.png"
        gradcam_overlay_path = ML_RESULTS_DIR / f"{image_id}_gradcam_overlay.jpg"
        gradcam_pp_heatmap_path = ML_RESULTS_DIR / f"{image_id}_gradcampp_heatmap.png"
        gradcam_pp_overlay_path = ML_RESULTS_DIR / f"{image_id}_gradcampp_overlay.jpg"
        saliency_heatmap_path = ML_RESULTS_DIR / f"{image_id}_saliency_heatmap.png"
        saliency_overlay_path = ML_RESULTS_DIR / f"{image_id}_saliency_overlay.jpg"
        if cls_available:
            try:
                gradcam_result = generate_gradcam(image_path, target_class=int(cls_result["class_id"]))
                gradcam_result["heatmap"].save(heatmap_path, format="PNG")
                gradcam_result["overlay"].save(gradcam_overlay_path, format="JPEG", quality=92)
                explainability_result = {
                    "status": "available",
                    "model_name": cls_result.get("model_name", "MobileNetV2"),
                    "predicted_class": gradcam_result["predicted_class"],
                    "target_class": gradcam_result["target_class"],
                    "confidence": round(gradcam_result["confidence"], 4),
                    "target_layer": gradcam_result["target_layer"],
                    "width": gradcam_result["width"],
                    "height": gradcam_result["height"],
                    "original_image_url": f"/images/{image_id}/original",
                    "heatmap_url": f"/images/{image_id}/gradcam/heatmap",
                    "overlay_url": f"/images/{image_id}/gradcam/overlay",
                    "gradcam_pp_status": "not_run",
                    "saliency_status": "not_run",
                    "explanation": "Grad-CAM highlights image regions that influenced the model's prediction. It helps interpret the model output but does not guarantee that the highlighted regions are correct.",
                }
                try:
                    pp = generate_gradcam_pp(image_path, target_class=int(cls_result["class_id"]))
                    pp["heatmap"].save(gradcam_pp_heatmap_path, format="PNG")
                    pp["overlay"].save(gradcam_pp_overlay_path, format="JPEG", quality=92)
                    explainability_result.update({"gradcam_pp_status":"available", "gradcam_pp_target_layer":pp["target_layer"], "gradcam_pp_heatmap_url":f"/images/{image_id}/explanation/gradcampp-heatmap", "gradcam_pp_overlay_url":f"/images/{image_id}/explanation/gradcampp-overlay"})
                except Exception as exc:
                    explainability_result["gradcam_pp_status"] = "unavailable"
                    explainability_result["gradcam_pp_reason"] = f"Grad-CAM++ could not be generated ({type(exc).__name__})."
                    gradcam_pp_heatmap_path.unlink(missing_ok=True); gradcam_pp_overlay_path.unlink(missing_ok=True)
                try:
                    sal = generate_saliency(image_path, target_class=int(cls_result["class_id"]))
                    sal["heatmap"].save(saliency_heatmap_path, format="PNG")
                    sal["overlay"].save(saliency_overlay_path, format="JPEG", quality=92)
                    explainability_result.update({"saliency_status":"available", "saliency_method":sal["method"], "saliency_heatmap_url":f"/images/{image_id}/explanation/saliency-heatmap", "saliency_overlay_url":f"/images/{image_id}/explanation/saliency-overlay"})
                except Exception as exc:
                    explainability_result["saliency_status"] = "unavailable"
                    explainability_result["saliency_reason"] = f"Input-gradient saliency could not be generated ({type(exc).__name__})."
                    saliency_heatmap_path.unlink(missing_ok=True); saliency_overlay_path.unlink(missing_ok=True)
            except Exception as exc:
                import logging
                logging.getLogger("infrascan").warning("Grad-CAM unavailable for image_id=%s: %s", image_id, exc)
                explainability_result["reason"] = "The classifier result is available, but its Grad-CAM visualization could not be generated."
                heatmap_path.unlink(missing_ok=True)
                gradcam_overlay_path.unlink(missing_ok=True)
                for path in (gradcam_pp_heatmap_path, gradcam_pp_overlay_path, saliency_heatmap_path, saliency_overlay_path): path.unlink(missing_ok=True)
        else:
            heatmap_path.unlink(missing_ok=True)
            gradcam_overlay_path.unlink(missing_ok=True)
            for path in (gradcam_pp_heatmap_path, gradcam_pp_overlay_path, saliency_heatmap_path, saliency_overlay_path): path.unlink(missing_ok=True)

        # Preserve whichever actual visual outputs are available.
        annotated_url = None
        if det_available or seg_available:
            with Image.open(image_path) as source_image:
                base_annotated = det_result.get("annotated_image") or source_image.convert("RGB")
                if seg_available:
                    final_overlay = visualize_geometry(base_annotated, seg_result["mask_array"], geo_result)
                else:
                    final_overlay = base_annotated
                annotated_path = ML_RESULTS_DIR / f"{image_id}_annotated.jpg"
                final_overlay.save(annotated_path, format="JPEG", quality=92)
                annotated_url = f"/images/{image_id}/annotated"
        else:
            (ML_RESULTS_DIR / f"{image_id}_annotated.jpg").unlink(missing_ok=True)

        analysis_data = build_analysis_result(
            image_id=image_id,
            asset_id=record.asset_id,
            filename=record.original_filename,
            quality_assessment=qa,
            classification=cls_result,
            model_availability={
                "classification": "available" if cls_available else "unavailable",
                "detection": "available" if det_available else "failed" if det_result.get("status") == "failed" else "unavailable",
                "segmentation": "available" if seg_available else "unavailable",
            },
            inspection_status="complete" if cls_available and det_available and seg_available else "partial",
            detection={
                "status": "available" if det_available else "failed" if det_result.get("status") == "failed" else "unavailable",
                "count": det_result.get("count") if det_available else None,
                "detections": det_result.get("detections", []) if det_available else [],
                "reason": det_result.get("error") if not det_available else None,
                "result_state": _detection_result_state(det_result, True),
                "model_name": det_result.get("model_name", "YOLO11n India RDD four-class"),
                "updated_at": datetime.now(timezone.utc).isoformat() if det_available else None,
            },
            segmentation={
                "status": "available" if seg_available else "unavailable",
                "crack_pixel_count": seg_result.get("crack_pixel_count") if seg_available else None,
                "crack_coverage_percent": seg_result.get("crack_coverage_percent") if seg_available else None,
                "mask_dimensions": list(seg_result["mask_array"].shape) if seg_available else None,
                "threshold": seg_result.get("threshold") if seg_available else None,
                "mask_url": f"/images/{image_id}/mask" if seg_available else None,
                "reason": seg_result.get("error") if not seg_available else None,
            },
            geometry=geo_result,
            severity_assessment=severity_result,
            explainability=explainability_result,
            annotated_url=annotated_url,
            inspected_at=record.uploaded_at.isoformat() if record.uploaded_at else None,
        )

        # Persist the structured result on the uploaded-image row. Keep the
        # JSON file as a backward-compatible cache/fallback for older callers.
        record.analysis_json = analysis_data
        # In-app notifications are tied to this saved inspection and deduplicated
        # by event key, so retrying analysis cannot create duplicate alerts.
        event_key = f"inspection:{record.id}:processed"
        if record.uploaded_by_id:
            if db.query(Notification.id).filter(Notification.event_key == event_key).first() is None:
                sev = severity_result.get("category") or severity_result.get("status_label") or "unavailable"
                db.add(Notification(user_id=record.uploaded_by_id, inspection_id=record.id, asset_id=record.asset_id,
                    event_key=event_key, kind="inspection_completed",
                    message=f"Inspection for asset {record.asset_id} completed with preliminary severity: {sev}."))
            category = str(severity_result.get("category") or "").casefold()
            if category in {"high", "critical", "severe"}:
                alert_key = f"inspection:{record.id}:high-severity"
                if db.query(Notification.id).filter(Notification.event_key == alert_key).first() is None:
                    db.add(Notification(user_id=record.uploaded_by_id, inspection_id=record.id, asset_id=record.asset_id,
                        event_key=alert_key, kind="high_severity_damage",
                        message=f"High-severity preliminary damage was detected for asset {record.asset_id}; engineering review is recommended."))
        analysis_json_path = ML_RESULTS_DIR / f"{image_id}_analysis.json"
        analysis_json_text = json.dumps(analysis_data, indent=2)
        db.commit()
        analysis_persisted = True
        # The database row is authoritative. The JSON file is a compatibility
        # cache, so a cache write failure must not turn a committed inference
        # into a misleading failed request.
        cache_temp = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=ML_RESULTS_DIR,
                prefix=f".{image_id}-analysis-", suffix=".tmp", delete=False,
            ) as cache_file:
                cache_temp = Path(cache_file.name)
                cache_file.write(analysis_json_text)
                cache_file.flush()
                os.fsync(cache_file.fileno())
            os.replace(cache_temp, analysis_json_path)
        except OSError:
            import logging
            logging.getLogger("infrascan").exception("Could not update inspection JSON cache")
            if cache_temp:
                cache_temp.unlink(missing_ok=True)
            previous_cache = artifact_backups.get(analysis_json_path)
            if previous_cache and previous_cache.exists():
                os.replace(previous_cache, analysis_json_path)
                artifact_backups.pop(analysis_json_path, None)
        if artifact_backup_dir:
            shutil.rmtree(artifact_backup_dir, ignore_errors=True)

        return analysis_data

    except HTTPException:
        if not analysis_persisted and artifact_backup_dir:
            _restore_inspection_artifacts(artifact_paths, artifact_backups, artifact_backup_dir)
        raise
    except Exception:
        import logging
        logging.getLogger("infrascan").exception("ML inspection pipeline failed for image_id=%s", image_id)
        if not analysis_persisted and artifact_backup_dir:
            _restore_inspection_artifacts(artifact_paths, artifact_backups, artifact_backup_dir)
        try:
            db.rollback()
            failure_key = f"inspection:{record.id}:failed"
            if db.query(Notification.id).filter(Notification.event_key == failure_key).first() is None:
                db.add(Notification(user_id=record.uploaded_by_id or current_user.id, inspection_id=record.id,
                    asset_id=record.asset_id, event_key=failure_key, kind="inspection_failed",
                    message=f"Inspection processing failed for asset {record.asset_id}. Retry the saved inspection or contact an administrator."))
                db.commit()
        except Exception:
            db.rollback()
        raise HTTPException(status_code=500, detail="AI damage inspection failed. The ML pipeline encountered an error. Please try again.")
    finally:
        _inspections_in_progress.discard(image_id)


@app.get("/images/{image_id}/analysis", tags=["ML Inspection"])
def get_image_analysis(
    image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("analysis.view"))
):
    """Returns previously computed inspection analysis or analyzed=False."""
    record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Image not found")
    _check_inspection_owner(db, record, current_user)

    data = _load_saved_analysis(record)
    if data:
        data["analyzed"] = True
        return data

    return {
        "analyzed": False,
        "image_id": image_id,
        "asset_id": record.asset_id,
        "filename": record.original_filename
    }


@app.get("/images/{image_id}/report.pdf", tags=["Reports"])
def download_inspection_report(image_id: str, db: Session = Depends(get_db), current_user: User = Depends(require_permission("reports.generate"))):
    """Create a readable preliminary inspection report from the persisted result."""
    record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Inspection not found")
    _check_inspection_owner(db, record, current_user)
    analysis = _load_saved_analysis(record)
    if not analysis:
        raise HTTPException(status_code=409, detail="This inspection has no saved AI results to report")
    asset = db.query(Asset).filter(Asset.id == record.asset_id).first()
    if asset is None:
        raise HTTPException(status_code=404, detail="Inspection asset not found")
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as PdfImage
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="PDF export dependency is unavailable") from exc
    from xml.sax.saxutils import escape
    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter, rightMargin=0.6*inch, leftMargin=0.6*inch, topMargin=0.6*inch, bottomMargin=0.6*inch)
    styles = getSampleStyleSheet()
    story = [Paragraph("InfraScan Preliminary Inspection Report", styles["Title"]), Spacer(1, 8),
        Paragraph("AI generated observations for review. This is not a certified engineering assessment.", styles["Italic"]), Spacer(1, 10)]
    detail_rows = [["Report ID", f"IN-{record.id}"], ["Asset", f"{asset.name} (#{asset.id})"], ["Infrastructure type", asset.type], ["Location", asset.location], ["Inspection date", str(record.uploaded_at or "Unavailable")], ["Report generated", datetime.now(timezone.utc).isoformat()], ["Image", record.original_filename]]
    table = Table([[escape(str(a)), escape(str(b))] for a,b in detail_rows], colWidths=[1.55*inch, 5.35*inch])
    table.setStyle(TableStyle([("BACKGROUND", (0,0),(0,-1), colors.HexColor("#edf2f8")), ("GRID",(0,0),(-1,-1),.4,colors.HexColor("#ccd5e1")), ("VALIGN",(0,0),(-1,-1),"TOP"), ("PADDING",(0,0),(-1,-1),6)]))
    story += [table, Spacer(1, 12)]
    for heading, obj in (("Image quality", analysis.get("quality_assessment", {})), ("Classification", analysis.get("classification", {})), ("Severity", analysis.get("severity_assessment", {})), ("Geometry", analysis.get("geometry", {})), ("Segmentation", analysis.get("segmentation", {})), ("Explainability", analysis.get("explainability", {}))):
        if not isinstance(obj, dict): obj = {}
        text = "; ".join(f"{k.replace('_',' ').title()}: {v}" for k,v in obj.items() if not isinstance(v, (dict,list)) and v is not None) or "Unavailable"
        story += [Paragraph(escape(heading), styles["Heading2"]), Paragraph(escape(text), styles["BodyText"]), Spacer(1,5)]
    detection = analysis.get("detection") if isinstance(analysis.get("detection"), dict) else {}
    detections = detection.get("detections") if isinstance(detection.get("detections"), list) else []
    story += [Paragraph("Damage detections", styles["Heading2"])]
    if detections:
        rows = [["Category", "Confidence", "Bounding box (px)"]]
        for item in detections:
            rows.append([str(item.get("class_name") or "Unspecified"), str(item.get("confidence", "Unavailable")), str(item.get("bbox", "Unavailable"))])
        dt = Table([[escape(str(c)) for c in row] for row in rows], repeatRows=1, colWidths=[2.0*inch,1.5*inch,3.4*inch])
        dt.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dce8f8")),("GRID",(0,0),(-1,-1),.4,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP")]))
        story.append(dt)
    else: story.append(Paragraph("No saved detections." if detection.get("status") == "available" else "Detection results unavailable or not run.", styles["BodyText"]))
    img = (BASE_DIR / record.original_path).resolve()
    try:
        img.relative_to(ORIGINAL_DIR.resolve())
        if img.is_file(): story += [Spacer(1,10), PdfImage(str(img), width=6.5*inch, height=4.2*inch, kind="proportional")]
    except (ValueError, OSError): pass
    annotated = (ML_RESULTS_DIR / f"{image_id}_annotated.jpg").resolve()
    try:
        annotated.relative_to(ML_RESULTS_DIR.resolve())
        if annotated.is_file(): story += [Spacer(1,10), Paragraph("Annotated model visualization", styles["Heading2"]), PdfImage(str(annotated), width=6.5*inch, height=4.2*inch, kind="proportional")]
    except (ValueError, OSError): pass
    story += [Spacer(1,10), Paragraph("Limitations: Measurements depend on image framing and calibration. Model observations can be incomplete or unavailable and require qualified engineering review.", styles["Italic"])]
    def footer(canvas, document):
        canvas.saveState(); canvas.setFont("Helvetica",8); canvas.drawRightString(7.8*inch,.35*inch,f"Page {document.page}"); canvas.restoreState()
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return Response(output.getvalue(), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="infrascan-inspection-{record.id}.pdf"'})


def _filtered_export_rows(db: Session, current_user: User, asset_id: Optional[int], search_query: Optional[str]):
    rows = _inspection_rows(
        db,
        asset_id=asset_id,
        inspector_id=current_user.id if _is_inspector(current_user) else None,
        maintenance_engineer_id=current_user.id if _is_maintenance_engineer(current_user) else None,
    )
    query = (search_query or "").strip().casefold()
    if query:
        rows = [row for row in rows if any(query in str(value or "").casefold() for value in (
            row["image"].original_filename, row["image"].image_id, row["asset"].name,
            row["asset"].type, row["asset"].location,
        ))]
    return rows


@app.get("/exports/inspections.csv", tags=["Reports"])
def export_inspections_csv(
    asset_id: Optional[int] = Query(default=None, gt=0), search_query: Optional[str] = Query(default=None, max_length=200),
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("reports.generate")),
):
    rows = _filtered_export_rows(db, current_user, asset_id, search_query)
    output = io.StringIO(newline="")
    import csv
    writer = csv.writer(output); writer.writerow(["inspection_id","image_id","asset_id","asset_name","asset_type","location","inspection_date","status","classification","confidence","severity","detection_status","detection_count","geometry_calibration"])
    for row in rows:
        a=row["analysis"]; cls=a.get("classification") or {}; det=a.get("detection") or {}; geo=a.get("geometry") or {}
        writer.writerow([row["image"].id,row["image"].image_id,row["asset"].id,row["asset"].name,row["asset"].type,row["asset"].location,row["image"].uploaded_at,row["inspection_status"],cls.get("prediction"),cls.get("confidence"),(a.get("severity_assessment") or {}).get("category"),det.get("status"),det.get("count"),((geo.get("calibration") or {}).get("status"))])
    return Response("\ufeff"+output.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition":"attachment; filename=infrascan-inspections.csv"})


@app.get("/exports/inspections.xlsx", tags=["Reports"])
def export_inspections_xlsx(
    asset_id: Optional[int] = Query(default=None, gt=0), search_query: Optional[str] = Query(default=None, max_length=200),
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("reports.generate")),
):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="Excel export dependency is unavailable") from exc
    rows = _filtered_export_rows(db, current_user, asset_id, search_query)
    wb = Workbook()
    wb.remove(wb.active)

    def add_sheet(title: str, headers: List[str], data_rows: List[List[Any]], date_columns: tuple = ()):
        sheet = wb.create_sheet(title)
        sheet.append(headers)
        for values in data_rows:
            sheet.append(values)
        sheet.freeze_panes = "A2"
        if sheet.max_column and sheet.max_row > 1:
            sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="315B99")
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        for col in sheet.columns:
            letter = col[0].column_letter
            width = max((len(str(cell.value or "")) for cell in col), default=12)
            sheet.column_dimensions[letter].width = min(40, max(14, width + 2))
        for column in date_columns:
            for cell in sheet[column][1:]:
                if cell.value is not None:
                    cell.number_format = "yyyy-mm-dd hh:mm"
        return sheet

    def excel_datetime(value):
        return value.replace(tzinfo=None) if isinstance(value, datetime) and value.tzinfo else value

    by_asset: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_asset[row["asset"].id].append(row)
    asset_query = db.query(Asset)
    if _is_inspector(current_user):
        assigned_asset_ids = {item[0] for item in db.query(AssetAssignment.asset_id).filter(AssetAssignment.inspector_user_id == current_user.id).all()}
        assigned_asset_ids.update(item[0] for item in db.query(UploadedImage.asset_id).join(InspectionAssignment, InspectionAssignment.inspection_id == UploadedImage.id).filter(InspectionAssignment.inspector_user_id == current_user.id).all())
        assigned_asset_ids.update(by_asset)
        asset_query = asset_query.filter(Asset.id.in_(assigned_asset_ids))
    elif _is_maintenance_engineer(current_user):
        asset_query = asset_query.filter(Asset.id.in_(_assigned_maintenance_asset_ids(db, current_user.id)))
    if asset_id is not None:
        asset_query = asset_query.filter(Asset.id == asset_id)
    visible_assets = asset_query.order_by(Asset.name).all()
    search_text = (search_query or "").strip().casefold()
    if search_text:
        visible_assets = [asset for asset in visible_assets if asset.id in by_asset or any(
            search_text in str(value or "").casefold() for value in (asset.name, asset.type, asset.location)
        )]
    asset_data = []
    for asset in visible_assets:
        asset_rows = by_asset.get(asset.id, [])
        latest = asset_rows[0] if asset_rows else None
        asset_data.append([asset.id, asset.name, asset.type, asset.location, asset.latitude, asset.longitude,
                           len(asset_rows), excel_datetime(latest["image"].uploaded_at) if latest else None,
                           latest["severity"] if latest else "No inspections"])
    add_sheet("Asset Summary", ["Asset ID", "Asset", "Infrastructure Type", "Location", "Latitude", "Longitude", "Inspections", "Latest Inspection", "Latest Severity"], asset_data, ("H",))

    inspection_data = []
    detection_data = []
    geometry_data = []
    class_counts, severity_counts, type_counts, detection_counts = Counter(), Counter(), Counter(), Counter()
    for row in rows:
        image, asset = row["image"], row["asset"]
        analysis = row["analysis"] if isinstance(row["analysis"], dict) else {}
        classification = analysis.get("classification") if isinstance(analysis.get("classification"), dict) else {}
        detection = analysis.get("detection") if isinstance(analysis.get("detection"), dict) else {}
        geometry = analysis.get("geometry") if isinstance(analysis.get("geometry"), dict) else {}
        calibration = geometry.get("calibration") if isinstance(geometry.get("calibration"), dict) else {}
        severity = row["severity_assessment"].get("category") or row["severity"]
        inspection_data.append([image.id, image.image_id, asset.id, asset.name, asset.type, asset.location,
                                excel_datetime(image.uploaded_at), row["inspection_status"], classification.get("prediction"),
                                classification.get("confidence"), severity, detection.get("status"), detection.get("count"),
                                calibration.get("status")])
        if row["has_analysis"]:
            class_counts[classification.get("prediction") or "Unavailable"] += 1
            severity_counts[severity or "Unavailable"] += 1
            type_counts[asset.type or "Unspecified"] += 1
        for item in detection.get("detections", []) if isinstance(detection.get("detections"), list) else []:
            if not isinstance(item, dict):
                continue
            category = item.get("class_name") or f"Unmapped class (ID {item.get('class_id', 'unknown')})"
            detection_counts[str(category)] += 1
            bbox = item.get("bbox")
            detection_data.append([image.id, image.image_id, asset.id, asset.name, excel_datetime(image.uploaded_at),
                                  category, item.get("confidence"), *(list(bbox) if isinstance(bbox, (list, tuple)) and len(bbox) == 4 else [None] * 4)])
        measurements = (("crack_pixel_area", "px²"), ("skeleton_length_px", "px"), ("mean_width_px", "px"),
                        ("min_width_px", "px"), ("max_width_px", "px"), ("area_percentage", "%"),
                        ("crack_length_mm", "mm"), ("mean_width_mm", "mm"), ("min_width_mm", "mm"), ("max_width_mm", "mm"))
        for key, unit in measurements:
            value = _finite_metric(geometry.get(key))
            if value is None or (unit == "mm" and calibration.get("status") != "calibrated"):
                continue
            geometry_data.append([image.id, image.image_id, asset.id, asset.name, excel_datetime(image.uploaded_at),
                                  key, value, unit, calibration.get("status") or "uncalibrated"])

    add_sheet("Inspection Records", ["Inspection ID", "Image ID", "Asset ID", "Asset", "Type", "Location", "Inspection Date", "Status", "Classification", "Confidence", "Severity", "Detection Status", "Detection Count", "Calibration"], inspection_data, ("G",))
    add_sheet("Damage Detections", ["Inspection ID", "Image ID", "Asset ID", "Asset", "Inspection Date", "Category", "Confidence", "X1 (px)", "Y1 (px)", "X2 (px)", "Y2 (px)"], detection_data, ("E",))
    add_sheet("Geometry Measurements", ["Inspection ID", "Image ID", "Asset ID", "Asset", "Inspection Date", "Measurement", "Value", "Unit", "Calibration Status"], geometry_data, ("E",))

    scoped_asset_ids = [asset.id for asset in visible_assets]
    maintenance_data = []
    if scoped_asset_ids:
        query = db.query(MaintenanceRecord, Asset).join(Asset, MaintenanceRecord.asset_id == Asset.id).filter(Asset.id.in_(scoped_asset_ids)).order_by(MaintenanceRecord.created_at.desc())
        if canonical_role(current_user.role) == "Maintenance Engineer":
            # Keep the workbook's maintenance worksheet aligned with the
            # assignment scope enforced by GET /maintenance and the dashboard.
            query = query.filter(MaintenanceRecord.assignee_user_id == current_user.id)
        for record, asset in query.all():
            reasons = record.priority_reasons
            if isinstance(reasons, list):
                reasons = "; ".join(str(reason) for reason in reasons)
            elif isinstance(reasons, (dict, tuple)):
                reasons = json.dumps(reasons, ensure_ascii=False, sort_keys=True)
            maintenance_data.append([record.id, asset.id, asset.name, record.inspection_id, record.priority,
                                     record.priority_score, reasons,
                                     record.provisional, record.recommendation, record.status, excel_datetime(record.scheduled_at),
                                     excel_datetime(record.completed_at), record.notes])
    add_sheet("Maintenance Priorities", ["Maintenance ID", "Asset ID", "Asset", "Inspection ID", "Priority", "Score", "Reasons", "Provisional", "Recommendation", "Status", "Scheduled At", "Completed At", "Notes"], maintenance_data, ("K", "L"))

    analytics_data = [["Total assets", len(by_asset), "assets"], ["Total inspections", len(rows), "inspections"],
                      ["Analyzed inspections", sum(bool(row["has_analysis"]) for row in rows), "inspections"]]
    for dimension, counts in (("Infrastructure type", type_counts), ("Classification", class_counts),
                              ("Severity", severity_counts), ("Damage category", detection_counts)):
        analytics_data.extend([[dimension, label, count] for label, count in sorted(counts.items())])
    add_sheet("Analytics", ["Measure", "Category", "Count"], analytics_data)

    output=io.BytesIO(); wb.save(output)
    return Response(output.getvalue(),media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":"attachment; filename=infrascan-inspections.xlsx"})


@app.post("/images/{image_id}/detect", tags=["ML Inspection"])
def refresh_image_detection(
    image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("analysis.run")),
):
    """Run the current YOLO detector for a saved inspection without replacing its other results."""
    if not HAS_ML:
        raise HTTPException(status_code=503, detail="ML inspection services not loaded")
    if image_id in _inspections_in_progress:
        raise HTTPException(status_code=409, detail="An inspection is already running for this image. Please wait.")

    record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Image record not found")
    _check_inspection_owner(db, record, current_user)
    image_path = (BASE_DIR / record.processed_path).resolve()
    try:
        image_path.relative_to(PROCESSED_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid processed image path")
    if not image_path.is_file():
        raise HTTPException(status_code=404, detail="Processed image file not found")

    analysis = _load_saved_analysis(record)
    if not analysis:
        raise HTTPException(status_code=409, detail="Run the full inspection before refreshing YOLO detection.")

    _inspections_in_progress.add(image_id)
    try:
        result = detect_damage(image_path)
        if result.get("status") != "available" or result.get("error"):
            raise HTTPException(status_code=503, detail=result.get("error") or "YOLO detector is unavailable")

        detections = result.get("detections") if isinstance(result.get("detections"), list) else []
        valid_detections = [item for item in detections if isinstance(item, dict)]
        categories = sorted({str(item["class_name"]) for item in valid_detections if item.get("class_name")})
        confidences = [
            value for item in valid_detections
            for value in [_finite_metric(item.get("confidence"))]
            if value is not None and 0 <= value <= 1
        ]
        detected_at = datetime.now(timezone.utc).isoformat()
        analysis["detection"] = {
            "status": "available",
            "model_name": result.get("model_name", "YOLO11n India RDD four-class"),
            "count": len(valid_detections),
            "detections": valid_detections,
            "reason": None,
            "updated_at": detected_at,
        }
        availability = analysis.get("model_availability")
        availability = availability if isinstance(availability, dict) else {}
        analysis["model_availability"] = {**availability, "detection": "available"}

        severity = analysis.get("severity_assessment")
        if isinstance(severity, dict):
            severity["detection_context"] = {
                "status": "available",
                "detected_instances": len(valid_detections),
                "damage_categories": categories,
                "max_detection_confidence": max(confidences) if confidences else None,
                "score_contribution": 0.0,
                "note": "YOLO category/count evidence is reviewer context only; refreshing detection does not change the saved severity score.",
            }

        classification_available = isinstance(analysis.get("classification"), dict) and analysis["classification"].get("status") == "available"
        segmentation_available = isinstance(analysis.get("segmentation"), dict) and analysis["segmentation"].get("status") == "available"
        analysis["inspection_status"] = "complete" if classification_available and segmentation_available else "partial"
        analysis["detection_updated_at"] = detected_at

        annotated = result.get("annotated_image")
        if annotated is None:
            with Image.open(image_path) as source:
                annotated = source.convert("RGB")
        mask_file = ML_RESULTS_DIR / f"{image_id}_mask.png"
        geometry = analysis.get("geometry") if isinstance(analysis.get("geometry"), dict) else None
        if mask_file.is_file() and geometry:
            try:
                with Image.open(mask_file) as mask_image:
                    mask = np.array(mask_image.convert("L"))
                annotated = visualize_geometry(annotated, mask, geometry)
            except (OSError, ValueError):
                pass
        annotated_file = ML_RESULTS_DIR / f"{image_id}_annotated.jpg"
        annotated.save(annotated_file, format="JPEG", quality=92)
        analysis["annotated_url"] = f"/images/{image_id}/annotated"

        record.analysis_json = analysis
        db.commit()
        analysis_file = ML_RESULTS_DIR / f"{image_id}_analysis.json"
        temporary_file = analysis_file.with_suffix(".json.tmp")
        try:
            temporary_file.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
            temporary_file.replace(analysis_file)
        except OSError:
            temporary_file.unlink(missing_ok=True)
        return analysis
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        import logging
        logging.getLogger("infrascan").exception("YOLO refresh failed for image_id=%s", image_id)
        raise HTTPException(status_code=500, detail=f"YOLO detection refresh failed ({type(exc).__name__}).")
    finally:
        _inspections_in_progress.discard(image_id)


@app.get("/images/{image_id}/mask", tags=["ML Inspection"])
def get_image_mask(
    image_id: str,
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("analysis.view"))
):
    """Returns the generated binary crack segmentation mask PNG."""
    record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Image not found")
    _check_inspection_owner(db, record, current_user)
    mask_file = (ML_RESULTS_DIR / f"{image_id}_mask.png").resolve()
    if not mask_file.is_file():
        raise HTTPException(status_code=404, detail="Segmentation mask not found")
    return FileResponse(path=mask_file, media_type="image/png", filename=f"{image_id}_mask.png")


@app.get("/images/{image_id}/annotated", tags=["ML Inspection"])
def get_image_annotated(
    image_id: str,
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("analysis.view"))
):
    """Returns the visual inspection overlay (YOLO detections + crack geometry)."""
    record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Image not found")
    _check_inspection_owner(db, record, current_user)
    annotated_file = (ML_RESULTS_DIR / f"{image_id}_annotated.jpg").resolve()
    if not annotated_file.is_file():
        raise HTTPException(status_code=404, detail="Annotated preview not found")
    return FileResponse(path=annotated_file, media_type="image/jpeg", filename=f"{image_id}_annotated.jpg")


@app.get("/images/{image_id}/gradcam/{kind}", tags=["ML Inspection"])
def get_gradcam_image(
    image_id: str,
    kind: str,
    db: Session = Depends(get_db), current_user: User = Depends(require_permission("analysis.view"))
):
    """Serves only the allow-listed Grad-CAM visualization files."""
    record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Image not found")
    _check_inspection_owner(db, record, current_user)
    files = {
        "heatmap": (f"{image_id}_gradcam_heatmap.png", "image/png"),
        "overlay": (f"{image_id}_gradcam_overlay.jpg", "image/jpeg"),
    }
    if kind not in files:
        raise HTTPException(status_code=404, detail="Grad-CAM image not found")
    filename, media_type = files[kind]
    image_file = (ML_RESULTS_DIR / filename).resolve()
    try:
        image_file.relative_to(ML_RESULTS_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid image path")
    if not image_file.is_file():
        raise HTTPException(status_code=404, detail="Grad-CAM image not found")
    return FileResponse(path=image_file, media_type=media_type, filename=filename)


@app.get("/images/{image_id}/explanation/{kind}", tags=["ML Inspection"])
def get_explanation_visualization(image_id: str, kind: str, db: Session = Depends(get_db), current_user: User = Depends(require_permission("analysis.view"))):
    """Serve only saved, allow-listed Grad-CAM++ and input-saliency images."""
    record = db.query(UploadedImage).filter(UploadedImage.image_id == image_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Image not found")
    _check_inspection_owner(db, record, current_user)
    files = {
        "gradcampp-heatmap": (f"{image_id}_gradcampp_heatmap.png", "image/png"),
        "gradcampp-overlay": (f"{image_id}_gradcampp_overlay.jpg", "image/jpeg"),
        "saliency-heatmap": (f"{image_id}_saliency_heatmap.png", "image/png"),
        "saliency-overlay": (f"{image_id}_saliency_overlay.jpg", "image/jpeg"),
    }
    if kind not in files:
        raise HTTPException(status_code=404, detail="Explanation visualization not found")
    filename, media_type = files[kind]
    image_file = (ML_RESULTS_DIR / filename).resolve()
    try:
        image_file.relative_to(ML_RESULTS_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid image path")
    if not image_file.is_file():
        raise HTTPException(status_code=404, detail="Explanation visualization not available")
    return FileResponse(path=image_file, media_type=media_type, filename=filename)
