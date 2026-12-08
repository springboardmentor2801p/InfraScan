"""
Milestone 1: Image Capture, Upload & Pre-Flight Validation Module
=================================================================
Implements PDF Section 5 Module 3:
- Ingestion routes for mobile camera, drone imagery, DSLR, and gallery uploads
- Quality pre-flight checks: Laplacian blur variance, low-light luminance,
  file size limits, and resolution checks
- Image transformations: EXIF orientation correction, arbitrary angle rotation,
  and bounding box cropping
"""

from Milestone_1.upload_validation.upload_routes import router as upload_router
from Milestone_1.upload_validation.upload_service import process_and_save_upload
from Milestone_1.upload_validation.validator import validate_image_file, assess_image_quality

__all__ = [
    "upload_router",
    "process_and_save_upload",
    "validate_image_file",
    "assess_image_quality",
]
