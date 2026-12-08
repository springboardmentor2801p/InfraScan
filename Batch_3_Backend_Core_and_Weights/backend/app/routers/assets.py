from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import InfrastructureAsset, User
from app.schemas import AssetIn, AssetUpdateIn, AssetOut
from app.auth import get_current_user, roles_allowed

router = APIRouter(prefix="/assets", tags=["Infrastructure Assets"])

@router.get("", response_model=List[AssetOut])
def list_assets(
    type: Optional[str] = Query(None, description="Filter by infrastructure type"),
    condition: Optional[str] = Query(None, description="Filter by condition rating"),
    db: Session = Depends(get_db)
):
    """Retrieves all registered infrastructure assets with optional filtering."""
    query = db.query(InfrastructureAsset)
    if type and type != "ALL":
        query = query.filter(InfrastructureAsset.infrastructure_type == type)
    if condition and condition != "ALL":
        query = query.filter(InfrastructureAsset.current_condition == condition)
    return query.order_by(InfrastructureAsset.id.asc()).all()

@router.get("/{asset_id:int}", response_model=AssetOut)
def get_asset(asset_id: int, db: Session = Depends(get_db)):
    """Retrieves details of a specific infrastructure asset."""
    asset = db.get(InfrastructureAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")
    return asset

@router.post("", response_model=AssetOut, status_code=status.HTTP_201_CREATED)
def create_asset(
    data: AssetIn,
    user: User = Depends(roles_allowed("INSPECTOR", "CIVIL_ENGINEER", "MANAGER", "ADMIN")),
    db: Session = Depends(get_db)
):
    """Registers a new infrastructure asset."""
    existing = db.query(InfrastructureAsset).filter(InfrastructureAsset.code == data.code).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An asset with code '{data.code}' already exists."
        )

    asset = InfrastructureAsset(
        **data.model_dump(),
        created_by=user.id
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset

@router.put("/{asset_id}", response_model=AssetOut)
def update_asset(
    asset_id: int,
    data: AssetUpdateIn,
    user: User = Depends(roles_allowed("CIVIL_ENGINEER", "MANAGER", "ADMIN")),
    db: Session = Depends(get_db)
):
    """Updates existing infrastructure asset attributes."""
    asset = db.get(InfrastructureAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")

    update_fields = data.model_dump(exclude_unset=True)
    for field, val in update_fields.items():
        setattr(asset, field, val)

    db.commit()
    db.refresh(asset)
    return asset

@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(
    asset_id: int,
    user: User = Depends(roles_allowed("ADMIN", "MANAGER")),
    db: Session = Depends(get_db)
):
    """Deletes an infrastructure asset (privileged role required)."""
    asset = db.get(InfrastructureAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")

    db.delete(asset)
    db.commit()
    return None
