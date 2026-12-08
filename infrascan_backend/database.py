import os
import ssl
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

RAW_DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+pg8000://infrascan_admin:InfraScan%402026@localhost:5432/infrascan_db",
).strip()

is_local = ("localhost" in RAW_DB_URL) or ("127.0.0.1" in RAW_DB_URL) or ("@db:" in RAW_DB_URL) or ("@db/" in RAW_DB_URL)

if is_local:
    if RAW_DB_URL.startswith("postgresql://"):
        DATABASE_URL = RAW_DB_URL.replace("postgresql://", "postgresql+pg8000://", 1)
    elif RAW_DB_URL.startswith("postgres://"):
        DATABASE_URL = RAW_DB_URL.replace("postgres://", "postgresql+pg8000://", 1)
    else:
        DATABASE_URL = RAW_DB_URL
    connect_args = {}
else:
    # Cloud PostgreSQL (Neon / Supabase): use psycopg2 with SSL enabled
    base_url = RAW_DB_URL.split("?")[0]
    if base_url.startswith("postgres://"):
        base_url = base_url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif base_url.startswith("postgresql+pg8000://"):
        base_url = base_url.replace("postgresql+pg8000://", "postgresql+psycopg2://", 1)
    elif base_url.startswith("postgresql://"):
        base_url = base_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    DATABASE_URL = base_url
    connect_args = {"sslmode": "require"}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_size=5 if not is_local else 10,
    max_overflow=10 if not is_local else 20,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()