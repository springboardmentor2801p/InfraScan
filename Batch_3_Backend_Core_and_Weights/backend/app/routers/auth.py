import os
from datetime import datetime, timezone, timedelta
import secrets
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, PasswordResetToken, AuditLog
from app.schemas import (
    UserRegisterIn, UserLoginIn, UserOut, TokenOut,
    ForgotPasswordIn, ResetPasswordIn,
    AdminUserCreateIn, AdminUserRoleUpdateIn
)
from app.auth import hash_password, verify_password, create_access_token, get_current_user, roles_allowed

VALID_ROLES = {"CIVIL_ENGINEER", "INSPECTOR", "MAINTENANCE_ENGINEER", "MANAGER", "ADMIN"}

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserRegisterIn, db: Session = Depends(get_db)):
    """Registers a new user account with role-based authorization check."""
    email_clean = data.email.strip().lower()
    if db.query(User).filter(User.email == email_clean).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists."
        )

    target_role = data.role.upper().replace(" ", "_")
    if target_role in ["ADMIN", "MANAGER"]:
        expected_key = os.getenv("AGENCY_AUTH_KEY", "INFRASCAN-GOV-2026")
        if not data.agency_auth_key or data.agency_auth_key.strip() != expected_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Privileged roles (Admin, Manager) require a valid agency security authorization key."
            )

    user = User(
        full_name=data.full_name.strip(),
        email=email_clean,
        password_hash=hash_password(data.password),
        role=target_role,
        department=data.department or "Civil Infrastructure Inspection",
        license_number=data.license_number,
        avatar_url=data.avatar_url or "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=256"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    audit = AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{user.id}",
        user_name=user.full_name,
        user_role=user.role,
        action="User Registered",
        entity_type="User",
        entity_id=str(user.id),
        details=f"New user {user.full_name} registered with role {user.role}."
    )
    db.add(audit)
    db.commit()

    return user

@router.post("/login", response_model=TokenOut)
def login(data: UserLoginIn, db: Session = Depends(get_db)):
    """Authenticates credentials and returns an RFC 7519 Bearer token."""
    email_clean = data.email.strip().lower()
    user = db.query(User).filter(User.email == email_clean).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = create_access_token(user)
    return TokenOut(access_token=token, token_type="bearer", user=user)

@router.post("/forgot-password", status_code=status.HTTP_200_OK)
def forgot_password(data: ForgotPasswordIn, db: Session = Depends(get_db)):
    """Generates a secure password reset token for user account recovery."""
    email_clean = data.email.strip().lower()
    user = db.query(User).filter(User.email == email_clean).first()
    if not user:
        # Don't leak existence, return standard success message
        return {
            "message": "If an account exists with this email address, a password reset token has been issued.",
            "token": None
        }

    reset_token = secrets.token_hex(24)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

    db_token = PasswordResetToken(
        user_id=user.id,
        token=reset_token,
        expires_at=expires_at,
        used=False
    )
    db.add(db_token)
    db.commit()

    return {
        "message": "Password reset token successfully generated.",
        "token": reset_token, # Returned for interactive local reset workflow
        "expires_in_minutes": 60
    }

@router.post("/reset-password", status_code=status.HTTP_200_OK)
def reset_password(data: ResetPasswordIn, db: Session = Depends(get_db)):
    """Validates reset token and sets the new password."""
    now = datetime.now(timezone.utc)
    token_record = db.query(PasswordResetToken).filter(
        PasswordResetToken.token == data.token,
        PasswordResetToken.used == False,
        PasswordResetToken.expires_at > now
    ).first()

    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, expired, or previously used password reset token."
        )

    user = db.query(User).filter(User.id == token_record.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user.password_hash = hash_password(data.new_password)
    token_record.used = True
    db.commit()

    audit = AuditLog(
        timestamp=now.isoformat(),
        user_id=f"usr-{user.id}",
        user_name=user.full_name,
        user_role=user.role,
        action="Password Reset Completed",
        entity_type="Security",
        entity_id=str(user.id),
        details=f"Password for user {user.full_name} was securely reset."
    )
    db.add(audit)
    db.commit()

    return {"message": "Password reset successfully. You may now log in with your new password."}

@router.get("/me", response_model=UserOut)
def get_authenticated_user_profile(user: User = Depends(get_current_user)):
    """Returns the profile of the currently authenticated session user."""
    return user

@router.get("/users", response_model=List[UserOut])
def list_registered_users(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists registered agency users for directory governance and task assignment."""
    return db.query(User).order_by(User.id.asc()).all()

@router.post("/admin/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def admin_create_user(
    data: AdminUserCreateIn,
    admin: User = Depends(roles_allowed("ADMIN")),
    db: Session = Depends(get_db)
):
    """Creates a new agency account with any role (Administrator only)."""
    target_role = data.role.upper().replace(" ", "_")
    if target_role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role '{data.role}'. Allowed roles: {sorted(VALID_ROLES)}"
        )

    email_clean = data.email.strip().lower()
    if db.query(User).filter(User.email == email_clean).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists."
        )

    user = User(
        full_name=data.full_name.strip(),
        email=email_clean,
        password_hash=hash_password(data.password),
        role=target_role,
        department=data.department or "Civil Infrastructure Inspection",
        license_number=data.license_number,
        avatar_url="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=256"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    db.add(AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{admin.id}",
        user_name=admin.full_name,
        user_role=admin.role,
        action="Admin Created User Account",
        entity_type="Security",
        entity_id=str(user.id),
        details=f"Administrator created account {user.full_name} ({user.email}) with role {user.role}."
    ))
    db.commit()
    return user

@router.put("/users/{user_id}/role", response_model=UserOut)
def admin_update_user_role(
    user_id: int,
    data: AdminUserRoleUpdateIn,
    admin: User = Depends(roles_allowed("ADMIN")),
    db: Session = Depends(get_db)
):
    """Assigns role, department, and accreditation updates to an agency user (Administrator only)."""
    target_role = data.role.upper().replace(" ", "_")
    if target_role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role '{data.role}'. Allowed roles: {sorted(VALID_ROLES)}"
        )

    target_user = db.get(User, user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="User account not found")

    prev_role = target_user.role
    target_user.role = target_role
    if data.department is not None:
        target_user.department = data.department.strip()
    if data.license_number is not None:
        target_user.license_number = data.license_number.strip() or None

    db.add(AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{admin.id}",
        user_name=admin.full_name,
        user_role=admin.role,
        action="Role & Permissions Updated",
        entity_type="Security",
        entity_id=str(target_user.id),
        details=f"Updated user {target_user.full_name} role from {prev_role} to {target_role}."
    ))
    db.commit()
    db.refresh(target_user)
    return target_user

@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_user(
    user_id: int,
    admin: User = Depends(roles_allowed("ADMIN")),
    db: Session = Depends(get_db)
):
    """Decommissions a non-self agency user account (Administrator only)."""
    if user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot delete their own active account."
        )
    target_user = db.get(User, user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="User account not found")

    db.add(AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{admin.id}",
        user_name=admin.full_name,
        user_role=admin.role,
        action="User Account Removed",
        entity_type="Security",
        entity_id=str(target_user.id),
        details=f"Administrator removed user account {target_user.full_name} ({target_user.email})."
    ))
    db.delete(target_user)
    db.commit()
    return None

