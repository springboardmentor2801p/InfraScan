from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import current_user, require_roles
from app.models.entities import Asset, User, AuditLog, Role

router = APIRouter(prefix="/assets", tags=["assets"])


# -------------------- SCHEMAS --------------------

class AssetCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=255)
    type: str = Field(min_length=1, max_length=50)
    material: str | None = None
    construction_year: int | None = Field(default=None, ge=1800, le=2100)
    department: str | None = None
    inspection_frequency_days: int | None = Field(default=None, ge=1)
    importance: int = Field(default=3, ge=1, le=5)
    maintenance_history: str | None = None


class AssetUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    type: str | None = Field(default=None, min_length=1, max_length=50)
    material: str | None = None
    construction_year: int | None = Field(default=None, ge=1800, le=2100)
    department: str | None = None
    inspection_frequency_days: int | None = Field(default=None, ge=1)
    importance: int | None = Field(default=None, ge=1, le=5)
    maintenance_history: str | None = None


# -------------------- ASSET RESPONSE --------------------

def asset_data(asset: Asset):
    return {
        "id": asset.id,
        "code": asset.code,
        "name": asset.name,
        "type": asset.type,
        "material": asset.material,
        "construction_year": asset.construction_year,
        "department": asset.department,
        "inspection_frequency_days": asset.inspection_frequency_days,
        "importance": asset.importance,
        "maintenance_history": asset.maintenance_history,
    }


# -------------------- CREATE ASSET --------------------

@router.post("/", status_code=status.HTTP_201_CREATED)
def create_asset(
    data: AssetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(Role.admin, Role.manager, Role.civil_engineer, Role.inspector)
    ),
):
    existing_asset = db.query(Asset).filter_by(code=data.code).first()

    if existing_asset:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Asset code already exists",
        )

    asset = Asset(**data.model_dump())

    try:
        db.add(asset)
        db.flush()

        db.add(
            AuditLog(
                user_id=user.id,
                action="create_asset",
                detail={
                    "asset_id": asset.id,
                    "code": asset.code,
                },
            )
        )

        db.commit()
        db.refresh(asset)

        return asset_data(asset)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create asset",
        )


# -------------------- LIST ASSETS --------------------

@router.get("/")
def list_assets(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    assets = db.query(Asset).order_by(Asset.id.desc()).all()

    return [asset_data(asset) for asset in assets]


# -------------------- GET SINGLE ASSET --------------------

@router.get("/{asset_id}")
def get_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    asset = db.get(Asset, asset_id)

    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Infrastructure asset not found",
        )

    return asset_data(asset)


# -------------------- UPDATE ASSET --------------------

@router.patch("/{asset_id}")
def update_asset(
    asset_id: int,
    data: AssetUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(Role.admin, Role.manager, Role.civil_engineer)
    ),
):
    asset = db.get(Asset, asset_id)

    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Infrastructure asset not found",
        )

    changes = data.model_dump(exclude_unset=True)

    for key, value in changes.items():
        setattr(asset, key, value)

    try:
        db.add(
            AuditLog(
                user_id=user.id,
                action="update_asset",
                detail={
                    "asset_id": asset.id,
                    "fields": list(changes.keys()),
                },
            )
        )

        db.commit()
        db.refresh(asset)

        return asset_data(asset)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not update asset",
        )


# -------------------- DELETE ASSET --------------------
# -------------------- DELETE ASSET --------------------

@router.delete("/{asset_id}")
def delete_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.admin)),
):
    asset = db.get(Asset, asset_id)

    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Infrastructure asset not found",
        )

    try:
        # Delete related inspections first to bypass foreign key block during testing
        for inspection in asset.inspections:
            db.delete(inspection)

        db.add(
            AuditLog(
                user_id=user.id,
                action="delete_asset",
                detail={
                    "asset_id": asset.id,
                    "code": asset.code,
                },
            )
        )

        db.delete(asset)
        db.commit()

        return {
            "message": "Asset deleted successfully",
            "asset_id": asset_id,
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete asset",
        )
