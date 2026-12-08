from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, status
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from pathlib import Path
from datetime import date
from typing import Optional
import shutil
import uuid
import json
import urllib.request
import urllib.error
import cv2

from database import get_db, SessionLocal
import models
from preprocessor import preprocess_infrastructure_image
from ai_orchestrator import ai_orchestrator
from crack_geometry import extract_crack_geometry
from damage_severity_engine import severity_engine
from xai_explainer import xai_engine
from historical_comparison import summarize_inspection, compare_two_inspections
from report_generator import generate_inspection_pdf, generate_fleet_summary_pdf
from notification_service import notification_engine
from video_processor import process_inspection_video
from db_optimizer import (
    ensure_database_indexes,
    get_optimized_gis_map,
    get_optimized_maintenance_priorities,
    get_optimized_asset_history,
    invalidate_analytics_cache
)
from auth_utils import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    require_roles
)

app = FastAPI(
    title="InfraScan AI Platform API",
    description="ONNX-Accelerated & Query-Optimized Civil Infrastructure Intelligence API",
    version="4.3.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "https://infrascan.pages.dev"], allow_origin_regex=r"https://.*\.infrascan\.pages\.dev",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
RAW_DIR = UPLOAD_DIR / "raw"
PROCESSED_DIR = UPLOAD_DIR / "processed"
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.on_event("startup")
def on_startup_optimize_db():
    from init_docker_db import initialize_schema, seed_initial_records
    initialize_schema()
    seed_initial_records()

# -----------------------------------------------------------------------------
# PYDANTIC SCHEMAS
# -----------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    email: str
    password: str
    username: str
    full_name: Optional[str] = None
    role: str
    country: Optional[str] = "India"
    department: Optional[str] = "Civil Infrastructure Assessment"


class LoginRequest(BaseModel):
    login_identifier: str
    password: str


class GoogleAuthRequest(BaseModel):
    access_token: str
    role: Optional[str] = "Civil_Engineer"


class AssetCreate(BaseModel):
    asset_code: str
    name: str
    asset_type: str
    latitude: float
    longitude: float
    address_text: str


class InspectionStatusUpdate(BaseModel):
    status: str
    engineer_notes: Optional[str] = None


class BroadcastAlertRequest(BaseModel):
    title: str
    message: str
    severity: Optional[str] = "Severe"
    asset_id: Optional[str] = None


ROLE_MAPPING = {
    "Administrator": "Administrator",
    "Infrastructure Manager": "Infrastructure_Manager",
    "Field Inspector": "Infrastructure_Inspector",
    "Civil Engineer": "Civil_Engineer",
    "Infrastructure_Inspector": "Infrastructure_Inspector",
    "Infrastructure_Manager": "Infrastructure_Manager",
    "Civil_Engineer": "Civil_Engineer"
}


# -----------------------------------------------------------------------------
# 1. HEALTH, AI MODEL STATUS & ONNX QUANTIZATION ENDPOINTS
# -----------------------------------------------------------------------------
@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    user_count = db.query(models.User).count()
    asset_count = db.query(models.InfrastructureAsset).count()
    image_count = db.query(models.InspectionImage).count()
    detection_count = db.query(models.DefectDetection).count() if hasattr(models, "DefectDetection") else 0
    notif_summary = notification_engine.list_alerts()
    models_status = ai_orchestrator.get_models_status()
    return {
        "status": "healthy",
        "database": "connected",
        "registered_users": user_count,
        "assets_monitored": asset_count,
        "images_stored": image_count,
        "defects_localized": detection_count,
        "unread_alerts": notif_summary["unread_count"],
        "ai_models_active": len(models_status["models"]),
        "compute_device": models_status["compute_device"]
    }


@app.get("/api/ai/models-status")
def get_ai_models_status():
    return ai_orchestrator.get_models_status()


@app.post("/api/ai/optimize-models")
def trigger_onnx_quantization():
    """Exports and INT8-quantizes Attention U-Net & YOLOv8n and returns latency speedup metrics."""
    try:
        from export_onnx_models import export_and_quantize_attention_unet, export_yolo_to_onnx
        unet_res = export_and_quantize_attention_unet()
        yolo_res = export_yolo_to_onnx()
        return {
            "status": "optimized",
            "attention_unet": unet_res,
            "yolo_detector": yolo_res
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ONNX optimization error: {str(e)}")


# -----------------------------------------------------------------------------
# 2. AUTHENTICATION & GOOGLE SSO
# -----------------------------------------------------------------------------
@app.post("/api/auth/register", status_code=201)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing_email = db.query(models.User).filter(models.User.email == payload.email).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="An account with this email address already exists.")

    display_name = payload.full_name or payload.username
    dept = f"{payload.department} ({payload.country})" if payload.country else payload.department
    canonical_role = ROLE_MAPPING.get(payload.role, "Civil_Engineer")

    new_user = models.User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=display_name,
        role=canonical_role,
        department=dept,
        is_active=True,
        is_approved=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token(data={"sub": str(new_user.user_id), "role": str(new_user.role)})
    return {
        "message": "User registered and verified immediately.",
        "access_token": token,
        "token_type": "bearer",
        "user_id": str(new_user.user_id),
        "email": new_user.email,
        "full_name": new_user.full_name,
        "role": str(new_user.role),
        "department": new_user.department
    }


@app.post("/api/auth/login")
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    user = (
        db.query(models.User)
        .filter(
            (models.User.email == credentials.login_identifier) |
            (models.User.full_name == credentials.login_identifier)
        )
        .first()
    )
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_approved:
        user.is_approved = True
        db.commit()

    token = create_access_token(data={"sub": str(user.user_id), "role": str(user.role)})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": str(user.user_id),
        "email": user.email,
        "full_name": user.full_name,
        "role": str(user.role),
        "department": user.department or "General Operations"
    }


@app.post("/api/auth/google")
def google_auth(payload: GoogleAuthRequest, db: Session = Depends(get_db)):
    google_url = "https://www.googleapis.com/oauth2/v3/userinfo"
    req = urllib.request.Request(
        google_url,
        headers={"Authorization": f"Bearer {payload.access_token}"}
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            google_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired Google token ({e.code})."
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unable to connect to Google Auth services: {str(e)}"
        )

    email = google_data.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Google account did not return a valid email address.")

    user = db.query(models.User).filter(models.User.email == email).first()

    if not user:
        canonical_role = ROLE_MAPPING.get(payload.role, "Civil_Engineer")
        display_name = google_data.get("name") or email.split("@")[0]

        user = models.User(
            email=email,
            password_hash=hash_password(str(uuid.uuid4())),
            full_name=display_name,
            role=canonical_role,
            department="Civil Infrastructure Assessment (Google SSO)",
            is_active=True,
            is_approved=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        if not user.is_approved:
            user.is_approved = True
            db.commit()

    token = create_access_token(data={"sub": str(user.user_id), "role": str(user.role)})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": str(user.user_id),
        "email": user.email,
        "full_name": user.full_name,
        "role": str(user.role),
        "department": user.department or "General Operations"
    }


@app.get("/api/auth/me")
def get_current_user_profile(current_user: models.User = Depends(get_current_user)):
    return {
        "user_id": str(current_user.user_id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": str(current_user.role),
        "department": current_user.department
    }


# -----------------------------------------------------------------------------
# 3. ASSET MANAGEMENT & O(1) BULK-INDEXED GEOSPATIAL MAP
# -----------------------------------------------------------------------------
@app.get("/api/assets")
def get_all_assets(db: Session = Depends(get_db)):
    assets = db.query(models.InfrastructureAsset).all()
    return [
        {
            "asset_id": str(a.asset_id),
            "asset_code": a.asset_code,
            "name": a.name,
            "asset_type": str(a.asset_type),
            "latitude": a.latitude,
            "longitude": a.longitude,
            "address_text": a.address_text
        }
        for a in assets
    ]


@app.post("/api/assets", status_code=201)
def create_asset(
    asset: AssetCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles(["Infrastructure_Manager", "Administrator"]))
):
    existing = db.query(models.InfrastructureAsset).filter(
        models.InfrastructureAsset.asset_code == asset.asset_code
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Asset code already exists")

    new_asset = models.InfrastructureAsset(
        asset_code=asset.asset_code,
        name=asset.name,
        asset_type=asset.asset_type,
        latitude=asset.latitude,
        longitude=asset.longitude,
        address_text=asset.address_text
    )
    db.add(new_asset)
    db.commit()
    db.refresh(new_asset)
    invalidate_analytics_cache()

    notification_engine.create_alert(
        title=f"New Asset Registered: {new_asset.name}",
        message=f"Asset {new_asset.asset_code} ({new_asset.asset_type}) registered in PostGIS spatial registry.",
        severity="Info",
        category="Broadcast",
        asset_id=str(new_asset.asset_id),
        asset_name=new_asset.name,
        asset_code=new_asset.asset_code,
        triggered_by=current_user.full_name
    )

    return {"message": "Asset registered successfully", "asset_id": str(new_asset.asset_id)}


@app.get("/api/gis/infrastructure-map")
def get_gis_infrastructure_map(db: Session = Depends(get_db)):
    return get_optimized_gis_map(db)


# -----------------------------------------------------------------------------
# 4. BATCH-INDEXED HISTORICAL TIMELINE & DELTA COMPARISONS
# -----------------------------------------------------------------------------
@app.get("/api/assets/{asset_id}/inspections-history")
def get_asset_inspections_history(asset_id: str, db: Session = Depends(get_db)):
    timeline = get_optimized_asset_history(db, asset_id)
    return {
        "asset_id": asset_id,
        "total_inspections": len(timeline),
        "timeline": timeline
    }


@app.get("/api/inspections/compare/{baseline_id}/{followup_id}")
def compare_inspections_endpoint(
    baseline_id: str,
    followup_id: str,
    db: Session = Depends(get_db)
):
    base_insp = db.query(models.Inspection).filter(models.Inspection.inspection_id == baseline_id).first()
    foll_insp = db.query(models.Inspection).filter(models.Inspection.inspection_id == followup_id).first()

    if not base_insp or not foll_insp:
        raise HTTPException(status_code=404, detail="One or both inspection sessions not found")

    base_summary = summarize_inspection(db, base_insp)
    foll_summary = summarize_inspection(db, foll_insp)

    return compare_two_inspections(base_summary, foll_summary)


# -----------------------------------------------------------------------------
# 5. O(1) BULK-INDEXED MAINTENANCE PRIORITIZATION & FLEET ANALYTICS
# -----------------------------------------------------------------------------
@app.get("/api/analytics/maintenance-priorities")
def get_maintenance_priorities(db: Session = Depends(get_db)):
    return get_optimized_maintenance_priorities(db)


# -----------------------------------------------------------------------------
# 6. UNIFIED ONNX-ACCELERATED AI IMAGE & VIDEO INSPECTION PIPELINES
# -----------------------------------------------------------------------------
@app.post("/api/inspections/{asset_id}/upload-image", status_code=201)
async def upload_and_analyze_image(
    asset_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles(["Infrastructure_Inspector", "Civil_Engineer", "Administrator", "Infrastructure_Manager"]))
):
    asset = db.query(models.InfrastructureAsset).filter(
        models.InfrastructureAsset.asset_id == asset_id
    ).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")

    inspection = models.Inspection(
        asset_id=asset.asset_id,
        inspector_id=current_user.user_id,
        scheduled_date=date.today(),
        status="In_Progress",
        notes=f"Automated AI Capture analyzed by {current_user.full_name} ({current_user.role})"
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)

    file_ext = Path(file.filename).suffix or ".jpg"
    base_uuid = str(uuid.uuid4())
    temp_raw_path = RAW_DIR / f"{base_uuid}{file_ext}"

    with open(temp_raw_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    loaded_img = cv2.imread(str(temp_raw_path), cv2.IMREAD_UNCHANGED)
    if loaded_img is None:
        temp_raw_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Unsupported or corrupted image file.")

    if loaded_img.ndim == 2:
        loaded_img = cv2.cvtColor(loaded_img, cv2.COLOR_GRAY2BGR)
    elif loaded_img.shape[2] == 4:
        loaded_img = cv2.cvtColor(loaded_img, cv2.COLOR_BGRA2BGR)

    h_orig, w_orig = loaded_img.shape[:2]
    max_dim = 1280
    if max(h_orig, w_orig) > max_dim:
        scale = max_dim / float(max(h_orig, w_orig))
        loaded_img = cv2.resize(
            loaded_img,
            (int(w_orig * scale), int(h_orig * scale)),
            interpolation=cv2.INTER_AREA
        )

    unique_filename = f"{base_uuid}.jpg"
    raw_path = RAW_DIR / unique_filename
    processed_path = PROCESSED_DIR / unique_filename
    cv2.imwrite(str(raw_path), loaded_img, [cv2.IMWRITE_JPEG_QUALITY, 95])

    if temp_raw_path != raw_path:
        temp_raw_path.unlink(missing_ok=True)

    try:
        metrics = preprocess_infrastructure_image(str(raw_path), str(processed_path))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Image preprocessing error: {str(e)}")

    image_record = models.InspectionImage(
        inspection_id=inspection.inspection_id,
        image_path=str(raw_path),
        filename=unique_filename,
        image_width=metrics["width"],
        image_height=metrics["height"]
    )
    db.add(image_record)
    db.commit()
    db.refresh(image_record)

    mask_filename = f"mask_{base_uuid}.png"
    overlay_filename = f"overlay_{base_uuid}.jpg"
    gradcam_filename = f"gradcam_{base_uuid}.jpg"

    try:
        pipeline_out = ai_orchestrator.run_full_frame_pipeline(
            raw_path=str(raw_path),
            processed_path=str(processed_path),
            mask_path=str(PROCESSED_DIR / mask_filename),
            overlay_path=str(PROCESSED_DIR / overlay_filename),
            asset_type=str(asset.asset_type),
            gradcam_path=str(PROCESSED_DIR / gradcam_filename)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Inference Pipeline Error: {str(e)}")

    detections = pipeline_out["detections"]
    geometry = pipeline_out["geometry"]
    condition_assessment = pipeline_out["condition_assessment"]
    seg_info = pipeline_out["segmentation"]

    if detections:
        db.bulk_save_objects([
            models.DefectDetection(
                image_id=image_record.image_id,
                defect_type=d["defect_type"],
                confidence_score=d["confidence_score"],
                bbox_xmin=d["bbox_xmin"],
                bbox_ymin=d["bbox_ymin"],
                bbox_xmax=d["bbox_xmax"],
                bbox_ymax=d["bbox_ymax"],
                severity=d["severity"],
                severity_score=d["severity_score"]
            )
            for d in detections
        ])
    db.commit()
    invalidate_analytics_cache()

    triggered_alerts = notification_engine.evaluate_and_trigger_inspection_alerts(
        asset_id=str(asset.asset_id),
        asset_name=asset.name,
        asset_code=asset.asset_code,
        inspection_id=str(inspection.inspection_id),
        condition_assessment=condition_assessment,
        detections=detections,
        geometry=geometry,
        inspector_name=current_user.full_name
    )

    return {
        "message": "AI analysis complete",
        "image_id": str(image_record.image_id),
        "inspection_id": str(inspection.inspection_id),
        "asset_id": str(asset.asset_id),
        "asset_name": asset.name,
        "asset_type": str(asset.asset_type),
        "uploaded_by": current_user.full_name,
        "uploader_role": str(current_user.role),
        "dimensions": {
            "width": metrics["width"],
            "height": metrics["height"]
        },
        "image_quality": {
            "status": metrics.get("quality_status"),
            "blur_score": metrics.get("blur_score"),
            "mean_brightness": metrics.get("mean_brightness"),
            "contrast_std": metrics.get("contrast_std")
        },
        "ai_screening": pipeline_out["screening"],
        "detections_count": len(detections),
        "detections": detections,
        "segmentation": {
            "crack_pixels": seg_info["crack_pixels"],
            "crack_pixel_ratio": seg_info["crack_pixel_ratio"],
            "inference_backend": seg_info.get("inference_backend")
        },
        "crack_geometry": geometry,
        "condition_assessment": condition_assessment,
        "pipeline_telemetry": pipeline_out["pipeline_telemetry"],
        "triggered_alerts": triggered_alerts,
        "xai_telemetry": pipeline_out["xai_telemetry"],
        "urls": {
            "raw_image": f"/uploads/raw/{unique_filename}",
            "processed_image": f"/uploads/processed/{unique_filename}",
            "overlay_image": f"/uploads/processed/{overlay_filename}",
            "mask_image": f"/uploads/processed/{mask_filename}",
            "gradcam_image": f"/uploads/processed/{gradcam_filename}"
        }
    }


@app.post("/api/inspections/{asset_id}/upload-video", status_code=201)
async def upload_and_analyze_video(
    asset_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles(["Infrastructure_Inspector", "Civil_Engineer", "Administrator", "Infrastructure_Manager"]))
):
    asset = db.query(models.InfrastructureAsset).filter(
        models.InfrastructureAsset.asset_id == asset_id
    ).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")

    inspection = models.Inspection(
        asset_id=asset.asset_id,
        inspector_id=current_user.user_id,
        scheduled_date=date.today(),
        status="In_Progress",
        notes=f"Drone/Dashcam Video Survey analyzed by {current_user.full_name} ({current_user.role})"
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)

    video_ext = Path(file.filename).suffix or ".mp4"
    video_uuid = str(uuid.uuid4())
    video_disk_path = RAW_DIR / f"survey_{video_uuid}{video_ext}"

    with open(video_disk_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        video_output = process_inspection_video(
            video_path=str(video_disk_path),
            raw_dir=RAW_DIR,
            processed_dir=PROCESSED_DIR,
            asset_type=str(asset.asset_type),
            orchestrator=ai_orchestrator,
            sample_interval_sec=1.0,
            max_keyframes=12
        )
    except Exception as e:
        video_disk_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Video processing error: {str(e)}")

    worst = video_output["worst_keyframe"]
    worst_filename = Path(worst["urls"]["processed_image"]).name

    image_record = models.InspectionImage(
        inspection_id=inspection.inspection_id,
        image_path=str(RAW_DIR / Path(worst["urls"]["raw_image"]).name),
        filename=worst_filename,
        image_width=worst["dimensions"]["width"],
        image_height=worst["dimensions"]["height"]
    )
    db.add(image_record)
    db.commit()
    db.refresh(image_record)

    stem = worst_filename.rsplit(".", 1)[0]
    gradcam_filename = f"gradcam_{stem}.jpg"
    gradcam_disk_path = PROCESSED_DIR / gradcam_filename
    try:
        xai_info = xai_engine.generate_heatmap(
            image_path=str(PROCESSED_DIR / worst_filename),
            output_path=str(gradcam_disk_path),
            target_class=1
        )
    except Exception as e:
        xai_info = {"error": str(e)}

    if video_output["all_detections"]:
        db.bulk_save_objects([
            models.DefectDetection(
                image_id=image_record.image_id,
                defect_type=d["defect_type"],
                confidence_score=d["confidence_score"],
                bbox_xmin=d["bbox_xmin"],
                bbox_ymin=d["bbox_ymin"],
                bbox_xmax=d["bbox_xmax"],
                bbox_ymax=d["bbox_ymax"],
                severity=d["severity"],
                severity_score=d["severity_score"]
            )
            for d in video_output["all_detections"]
        ])
    db.commit()
    invalidate_analytics_cache()

    worst["urls"]["gradcam_image"] = f"/uploads/processed/{gradcam_filename}"

    triggered_alerts = notification_engine.evaluate_and_trigger_inspection_alerts(
        asset_id=str(asset.asset_id),
        asset_name=asset.name,
        asset_code=asset.asset_code,
        inspection_id=str(inspection.inspection_id),
        condition_assessment=worst["condition_assessment"],
        detections=worst["detections"],
        geometry=worst["crack_geometry"],
        inspector_name=current_user.full_name
    )

    return {
        "message": "Video survey triage complete",
        "is_video_survey": True,
        "video_telemetry": video_output["video_telemetry"],
        "keyframes": video_output["keyframes"],
        "image_id": str(image_record.image_id),
        "inspection_id": str(inspection.inspection_id),
        "asset_id": str(asset.asset_id),
        "asset_name": asset.name,
        "asset_type": str(asset.asset_type),
        "uploaded_by": current_user.full_name,
        "uploader_role": str(current_user.role),
        "dimensions": worst["dimensions"],
        "image_quality": {
            "status": "Video Keyframe Verified",
            "blur_score": worst["blur_score"]
        },
        "detections_count": worst["detections_count"],
        "detections": worst["detections"],
        "segmentation": worst["segmentation"],
        "crack_geometry": worst["crack_geometry"],
        "condition_assessment": worst["condition_assessment"],
        "pipeline_telemetry": worst.get("pipeline_telemetry"),
        "triggered_alerts": triggered_alerts,
        "xai_telemetry": xai_info,
        "urls": worst["urls"]
    }


# -----------------------------------------------------------------------------
# 7. AUDIT SIGN-OFF PERSISTENCE & AUTOMATED PDF REPORTS
# -----------------------------------------------------------------------------
@app.patch("/api/inspections/{inspection_id}/status")
def update_inspection_audit_status(
    inspection_id: str,
    payload: InspectionStatusUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles(["Infrastructure_Inspector", "Civil_Engineer", "Administrator", "Infrastructure_Manager"]))
):
    inspection = db.query(models.Inspection).filter(
        models.Inspection.inspection_id == inspection_id
    ).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection session not found")

    asset = db.query(models.InfrastructureAsset).filter(
        models.InfrastructureAsset.asset_id == inspection.asset_id
    ).first()

    inspection.status = payload.status
    stamp_note = f"[{payload.status.replace('_', ' ')} by {current_user.full_name} ({current_user.role}) on {date.today()}]"
    if payload.engineer_notes:
        stamp_note += f" Note: {payload.engineer_notes}"
    inspection.notes = f"{inspection.notes or ''} | {stamp_note}".strip(" |")

    db.commit()
    db.refresh(inspection)
    invalidate_analytics_cache()

    is_work_order = "Maintenance" in payload.status or "Work" in payload.status
    notification_engine.create_alert(
        title=f"{'Work Order Scheduled' if is_work_order else 'Assessment Verified'}: {asset.name if asset else 'Asset'}",
        message=f"Audit {str(inspection.inspection_id)[:8]} marked as {payload.status.replace('_', ' ')} by {current_user.full_name}.",
        severity="Moderate" if is_work_order else "Success",
        category="Work_Order" if is_work_order else "Audit_SignOff",
        asset_id=str(asset.asset_id) if asset else None,
        asset_name=asset.name if asset else None,
        asset_code=asset.asset_code if asset else None,
        inspection_id=str(inspection.inspection_id),
        triggered_by=current_user.full_name
    )

    return {
        "message": "Inspection audit status persisted",
        "inspection_id": str(inspection.inspection_id),
        "status": inspection.status,
        "notes": inspection.notes
    }


@app.get("/api/inspections/{inspection_id}/export-report")
def export_inspection_pdf_report(inspection_id: str, db: Session = Depends(get_db)):
    inspection = db.query(models.Inspection).filter(
        models.Inspection.inspection_id == inspection_id
    ).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection session not found")

    asset = db.query(models.InfrastructureAsset).filter(
        models.InfrastructureAsset.asset_id == inspection.asset_id
    ).first()

    inspector = db.query(models.User).filter(
        models.User.user_id == inspection.inspector_id
    ).first()

    image_rec = (
        db.query(models.InspectionImage)
        .filter(models.InspectionImage.inspection_id == inspection.inspection_id)
        .order_by(models.InspectionImage.image_id.desc())
        .first()
    )

    defects = []
    processed_disk = None
    overlay_disk = None
    gradcam_disk = None
    geometry = {}

    if image_rec:
        stem = image_rec.filename.rsplit(".", 1)[0]
        processed_disk = PROCESSED_DIR / image_rec.filename
        overlay_disk = PROCESSED_DIR / f"overlay_{stem}.jpg"
        gradcam_disk = PROCESSED_DIR / f"gradcam_{stem}.jpg"
        mask_disk = PROCESSED_DIR / f"mask_{stem}.png"

        if mask_disk.exists():
            geometry = extract_crack_geometry(
                str(mask_disk),
                mm_per_pixel=0.5,
                raw_image_path=image_rec.image_path,
                asset_type=str(asset.asset_type) if asset else "Road",
            )

        db_defects = (
            db.query(models.DefectDetection)
            .filter(models.DefectDetection.image_id == image_rec.image_id)
            .all()
        )
        for d in db_defects:
            defects.append({
                "defect_type": d.defect_type,
                "confidence_score": d.confidence_score,
                "bbox_xmin": d.bbox_xmin,
                "bbox_ymin": d.bbox_ymin,
                "bbox_xmax": d.bbox_xmax,
                "bbox_ymax": d.bbox_ymax,
                "severity": d.severity,
                "severity_score": d.severity_score
            })

    condition_eval = severity_engine.evaluate_inspection(
        asset_type=str(asset.asset_type) if asset else "Road",
        detections=defects,
        screening={"is_defective": len(defects) > 0, "confidence": 0.9},
        geometry=geometry,
        calibration_mm_per_px=0.5
    )

    reports_dir = UPLOAD_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    pdf_filename = f"InfraScan_Audit_{str(inspection.inspection_id)[:8]}.pdf"
    pdf_output_path = reports_dir / pdf_filename

    report_payload = {
        "inspection_id": str(inspection.inspection_id),
        "inspection_date": str(inspection.scheduled_date),
        "audit_status": str(inspection.status or "Awaiting Review"),
        "engineer_notes": inspection.notes,
        "asset_name": asset.name if asset else "Unknown Asset",
        "asset_code": asset.asset_code if asset else "N/A",
        "asset_type": str(asset.asset_type) if asset else "Infrastructure",
        "address": asset.address_text if asset else "WGS84 Geo-Referenced",
        "inspector_name": inspector.full_name if inspector else "Lead Civil Engineer",
        "condition_score": condition_eval.get("condition_index", 100.0),
        "structural_rating": condition_eval.get("structural_rating", "Good"),
        "recommended_action": condition_eval.get("recommended_action", "Routine Monitoring"),
        "crack_geometry": geometry,
        "detections": defects,
        "processed_image_disk": str(processed_disk) if processed_disk else None,
        "overlay_image_disk": str(overlay_disk) if overlay_disk else None,
        "gradcam_image_disk": str(gradcam_disk) if gradcam_disk else None,
    }

    generate_inspection_pdf(report_payload, str(pdf_output_path))

    return FileResponse(
        path=str(pdf_output_path),
        media_type="application/pdf",
        filename=pdf_filename
    )


@app.get("/api/analytics/export-fleet-report")
def export_fleet_maintenance_pdf_report(db: Session = Depends(get_db)):
    analytics_data = get_optimized_maintenance_priorities(db)
    reports_dir = UPLOAD_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    pdf_filename = f"InfraScan_Fleet_Report_{date.today().isoformat()}.pdf"
    pdf_output_path = reports_dir / pdf_filename

    generate_fleet_summary_pdf(analytics_data, str(pdf_output_path))

    return FileResponse(
        path=str(pdf_output_path),
        media_type="application/pdf",
        filename=pdf_filename
    )


# -----------------------------------------------------------------------------
# 8. REAL-TIME NOTIFICATIONS & STRUCTURAL ALERTS API
# -----------------------------------------------------------------------------
@app.get("/api/notifications")
def get_notifications(unread_only: bool = False, severity: Optional[str] = None):
    return notification_engine.list_alerts(unread_only=unread_only, severity=severity)


@app.post("/api/notifications/acknowledge/{alert_id}")
def acknowledge_single_notification(
    alert_id: str,
    current_user: models.User = Depends(get_current_user)
):
    updated = notification_engine.acknowledge_alert(alert_id, current_user.full_name)
    if not updated:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"message": "Alert acknowledged", "alert": updated}


@app.post("/api/notifications/acknowledge-all")
def acknowledge_all_notifications(current_user: models.User = Depends(get_current_user)):
    count = notification_engine.acknowledge_all(current_user.full_name)
    return {"message": f"Acknowledged {count} alert(s)", "acknowledged_count": count}


@app.post("/api/notifications/broadcast", status_code=201)
def create_broadcast_alert(
    payload: BroadcastAlertRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles(["Infrastructure_Manager", "Administrator", "Civil_Engineer"]))
):
    asset_name = None
    asset_code = None
    if payload.asset_id:
        asset = db.query(models.InfrastructureAsset).filter(
            models.InfrastructureAsset.asset_id == payload.asset_id
        ).first()
        if asset:
            asset_name = asset.name
            asset_code = asset.asset_code

    alert = notification_engine.create_alert(
        title=payload.title,
        message=payload.message,
        severity=payload.severity or "Severe",
        category="Broadcast",
        asset_id=payload.asset_id,
        asset_name=asset_name,
        asset_code=asset_code,
        triggered_by=current_user.full_name
    )
    return {"message": "Safety alert broadcasted", "alert": alert}

# Ensure ephemeral Hugging Face container upload folders always exist
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

@app.get("/")
def root_status():
    return {"service": "InfraScan AI Structural Inspection Engine", "status": "running", "health": "/health"}
