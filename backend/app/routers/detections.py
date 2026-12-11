from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import require_roles
from app.models.entities import (
    User,
    Role,
    InspectionImage,
    DamageDetection,
)
from app.services.damage_detection import detect_damage

router = APIRouter(
    prefix="/detections",
    tags=["damage detection"],
)

# Backend uploads directory
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"


@router.post("/{inspection_image_id}/run")
def run_damage_detection(
    inspection_image_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(
            Role.admin,
            Role.inspector,
            Role.civil_engineer,
        )
    ),
):

    # 1. Find inspection image (handles both numeric ID and hex string ID)
    inspection_image = None
    if inspection_image_id.isdigit():
        inspection_image = db.get(InspectionImage, int(inspection_image_id))

    if inspection_image is None:
        inspection_image = (
            db.query(InspectionImage)
            .filter(InspectionImage.storage_key.like(f"%{inspection_image_id}%"))
            .first()
        )

    if inspection_image is None:
        raise HTTPException(
            status_code=404,
            detail="Inspection image not found",
        )

    real_image_id = inspection_image.id

    # 2. Resolve processed image path safely
    storage_key = Path(inspection_image.storage_key)

    if storage_key.is_absolute() or ".." in storage_key.parts:
        raise HTTPException(
            status_code=400,
            detail="Invalid image storage path",
        )

    image_path = (UPLOAD_DIR / storage_key).resolve()

    if not image_path.is_relative_to(UPLOAD_DIR.resolve()):
        raise HTTPException(
            status_code=400,
            detail="Invalid image storage path",
        )

    if not image_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Processed image file not found",
        )

    # 3. Run YOLO detection
    try:
        detections = detect_damage(str(image_path))

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Damage detection failed",
        )

    # 4. Save predictions
    try:
        db.query(DamageDetection).filter(
            DamageDetection.inspection_image_id == real_image_id
        ).delete(synchronize_session=False)

        saved_detections = []

        for detection in detections:

            record = DamageDetection(
                inspection_image_id=real_image_id,
                class_id=detection["class_id"],
                class_code=detection["class_code"],
                confidence=detection["confidence"],
                x1=detection["x1"],
                y1=detection["y1"],
                x2=detection["x2"],
                y2=detection["y2"],
            )

            db.add(record)
            saved_detections.append(record)

        db.commit()

        for record in saved_detections:
            db.refresh(record)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Could not save detection results",
        )

    # 5. Return results
    return {
        "message": "Damage detection completed successfully",
        "inspection_image_id": real_image_id,
        "total_detections": len(saved_detections),
        "detections": [
            {
                "id": record.id,
                "class_id": record.class_id,
                "class_code": record.class_code,
                "confidence": record.confidence,
                "bounding_box": {
                    "x1": record.x1,
                    "y1": record.y1,
                    "x2": record.x2,
                    "y2": record.y2,
                },
            }
            for record in saved_detections
        ],
    }


@router.get("/{inspection_image_id}")
def get_damage_detections(
    inspection_image_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(
            Role.admin,
            Role.inspector,
            Role.civil_engineer,
        )
    ),
):

    inspection_image = None
    if inspection_image_id.isdigit():
        inspection_image = db.get(InspectionImage, int(inspection_image_id))

    if inspection_image is None:
        inspection_image = (
            db.query(InspectionImage)
            .filter(InspectionImage.storage_key.like(f"%{inspection_image_id}%"))
            .first()
        )

    if inspection_image is None:
        raise HTTPException(
            status_code=404,
            detail="Inspection image not found",
        )

    records = (
        db.query(DamageDetection)
        .filter(DamageDetection.inspection_image_id == inspection_image.id)
        .order_by(DamageDetection.id)
        .all()
    )

    return {
        "inspection_image_id": inspection_image.id,
        "total_detections": len(records),
        "detections": [
            {
                "id": record.id,
                "class_code": record.class_code,
                "confidence": record.confidence,
                "bounding_box": {
                    "x1": record.x1,
                    "y1": record.y1,
                    "x2": record.x2,
                    "y2": record.y2,
                },
            }
            for record in records
        ],
    }