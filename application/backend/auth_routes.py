
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import SessionLocal
from user_models import User
from auth_schemas import UserRegister, UserResponse, TokenResponse
from auth_utils import (
    hash_password,
    verify_password,
    create_access_token
)
from rbac import canonical_role, permissions_for_role
from login_rate_limit import login_attempt_limiter

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# ---------------- DATABASE ----------------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- REGISTER USER ----------------

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    # Check whether the email is already registered
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered"
        )

    # Public registration always creates an inspector account
    user = User(
        name=user_data.name,
        email=str(user_data.email).lower(),
        hashed_password=hash_password(user_data.password),
        role="Infrastructure Inspector"
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not register user"
        )

    return user


# ---------------- LOGIN USER ----------------

@router.post(
    "/login",
    response_model=TokenResponse
)
def login_user(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    # Swagger sends the email through the username field
    email = form_data.username.strip().lower()
    attempt_key = login_attempt_limiter.check(request, email)

    user = db.query(User).filter(
        User.email == email
    ).first()

    # Verify credentials
    if not user or not verify_password(
        form_data.password,
        user.hashed_password
    ):
        login_attempt_limiter.failed(attempt_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # A correct password clears only this account/IP pair. We do not disable
    # accounts or impose an account-wide lockout when another client fails.
    login_attempt_limiter.succeeded(attempt_key)

    if not getattr(user, "is_active", True):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is inactive", headers={"WWW-Authenticate": "Bearer"})

    # Create token using the role stored in the database
    token = create_access_token(
        user_id=user.id,
        role=user.role
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": canonical_role(user.role) or user.role,
        "permissions": sorted(permissions_for_role(user.role)),
    }
