from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from shared.database.db import get_db
from shared.database.models import InfrastructureAsset, User, AuditLog
from shared.schemas.schemas import InfrastructureAssetCreate, InfrastructureAssetUpdate, InfrastructureAssetOut
from Milestone_1.auth_module.rbac import (
    get_current_user, require_roles, ROLE_ADMIN, ROLE_MANAGER, ROLE_CIVIL_ENGINEER
)

router = APIRouter(prefix="/assets", tags=["Infrastructure Asset Management"])

SUPPORTED_ASSET_TYPES = [
    "Buildings",
    "Bridges",
    "Roads",
    "Tunnels",
    "Dams",
    "Concrete structures",
    "Retaining walls",
    "Industrial structures"
]

@router.get("", response_model=List[InfrastructureAssetOut], dependencies=[Depends(get_current_user)])
def list_infrastructure_assets(
    asset_type: Optional[str] = Query(None, description="Filter by asset type"),
    search: Optional[str] = Query(None, description="Search by name or UID"),
    min_condition: Optional[float] = Query(None, description="Minimum condition score"),
    db: Session = Depends(get_db)
):
    query = db.query(InfrastructureAsset)
    if asset_type:
        query = query.filter(InfrastructureAsset.asset_type == asset_type)
    if search:
        query = query.filter(
            (InfrastructureAsset.name.ilike(f"%{search}%")) |
            (InfrastructureAsset.asset_uid.ilike(f"%{search}%")) |
            (InfrastructureAsset.location_name.ilike(f"%{search}%"))
        )
    if min_condition is not None:
        query = query.filter(InfrastructureAsset.condition_score >= min_condition)
    return query.order_by(InfrastructureAsset.id.desc()).all()

@router.post("", response_model=InfrastructureAssetOut, status_code=status.HTTP_201_CREATED)
def create_infrastructure_asset(
    asset_in: InfrastructureAssetCreate,
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_MANAGER, ROLE_CIVIL_ENGINEER])),
    db: Session = Depends(get_db)
):
    if asset_in.asset_type not in SUPPORTED_ASSET_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid asset_type. Must be one of: {SUPPORTED_ASSET_TYPES}"
        )

    existing = db.query(InfrastructureAsset).filter(InfrastructureAsset.asset_uid == asset_in.asset_uid).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Asset UID '{asset_in.asset_uid}' already exists.")

    new_asset = InfrastructureAsset(**asset_in.model_dump())
    db.add(new_asset)
    db.commit()
    db.refresh(new_asset)

    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="ASSET_CREATED",
        entity_type="InfrastructureAsset",
        entity_id=new_asset.id,
        details_json=f'{{"uid": "{new_asset.asset_uid}", "type": "{new_asset.asset_type}"}}'
    )
    db.add(audit)
    db.commit()

    return new_asset

@router.get("/{asset_id}", response_model=InfrastructureAssetOut, dependencies=[Depends(get_current_user)])
def get_infrastructure_asset(asset_id: int, db: Session = Depends(get_db)):
    asset = db.query(InfrastructureAsset).filter(InfrastructureAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")
    return asset

@router.put("/{asset_id}", response_model=InfrastructureAssetOut)
def update_infrastructure_asset(
    asset_id: int,
    asset_update: InfrastructureAssetUpdate,
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_MANAGER, ROLE_CIVIL_ENGINEER])),
    db: Session = Depends(get_db)
):
    asset = db.query(InfrastructureAsset).filter(InfrastructureAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")

    update_data = asset_update.model_dump(exclude_unset=True)
    if "asset_type" in update_data and update_data["asset_type"] not in SUPPORTED_ASSET_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid asset_type: {SUPPORTED_ASSET_TYPES}")

    for field, val in update_data.items():
        setattr(asset, field, val)

    db.commit()
    db.refresh(asset)
    return asset

@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_infrastructure_asset(
    asset_id: int,
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_MANAGER])),
    db: Session = Depends(get_db)
):
    asset = db.query(InfrastructureAsset).filter(InfrastructureAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")
    db.delete(asset)
    db.commit()
    return None
