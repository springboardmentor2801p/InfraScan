"""Create isolated Docker validation users after an explicit DB identity guard."""
from pathlib import Path

from sqlalchemy import text

from auth_utils import hash_password
from database import EXPECTED_DATABASE_NAME, SessionLocal, engine
from user_models import User


EXPECTED = "infrascan_docker_validation_db"
PASSWORD_FILE = Path("/run/secrets/validation_seed_password")
ROLE_USERS = (
    ("Docker Validation Inspector", "docker-inspector@example.invalid", "Infrastructure Inspector"),
    ("Docker Validation Civil Engineer", "docker-civil@example.invalid", "Civil Engineer"),
    ("Docker Validation Maintenance Engineer", "docker-maintenance@example.invalid", "Maintenance Engineer"),
    ("Docker Validation Manager", "docker-manager@example.invalid", "Infrastructure Manager"),
    ("Docker Validation Administrator", "docker-admin@example.invalid", "Administrator"),
)

if EXPECTED_DATABASE_NAME != EXPECTED or engine.url.host != "db" or engine.url.database != EXPECTED:
    raise RuntimeError("Refusing to seed: database URL is not the dedicated Docker validation database")
if not PASSWORD_FILE.is_file():
    raise RuntimeError("Dedicated validation seed secret is unavailable")
password = PASSWORD_FILE.read_text(encoding="utf-8").strip()
if len(password.encode("utf-8")) < 32:
    raise RuntimeError("Dedicated validation password must contain at least 32 UTF-8 bytes")

# The identity query is deliberately separate and precedes all user writes.
with engine.connect() as connection:
    active = connection.execute(text("SELECT current_database()")).scalar_one()
if active != EXPECTED or active.casefold() == "infrascan_db":
    raise RuntimeError("Refusing to seed: current_database() did not match the authorized Docker database")

with SessionLocal() as session:
    active = session.execute(text("SELECT current_database()")).scalar_one()
    if active != EXPECTED:
        raise RuntimeError("Refusing to seed: database identity changed before transaction")
    existing = {
        row.email: row
        for row in session.query(User).filter(User.email.in_([email for _, email, _ in ROLE_USERS])).all()
    }
    if existing:
        if set(existing) != {email for _, email, _ in ROLE_USERS} or any(
            existing[email].role != role or not existing[email].is_active
            for _, email, role in ROLE_USERS
        ):
            raise RuntimeError("Refusing to modify an unexpected partial validation account set")
        print(f"current_database={active}; validation_roles_already_seeded={len(existing)}")
    else:
        # ORM insertion uses the same database write guard as API writes.
        session.add_all([
            User(name=name, email=email, role=role, hashed_password=hash_password(password), is_active=True)
            for name, email, role in ROLE_USERS
        ])
        session.commit()
        print(f"current_database={active}; validation_roles_seeded={len(ROLE_USERS)}")
