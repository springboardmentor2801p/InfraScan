import os
from pathlib import Path

# Paths
BACKEND_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BACKEND_DIR / "uploads"
PROCESSED_DIR = UPLOAD_DIR / "processed"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Database
DEFAULT_DB_PATH = (BACKEND_DIR / "infra_scan.db").as_posix()
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}")

# Security & JWT
# Never hardcode production secrets. For local development, fallback is provided.
JWT_SECRET = os.getenv("INFRASCAN_JWT_SECRET", "infrascan-dev-secret-key-change-in-production-2026")
JWT_ALGORITHM = os.getenv("INFRASCAN_JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", str(60 * 8)))

# CORS Allowed Origins
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
env_cors = os.getenv("CORS_ORIGINS")
if env_cors:
    CORS_ORIGINS.extend([origin.strip() for origin in env_cors.split(",") if origin.strip()])

# Optional InfraBot Add-On Configuration (completely isolated from core InfraScan workflows)
ENABLE_INFRABOT = os.getenv("ENABLE_INFRABOT", "true").strip().lower() in ("1", "true", "yes", "on")
INFRABOT_PROVIDER = os.getenv("INFRABOT_PROVIDER", "auto").strip().lower()
INFRABOT_MODEL = os.getenv("INFRABOT_MODEL", "").strip()
