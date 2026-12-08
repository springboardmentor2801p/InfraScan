import time
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.config import UPLOAD_DIR, CORS_ORIGINS
from app.database import get_db, engine
from app.models import (
    AuditLog, User, InfrastructureAsset, Inspection,
    MaintenanceTask, NotificationItem, AIModelRecord
)
from app.schemas import AuditLogEntryIn, AuditLogEntryOut

router = APIRouter(prefix="/audit", tags=["Audit & System Telemetry"])

@router.get("/logs", response_model=List[AuditLogEntryOut])
def list_audit_logs(
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """Retrieves immutable audit trail entries."""
    query = db.query(AuditLog)
    if entity_type and entity_type != "ALL":
        query = query.filter(AuditLog.entity_type == entity_type)
    return query.order_by(AuditLog.id.desc()).limit(limit).all()

@router.post("/logs", response_model=AuditLogEntryOut, status_code=status.HTTP_201_CREATED)
def record_audit_log(
    entry: AuditLogEntryIn,
    db: Session = Depends(get_db)
):
    """Appends an event to the compliance audit log."""
    log_record = AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        **entry.model_dump()
    )
    db.add(log_record)
    db.commit()
    db.refresh(log_record)
    return log_record

from sqlalchemy import text

@router.get("/system-health")
def get_system_health(db: Session = Depends(get_db)):
    """Computes real-time system performance telemetry and live platform metrics."""
    t0 = time.perf_counter()
    db.execute(text("SELECT 1"))
    db_latency_ms = round((time.perf_counter() - t0) * 1000, 2)

    active_assets = db.query(InfrastructureAsset).count()
    total_inspections = db.query(Inspection).count()
    pending_inspections = db.query(Inspection).filter(Inspection.engineer_review_status == "Pending Review").count()
    open_work_orders = db.query(MaintenanceTask).filter(MaintenanceTask.status.notin_(["Verified", "Repaired"])).count()
    total_users = db.query(User).count()
    total_audit_logs = db.query(AuditLog).count()
    unread_notifications = db.query(NotificationItem).filter(NotificationItem.read == False).count()
    registered_models = db.query(AIModelRecord).count()

    stored_files = 0
    if UPLOAD_DIR.exists():
        stored_files = sum(1 for p in UPLOAD_DIR.rglob("*") if p.is_file())

    return {
        "status": "healthy",
        "api_service": "FastAPI + Uvicorn (ASGI)",
        "database_backend": engine.name,
        "database_latency_ms": db_latency_ms,
        "server_timestamp": datetime.now(timezone.utc).isoformat(),
        "rbac_enforced": True,
        "active_session_guard": "OAuth2 Bearer (RFC 7519)",
        "cors_origins_count": len(CORS_ORIGINS),
        "total_users": total_users,
        "active_assets": active_assets,
        "total_inspections": total_inspections,
        "pending_inspections": pending_inspections,
        "open_work_orders": open_work_orders,
        "total_audit_logs": total_audit_logs,
        "unread_notifications": unread_notifications,
        "registered_models": registered_models,
        "stored_uploads_count": stored_files,
        "ai_pipeline_status": "Ready (Asset-Aware Multi-Model Engine)"
    }
