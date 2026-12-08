import json
from typing import List, Optional, Dict, Any
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from shared.database.db import get_db
from shared.database.models import User, RolePermission
from Milestone_1.auth_module.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

ROLE_ADMIN = "Administrator"
ROLE_CIVIL_ENGINEER = "Civil Engineer"
ROLE_INSPECTOR = "Infrastructure Inspector"
ROLE_MAINTENANCE = "Maintenance Engineer"
ROLE_MANAGER = "Infrastructure Manager"

ALL_ROLES = [
    ROLE_ADMIN,
    ROLE_CIVIL_ENGINEER,
    ROLE_INSPECTOR,
    ROLE_MAINTENANCE,
    ROLE_MANAGER
]

ROLE_ALIAS_MAP = {
    "admin": ROLE_ADMIN,
    "administrator": ROLE_ADMIN,
    "system administrator": ROLE_ADMIN,
    "civil_eng": ROLE_CIVIL_ENGINEER,
    "civil engineer": ROLE_CIVIL_ENGINEER,
    "engineer": ROLE_CIVIL_ENGINEER,
    "inspector": ROLE_INSPECTOR,
    "field inspector": ROLE_INSPECTOR,
    "infrastructure inspector": ROLE_INSPECTOR,
    "maint_eng": ROLE_MAINTENANCE,
    "maintenance engineer": ROLE_MAINTENANCE,
    "maintenance": ROLE_MAINTENANCE,
    "manager": ROLE_MANAGER,
    "infrastructure manager": ROLE_MANAGER,
}

# Default permission matrix for each of the 5 system roles
DEFAULT_ROLE_PERMISSIONS: Dict[str, Dict[str, Any]] = {
    ROLE_INSPECTOR: {
        "allowed_modules": ["dashboard", "assets", "inspect", "visualizer"],
        "can_create_assets": False,
        "can_delete_assets": False,
        "can_create_inspections": True,
        "can_review_inspections": False,
        "can_manage_maintenance": False,
        "can_manage_users": False,
        "can_manage_models": False,
        "can_view_audit_logs": False,
    },
    ROLE_CIVIL_ENGINEER: {
        "allowed_modules": ["dashboard", "visualizer", "progression", "map-view", "reports", "assets"],
        "can_create_assets": False,
        "can_delete_assets": False,
        "can_create_inspections": False,
        "can_review_inspections": True,
        "can_manage_maintenance": False,
        "can_manage_users": False,
        "can_manage_models": False,
        "can_view_audit_logs": False,
    },
    ROLE_MAINTENANCE: {
        "allowed_modules": ["dashboard", "maintenance", "map-view", "assets"],
        "can_create_assets": False,
        "can_delete_assets": False,
        "can_create_inspections": False,
        "can_review_inspections": False,
        "can_manage_maintenance": True,
        "can_manage_users": False,
        "can_manage_models": False,
        "can_view_audit_logs": False,
    },
    ROLE_MANAGER: {
        "allowed_modules": ["dashboard", "assets", "map-view", "progression", "maintenance", "reports"],
        "can_create_assets": True,
        "can_delete_assets": True,
        "can_create_inspections": False,
        "can_review_inspections": False,
        "can_manage_maintenance": True,
        "can_manage_users": False,
        "can_manage_models": False,
        "can_view_audit_logs": False,
    },
    ROLE_ADMIN: {
        "allowed_modules": [
            "dashboard", "admin", "models", "assets", "inspect",
            "visualizer", "map-view", "progression", "maintenance", "reports"
        ],
        "can_create_assets": True,
        "can_delete_assets": True,
        "can_create_inspections": True,
        "can_review_inspections": True,
        "can_manage_maintenance": True,
        "can_manage_users": True,
        "can_manage_models": True,
        "can_view_audit_logs": True,
    },
}

def canonicalize_role(role: Optional[str]) -> str:
    if not role:
        return ROLE_INSPECTOR
    if role in ALL_ROLES:
        return role
    key = role.strip().lower()
    return ROLE_ALIAS_MAP.get(key, ROLE_INSPECTOR)

def seed_default_role_permissions(db: Session) -> None:
    """Ensures all 5 role permission rows exist in the database."""
    for role_name, cfg in DEFAULT_ROLE_PERMISSIONS.items():
        existing = db.query(RolePermission).filter(RolePermission.role_name == role_name).first()
        if not existing:
            rp = RolePermission(
                role_name=role_name,
                allowed_modules_json=json.dumps(cfg["allowed_modules"]),
                can_create_assets=cfg["can_create_assets"],
                can_delete_assets=cfg["can_delete_assets"],
                can_create_inspections=cfg["can_create_inspections"],
                can_review_inspections=cfg["can_review_inspections"],
                can_manage_maintenance=cfg["can_manage_maintenance"],
                can_manage_users=cfg["can_manage_users"],
                can_manage_models=cfg["can_manage_models"],
                can_view_audit_logs=cfg["can_view_audit_logs"],
            )
            db.add(rp)
    db.commit()

def serialize_role_permission(rp: RolePermission) -> Dict[str, Any]:
    try:
        modules = json.loads(rp.allowed_modules_json or "[]")
    except Exception:
        modules = DEFAULT_ROLE_PERMISSIONS.get(rp.role_name, {}).get("allowed_modules", ["dashboard"])
    return {
        "id": rp.id,
        "role_name": rp.role_name,
        "allowed_modules": modules,
        "can_create_assets": rp.can_create_assets,
        "can_delete_assets": rp.can_delete_assets,
        "can_create_inspections": rp.can_create_inspections,
        "can_review_inspections": rp.can_review_inspections,
        "can_manage_maintenance": rp.can_manage_maintenance,
        "can_manage_users": rp.can_manage_users,
        "can_manage_models": rp.can_manage_models,
        "can_view_audit_logs": rp.can_view_audit_logs,
    }

def get_role_permissions_for_role(db: Session, role_name: str) -> Dict[str, Any]:
    canon = canonicalize_role(role_name)
    rp = db.query(RolePermission).filter(RolePermission.role_name == canon).first()
    if not rp:
        seed_default_role_permissions(db)
        rp = db.query(RolePermission).filter(RolePermission.role_name == canon).first()
    if rp:
        return serialize_role_permission(rp)
    cfg = DEFAULT_ROLE_PERMISSIONS.get(canon, DEFAULT_ROLE_PERMISSIONS[ROLE_INSPECTOR])
    return {"id": 0, "role_name": canon, **cfg}

def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials or token expired",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    username: str = payload.get("sub")
    if username is None:
        raise credentials_exception

    user = db.query(User).filter(User.username == username).first()
    if user is None or not user.is_active:
        raise credentials_exception
    return user

def require_roles(allowed_roles: List[str]):
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        user_role = canonicalize_role(current_user.role)
        if user_role == ROLE_ADMIN:
            return current_user  # Administrator has global access across permitted modules
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Requires one of roles: {allowed_roles}. Current role: {user_role}"
            )
        return current_user
    return role_checker
