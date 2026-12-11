from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import require_roles
from app.models.entities import User, Role, InspectionImage
from app.services.segmentation import generate_crack_mask

router = APIRouter(prefix="/geometry", tags=["Geometry"])

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"

@router.get("/{inspection_image_id}")
def get_crack_geometry(
    inspection_image_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.admin, Role.inspector, Role.civil_engineer)),
):
    # 1. Find inspection image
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
        raise HTTPException(status_code=404, detail="Inspection image not found")

    # 2. Resolve image path safely
    storage_key = Path(inspection_image.storage_key)
    image_path = (UPLOAD_DIR / storage_key).resolve()

    if not image_path.is_file():
        raise HTTPException(status_code=404, detail="Processed image file not found")

    # 3. Run U-Net segmentation and geometry extraction
    try:
        metrics = generate_crack_mask(str(image_path))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Geometry extraction failed: {e}")

    return {
        "inspection_image_id": inspection_image.id,
        "crack_area_pixels": metrics["crack_area_pixels"],
        "crack_length_pixels": metrics["crack_length_pixels"],
        "crack_width_pixels": metrics["crack_width_pixels"],
        "number_of_crack_regions": metrics["number_of_crack_regions"],
        "surface_coverage_percentage": round((metrics["crack_area_pixels"] / (inspection_image.width * inspection_image.height)) * 100, 2) if inspection_image.width and inspection_image.height else 0.0
    }