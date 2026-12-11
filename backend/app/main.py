from dotenv import load_dotenv

load_dotenv()
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from sqlalchemy import text
from app.routers import auth, assets, inspections, detections, geometry
from app.models import entities  # Register database tables
from app.core.db import Base, engine

# Create database tables directly using the engine
Base.metadata.create_all(bind=engine)

app = FastAPI(title="InfraScan API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount the uploads directory so images can be viewed in the frontend
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# Register API routers
app.include_router(auth.router)
app.include_router(assets.router)
app.include_router(inspections.router)
app.include_router(detections.router)
app.include_router(geometry.router)

@app.get("/health")
def health():
    return {"status": "ok"}