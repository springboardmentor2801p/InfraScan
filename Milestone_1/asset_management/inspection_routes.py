import json
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.orm import Session
from shared.database.db import get_db
from shared.database.models import Inspection, InfrastructureAsset, User, Notification, AuditLog
from shared.schemas.schemas import (
    InspectionCreate, InspectionUpdate, InspectionOut, InspectionReviewRequest
)
from Milestone_1.auth_module.rbac import (
    get_current_user, require_roles, canonicalize_role,
    ROLE_CIVIL_ENGINEER, ROLE_ADMIN, ROLE_INSPECTOR, ROLE_MANAGER
)

router = APIRouter(prefix="/inspections", tags=["Inspection Management"])

@router.get("", response_model=List[InspectionOut])
def list_inspections(
    asset_id: Optional[int] = Query(None, description="Filter by asset ID"),
    status_filter: Optional[str] = Query(None, alias="status"),
    review_status: Optional[str] = Query(None, description="Filter by engineering review status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Inspection)
    # Inspectors strictly see only inspections assigned to them
    if canonicalize_role(current_user.role) == ROLE_INSPECTOR:
        query = query.filter(Inspection.inspector_id == current_user.id)
    if asset_id:
        query = query.filter(Inspection.asset_id == asset_id)
    if status_filter:
        query = query.filter(Inspection.status == status_filter)
    if review_status:
        query = query.filter(Inspection.review_status == review_status)
    return query.order_by(Inspection.inspection_date.desc()).all()

@router.post("", response_model=InspectionOut, status_code=status.HTTP_201_CREATED)
def create_inspection(
    insp_in: InspectionCreate,
    current_user: User = Depends(require_roles([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    asset = db.query(InfrastructureAsset).filter(InfrastructureAsset.id == insp_in.asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Target infrastructure asset not found")

    # Inspectors always create inspections assigned to themselves
    if canonicalize_role(current_user.role) == ROLE_INSPECTOR:
        inspector_id = current_user.id
    else:
        inspector_id = insp_in.inspector_id if insp_in.inspector_id else current_user.id

    now_utc = datetime.now(timezone.utc)
    timestamp = now_utc.strftime("%Y%m%d%H%M%S")
    inspection_uid = insp_in.inspection_uid or f"INSP-{asset.asset_uid[:6]}-{timestamp[-6:]}"

    new_insp = Inspection(
        inspection_uid=inspection_uid,
        asset_id=insp_in.asset_id,
        inspector_id=inspector_id,
        inspection_date=insp_in.inspection_date or now_utc,
        status="Completed",
        notes=insp_in.notes or "",
        weather_conditions=insp_in.weather_conditions or "Clear / Dry",
        review_status="Pending"
    )
    db.add(new_insp)
    db.commit()
    db.refresh(new_insp)

    notif = Notification(
        user_id=inspector_id,
        title="Inspection Scheduled / Created",
        message=f"Inspection {new_insp.inspection_uid} created for {asset.name}.",
        alert_level="Informational",
        event_type="Inspection Assigned",
        related_entity_type="Inspection",
        related_entity_id=new_insp.id
    )
    db.add(notif)
    db.commit()

    return new_insp

@router.get("/{inspection_id}", response_model=InspectionOut)
def get_inspection(
    inspection_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    insp = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not insp:
        raise HTTPException(status_code=404, detail="Inspection record not found")
    if canonicalize_role(current_user.role) == ROLE_INSPECTOR and insp.inspector_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Inspectors may only view inspections assigned to them."
        )
    return insp

@router.put("/{inspection_id}/review", response_model=InspectionOut)
def review_inspection(
    inspection_id: int,
    review_status: Optional[str] = Query(None, description="'Approved' or 'Needs Engineering Review'"),
    review_notes: Optional[str] = Query(None),
    body: Optional[InspectionReviewRequest] = Body(None),
    current_user: User = Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    insp = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not insp:
        raise HTTPException(status_code=404, detail="Inspection record not found")

    final_status = (body.review_status if body else None) or review_status
    final_notes = (body.review_notes if body else None) or review_notes

    if final_status not in ["Approved", "Needs Engineering Review", "Pending"]:
        raise HTTPException(
            status_code=400,
            detail="review_status must be 'Approved', 'Needs Engineering Review', or 'Pending'"
        )

    insp.review_status = final_status
    insp.reviewed_by_id = current_user.id
    insp.reviewed_at = datetime.now(timezone.utc)
    if final_notes:
        timestamp_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        insp.notes = ((insp.notes or "") + f"\n[PE Review ({current_user.full_name}, {timestamp_str})]: {final_notes}").strip()

    notif = Notification(
        user_id=insp.inspector_id,
        title=f"Inspection Review: {final_status}",
        message=f"Inspection {insp.inspection_uid} reviewed by {current_user.full_name} ({final_status}).",
        alert_level="Low" if final_status == "Approved" else "High",
        event_type="Engineering Review Required",
        related_entity_type="Inspection",
        related_entity_id=insp.id
    )
    db.add(notif)
    db.add(AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="INSPECTION_REVIEWED",
        entity_type="Inspection",
        entity_id=insp.id,
        details_json=json.dumps({"inspection_uid": insp.inspection_uid, "review_status": final_status})
    ))
    db.commit()
    db.refresh(insp)
    return insp
