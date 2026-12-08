from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from shared.database.db import get_db
from shared.database.models import Inspection, InspectionImage, User
from shared.schemas.schemas import InspectionImageOut
from Milestone_1.auth_module.rbac import (
    get_current_user, require_roles, canonicalize_role,
    ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_ADMIN
)
from Milestone_1.upload_validation.validator import validate_image_file
from Milestone_1.upload_validation.upload_service import process_and_save_upload

router = APIRouter(prefix="/upload", tags=["Image Capture & Upload Engine"])

@router.post("", response_model=InspectionImageOut, status_code=status.HTTP_201_CREATED)
async def upload_inspection_image(
    file: UploadFile = File(...),
    inspection_id: int = Form(...),
    image_source: str = Form("Mobile Camera"),
    rotation: int = Form(0),
    crop_x: Optional[int] = Form(None),
    crop_y: Optional[int] = Form(None),
    crop_w: Optional[int] = Form(None),
    crop_h: Optional[int] = Form(None),
    current_user: User = Depends(require_roles([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Target inspection record not found")

    if canonicalize_role(current_user.role) == ROLE_INSPECTOR and inspection.inspector_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Inspectors may only upload images to inspections assigned to them."
        )

    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Empty upload payload")

    validation = validate_image_file(file_bytes, file.filename, db=db, allow_duplicates=True)
    if not validation["is_valid"]:
        raise HTTPException(
            status_code=400,
            detail=f"Image validation failed: {'; '.join(validation['errors'])}"
        )

    crop_box = None
    if all(v is not None for v in [crop_x, crop_y, crop_w, crop_h]):
        crop_box = (crop_x, crop_y, crop_w, crop_h)

    saved_path, width, height = process_and_save_upload(
        file_bytes=file_bytes,
        original_filename=file.filename,
        crop_box=crop_box,
        rotation_angle=rotation
    )

    db_image = InspectionImage(
        inspection_id=inspection_id,
        file_path=saved_path,
        original_filename=file.filename,
        image_source=image_source,
        file_size_kb=validation["file_size_kb"],
        width=width,
        height=height,
        blur_score=validation["blur_score"],
        is_blurry=validation["is_blurry"],
        brightness_score=validation["brightness_score"],
        is_low_light=validation["is_low_light"],
        quality_assessment_passed=validation["is_valid"],
        validation_errors="; ".join(validation["warnings"]) if validation["warnings"] else "Passed"
    )
    db.add(db_image)
    db.commit()
    db.refresh(db_image)

    return db_image

@router.post("/validate-only")
async def validate_image_only(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_ADMIN]))
):
    """Pre-flight quality assessment for live mobile / drone feeds."""
    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Empty image payload")
    result = validate_image_file(file_bytes, file.filename)
    return result

@router.get("/images/{image_id}", response_model=InspectionImageOut)
def get_image_details(
    image_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    img = db.query(InspectionImage).filter(InspectionImage.id == image_id).first()
    if not img:
        raise HTTPException(status_code=404, detail="Image record not found")
    return img

@router.get("/inspection/{inspection_id}/images", response_model=List[InspectionImageOut])
def list_images_for_inspection(
    inspection_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    insp = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not insp:
        raise HTTPException(status_code=404, detail="Inspection not found")
    if canonicalize_role(current_user.role) == ROLE_INSPECTOR and insp.inspector_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied to another inspector's images.")
    images = db.query(InspectionImage).filter(InspectionImage.inspection_id == inspection_id).all()
    return images
