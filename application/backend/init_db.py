import os

from sqlalchemy import text

from database import engine, Base, EXPECTED_DATABASE_NAME
# Import all models so SQLAlchemy registers them before create_all().
from models import (  # noqa: F401
    Asset, UploadedImage, AssetAssignment, InspectionAssignment,
    EngineeringReview, MaintenanceRecord,
)
from user_models import User, AuditLog, Notification  # noqa: F401

expected = os.getenv("INFRASCAN_EXPECTED_DATABASE_NAME")
if not expected or expected != EXPECTED_DATABASE_NAME:
    raise RuntimeError("Refusing schema initialization without the expected validation database name")
if engine.url.host != "db" or engine.url.database != expected:
    raise RuntimeError("Refusing schema initialization: database URL is not the isolated Docker service")
with engine.connect() as connection:
    active_database = connection.execute(text("SELECT current_database()")).scalar_one()
if active_database != expected or active_database.casefold() == "infrascan_db":
    raise RuntimeError("Refusing schema initialization: active database identity check failed")

Base.metadata.create_all(bind=engine)

print(f"InfraScan schema initialized for guarded database: {active_database}")
