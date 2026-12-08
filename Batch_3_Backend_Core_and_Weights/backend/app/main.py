from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import CORS_ORIGINS, UPLOAD_DIR
from app.database import engine, Base

# Routers
from app.routers import (
    auth,
    assets,
    inspections,
    maintenance,
    audit,
    notifications,
    models,
    ai,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure all database tables exist and apply non-destructive SQLite schema migrations
    Base.metadata.create_all(bind=engine)
    from sqlalchemy import text
    with engine.begin() as conn:
        if engine.name == "sqlite":
            insp_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(inspections)"))}
            for col_name, col_def in [
                ("gps_latitude", "FLOAT"),
                ("gps_longitude", "FLOAT"),
                ("due_date", "VARCHAR(30)"),
                ("assigned_by", "VARCHAR(120)"),
            ]:
                if col_name not in insp_cols:
                    conn.execute(text(f"ALTER TABLE inspections ADD COLUMN {col_name} {col_def}"))

            maint_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(maintenance_tasks)"))}
            for col_name, col_def in [
                ("actual_cost_usd", "FLOAT"),
                ("materials_used", "TEXT"),
                ("equipment_used", "TEXT"),
                ("repair_photo_url", "VARCHAR(500)"),
                ("repair_notes", "TEXT"),
            ]:
                if col_name not in maint_cols:
                    conn.execute(text(f"ALTER TABLE maintenance_tasks ADD COLUMN {col_name} {col_def}"))
    yield

app = FastAPI(
    title="InfraScan Civil Infrastructure Inspection API",
    description="High-integrity backend API for structural crack analysis, asset inventory, inspection records, and work orders.",
    version="1.0.0",
    lifespan=lifespan
)

# Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount local image uploads directory for preview and static access
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# Mount modular routers under both /api prefix and root for full compatibility
from fastapi import APIRouter
api_router = APIRouter(prefix="/api")
for r in [auth.router, assets.router, inspections.router, maintenance.router, audit.router, notifications.router, models.router, ai.router]:
    api_router.include_router(r)
    app.include_router(r)

# Optional isolated InfraBot add-on (core InfraScan never depends on it)
try:
    from app.routers import infrabot as _infrabot_router
    api_router.include_router(_infrabot_router.router)
    app.include_router(_infrabot_router.router)
except Exception:
    pass

app.include_router(api_router)

# Serve static asset images (e.g. sample photos) without intercepting API routes on /assets
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi import HTTPException

@app.get("/assets/{filename}")
def get_static_asset_image(filename: str):
    backend_root = Path(__file__).resolve().parent.parent
    proj_root = backend_root.parent
    for candidate in [
        backend_root / "static_assets" / filename,
        proj_root / "public" / "assets" / filename,
        proj_root / "src" / "assets" / "images" / filename,
    ]:
        if candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
    raise HTTPException(status_code=404, detail="Asset image not found")

@app.get("/")
def root():
    return {
        "project": "InfraScan",
        "service": "AI-Powered Civil Infrastructure Damage Assessment API",
        "status": "operational",
        "docs": "/docs",
        "version": "1.0.0"
    }

@app.get("/health")
@api_router.get("/health")
def health():
    return {"status": "ok"}
