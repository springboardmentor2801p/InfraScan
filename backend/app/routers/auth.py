from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from google.oauth2 import id_token
from google.auth.transport import requests

from app.core.db import get_db
from app.core.security import (
    hash_password,
    verify_password,
    create_token,
    current_user,
)
from app.models.entities import User, Role, AuditLog

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8, max_length=72)
    role: Role = Role.inspector


class GoogleAuthIn(BaseModel):
    token: str


@router.post("/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    clean_email = data.email.strip().lower()
    if db.query(User).filter_by(email=clean_email).first():
        raise HTTPException(400, "Email already registered")

    user = User(
    email=clean_email,
    full_name=data.full_name.strip(),
    hashed_password=hash_password(data.password),
    role=data.role,
)

    db.add(user)
    db.flush()

    db.add(
        AuditLog(
            user_id=user.id,
            action="register",
            detail={"email": user.email},
        )
    )

    db.commit()
    db.refresh(user)

    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
    }


@router.post("/login")
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    clean_email = form.username.strip().lower()
    user = db.query(User).filter_by(email=clean_email).first()

    if not user or not verify_password(
        form.password, user.hashed_password
    ):
        raise HTTPException(401, "Bad credentials")

    if not user.is_active:
        raise HTTPException(401, "User account is inactive")

    db.add(AuditLog(user_id=user.id, action="login"))
    db.commit()

    return {
        "access_token": create_token(user.id),
        "token_type": "bearer",
    }

@router.post("/google")
def google_auth(payload: GoogleAuthIn, db: Session = Depends(get_db)):
    try:
        import os

        GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
        
        idinfo = id_token.verify_oauth2_token(payload.token, requests.Request(), GOOGLE_CLIENT_ID)

        email = idinfo['email']
        name = idinfo.get('name', 'Google User')

        user = db.query(User).filter_by(email=email).first()
        if not user:
            user = User(
                email=email,
                full_name=name,
                hashed_password=hash_password("OAUTH_USER_SECURE_RANDOM_PASS"),
                role=Role.inspector,
                is_active=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        db.add(AuditLog(user_id=user.id, action="google_login"))
        db.commit()

        return {
            "access_token": create_token(user.id),
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "email": user.email,
                "role": user.role
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid Google Token: {str(e)}")


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "name": user.full_name,
        "role": user.role,
    }