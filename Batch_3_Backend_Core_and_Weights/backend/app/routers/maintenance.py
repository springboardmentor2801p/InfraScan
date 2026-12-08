import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional
from PIL import Image, UnidentifiedImageError
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, status
from sqlalchemy.orm import Session
from app.config import UPLOAD_DIR
from app.database import get_db
from app.models import MaintenanceTask, InfrastructureAsset, User, NotificationItem, AuditLog
from app.schemas import MaintenanceTaskIn, MaintenanceTaskUpdateIn, MaintenanceTaskOut
from app.auth import get_current_user, roles_allowed

REPAIRS_DIR = UPLOAD_DIR / "repairs"
REPAIRS_DIR.mkdir(parents=True, exist_ok=True)

router = APIRouter(prefix="/maintenance", tags=["Maintenance Work Orders"])

@router.get("", response_model=List[MaintenanceTaskOut])
def list_tasks(
    priority: Optional[str] = Query(None, description="Filter by priority"),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
):
    """Retrieves all maintenance remediation work orders."""
    query = db.query(MaintenanceTask)
    if priority and priority != "ALL":
        query = query.filter(MaintenanceTask.priority == priority)
    if status and status != "ALL":
        query = query.filter(MaintenanceTask.status == status)
    return query.order_by(MaintenanceTask.id.desc()).all()

@router.post("", response_model=MaintenanceTaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    data: MaintenanceTaskIn,
    user: User = Depends(roles_allowed("CIVIL_ENGINEER", "MAINTENANCE_ENGINEER", "MANAGER", "ADMIN")),
    db: Session = Depends(get_db)
):
    task_dict = data.model_dump()
    if not task_dict.get("created_date"):
        task_dict["created_date"] = datetime.now().strftime("%Y-%m-%d")
    task = MaintenanceTask(**task_dict)
    db.add(task)
    db.commit()
    db.refresh(task)

    # Automatically dispatch notification for maintenance team
    notif = NotificationItem(
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
        title=f"Work Order Dispatched: {task.title}",
        message=f"Work Order #{task.id} scheduled for {task.asset_name}. Priority: {task.priority}. Assigned: {task.assigned_to_name}.",
        type="warning" if any(k in (task.priority or "") for k in ["Urgent", "High"]) else "info",
        read=False,
        link_tab="maintenance"
    )
    db.add(notif)
    db.commit()

    return task

@router.put("/{task_id}", response_model=MaintenanceTaskOut)
def update_task(
    task_id: int,
    data: MaintenanceTaskUpdateIn,
    user: User = Depends(roles_allowed("MAINTENANCE_ENGINEER", "CIVIL_ENGINEER", "MANAGER", "ADMIN")),
    db: Session = Depends(get_db)
):
    """Updates work order lifecycle status, materials/equipment/costs, or remediation approval."""
    task = db.get(MaintenanceTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Maintenance task not found")

    prev_status = task.status
    update_fields = data.model_dump(exclude_unset=True)
    for field, val in update_fields.items():
        setattr(task, field, val)

    if task.status != prev_status and task.status in ["Repaired", "Verified"]:
        notif = NotificationItem(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
            title=f"Work Order {task.status}: #{task.id}",
            message=f"Work Order #{task.id} on {task.asset_name} transitioned from {prev_status} to {task.status} by {user.full_name}.",
            type="info",
            read=False,
            link_tab="maintenance"
        )
        db.add(notif)

    db.commit()
    db.refresh(task)
    return task

@router.post("/{task_id}/repair-photo", response_model=MaintenanceTaskOut)
async def upload_repair_photo(
    task_id: int,
    file: UploadFile = File(...),
    user: User = Depends(roles_allowed("MAINTENANCE_ENGINEER", "CIVIL_ENGINEER", "ADMIN")),
    db: Session = Depends(get_db)
):
    """Uploads and validates a post-repair verification photograph for a maintenance work order."""
    task = db.get(MaintenanceTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Maintenance task not found")

    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, and WEBP images are supported")

    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Maximum image file size is 15 MB")

    ext = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}.get(file.content_type, ".jpg")
    filename = f"repair_{task.id}_{uuid.uuid4().hex[:10]}{ext}"
    dest = REPAIRS_DIR / filename

    try:
        dest.write_bytes(content)
        with Image.open(dest) as img_pil:
            img_pil.verify()
    except (UnidentifiedImageError, OSError, ValueError) as err:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Invalid repair photograph file: {err}")

    task.repair_photo_url = f"/uploads/repairs/{filename}"
    db.add(AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{user.id}",
        user_name=user.full_name,
        user_role=user.role,
        action="Repair Photograph Uploaded",
        entity_type="WorkOrder",
        entity_id=task.code,
        details=f"Repair verification photograph uploaded for {task.asset_name} ({task.code})."
    ))
    db.commit()
    db.refresh(task)
    return task

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    user: User = Depends(roles_allowed("MANAGER", "ADMIN")),
    db: Session = Depends(get_db)
):
    """Deletes or cancels a maintenance work order (Manager / Admin only)."""
    task = db.get(MaintenanceTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Maintenance task not found")

    db.delete(task)
    db.commit()
    return None
