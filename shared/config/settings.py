import os
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
REPORTS_DIR = BASE_DIR / "reports"
SHARED_DIR = BASE_DIR / "shared"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

class Settings:
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "InfraScan – AI-Powered Crack & Damage Assessment for Civil Infrastructure")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = os.getenv("DEBUG", "True").lower() in ("true", "1")
    API_V1_STR: str = os.getenv("API_V1_STR", "/api/v1")

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "infrascan_super_secret_jwt_key_change_in_production_2026")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'infrascan.db'}")

    # Paths
    BASE_DIR: Path = BASE_DIR
    UPLOAD_DIR: Path = UPLOAD_DIR
    REPORTS_DIR: Path = REPORTS_DIR

    # Image Quality Assessment
    BLUR_THRESHOLD: float = float(os.getenv("BLUR_THRESHOLD", "100.0"))
    LOW_LIGHT_THRESHOLD: float = float(os.getenv("LOW_LIGHT_THRESHOLD", "45.0"))
    MAX_IMAGE_SIZE_MB: float = float(os.getenv("MAX_IMAGE_SIZE_MB", "25.0"))
    MIN_IMAGE_DIMENSION: int = int(os.getenv("MIN_IMAGE_DIMENSION", "224"))

    # AI Defaults
    CALIBRATION_DEFAULT_MM_PER_PIXEL: float = float(os.getenv("CALIBRATION_DEFAULT_MM_PER_PIXEL", "0.25"))
    MODEL_INFERENCE_DEVICE: str = os.getenv("MODEL_INFERENCE_DEVICE", "cpu")

settings = Settings()
