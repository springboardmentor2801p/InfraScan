import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Form, status
from sqlalchemy.orm import Session
from app.config import UPLOAD_DIR, PROCESSED_DIR
from app.database import get_db
from app.models import (
    Inspection,
    InspectionImage,
    InfrastructureAsset,
    User,
    DefectFinding,
    DefectMeasurement,
    NotificationItem,
    AuditLog
)
from app.schemas import (
    InspectionIn,
    InspectionAssignIn,
    InspectionReviewIn,
    InspectionOut,
    InspectionImageOut
)
from app.auth import get_current_user, roles_allowed
from app.ai.preprocessing import ImagePreprocessingPipeline

router = APIRouter(prefix="/inspections", tags=["Inspections"])

@router.get("", response_model=List[InspectionOut])
def list_inspections(
    asset_id: Optional[int] = Query(None, description="Filter by asset ID"),
    status: Optional[str] = Query(None, description="Filter by inspection status"),
    db: Session = Depends(get_db)
):
    """Retrieves all inspection records with associated images and defect findings."""
    query = db.query(Inspection)
    if asset_id:
        query = query.filter(Inspection.asset_id == asset_id)
    if status and status != "ALL":
        query = query.filter(Inspection.status == status)
    return query.order_by(Inspection.id.desc()).all()

@router.get("/compare")
def compare_asset_inspections(
    asset_id: int = Query(..., description="Infrastructure asset ID"),
    baseline_id: int = Query(..., description="Earlier inspection ID"),
    target_id: int = Query(..., description="Later inspection ID"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Compares two historical inspections belonging to the same infrastructure asset
    using actual persisted images, calibration flags, and extracted crack geometry.
    """
    asset = db.get(InfrastructureAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")

    base_insp = db.get(Inspection, baseline_id)
    tgt_insp = db.get(Inspection, target_id)
    if not base_insp or not tgt_insp:
        raise HTTPException(status_code=404, detail="One or both inspection records not found")
    if base_insp.asset_id != asset_id or tgt_insp.asset_id != asset_id:
        raise HTTPException(
            status_code=400,
            detail="Both compared inspections must belong to the same infrastructure asset."
        )

    def _summarize(insp: Inspection):
        img = insp.images[0] if insp.images else None
        meas = img.measurements[0] if (img and img.measurements) else None
        is_cal = bool(meas.is_calibrated) if meas else False
        return {
            "id": insp.id,
            "date": insp.inspection_date,
            "status": insp.status,
            "severity": insp.overall_severity,
            "priority": insp.maintenance_priority,
            "inspector_name": insp.inspector_name,
            "notes": insp.notes,
            "image_url": img.image_url if img else None,
            "width": img.width if img else None,
            "height": img.height if img else None,
            "findings_count": len(img.findings) if img else 0,
            "has_measurements": meas is not None,
            "is_calibrated": is_cal,
            "calibration_scale_mm_per_px": meas.calibration_scale_mm_per_px if meas else None,
            "length_px": round(meas.crack_length_px, 2) if (meas and meas.crack_length_px is not None) else None,
            "length_mm": round(meas.crack_length_mm, 2) if (meas and meas.crack_length_mm is not None) else None,
            "max_width_px": round(meas.max_width_px, 2) if (meas and meas.max_width_px is not None) else None,
            "max_width_mm": round(meas.max_width_mm, 2) if (meas and meas.max_width_mm is not None) else None,
            "mean_width_px": round(meas.average_width_px, 2) if (meas and meas.average_width_px is not None) else None,
            "mean_width_mm": round(meas.average_width_mm, 2) if (meas and meas.average_width_mm is not None) else None,
            "area_px": round(meas.crack_area_px, 2) if (meas and meas.crack_area_px is not None) else None,
            "density_pct": round(meas.crack_density_pct, 3) if (meas and meas.crack_density_pct is not None) else None,
            "orientation_deg": round(meas.orientation_deg, 1) if (meas and meas.orientation_deg is not None) else None,
        }

    b_sum = _summarize(base_insp)
    t_sum = _summarize(tgt_insp)

    warnings = []
    if not b_sum["has_measurements"] or not t_sum["has_measurements"]:
        warnings.append("Quantitative geometry missing on one or both inspections; deltas reflect available records only.")

    both_calibrated = b_sum["is_calibrated"] and t_sum["is_calibrated"]
    unit = "mm" if both_calibrated else "px"
    if not both_calibrated:
        warnings.append("Physical calibration unavailable on one or both scans; displaying uncalibrated pixel (px) geometry.")
    elif b_sum["calibration_scale_mm_per_px"] != t_sum["calibration_scale_mm_per_px"]:
        warnings.append("Calibration scale differs between baseline and target captures; verify perspective consistency.")

    if b_sum["width"] and t_sum["width"] and (b_sum["width"] != t_sum["width"] or b_sum["height"] != t_sum["height"]):
        warnings.append(
            f"Camera resolution mismatch ({b_sum['width']}x{b_sum['height']} vs {t_sum['width']}x{t_sum['height']}); pixel comparison without matching calibration may be unreliable."
        )

    base_len = b_sum["length_mm"] if both_calibrated else b_sum["length_px"]
    tgt_len = t_sum["length_mm"] if both_calibrated else t_sum["length_px"]
    base_w = b_sum["max_width_mm"] if both_calibrated else b_sum["max_width_px"]
    tgt_w = t_sum["max_width_mm"] if both_calibrated else t_sum["max_width_px"]
    base_den = b_sum["density_pct"]
    tgt_den = t_sum["density_pct"]

    len_delta = round(tgt_len - base_len, 2) if (base_len is not None and tgt_len is not None) else None
    len_pct = round(((tgt_len - base_len) / base_len) * 100.0, 1) if (base_len and tgt_len is not None) else None
    w_delta = round(tgt_w - base_w, 2) if (base_w is not None and tgt_w is not None) else None
    w_pct = round(((tgt_w - base_w) / base_w) * 100.0, 1) if (base_w and tgt_w is not None) else None
    den_delta = round(tgt_den - base_den, 3) if (base_den is not None and tgt_den is not None) else None

    trend = "Insufficient Data"
    if len_delta is not None or w_delta is not None or den_delta is not None:
        if (len_pct is not None and len_pct > 5.0) or (w_pct is not None and w_pct > 5.0) or (den_delta is not None and den_delta > 0.2):
            trend = "Increased"
        elif (len_pct is not None and len_pct < -5.0) or (w_pct is not None and w_pct < -5.0) or (den_delta is not None and den_delta < -0.2):
            trend = "Decreased"
        else:
            trend = "Approximately Stable"

    return {
        "asset_id": asset.id,
        "asset_name": asset.name,
        "unit": unit,
        "both_calibrated": both_calibrated,
        "baseline": b_sum,
        "target": t_sum,
        "deltas": {
            "length_delta": len_delta,
            "length_pct": len_pct,
            "max_width_delta": w_delta,
            "max_width_pct": w_pct,
            "density_delta_pct": den_delta,
            "findings_delta": t_sum["findings_count"] - b_sum["findings_count"],
        },
        "trend": trend,
        "reliability_warnings": warnings,
        "is_reliable_comparison": len(warnings) == 0,
    }

@router.get("/{inspection_id}", response_model=InspectionOut)
def get_inspection(inspection_id: int, db: Session = Depends(get_db)):
    """Retrieves full details of a specific inspection record."""
    inspection = db.get(Inspection, inspection_id)
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection record not found")
    return inspection

@router.post("", response_model=InspectionOut, status_code=status.HTTP_201_CREATED)
def create_inspection(
    data: InspectionIn,
    user: User = Depends(roles_allowed("INSPECTOR", "CIVIL_ENGINEER", "ADMIN")),
    db: Session = Depends(get_db)
):
    """Creates a new inspection record."""
    asset = db.get(InfrastructureAsset, data.asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Target infrastructure asset not found")

    inspection = Inspection(
        asset_id=asset.id,
        asset_name=asset.name,
        inspector_id=user.id,
        inspector_name=user.full_name,
        inspection_date=data.inspection_date,
        status=data.status,
        notes=data.notes,
        weather_condition=data.weather_condition,
        overall_severity=data.overall_severity,
        maintenance_priority=data.maintenance_priority,
        engineer_review_status=data.engineer_review_status,
        engineer_review_notes=data.engineer_review_notes,
        gps_latitude=data.gps_latitude if data.gps_latitude is not None else asset.latitude,
        gps_longitude=data.gps_longitude if data.gps_longitude is not None else asset.longitude,
        due_date=data.due_date,
        assigned_by=data.assigned_by,
        is_demo_seed=data.is_demo_seed
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)

    # If initial images were included in the payload, persist them
    if data.images:
        for img_in in data.images:
            img_rec = InspectionImage(
                inspection_id=inspection.id,
                asset_id=asset.id,
                title=img_in.title,
                structural_component=img_in.structural_component or f"{asset.name} Structural Face",
                original_name=img_in.original_name,
                stored_name=img_in.stored_name,
                processed_name=img_in.processed_name,
                image_url=img_in.image_url,
                processed_url=img_in.processed_url,
                width=img_in.width,
                height=img_in.height,
                blur_variance=img_in.blur_variance,
                is_blurry=img_in.is_blurry,
                average_luminance=img_in.average_luminance,
                is_low_light=img_in.is_low_light,
                quality_status=img_in.quality_status,
                quality_summary=img_in.quality_summary,
                uploaded_by=user.id
            )
            db.add(img_rec)
            db.flush()

            for f_in in img_in.findings:
                finding = DefectFinding(
                    image_id=img_rec.id,
                    label=f_in.label,
                    defect_type=f_in.defect_type,
                    crack_type=f_in.crack_type,
                    surface_damage_type=f_in.surface_damage_type,
                    confidence=f_in.confidence,
                    bbox_x=f_in.bbox_x,
                    bbox_y=f_in.bbox_y,
                    bbox_width=f_in.bbox_width,
                    bbox_height=f_in.bbox_height,
                    is_demo_seed=f_in.is_demo_seed
                )
                db.add(finding)
                db.flush()

            for m_in in img_in.measurements:
                meas = DefectMeasurement(
                    image_id=img_rec.id,
                    crack_length_px=m_in.crack_length_px,
                    crack_length_mm=m_in.crack_length_mm,
                    average_width_px=m_in.average_width_px,
                    average_width_mm=m_in.average_width_mm,
                    max_width_px=m_in.max_width_px,
                    max_width_mm=m_in.max_width_mm,
                    crack_area_px=m_in.crack_area_px,
                    crack_density_pct=m_in.crack_density_pct,
                    orientation_deg=m_in.orientation_deg,
                    branching_count=m_in.branching_count,
                    is_calibrated=m_in.is_calibrated,
                    calibration_scale_mm_per_px=m_in.calibration_scale_mm_per_px,
                    uncertainty_estimate_pct=m_in.uncertainty_estimate_pct
                )
                db.add(meas)
        db.commit()
        db.refresh(inspection)

    # Automatically update asset lastInspectedDate and condition rating if critical
    asset.last_inspected_date = data.inspection_date
    if "Critical" in data.overall_severity:
        asset.current_condition = "Critical"
    elif "Severe" in data.overall_severity:
        asset.current_condition = "Poor"
    db.commit()

    # Generate system notification for critical/severe damage or high priority
    if any(k in (data.overall_severity or "") for k in ["Critical", "Severe"]) or any(k in (data.maintenance_priority or "") for k in ["Urgent", "High"]):
        alert_notif = NotificationItem(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
            title=f"Critical Structural Alert: {asset.name}",
            message=f"Condition '{data.overall_severity}' flagged on {asset.name} (#{asset.code}). Priority: {data.maintenance_priority}. Engineering inspection required.",
            type="critical" if "Critical" in (data.overall_severity or "") else "warning",
            read=False,
            link_tab="reports"
        )
        db.add(alert_notif)
        db.commit()

    return inspection

@router.post("/assign", response_model=InspectionOut, status_code=status.HTTP_201_CREATED)
def assign_inspection_task(
    data: InspectionAssignIn,
    user: User = Depends(roles_allowed("MANAGER", "CIVIL_ENGINEER", "ADMIN")),
    db: Session = Depends(get_db)
):
    """Assigns a scheduled field inspection task to a designated Infrastructure Inspector."""
    asset = db.get(InfrastructureAsset, data.asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Target infrastructure asset not found")

    assignee = db.get(User, data.inspector_id)
    if not assignee:
        raise HTTPException(status_code=404, detail="Assigned inspector user not found")

    from datetime import timezone
    inspection = Inspection(
        asset_id=asset.id,
        asset_name=asset.name,
        inspector_id=assignee.id,
        inspector_name=assignee.full_name,
        inspection_date=data.due_date,
        due_date=data.due_date,
        assigned_by=user.full_name,
        status="Pending",
        notes=data.notes or f"Scheduled field inspection assigned by {user.full_name}.",
        weather_condition="Field Acquisition Pending",
        overall_severity="No Visible Damage",
        maintenance_priority=data.priority,
        engineer_review_status="Pending Review",
        gps_latitude=asset.latitude,
        gps_longitude=asset.longitude,
        is_demo_seed=False
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)

    db.add(NotificationItem(
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
        title=f"Inspection Assigned: {asset.name}",
        message=f"Assigned to {assignee.full_name} by {user.full_name}. Target due date: {data.due_date}. Priority: {data.priority}.",
        type="info",
        read=False,
        link_tab="inspection"
    ))
    db.add(AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{user.id}",
        user_name=user.full_name,
        user_role=user.role,
        action="Inspection Task Assigned",
        entity_type="Inspection",
        entity_id=str(inspection.id),
        details=f"Assigned inspection for {asset.name} ({asset.code}) to {assignee.full_name} (Due: {data.due_date})."
    ))
    db.commit()
    return inspection

@router.put("/{inspection_id}/review", response_model=InspectionOut)
def review_inspection(
    inspection_id: int,
    data: InspectionReviewIn,
    user: User = Depends(roles_allowed("CIVIL_ENGINEER", "ADMIN")),
    db: Session = Depends(get_db)
):
    """Qualified Civil Engineering sign-off and severity review workflow."""
    inspection = db.get(Inspection, inspection_id)
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection record not found")

    inspection.engineer_review_status = data.engineer_review_status
    inspection.engineer_review_notes = data.engineer_review_notes
    inspection.reviewed_by = user.full_name
    from datetime import datetime, timezone
    inspection.reviewed_at = datetime.now(timezone.utc).isoformat()

    if data.overall_severity:
        inspection.overall_severity = data.overall_severity
    if data.maintenance_priority:
        inspection.maintenance_priority = data.maintenance_priority

    if data.engineer_review_status == "Approved":
        inspection.status = "Completed"
        approval_notif = NotificationItem(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
            title=f"PE Sign-off: {inspection.asset_name}",
            message=f"Inspection #{inspection.id} signed off by {user.full_name} ({user.license_number or 'Licensed PE'}). Status: Approved.",
            type="info",
            read=False,
            link_tab="reports"
        )
        db.add(approval_notif)

    db.commit()
    db.refresh(inspection)
    return inspection

@router.post("/{inspection_id}/images", response_model=InspectionImageOut, status_code=status.HTTP_201_CREATED)
async def upload_inspection_image(
    inspection_id: int,
    structural_component: Optional[str] = None,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Uploads, validates, preprocesses, and stores an inspection image using OpenCV."""
    inspection = db.get(Inspection, inspection_id)
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection record not found")

    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, and WEBP images are supported")

    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Maximum image file size is 15 MB")

    extension = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp"
    }.get(file.content_type, ".jpg")

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    stored_path = UPLOAD_DIR / stored_filename

    try:
        stored_path.write_bytes(content)

        # 1. PIL validation & duplicate check before writing
        dup_info = {"is_duplicate": False, "match_type": None, "matched_file": None, "hamming_distance": None}
        with Image.open(stored_path) as img_pil:
            img_pil.verify()

        # 2. EXIF-aware OpenCV read & analysis (original uploaded file remains unmodified)
        try:
            img_cv, _exif_fixed = ImagePreprocessingPipeline.correct_exif_orientation(content)
        except Exception:
            img_cv = cv2.imread(str(stored_path))
        if img_cv is None:
            raise ValueError("Corrupted or unreadable image stream")

        dup_info = ImagePreprocessingPipeline.check_duplicate_against_directory(
            img_cv, [UPLOAD_DIR], raw_bytes=content, exclude_names={stored_filename}
        )

        h, w = img_cv.shape[:2]

        # Grayscale Laplacian convolution for blur detection
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        avg_luminance = float(np.mean(gray))

        is_blurry = laplacian_var < 85.0
        is_low_light = avg_luminance < 45.0

        quality_status = "PASSED"
        notes = []
        if is_blurry:
            quality_status = "WARNING"
            notes.append("Motion blur / low edge sharpness detected.")
        if is_low_light:
            quality_status = "WARNING"
            notes.append("Low ambient surface illumination.")
        if not notes:
            notes.append("Optimal dimensional resolution and edge fidelity verified.")

        # OpenCV Preprocessing: Aspect-ratio resize (max 1024), CLAHE contrast & Gaussian denoising
        scale = min(1.0, 1024.0 / max(h, w))
        resized = cv2.resize(
            img_cv,
            (max(1, int(w * scale)), max(1, int(h * scale))),
            interpolation=cv2.INTER_AREA
        ) if scale < 1.0 else img_cv

        # CLAHE on L-channel in LAB color space
        lab = cv2.cvtColor(resized, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        cl = clahe.apply(l_ch)
        enhanced_bgr = cv2.cvtColor(cv2.merge((cl, a_ch, b_ch)), cv2.COLOR_LAB2BGR)
        denoised = cv2.GaussianBlur(enhanced_bgr, (3, 3), 0.8)

        processed_filename = f"processed_{Path(stored_filename).stem}.jpg"
        cv2.imwrite(str(PROCESSED_DIR / processed_filename), denoised)

    except (UnidentifiedImageError, OSError, ValueError, cv2.error) as err:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Invalid image file: {str(err)}")

    record = InspectionImage(
        inspection_id=inspection.id,
        asset_id=inspection.asset_id,
        title=Path(file.filename or "inspection_photo").stem.replace("_", " ").title(),
        structural_component=structural_component or f"{inspection.asset_name} Structural Component",
        original_name=Path(file.filename or "image.jpg").name,
        stored_name=stored_filename,
        processed_name=processed_filename,
        image_url=f"/uploads/{stored_filename}",
        processed_url=f"/uploads/processed/{processed_filename}",
        width=w,
        height=h,
        blur_variance=round(laplacian_var, 1),
        is_blurry=is_blurry,
        average_luminance=round(avg_luminance, 1),
        is_low_light=is_low_light,
        quality_status=quality_status,
        quality_summary=" ".join(notes),
        uploaded_by=user.id
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_standalone_image(
    file: UploadFile = File(...),
    asset_id: Optional[int] = Form(None),
    structural_component: Optional[str] = Form(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Uploads, validates, and preprocesses an image using OpenCV before saving an inspection record."""
    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, and WEBP images are supported")

    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Maximum image file size is 15 MB")

    extension = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp"
    }.get(file.content_type, ".jpg")

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    stored_path = UPLOAD_DIR / stored_filename

    try:
        stored_path.write_bytes(content)
        with Image.open(stored_path) as img_pil:
            img_pil.verify()

        try:
            img_cv, exif_corrected = ImagePreprocessingPipeline.correct_exif_orientation(content)
        except Exception:
            img_cv = cv2.imread(str(stored_path))
            exif_corrected = False
        if img_cv is None:
            raise ValueError("Corrupted or unreadable image stream")

        dup_info = ImagePreprocessingPipeline.check_duplicate_against_directory(
            img_cv, [UPLOAD_DIR], raw_bytes=content, exclude_names={stored_filename}
        )

        h, w = img_cv.shape[:2]
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        avg_luminance = float(np.mean(gray))

        is_blurry = laplacian_var < 85.0
        is_low_light = avg_luminance < 45.0

        quality_status = "PASSED"
        notes = []
        if is_blurry:
            quality_status = "WARNING"
            notes.append("Low edge sharpness / blur detected.")
        if is_low_light:
            quality_status = "WARNING"
            notes.append("Low ambient lighting.")
        if not notes:
            notes.append("Optimal resolution and focus verified.")

        # OpenCV Preprocessing: Aspect-ratio resize (max 1024), CLAHE contrast & Gaussian denoising
        scale = min(1.0, 1024.0 / max(h, w))
        resized = cv2.resize(
            img_cv,
            (max(1, int(w * scale)), max(1, int(h * scale))),
            interpolation=cv2.INTER_AREA
        ) if scale < 1.0 else img_cv

        lab = cv2.cvtColor(resized, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        cl = clahe.apply(l_ch)
        enhanced_bgr = cv2.cvtColor(cv2.merge((cl, a_ch, b_ch)), cv2.COLOR_LAB2BGR)
        denoised = cv2.GaussianBlur(enhanced_bgr, (3, 3), 0.8)

        processed_filename = f"processed_{Path(stored_filename).stem}.jpg"
        cv2.imwrite(str(PROCESSED_DIR / processed_filename), denoised)

    except (UnidentifiedImageError, OSError, ValueError, cv2.error) as err:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Invalid image file: {str(err)}")

    return {
        "title": Path(file.filename or "inspection_photo").stem.replace("_", " ").title(),
        "structural_component": structural_component or "Structural Face",
        "original_name": Path(file.filename or "image.jpg").name,
        "stored_name": stored_filename,
        "processed_name": processed_filename,
        "image_url": f"/uploads/{stored_filename}",
        "processed_url": f"/uploads/processed/{processed_filename}",
        "width": w,
        "height": h,
        "blur_variance": round(laplacian_var, 1),
        "is_blurry": is_blurry,
        "average_luminance": round(avg_luminance, 1),
        "is_low_light": is_low_light,
        "quality_status": quality_status,
        "quality_summary": " ".join(notes),
        "exif_orientation_corrected": exif_corrected,
        "is_duplicate": dup_info.get("is_duplicate", False),
        "duplicate_type": dup_info.get("match_type"),
        "duplicate_matched_file": dup_info.get("matched_file"),
        "duplicate_distance": dup_info.get("hamming_distance"),
        "duplicate_warning": (
            f"Possible duplicate upload matching '{dup_info['matched_file']}' ({dup_info['match_type']})."
            if dup_info.get("is_duplicate") else None
        )
    }

