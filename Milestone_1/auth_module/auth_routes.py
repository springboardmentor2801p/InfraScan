import json
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from shared.database.db import get_db
from shared.database.models import User, AuditLog, RolePermission
from shared.schemas.schemas import (
    UserCreate, UserLogin, UserOut, Token, UserAdminUpdate,
    RolePermissionOut, RolePermissionUpdate
)
from shared.config.settings import settings
from Milestone_1.auth_module.security import hash_password, verify_password, create_access_token
from Milestone_1.auth_module.rbac import (
    get_current_user, require_roles, ROLE_ADMIN, ALL_ROLES,
    canonicalize_role, seed_default_role_permissions,
    serialize_role_permission, get_role_permissions_for_role
)

router = APIRouter(prefix="/auth", tags=["Authentication & Access Control"])
admin_router = APIRouter(prefix="/admin", tags=["System Administration"])

# Mutable in-memory system settings snapshot (backed by settings defaults)
_SYSTEM_SETTINGS_STATE: Dict[str, Any] = {
    "calibration_default_mm_per_pixel": settings.CALIBRATION_DEFAULT_MM_PER_PIXEL,
    "max_upload_size_mb": getattr(settings, "MAX_IMAGE_SIZE_MB", 20),
    "access_token_expire_minutes": settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    "model_inference_device": settings.MODEL_INFERENCE_DEVICE,
    "environment": settings.ENVIRONMENT,
    "auto_maintenance_dispatch_enabled": True,
    "require_pe_signoff_for_critical": True,
}


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == user_in.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already registered")

    existing_email = db.query(User).filter(User.email == user_in.email).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="Email already registered")

    resolved_role = canonicalize_role(user_in.role)
    if resolved_role not in ALL_ROLES:
        resolved_role = "Infrastructure Inspector"

    new_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        full_name=user_in.full_name,
        role=resolved_role,
        department=user_in.department,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    audit = AuditLog(
        user_id=new_user.id,
        username=new_user.username,
        action="USER_REGISTERED",
        entity_type="User",
        entity_id=new_user.id,
        details_json=json.dumps({"role": new_user.role, "email": new_user.email})
    )
    db.add(audit)
    db.commit()

    return new_user


@router.post("/login", response_model=Token)
def login_user(login_in: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == login_in.username).first()
    if not user or not verify_password(login_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account has been deactivated by an administrator")

    token_data = {"sub": user.username, "role": user.role, "id": user.id}
    access_token = create_access_token(data=token_data)

    audit = AuditLog(
        user_id=user.id,
        username=user.username,
        action="USER_LOGIN",
        entity_type="Session",
        entity_id=user.id,
        details_json=json.dumps({"role": user.role})
    )
    db.add(audit)
    db.commit()

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }


@router.get("/me", response_model=UserOut)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/me/permissions")
def get_my_permissions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Returns the authenticated user's exact role and permitted UI/API capabilities from DB."""
    perms = get_role_permissions_for_role(db, current_user.role)
    return {
        "user_id": current_user.id,
        "username": current_user.username,
        "full_name": current_user.full_name,
        "role": canonicalize_role(current_user.role),
        "department": current_user.department,
        "permissions": perms
    }


@router.post("/logout")
def logout_user(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Logs user out, terminates session context, and appends an audit event."""
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="USER_LOGOUT",
        entity_type="Session",
        entity_id=current_user.id,
        details_json=json.dumps({"role": current_user.role})
    )
    db.add(audit)
    db.commit()
    return {"message": "Logged out successfully", "status": "success"}


@router.post("/oauth2-mock", response_model=Token)
def mock_oauth2_sso_login(provider: str = "Google-Civil-Enterprise", db: Session = Depends(get_db)):
    """Simulates enterprise OAuth2/SSO token exchange for civil engineering consortia."""
    username = "inspector"
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="SSO User profile not found")

    token_data = {"sub": user.username, "role": user.role, "id": user.id, "auth_provider": provider}
    access_token = create_access_token(data=token_data)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }


@router.get("/users", response_model=List[UserOut])
def list_system_users(
    role: str = None,
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    """Administrator-only user listing."""
    query = db.query(User)
    if role:
        query = query.filter(User.role == canonicalize_role(role))
    return query.order_by(User.id.asc()).all()


# -------------------------------------------------------------
# ADMINISTRATOR-ONLY USER, ROLE PERMISSION & SYSTEM ENDPOINTS
# -------------------------------------------------------------

@admin_router.get("/users", response_model=List[UserOut])
def admin_list_users(
    role: Optional[str] = None,
    active_only: Optional[bool] = None,
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    query = db.query(User)
    if role:
        query = query.filter(User.role == canonicalize_role(role))
    if active_only is not None:
        query = query.filter(User.is_active == active_only)
    return query.order_by(User.id.asc()).all()


@admin_router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def admin_create_user(
    user_in: UserCreate,
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    if db.query(User).filter(User.username == user_in.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")
    if db.query(User).filter(User.email == user_in.email).first():
        raise HTTPException(status_code=400, detail="Email already exists")

    resolved_role = canonicalize_role(user_in.role)
    new_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        full_name=user_in.full_name,
        role=resolved_role,
        department=user_in.department,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    db.add(AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="ADMIN_USER_CREATED",
        entity_type="User",
        entity_id=new_user.id,
        details_json=json.dumps({"target_user": new_user.username, "role": new_user.role})
    ))
    db.commit()
    return new_user


@admin_router.put("/users/{user_id}", response_model=UserOut)
def admin_update_user(
    user_id: int,
    update_in: UserAdminUpdate,
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    if target.id == current_user.id and update_in.is_active is False:
        raise HTTPException(status_code=400, detail="Administrator cannot deactivate their own active account")

    changes: Dict[str, Any] = {}
    if update_in.full_name is not None:
        target.full_name = update_in.full_name
        changes["full_name"] = update_in.full_name
    if update_in.department is not None:
        target.department = update_in.department
        changes["department"] = update_in.department
    if update_in.role is not None:
        resolved = canonicalize_role(update_in.role)
        if resolved not in ALL_ROLES:
            raise HTTPException(status_code=400, detail=f"Invalid role. Allowed: {ALL_ROLES}")
        if target.id == current_user.id and resolved != ROLE_ADMIN:
            raise HTTPException(status_code=400, detail="Administrator cannot remove their own Administrator role")
        target.role = resolved
        changes["role"] = resolved
    if update_in.is_active is not None:
        target.is_active = update_in.is_active
        changes["is_active"] = update_in.is_active

    db.commit()
    db.refresh(target)

    db.add(AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="ADMIN_USER_UPDATED",
        entity_type="User",
        entity_id=target.id,
        details_json=json.dumps({"target_user": target.username, "changes": changes})
    ))
    db.commit()
    return target


@admin_router.get("/permissions", response_model=List[RolePermissionOut])
def admin_list_role_permissions(
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    seed_default_role_permissions(db)
    rows = db.query(RolePermission).order_by(RolePermission.id.asc()).all()
    return [serialize_role_permission(r) for r in rows]


@admin_router.put("/permissions/{role_name}", response_model=RolePermissionOut)
def admin_update_role_permissions(
    role_name: str,
    perm_in: RolePermissionUpdate,
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    seed_default_role_permissions(db)
    canon = canonicalize_role(role_name)
    rp = db.query(RolePermission).filter(RolePermission.role_name == canon).first()
    if not rp:
        raise HTTPException(status_code=404, detail=f"Role permission profile not found for '{role_name}'")

    data = perm_in.model_dump(exclude_unset=True)
    if "allowed_modules" in data:
        mods = list(dict.fromkeys(["dashboard"] + data.pop("allowed_modules")))
        rp.allowed_modules_json = json.dumps(mods)
    for field, value in data.items():
        setattr(rp, field, value)

    db.commit()
    db.refresh(rp)

    db.add(AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="ADMIN_PERMISSIONS_UPDATED",
        entity_type="RolePermission",
        entity_id=rp.id,
        details_json=json.dumps({"role_name": canon, "updated_fields": list(perm_in.model_dump(exclude_unset=True).keys())})
    ))
    db.commit()
    return serialize_role_permission(rp)


@admin_router.get("/settings")
def admin_get_system_settings(
    current_user: User = Depends(require_roles([ROLE_ADMIN]))
):
    return {
        "status": "ok",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "settings": _SYSTEM_SETTINGS_STATE
    }


@admin_router.put("/settings")
def admin_update_system_settings(
    payload: Dict[str, Any],
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    allowed_keys = {
        "calibration_default_mm_per_pixel",
        "max_upload_size_mb",
        "auto_maintenance_dispatch_enabled",
        "require_pe_signoff_for_critical"
    }
    applied = {}
    for k, v in payload.items():
        if k in allowed_keys:
            _SYSTEM_SETTINGS_STATE[k] = v
            applied[k] = v

    db.add(AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="ADMIN_SETTINGS_UPDATED",
        entity_type="SystemSettings",
        entity_id=None,
        details_json=json.dumps(applied)
    ))
    db.commit()
    return {"status": "updated", "settings": _SYSTEM_SETTINGS_STATE}
