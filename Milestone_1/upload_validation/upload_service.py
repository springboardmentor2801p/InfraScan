import os
import uuid
from pathlib import Path
from typing import Optional, Tuple
import cv2
import numpy as np
from PIL import Image, ImageOps
from shared.config.settings import settings

def correct_exif_orientation(image_path: Path) -> None:
    """Corrects camera/phone/drone EXIF orientation in-place if present."""
    try:
        with Image.open(image_path) as img:
            transposed = ImageOps.exif_transpose(img)
            if transposed:
                transposed.save(image_path)
    except Exception:
        pass

def process_and_save_upload(
    file_bytes: bytes,
    original_filename: str,
    crop_box: Optional[Tuple[int, int, int, int]] = None,  # (x, y, w, h)
    rotation_angle: int = 0
) -> Tuple[str, int, int]:
    """
    Saves uploaded image to disk with optional cropping and rotation.
    Returns: (saved_relative_path, width, height)
    """
    nparr = np.frombuffer(file_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    # Apply rotation if specified (90, 180, 270)
    if rotation_angle == 90:
        img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    elif rotation_angle == 180:
        img = cv2.rotate(img, cv2.ROTATE_180)
    elif rotation_angle == 270:
        img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)

    # Apply crop if specified
    if crop_box:
        x, y, w, h = crop_box
        ih, iw = img.shape[:2]
        x = max(0, min(x, iw - 1))
        y = max(0, min(y, ih - 1))
        w = max(10, min(w, iw - x))
        h = max(10, min(h, ih - y))
        img = img[y:y+h, x:x+w]

    # Unique filename
    ext = os.path.splitext(original_filename)[1] or ".jpg"
    unique_name = f"{uuid.uuid4().hex[:12]}_{original_filename.replace(' ', '_')}"
    save_path = settings.UPLOAD_DIR / unique_name

    cv2.imwrite(str(save_path), img)
    correct_exif_orientation(save_path)

    h, w = img.shape[:2]
    # Return path relative to base or uploads
    rel_path = f"uploads/{unique_name}"
    return rel_path, w, h
