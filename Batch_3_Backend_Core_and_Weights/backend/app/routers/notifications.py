from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import NotificationItem, User
from app.schemas import NotificationIn, NotificationOut
from app.auth import get_current_user, roles_allowed

router = APIRouter(prefix="/notifications", tags=["Notifications"])

@router.get("", response_model=List[NotificationOut])
def list_notifications(db: Session = Depends(get_db)):
    """Retrieves all notifications."""
    return db.query(NotificationItem).order_by(NotificationItem.id.desc()).all()

@router.post("", response_model=NotificationOut, status_code=status.HTTP_201_CREATED)
def create_notification(
    data: NotificationIn,
    user: User = Depends(roles_allowed("ADMIN", "MANAGER", "CIVIL_ENGINEER")),
    db: Session = Depends(get_db)
):
    """Creates a system or engineering alert notification."""
    notif = NotificationItem(
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
        title=data.title.strip(),
        message=data.message.strip(),
        type=data.type,
        read=False,
        link_tab=data.link_tab
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif

@router.put("/read-all")
def mark_all_notifications_read(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Marks all notifications as read."""
    db.query(NotificationItem).filter(NotificationItem.read == False).update({"read": True})
    db.commit()
    return {"status": "ok", "message": "All notifications marked as read."}

@router.put("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(notification_id: int, db: Session = Depends(get_db)):
    """Marks a notification as read."""
    notif = db.get(NotificationItem, notification_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.read = True
    db.commit()
    db.refresh(notif)
    return notif

@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_notification(
    notification_id: int,
    user: User = Depends(roles_allowed("ADMIN")),
    db: Session = Depends(get_db)
):
    """Removes a notification item (Administrator only)."""
    notif = db.get(NotificationItem, notification_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    db.delete(notif)
    db.commit()
    return None
