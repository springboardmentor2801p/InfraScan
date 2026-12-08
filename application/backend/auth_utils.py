import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash

load_dotenv()

password_hash = PasswordHash.recommended()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
MIN_JWT_SECRET_BYTES = 32
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)


def is_jwt_secret_strong(secret: str | None = None) -> bool:
    """HS256 requires a key of at least 256 bits; never reveal the key."""
    value = JWT_SECRET_KEY if secret is None else secret
    return bool(value) and len(value.encode("utf-8")) >= MIN_JWT_SECRET_BYTES


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(user_id: int, role: str) -> str:
    if not is_jwt_secret_strong():
        raise RuntimeError(
            "JWT_SECRET_KEY must contain at least 32 UTF-8 bytes before tokens can be issued."
        )

    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": expires_at
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )
