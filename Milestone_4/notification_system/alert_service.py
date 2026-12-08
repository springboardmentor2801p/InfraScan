"""
Milestone 4: Notification & Alert System Engine
Implements event-driven notifications from PDF Section 5 Module 20:
- 5 Alert Levels: Informational, Low, Medium, High, Critical
- Event Triggers:
  * Inspection assigned
  * Inspection completed
  * Damage detected
  * Severe damage identified
  * Engineering review required
  * Maintenance task assigned
  * Maintenance deadline approaching
  * Inspection report generated
  * Follow-up inspection required
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from shared.database.models import Notification, User, Inspection, MaintenanceTask

ALERT_LEVELS = ["Informational", "Low", "Medium", "High", "Critical"]

def create_system_alert(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    alert_level: str = "Informational",
    event_type: str = "General System Notification",
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[int] = None
) -> Notification:
    if alert_level not in ALERT_LEVELS:
        alert_level = "Informational"

    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        alert_level=alert_level,
        event_type=event_type,
        is_read=False,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif

def broadcast_alert_to_role(
    db: Session,
    target_role: str,
    title: str,
    message: str,
    alert_level: str = "Medium",
    event_type: str = "Role Broadcast",
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[int] = None
) -> int:
    users = db.query(User).filter(User.role == target_role, User.is_active == True).all()
    count = 0
    for u in users:
        create_system_alert(
            db=db,
            user_id=u.id,
            title=title,
            message=message,
            alert_level=alert_level,
            event_type=event_type,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id
        )
        count += 1
    return count

def notify_inspection_assigned(db: Session, inspection: Inspection, inspector_id: int) -> Notification:
    """Dispatches alert when an inspection is scheduled/assigned to a field inspector."""
    asset_name = inspection.asset.name if inspection.asset else "Civil Asset"
    return create_system_alert(
        db=db,
        user_id=inspector_id,
        title=f"Inspection Assigned: {asset_name}",
        message=f"You have been assigned to conduct an inspection for {asset_name} (UID: {inspection.inspection_uid}).",
        alert_level="Informational",
        event_type="Inspection assigned",
        related_entity_type="Inspection",
        related_entity_id=inspection.id
    )

def notify_inspection_completed(db: Session, inspection: Inspection) -> Notification:
    """Dispatches alert when inspection scanning and AI inference completes."""
    asset_name = inspection.asset.name if inspection.asset else "Civil Asset"
    return create_system_alert(
        db=db,
        user_id=inspection.inspector_id,
        title=f"Inspection Completed: {inspection.inspection_uid}",
        message=f"AI damage assessment pipeline successfully processed scan for {asset_name}.",
        alert_level="Low",
        event_type="Inspection completed",
        related_entity_type="Inspection",
        related_entity_id=inspection.id
    )

def notify_damage_detected(db: Session, inspection: Inspection, damage_type: str, severity: str) -> None:
    """Dispatches alert when damage or cracking is detected in an inspection."""
    asset_name = inspection.asset.name if inspection.asset else "Civil Asset"
    level = "Medium" if severity in ["Moderate", "Minor"] else ("High" if severity == "Severe" else "Critical")

    # Notify inspector
    create_system_alert(
        db=db,
        user_id=inspection.inspector_id,
        title=f"Damage Detected: {asset_name}",
        message=f"Surface defect detected in {inspection.inspection_uid}. Classification: {damage_type}. Assessed Severity: {severity}.",
        alert_level=level,
        event_type="Damage detected",
        related_entity_type="Inspection",
        related_entity_id=inspection.id
    )

def notify_severe_damage_identified(db: Session, inspection: Inspection, severity: str, recommendation: str) -> None:
    """
    Dispatches Critical/High alerts for severe structural distress.
    Broadcasts to Civil Engineers and Infrastructure Managers.
    Includes explicit civil engineering disclaimer per project specifications.
    """
    asset_name = inspection.asset.name if inspection.asset else "Civil Structure"
    title = f"CRITICAL STRUCTURAL DEFECT: {asset_name}"
    message = (
        f"Severe structural damage identified in inspection {inspection.inspection_uid} ({severity}). "
        f"Recommendation: {recommendation}. "
        "Qualified professional engineering review is required per ACI 224R-01. "
        "Do not automatically declare structure unsafe without physical PE sign-off."
    )

    # 1. Inspector
    create_system_alert(
        db=db,
        user_id=inspection.inspector_id,
        title=title,
        message=message,
        alert_level="Critical",
        event_type="Severe damage identified",
        related_entity_type="Inspection",
        related_entity_id=inspection.id
    )
    # 2. Civil Engineers
    broadcast_alert_to_role(
        db=db,
        target_role="Civil Engineer",
        title=title,
        message=message,
        alert_level="Critical",
        event_type="Severe damage identified",
        related_entity_type="Inspection",
        related_entity_id=inspection.id
    )
    # 3. Infrastructure Managers
    broadcast_alert_to_role(
        db=db,
        target_role="Infrastructure Manager",
        title=title,
        message=message,
        alert_level="High",
        event_type="Severe damage identified",
        related_entity_type="Inspection",
        related_entity_id=inspection.id
    )

def notify_engineering_review_required(db: Session, inspection: Inspection, rationale: str) -> None:
    """Dispatches high-priority alert when structural review is mandated."""
    asset_name = inspection.asset.name if inspection.asset else "Civil Asset"
    broadcast_alert_to_role(
        db=db,
        target_role="Civil Engineer",
        title=f"Engineering Review Required: {inspection.inspection_uid}",
        message=f"Inspection findings on {asset_name} require formal PE sign-off. Rationale: {rationale}.",
        alert_level="High",
        event_type="Engineering review required",
        related_entity_type="Inspection",
        related_entity_id=inspection.id
    )

def notify_report_generated(db: Session, inspection: Inspection, report_type: str, user_id: int) -> Notification:
    """Dispatches informational alert when an official report is generated."""
    asset_name = inspection.asset.name if inspection.asset else "Civil Asset"
    return create_system_alert(
        db=db,
        user_id=user_id,
        title=f"Report Generated ({report_type}): {inspection.inspection_uid}",
        message=f"Official {report_type} inspection report generated for {asset_name}.",
        alert_level="Informational",
        event_type="Inspection report generated",
        related_entity_type="Inspection",
        related_entity_id=inspection.id
    )

def notify_follow_up_required(db: Session, inspection: Inspection, reason: str) -> None:
    """Dispatches alert when accelerated follow-up inspection is scheduled."""
    asset_name = inspection.asset.name if inspection.asset else "Civil Asset"
    create_system_alert(
        db=db,
        user_id=inspection.inspector_id,
        title=f"Follow-Up Inspection Required: {asset_name}",
        message=f"Accelerated follow-up inspection scheduled within 14 days. Reason: {reason}.",
        alert_level="High",
        event_type="Follow-up inspection required",
        related_entity_type="Inspection",
        related_entity_id=inspection.id
    )

def check_and_notify_upcoming_deadlines(db: Session) -> int:
    """
    Checks all active maintenance tasks approaching their deadline (within 3 days)
    and dispatches high alert to maintenance engineers.
    """
    now = datetime.now(timezone.utc)
    threshold = now + timedelta(days=3)
    tasks = (
        db.query(MaintenanceTask)
        .filter(
            MaintenanceTask.status.in_(["Pending", "Assigned", "In Progress"]),
            MaintenanceTask.deadline <= threshold
        )
        .all()
    )

    alert_count = 0
    for t in tasks:
        target_user_id = t.assigned_to_id
        if target_user_id:
            # Check if alert already sent recently for this task
            existing = (
                db.query(Notification)
                .filter(
                    Notification.user_id == target_user_id,
                    Notification.related_entity_type == "MaintenanceTask",
                    Notification.related_entity_id == t.id,
                    Notification.event_type == "Maintenance deadline approaching"
                )
                .first()
            )
            if not existing:
                create_system_alert(
                    db=db,
                    user_id=target_user_id,
                    title=f"DEADLINE APPROACHING: {t.task_title}",
                    message=f"Maintenance task #{t.id} is due within 72 hours (Deadline: {t.deadline.strftime('%Y-%m-%d')}). Priority: {t.priority}.",
                    alert_level="High",
                    event_type="Maintenance deadline approaching",
                    related_entity_type="MaintenanceTask",
                    related_entity_id=t.id
                )
                alert_count += 1
    return alert_count

def get_user_notifications(db: Session, user_id: int, unread_only: bool = False) -> List[Notification]:
    query = db.query(Notification).filter(Notification.user_id == user_id)
    if unread_only:
        query = query.filter(Notification.is_read == False)
    return query.order_by(Notification.created_at.desc()).all()

def mark_notification_read(db: Session, notif_id: int) -> bool:
    notif = db.query(Notification).filter(Notification.id == notif_id).first()
    if notif:
        notif.is_read = True
        db.commit()
        return True
    return False
