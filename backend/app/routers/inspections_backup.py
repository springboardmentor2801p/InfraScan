
import os
import uuid
from pathlib import Path
from io import BytesIO

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import require_roles
from app.models.entities import Asset, User, AuditLog, Role

router = APIRouter(prefix="/inspections", tags=["inspections"])

# Persistent upload directory inside the backend container.
UPLOAD_DIR = Path(os.getenv("INFRASCAN_UPLOAD_DIR", "/code/uploads"))
ORIGINAL_DIR = UPLOAD_DIR / "original"
PROCESSED_DIR = UPLOAD_DIR / "processed"

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


def prepare_directories():
    ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/upload")
async def upload_inspection_image(
    asset_id: int = Form(...),
    notes: str = Form(default=""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(
            Role.admin,
            Role.inspector,
            Role.civil_engineer,
        )
    ),
):
    # Check that the infrastructure asset exists.
    asset = db.get(Asset, asset_id)

    if asset is None:
        raise HTTPException(
            status_code=404,
            detail="Infrastructure asset not found",
        )

    # Read no more than 10 MB + 1 byte to detect oversized uploads.
    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image must be 10 MB or smaller",
        )

    # Validate the actual image.
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()

        with Image.open(BytesIO(content)) as image:
            image_format = image.format

            if image_format not in ALLOWED_FORMATS:
                raise HTTPException(
                    status_code=415,
                    detail="Only JPEG, PNG, and WEBP images are supported",
                )

            # Correct image orientation using EXIF information.
            image = ImageOps.exif_transpose(image)

            # Convert image to RGB.
            image = image.convert("RGB")

            original_width, original_height = image.size

            # Resize large images to a maximum dimension of 1024 pixels.
            image.thumbnail((1024, 1024))

            # Save processed image as optimized JPEG.
            processed_buffer = BytesIO()

            image.save(
                processed_buffer,
                format="JPEG",
                quality=90,
                optimize=True,
            )

            processed_content = processed_buffer.getvalue()

    except UnidentifiedImageError:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid image",
        )

    except OSError:
        raise HTTPException(
            status_code=400,
            detail="The image file could not be processed",
        )

    # Create upload directories.
    prepare_directories()

    # Generate a unique filename.
    image_id = uuid.uuid4().hex

    original_path = ORIGINAL_DIR / f"{image_id}.{image_format.lower()}"
    processed_path = PROCESSED_DIR / f"{image_id}.jpg"

    try:
        # Save original and processed images.
        original_path.write_bytes(content)
        processed_path.write_bytes(processed_content)

        # Record upload activity.
        db.add(
            AuditLog(
                user_id=user.id,
                action="upload_inspection_image",
                detail={
                    "asset_id": asset.id,
                    "image_id": image_id,
                    "notes": notes[:1000],
                },
            )
        )

        db.commit()

    except Exception:
        db.rollback()

        original_path.unlink(missing_ok=True)
        processed_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Could not save inspection image",
        )

    return {
        "message": "Image uploaded and preprocessed successfully",
        "image_id": image_id,
        "asset_id": asset.id,
        "asset_code": asset.code,
        "original_filename": Path(file.filename or "upload").name,
        "original_format": image_format,
        "original_dimensions": {
            "width": original_width,
            "height": original_height,
        },
        "processed_dimensions": {
            "width": image.size[0],
            "height": image.size[1],
        },
        "original_size_bytes": len(content),
        "processed_size_bytes": len(processed_content),
        "notes": notes[:1000],
        "status": "preprocessed",
    }
