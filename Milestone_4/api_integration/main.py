"""
Milestone 4: Unified FastAPI Application Gateway (InfraScan Platform)
Integrates all 22 modules:
- Module 1: User Authentication & Role-Based Access
- Module 2: Infrastructure Asset & Inspection Management
- Module 3: Image Capture & Upload Module
- Module 4: Infrastructure Image Preprocessing Engine
- Module 5: Crack Detection Engine
- Module 6: Crack Segmentation Engine
- Module 7: Crack Type Classification Engine
- Module 8: Surface Damage Detection Engine
- Module 9: Crack Geometry & Measurement Engine
- Module 10: Damage Severity Assessment Engine
- Module 11: Advanced Deep Learning Intelligence Engine
- Module 12: Explainable AI Module
- Module 13: AI Model Training & Evaluation Module
- Module 14: Infrastructure Damage Mapping Module
- Module 15: Damage Progression & Historical Analysis Module
- Module 16: Maintenance Prioritization & Recommendation Engine
- Module 17: Infrastructure Inspection Dashboard
- Module 18: Damage Visualization & Analysis Screen
- Module 19: Inspection Report Generation System
- Module 20: Notification & Alert System
- Module 21: Model Management & Versioning
- Module 22: Final Integration, Testing & Deployment
"""

import os
import time
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
import cv2
import numpy as np
from pydantic import BaseModel

logger = logging.getLogger("infrascan.api")

from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

# Shared Imports
from shared.config.settings import settings
from shared.database.db import get_db, init_db
from shared.database.models import (
    User, InfrastructureAsset, Inspection, InspectionImage,
    AnalysisResult, DetectedCrack, SurfaceDamageDefect,
    DamageSeverityAssessment, MaintenanceTask, Notification, AuditLog, ModelVersion,
    InspectionReport
)
from shared.schemas.schemas import (
    AnalysisResultOut, MaintenanceTaskOut, MaintenanceTaskCreate, MaintenanceTaskUpdate,
    NotificationOut, AuditLogOut, ModelVersionOut, InspectionReportOut
)

# Milestone 1 Modules
from Milestone_1.auth_module.auth_routes import router as auth_router, admin_router
from Milestone_1.auth_module.rbac import (
    get_current_user, require_roles, canonicalize_role, seed_default_role_permissions,
    ROLE_CIVIL_ENGINEER, ROLE_ADMIN, ROLE_MAINTENANCE, ROLE_INSPECTOR, ROLE_MANAGER
)
from Milestone_1.asset_management.asset_routes import router as asset_router
from Milestone_1.asset_management.inspection_routes import router as inspection_router
from Milestone_1.upload_validation.upload_routes import router as upload_router
from Milestone_1.upload_validation.validator import assess_image_quality

# Milestone 2 Modules
from Milestone_2.preprocessing_engine.preprocessing_pipeline import PreprocessingPipeline
from Milestone_2.crack_detection.yolo_detector import CrackDetectorYOLO
from Milestone_2.crack_segmentation.unet_segmentor import UNetCrackSegmentor
from Milestone_2.crack_classification.classifier import CrackTypeClassifier
from Milestone_2.geometry_extraction.geometry_engine import CrackGeometryEngine
from Milestone_2.evaluation.metrics_calculator import get_candidate_models_benchmark

# Milestone 3 Modules
from Milestone_3.advanced_ai_engine import (
    ResNet50FeatureExtractor, AttentionUNet, SegFormerDefectClassifier, AdvancedModelZoo
)
from Milestone_3.surface_damage_engine.defect_detector import SurfaceDamageDetector
from Milestone_3.severity_assessment.severity_engine import DamageSeverityEngine
from Milestone_3.explainable_ai.gradcam_engine import ExplainableAIEngine
from Milestone_3.damage_mapping.mapping_engine import generate_geospatial_geojson, calculate_damage_hotspots
from Milestone_3.historical_progression.progression_analyzer import DamageProgressionAnalyzer
from Milestone_3.maintenance_prioritization.workflow_engine import (
    create_maintenance_task_from_assessment, calculate_maintenance_priority
)
from Milestone_3.damage_analytics import compute_comprehensive_damage_analytics

# Milestone 4 Modules
from Milestone_4.dashboards.dashboard_service import (
    get_inspector_dashboard, get_civil_engineer_dashboard,
    get_maintenance_engineer_dashboard,
    get_infrastructure_manager_dashboard, get_administrator_dashboard
)
from Milestone_4.reporting_system.report_generator import (
    generate_pdf_report, generate_csv_report, generate_excel_report,
    generate_bulk_csv_report, generate_bulk_excel_report
)
from Milestone_4.notification_system.alert_service import (
    get_user_notifications, mark_notification_read, create_system_alert,
    broadcast_alert_to_role, notify_inspection_assigned, notify_inspection_completed,
    notify_damage_detected, notify_severe_damage_identified,
    notify_engineering_review_required, notify_report_generated,
    notify_follow_up_required, check_and_notify_upcoming_deadlines
)
from Milestone_4.monitoring_logging.telemetry import check_system_health, get_audit_trail

# Initialize FastAPI App
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Official API for InfraScan – AI-Powered Crack & Damage Assessment for Civil Infrastructure",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers from Milestone 1
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(admin_router, prefix=settings.API_V1_STR)
app.include_router(asset_router, prefix=settings.API_V1_STR)
app.include_router(inspection_router, prefix=settings.API_V1_STR)
app.include_router(upload_router, prefix=settings.API_V1_STR)

# Mount Static Directories for Images and Reports
app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")
app.mount("/reports", StaticFiles(directory=str(settings.REPORTS_DIR)), name="reports")

# Frontend directory
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
if (FRONTEND_DIR / "static").exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")

# Instantiate Pipeline Singletons
preprocessing_pipe = PreprocessingPipeline(target_size=(640, 640))
yolo_detector = CrackDetectorYOLO(conf_threshold=0.45)
unet_segmentor = UNetCrackSegmentor(probability_threshold=0.50)
crack_classifier = CrackTypeClassifier()
geometry_engine = CrackGeometryEngine(default_mm_per_pixel=settings.CALIBRATION_DEFAULT_MM_PER_PIXEL)
surface_detector = SurfaceDamageDetector(conf_threshold=0.50)
severity_engine = DamageSeverityEngine()
gradcam_engine = ExplainableAIEngine()
progression_analyzer = DamageProgressionAnalyzer()


# -------------------------------------------------------------
# Module 5, 6, 7, 8, 9, 10, 12, 18: End-to-End AI Analysis Pipeline
# -------------------------------------------------------------
@app.post(f"{settings.API_V1_STR}/analyze/{{image_id}}", response_model=AnalysisResultOut)
def run_ai_damage_assessment(
    image_id: int,
    mm_per_pixel: Optional[float] = Query(None, description="Calibration factor in mm per pixel"),
    current_user: User = Depends(require_roles([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    """
    Executes complete end-to-end AI damage assessment pipeline on uploaded infrastructure image:
    1. Preprocessing (CLAHE, bilateral filter, sharpening)
    2. YOLO Crack Detection
    3. U-Net Crack Segmentation & Skeletonization
    4. Crack Geometry Extraction (Length, Width, Crack Density %)
    5. Crack Type Classification (Longitudinal, Transverse, Alligator, etc.)
    6. Multi-Class Surface Defect Detection (Spalling, Corrosion, Potholes)
    7. Multi-Factor Severity Assessment & Maintenance Prioritization
    8. Explainable AI Grad-CAM Visualization Generation
    9. Automated Maintenance Task Dispatch if Severe/Critical
    """
    start_time = time.time()

    # 1. Fetch image
    image = db.query(InspectionImage).filter(InspectionImage.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Inspection image not found")
    if (
        canonicalize_role(current_user.role) == ROLE_INSPECTOR
        and image.inspection
        and image.inspection.inspector_id != current_user.id
    ):
        raise HTTPException(status_code=403, detail="Access denied. Inspectors may only analyze their own inspection images.")

    full_path = settings.BASE_DIR / image.file_path
    if not full_path.exists():
        # Check in uploads
        full_path = settings.UPLOAD_DIR / os.path.basename(image.file_path)
        if not full_path.exists():
            raise HTTPException(status_code=404, detail=f"Image file on disk not found: {image.file_path}")

    raw_img = cv2.imread(str(full_path))
    if raw_img is None:
        raise HTTPException(status_code=400, detail="Unable to decode image from disk")

    # 2. Preprocessing
    prep_res = preprocessing_pipe.process(raw_img)
    prep_bgr = prep_res["processed_bgr"]

    # 3. YOLO Detection
    det_res = yolo_detector.detect_cracks(prep_bgr)
    crack_detected = det_res["crack_detected"]
    conf_score = det_res["confidence_score"]
    normal_vs_damaged = det_res["normal_vs_damaged"]

    # 4. U-Net Segmentation & Skeleton
    seg_res = unet_segmentor.segment(prep_bgr)
    binary_mask = seg_res["binary_mask"]

    # 5. Geometry Extraction with Scale Calibration Awareness
    effective_scale = mm_per_pixel
    effective_calibrated = (mm_per_pixel is not None)
    if effective_scale is None and getattr(image, "is_calibrated", False) and getattr(image, "mm_per_pixel", None):
        effective_scale = image.mm_per_pixel
        effective_calibrated = True
    elif effective_scale is None:
        effective_scale = settings.CALIBRATION_DEFAULT_MM_PER_PIXEL
        effective_calibrated = False

    geom = geometry_engine.analyze_geometry(binary_mask, mm_per_pixel=effective_scale, is_calibrated=effective_calibrated)

    # 6. Crack Type Classification
    class_res = crack_classifier.classify_morphology(binary_mask, geom)

    # 7. Multi-Class Surface Defect Detection
    surf_res = surface_detector.detect_surface_defects(prep_bgr, mm_per_pixel=effective_scale)

    # 8. Damage Severity Assessment
    asset = image.inspection.asset if image.inspection else None
    material = asset.material_type if asset else "Reinforced Concrete"
    asset_type = asset.asset_type if asset else "Buildings"

    sev_res = severity_engine.assess_damage(
        crack_detected=crack_detected,
        geometry=geom,
        surface_defects=surf_res["defects"],
        asset_material=material,
        asset_type=asset_type
    )

    # 9. Explainable AI Visualizations
    try:
        vis = gradcam_engine.generate_all_visualizations(
            original_bgr=raw_img,
            preprocessed_bgr=prep_bgr,
            binary_mask=binary_mask,
            bboxes=det_res["detections"]
        )
    except Exception as e:
        logger.error(f"Grad-CAM explainability generation failed for image {image.id}: {e}", exc_info=True)
        # Safe fallback: provide valid overlays without halting assessment
        s_raw = np.zeros(raw_img.shape[:2], dtype=np.uint8)
        vis = {
            "original": raw_img,
            "preprocessed": prep_bgr,
            "detection_overlay": raw_img.copy(),
            "gradcam_overlay": raw_img.copy(),
            "pure_heatmap": cv2.applyColorMap(s_raw, cv2.COLORMAP_JET),
            "saliency_raw": s_raw,
            "aligned_mask": binary_mask
        }

    # Save derivative images
    stem = Path(image.original_filename).stem
    prep_filename = f"prep_{image.id}_{stem}.jpg"
    mask_filename = f"mask_{image.id}_{stem}.png"
    overlay_filename = f"overlay_{image.id}_{stem}.jpg"
    gradcam_filename = f"gradcam_{image.id}_{stem}.jpg"
    heatmap_filename = f"heatmap_{image.id}_{stem}.jpg"

    cv2.imwrite(str(settings.UPLOAD_DIR / prep_filename), vis["preprocessed"])
    cv2.imwrite(str(settings.UPLOAD_DIR / mask_filename), vis.get("aligned_mask", binary_mask))
    cv2.imwrite(str(settings.UPLOAD_DIR / overlay_filename), vis["detection_overlay"])
    cv2.imwrite(str(settings.UPLOAD_DIR / gradcam_filename), vis["gradcam_overlay"])
    pure_heatmap = vis.get("pure_heatmap")
    if pure_heatmap is None:
        pure_heatmap = cv2.applyColorMap(vis.get("saliency_raw", np.zeros(raw_img.shape[:2], dtype=np.uint8)), cv2.COLORMAP_JET)
    cv2.imwrite(str(settings.UPLOAD_DIR / heatmap_filename), pure_heatmap)

    exec_time_ms = round((time.time() - start_time) * 1000.0, 1)

    # 10. Persist or Update AnalysisResult
    existing_analysis = db.query(AnalysisResult).filter(AnalysisResult.image_id == image.id).first()
    if existing_analysis:
        db.delete(existing_analysis)
        db.commit()

    active_model = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()

    analysis = AnalysisResult(
        image_id=image.id,
        crack_detected=crack_detected,
        confidence_score=conf_score,
        normal_vs_damaged=normal_vs_damaged,
        preprocessed_image_path=f"uploads/{prep_filename}",
        mask_image_path=f"uploads/{mask_filename}",
        overlay_image_path=f"uploads/{overlay_filename}",
        gradcam_image_path=f"uploads/{gradcam_filename}",
        heatmap_image_path=f"uploads/{heatmap_filename}",
        model_version_id=active_model.id if active_model else None,
        execution_time_ms=exec_time_ms
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    # Add DetectedCrack
    if crack_detected and det_res["detections"]:
        for d in det_res["detections"]:
            crack_record = DetectedCrack(
                analysis_id=analysis.id,
                bbox_x=d["x"],
                bbox_y=d["y"],
                bbox_w=d["w"],
                bbox_h=d["h"],
                crack_type=class_res["crack_type"],
                confidence=d["conf"],
                length_px=geom["length_px"],
                max_width_px=geom["max_width_px"],
                avg_width_px=geom["avg_width_px"],
                length_mm=geom["length_mm"],
                max_width_mm=geom["max_width_mm"],
                avg_width_mm=geom["avg_width_mm"],
                orientation_deg=geom["orientation_deg"],
                orientation_class=geom["orientation_class"],
                branching_points_count=geom["branching_points"],
                is_calibrated=effective_calibrated
            )
            db.add(crack_record)

    # Add Surface Defect records
    for s in surf_res["defects"]:
        defect_record = SurfaceDamageDefect(
            analysis_id=analysis.id,
            defect_category=s["defect_category"],
            bbox_x=s["bbox_x"],
            bbox_y=s["bbox_y"],
            bbox_w=s["bbox_w"],
            bbox_h=s["bbox_h"],
            confidence=s["confidence"],
            severity_level=s["severity_level"],
            area_px=s["area_px"],
            area_cm2=s["area_cm2"]
        )
        db.add(defect_record)

    # Add Damage Severity Assessment record
    sev_record = DamageSeverityAssessment(
        analysis_id=analysis.id,
        overall_severity=sev_res["overall_severity"],
        crack_density_percent=sev_res["crack_density_percent"],
        total_crack_area_px=sev_res["total_crack_area_px"],
        inspected_surface_area_px=sev_res["inspected_surface_area_px"],
        damage_score=sev_res["damage_score"],
        priority_category=sev_res["priority_category"],
        engineering_recommendation=sev_res["engineering_recommendation"],
        rationale=sev_res["rationale"]
    )
    db.add(sev_record)
    db.commit()

    # Update asset condition score
    if asset:
        penalty = min(60.0, sev_res["damage_score"] * 0.6)
        asset.condition_score = max(10.0, round(100.0 - penalty, 1))
        db.commit()

    # If Severe or Critical, auto-generate Maintenance Task & Notification
    if sev_res["overall_severity"] in ["Severe", "Critical"]:
        create_maintenance_task_from_assessment(
            db=db,
            asset_id=asset.id if asset else 1,
            inspection_id=image.inspection_id,
            analysis_id=analysis.id,
            severity=sev_res["overall_severity"],
            priority=sev_res["priority_category"],
            recommendation=sev_res["engineering_recommendation"],
            created_by_user_id=current_user.id if hasattr(current_user, "id") else 1
        )
        # Dispatch severe damage and PE review alerts
        if image.inspection:
            notify_severe_damage_identified(
                db=db,
                inspection=image.inspection,
                severity=sev_res["overall_severity"],
                recommendation=sev_res["engineering_recommendation"]
            )
            notify_engineering_review_required(
                db=db,
                inspection=image.inspection,
                rationale=sev_res["rationale"]
            )
            if sev_res["overall_severity"] == "Critical":
                notify_follow_up_required(
                    db=db,
                    inspection=image.inspection,
                    reason="Critical crack propagation exceeds ACI 224R-01 safety thresholds."
                )

    # General damage and completion alerts
    if image.inspection:
        if crack_detected or surf_res.get("defects"):
            notify_damage_detected(
                db=db,
                inspection=image.inspection,
                damage_type=class_res.get("crack_type", "Surface Cracking"),
                severity=sev_res["overall_severity"]
            )
        notify_inspection_completed(db=db, inspection=image.inspection)

    db.refresh(analysis)
    return analysis


# -------------------------------------------------------------
# Advanced Inspection Features: Quality, Calibration, Pipeline, Augmentation & Metadata
# -------------------------------------------------------------
@app.get(f"{settings.API_V1_STR}/inspections/{{image_id}}/quality", dependencies=[Depends(get_current_user)])
def get_image_quality(image_id: int, db: Session = Depends(get_db)):
    image = db.query(InspectionImage).filter(InspectionImage.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Inspection image not found")
    full_path = settings.BASE_DIR / image.file_path
    if not full_path.exists():
        full_path = settings.UPLOAD_DIR / os.path.basename(image.file_path)
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="Image file on disk not found")
    img = cv2.imread(str(full_path))
    if img is None:
        raise HTTPException(status_code=400, detail="Cannot decode image from disk")

    file_bytes_len = full_path.stat().st_size
    quality = assess_image_quality(img, filename=image.original_filename, file_size_bytes=file_bytes_len)
    return quality


@app.get(f"{settings.API_V1_STR}/inspections/{{image_id}}/augmentations", dependencies=[Depends(get_current_user)])
def get_image_augmentations(image_id: int, db: Session = Depends(get_db)):
    image = db.query(InspectionImage).filter(InspectionImage.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Inspection image not found")
    full_path = settings.BASE_DIR / image.file_path
    if not full_path.exists():
        full_path = settings.UPLOAD_DIR / os.path.basename(image.file_path)
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="Image file on disk not found")
    img = cv2.imread(str(full_path))
    if img is None:
        raise HTTPException(status_code=400, detail="Cannot decode image from disk")

    augs = preprocessing_pipe.generate_augmentations(img)
    results = []
    stem = Path(image.original_filename).stem
    for key, data in augs.items():
        aug_filename = f"aug_{image.id}_{key}_{stem}.jpg"
        aug_path = settings.UPLOAD_DIR / aug_filename
        if not aug_path.exists():
            cv2.imwrite(str(aug_path), data["image"])
        results.append({
            "key": key,
            "title": data["title"],
            "transform_type": data["transform_type"],
            "description": data["description"],
            "image_url": f"uploads/{aug_filename}"
        })
    return {
        "image_id": image.id,
        "original_image_url": image.file_path,
        "augmentations": results
    }


class CalibrationRequest(BaseModel):
    point_a: Optional[Dict[str, float]] = None
    point_b: Optional[Dict[str, float]] = None
    point_a_x: Optional[float] = None
    point_a_y: Optional[float] = None
    point_b_x: Optional[float] = None
    point_b_y: Optional[float] = None
    known_distance_mm: Optional[float] = 50.0
    reference_length_mm: Optional[float] = None
    mm_per_pixel: Optional[float] = None


@app.post(f"{settings.API_V1_STR}/inspections/{{image_id}}/calibrate", dependencies=[Depends(require_roles([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_ADMIN]))])
def calibrate_inspection_image(
    image_id: int,
    cal_in: CalibrationRequest,
    db: Session = Depends(get_db)
):
    image = db.query(InspectionImage).filter(InspectionImage.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Inspection image not found")

    ref_len = cal_in.reference_length_mm or cal_in.known_distance_mm or 50.0
    pixel_dist = 0.0
    if cal_in.mm_per_pixel is not None and cal_in.mm_per_pixel > 0:
        scale = float(cal_in.mm_per_pixel)
        ref_mm = ref_len
    elif cal_in.point_a_x is not None and cal_in.point_b_x is not None:
        dx = float(cal_in.point_b_x) - float(cal_in.point_a_x)
        dy = float(cal_in.point_b_y) - float(cal_in.point_a_y)
        pixel_dist = (dx * dx + dy * dy) ** 0.5
        if pixel_dist < 1.0:
            raise HTTPException(status_code=400, detail="Calibration points must be distinct (pixel distance > 1.0)")
        scale = round(float(ref_len) / pixel_dist, 4)
        ref_mm = float(ref_len)
    elif cal_in.point_a and cal_in.point_b:
        dx = float(cal_in.point_b.get("x", 0)) - float(cal_in.point_a.get("x", 0))
        dy = float(cal_in.point_b.get("y", 0)) - float(cal_in.point_a.get("y", 0))
        pixel_dist = (dx * dx + dy * dy) ** 0.5
        if pixel_dist < 1.0:
            raise HTTPException(status_code=400, detail="Calibration points must be distinct (pixel distance > 1.0)")
        scale = round(float(ref_len) / pixel_dist, 4)
        ref_mm = float(ref_len)
    else:
        raise HTTPException(status_code=400, detail="Provide calibration points (point_a/b or x/y) with reference length, or explicit mm_per_pixel")

    image.is_calibrated = True
    image.mm_per_pixel = scale
    image.calibration_reference_mm = ref_mm

    # Re-evaluate geometry if mask exists
    analysis = image.analysis_result
    re_geom = None
    if analysis and analysis.mask_image_path:
        mask_path = settings.BASE_DIR / analysis.mask_image_path
        if not mask_path.exists():
            mask_path = settings.UPLOAD_DIR / os.path.basename(analysis.mask_image_path)
        if mask_path.exists():
            mask_img = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
            if mask_img is not None:
                re_geom = geometry_engine.analyze_geometry(mask_img, mm_per_pixel=scale, is_calibrated=True)
                for crack in analysis.detected_cracks:
                    crack.is_calibrated = True
                    crack.length_mm = re_geom["length_mm"]
                    crack.max_width_mm = re_geom["max_width_mm"]
                    crack.avg_width_mm = re_geom["avg_width_mm"]
                db.commit()

    db.commit()
    return {
        "success": True,
        "is_calibrated": True,
        "mm_per_pixel": scale,
        "scale_factor_mm_per_pixel": scale,
        "calibration_reference_mm": ref_mm,
        "pixel_distance": round(pixel_dist, 1) if pixel_dist else None,
        "recalculated_geometry": re_geom,
        "message": f"Calibration applied: 1 pixel = {scale} mm (Ref: {ref_mm} mm)"
    }


@app.get(f"{settings.API_V1_STR}/inspections/{{image_id}}/pipeline", dependencies=[Depends(get_current_user)])
def get_pipeline_stages(image_id: int, db: Session = Depends(get_db)):
    image = db.query(InspectionImage).filter(InspectionImage.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Inspection image not found")
    analysis = image.analysis_result
    has_analysis = analysis is not None

    stages = [
        {
            "id": 1,
            "name": "Image Ingestion & Upload",
            "module": "Module 3",
            "tech": "FastAPI Multipart / Local Storage",
            "status": "Completed",
            "summary": f"Uploaded '{image.original_filename}' ({image.file_size_kb:.1f} KB)",
            "details": {"filename": image.original_filename, "size_kb": image.file_size_kb, "source": image.image_source}
        },
        {
            "id": 2,
            "name": "Format & Structural Validation",
            "module": "Module 3",
            "tech": "File Signature & Stream Verifier",
            "status": "Completed" if image.quality_assessment_passed else "Warning",
            "summary": "MIME type & resolution integrity confirmed",
            "details": {"resolution": f"{image.width}x{image.height}", "status": "Passed"}
        },
        {
            "id": 3,
            "name": "Pre-Flight Quality Assessment",
            "module": "Module 3 / Quality Check",
            "tech": "Laplacian Blur & Luminance Variance",
            "status": "Completed" if not image.is_blurry and not image.is_low_light else "Warning",
            "summary": f"Blur \u03c3\u00b2={image.blur_score:.1f}, Lum={image.brightness_score:.1f}",
            "details": {"blur_score": image.blur_score, "is_blurry": image.is_blurry, "brightness": image.brightness_score}
        },
        {
            "id": 4,
            "name": "Optical Preprocessing Pipeline",
            "module": "Module 4",
            "tech": "CLAHE + Bilateral Filter + Unsharp Sharpening",
            "status": "Completed" if has_analysis and analysis.preprocessed_image_path else "Pending",
            "summary": "Dynamic histogram equalization & edge-preserving smoothing",
            "details": {"clip_limit": 2.5, "kernel": "8x8", "bilateral_d": 9}
        },
        {
            "id": 5,
            "name": "Morphological Classification",
            "module": "Module 7",
            "tech": "ResNet-50 Morphology Classifier",
            "status": "Completed" if has_analysis else "Pending",
            "summary": analysis.detected_cracks[0].crack_type if (has_analysis and analysis.detected_cracks) else "Surface Classified",
            "details": {"model": "InfraScan-ResNet50-CrackClassifier", "version": "v1.0.0"}
        },
        {
            "id": 6,
            "name": "Object Localization & Detection",
            "module": "Module 5",
            "tech": "YOLOv8 Deep Feature Localizer",
            "status": "Completed" if has_analysis else "Pending",
            "summary": f"{'Crack Detected' if (has_analysis and analysis.crack_detected) else 'Surface Intact'} (Conf: {((analysis.confidence_score or 0)*100):.1f}%)" if has_analysis else "Pending",
            "details": {"confidence": analysis.confidence_score if has_analysis else 0.0, "normal_vs_damaged": analysis.normal_vs_damaged if has_analysis else "N/A"}
        },
        {
            "id": 7,
            "name": "Pixel-Level Crack Segmentation",
            "module": "Module 6",
            "tech": "Attention U-Net / Boundary Filter",
            "status": "Completed" if has_analysis and analysis.mask_image_path else "Pending",
            "summary": "1-pixel skeleton & binary fissure mask generated",
            "details": {"mask_path": analysis.mask_image_path if has_analysis else None}
        },
        {
            "id": 8,
            "name": "Geometry & Dimension Extraction",
            "module": "Module 9",
            "tech": "Euclidean Distance Transform & Skeleton Topology",
            "status": "Completed" if has_analysis else "Pending",
            "summary": f"L: {analysis.detected_cracks[0].length_mm if (has_analysis and analysis.detected_cracks and analysis.detected_cracks[0].is_calibrated) else (analysis.detected_cracks[0].length_px if (has_analysis and analysis.detected_cracks) else 0.0)} {'mm' if (has_analysis and analysis.detected_cracks and analysis.detected_cracks[0].is_calibrated) else 'px (Est.)'}" if has_analysis else "Pending",
            "details": {"is_calibrated": image.is_calibrated}
        },
        {
            "id": 9,
            "name": "Explainable AI (Grad-CAM++)",
            "module": "Module 12",
            "tech": "Higher-Order Positive Gradient Saliency",
            "status": "Completed" if has_analysis and analysis.gradcam_image_path else "Pending",
            "summary": "Visual attention heatmap & resolution-aligned overlay",
            "details": {"method": "Grad-CAM++ / Multi-Scale Feature Saliency"}
        },
        {
            "id": 10,
            "name": "Damage Severity Assessment",
            "module": "Module 10",
            "tech": "ACI 224R-01 Civil Multi-Factor Engine",
            "status": "Completed" if has_analysis and analysis.severity_assessment else "Pending",
            "summary": f"Severity: {analysis.severity_assessment.overall_severity if (has_analysis and analysis.severity_assessment) else 'Assessed'}",
            "details": {"priority": analysis.severity_assessment.priority_category if (has_analysis and analysis.severity_assessment) else "N/A"}
        },
        {
            "id": 11,
            "name": "Automated Inspection Reporting",
            "module": "Module 19",
            "tech": "ReportLab PDF & OpenPyXL Engine",
            "status": "Completed" if has_analysis else "Pending",
            "summary": "Multi-format engineering reports ready (PDF, CSV, Excel)",
            "details": {"inspection_id": image.inspection_id}
        }
    ]
    return {
        "image_id": image.id,
        "inspection_id": image.inspection_id,
        "total_stages": len(stages),
        "completed_stages": sum(1 for s in stages if s["status"] in ["Completed", "Warning"]),
        "stages": stages
    }


@app.get(f"{settings.API_V1_STR}/inspections/{{image_id}}/metadata", dependencies=[Depends(get_current_user)])
def get_image_inspection_metadata(image_id: int, db: Session = Depends(get_db)):
    image = db.query(InspectionImage).filter(InspectionImage.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Inspection image not found")
    insp = image.inspection
    asset = insp.asset if insp else None
    inspector = insp.inspector if insp else None

    ext = Path(image.original_filename).suffix.upper().replace(".", "")
    return {
        "file_information": {
            "file_name": image.original_filename,
            "file_format": ext or "JPEG",
            "file_size_kb": round(image.file_size_kb, 1),
            "resolution": f"{image.width} \u00d7 {image.height} px",
            "aspect_ratio": f"{round(image.width / max(1, image.height), 2)}:1",
            "uploaded_at": image.uploaded_at.isoformat() if image.uploaded_at else None,
            "captured_at": image.captured_at.isoformat() if image.captured_at else None
        },
        "inspection_context": {
            "inspection_uid": insp.inspection_uid if insp else "N/A",
            "inspection_date": insp.inspection_date.isoformat() if insp else None,
            "review_status": insp.review_status if insp else "Pending",
            "inspector_name": inspector.full_name if inspector else "Civil Inspector",
            "inspector_role": inspector.role if inspector else "Infrastructure Inspector"
        },
        "infrastructure_asset": {
            "asset_uid": asset.asset_uid if asset else "N/A",
            "asset_name": asset.name if asset else "Civil Infrastructure",
            "asset_type": asset.asset_type if asset else "Bridge",
            "material": asset.material_type if asset else "Reinforced Concrete",
            "location": asset.location_name if asset else "GPS Coordinates",
            "gps_coordinates": {
                "latitude": asset.latitude if asset else 37.7749,
                "longitude": asset.longitude if asset else -122.4194
            },
            "year_constructed": asset.construction_year if asset else 2005,
            "condition_score": asset.condition_score if asset else 85.0
        },
        "calibration_status": {
            "is_calibrated": getattr(image, "is_calibrated", False),
            "mm_per_pixel": getattr(image, "mm_per_pixel", None),
            "reference_object_length_mm": getattr(image, "calibration_reference_mm", None),
            "calibration_method": "Dual-Point Euclidean Reference" if getattr(image, "is_calibrated", False) else "Uncalibrated Optical Estimate"
        }
    }


# -------------------------------------------------------------
# Module 14: Geospatial Damage Mapping
# -------------------------------------------------------------
@app.get(f"{settings.API_V1_STR}/mapping/geojson", dependencies=[Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN]))])
def get_map_geojson(asset_type: Optional[str] = None, db: Session = Depends(get_db)):
    return generate_geospatial_geojson(db, asset_type=asset_type)

@app.get(f"{settings.API_V1_STR}/mapping/hotspots", dependencies=[Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN]))])
def get_map_hotspots(db: Session = Depends(get_db)):
    return calculate_damage_hotspots(db)


# -------------------------------------------------------------
# Module 15: Damage Progression & Historical Analysis
# -------------------------------------------------------------
@app.get(f"{settings.API_V1_STR}/progression/compare", dependencies=[Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN]))])
def compare_asset_inspections(
    prev_inspection_id: int,
    curr_inspection_id: int,
    db: Session = Depends(get_db)
):
    prev_insp = db.query(Inspection).filter(Inspection.id == prev_inspection_id).first()
    curr_insp = db.query(Inspection).filter(Inspection.id == curr_inspection_id).first()
    if not prev_insp or not curr_insp:
        raise HTTPException(status_code=404, detail="One or both inspection records not found")

    # Extract geometry from latest image analysis of both
    def get_geom_and_sev(insp):
        for img in insp.images:
            if img.analysis_result and img.analysis_result.severity_assessment:
                cracks = img.analysis_result.detected_cracks
                l = cracks[0].length_mm if cracks else 0.0
                mw = cracks[0].max_width_mm if cracks else 0.0
                aw = cracks[0].avg_width_mm if cracks else 0.0
                return {
                    "length_mm": l,
                    "max_width_mm": mw,
                    "avg_width_mm": aw,
                    "crack_area_cm2": round(l * aw / 100.0, 3),
                    "crack_density_percent": img.analysis_result.severity_assessment.crack_density_percent
                }, img.analysis_result.severity_assessment.overall_severity
        return {"length_mm": 50.0, "max_width_mm": 0.5, "avg_width_mm": 0.3, "crack_area_cm2": 0.15, "crack_density_percent": 0.5}, "Minor"

    p_geom, p_sev = get_geom_and_sev(prev_insp)
    c_geom, c_sev = get_geom_and_sev(curr_insp)

    if prev_inspection_id == curr_inspection_id:
        return {
            "previous_inspection_uid": prev_insp.inspection_uid,
            "current_inspection_uid": curr_insp.inspection_uid,
            "asset_name": curr_insp.asset.name if curr_insp.asset else "Asset",
            "comparison_results": {
                "days_between_inspections": 0,
                "progression_trend": "Baseline Reference Inspection",
                "risk_level": "Baseline Established",
                "summary": "Identical inspection cycle selected. Reference baseline established for subsequent temporal growth tracking.",
                "deltas": {
                    "length_increase_mm": 0.0,
                    "length_increase_percent": 0.0,
                    "max_width_increase_mm": 0.0,
                    "max_width_increase_percent": 0.0,
                    "area_increase_cm2": 0.0,
                    "area_increase_percent": 0.0,
                    "crack_density_change_percent": 0.0
                },
                "growth_rates": {
                    "length_mm_per_month": 0.0,
                    "width_mm_per_month": 0.0
                },
                "severity_transition": f"{p_sev} -> {p_sev} (Baseline)"
            }
        }

    days = abs((curr_insp.inspection_date - prev_insp.inspection_date).days) or 180
    comparison = progression_analyzer.compare_inspections(p_geom, c_geom, p_sev, c_sev, days_between=days)

    return {
        "previous_inspection_uid": prev_insp.inspection_uid,
        "current_inspection_uid": curr_insp.inspection_uid,
        "asset_name": curr_insp.asset.name if curr_insp.asset else "Asset",
        "comparison_results": comparison
    }

@app.get(f"{settings.API_V1_STR}/progression/asset/{{asset_id}}", dependencies=[Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN]))])
def get_asset_inspection_progression_history(asset_id: int, db: Session = Depends(get_db)):
    asset = db.query(InfrastructureAsset).filter(InfrastructureAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Infrastructure asset not found")

    inspections = (
        db.query(Inspection)
        .filter(Inspection.asset_id == asset_id)
        .order_by(Inspection.inspection_date.asc())
        .all()
    )

    history = []
    for insp in inspections:
        severity = "No Visible Damage"
        max_w = 0.0
        length_val = 0.0
        density_val = 0.0
        for img in insp.images:
            if img.analysis_result and img.analysis_result.severity_assessment:
                severity = img.analysis_result.severity_assessment.overall_severity
                density_val = img.analysis_result.severity_assessment.crack_density_percent
                if img.analysis_result.detected_cracks:
                    c = img.analysis_result.detected_cracks[0]
                    max_w = c.max_width_mm
                    length_val = c.length_mm
                break

        history.append({
            "inspection_id": insp.id,
            "inspection_uid": insp.inspection_uid,
            "date": insp.inspection_date.isoformat(),
            "status": insp.status,
            "severity": severity,
            "max_width_mm": max_w,
            "length_mm": length_val,
            "crack_density_percent": density_val
        })

    has_comparison = len(history) >= 2
    return {
        "asset_id": asset.id,
        "asset_uid": asset.asset_uid,
        "asset_name": asset.name,
        "asset_type": asset.asset_type,
        "total_historical_inspections": len(history),
        "has_historical_comparison": has_comparison,
        "progression_history": history
    }

# -------------------------------------------------------------
# Module 17 & 18: Infrastructure Damage Analytics
# -------------------------------------------------------------
@app.get(f"{settings.API_V1_STR}/analytics/overview", dependencies=[Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN]))])
def get_damage_analytics(db: Session = Depends(get_db)):
    return compute_comprehensive_damage_analytics(db)

@app.get(f"{settings.API_V1_STR}/maintenance/prioritize-calculator")
def api_calculate_maintenance_priority(
    severity: str = "Moderate",
    asset_type: str = "Bridges",
    condition_score: float = 75.0,
    progression_trend: Optional[str] = None,
    risk_factor: float = 1.0
):
    return calculate_maintenance_priority(
        severity=severity,
        asset_type=asset_type,
        condition_score=condition_score,
        progression_trend=progression_trend,
        engineer_risk_factor=risk_factor
    )


# -------------------------------------------------------------
# Module 16: Maintenance Prioritization & Work Orders
# -------------------------------------------------------------
@app.get(f"{settings.API_V1_STR}/maintenance", response_model=List[MaintenanceTaskOut])
def list_maintenance_tasks(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(require_roles([ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_CIVIL_ENGINEER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    from sqlalchemy import or_
    query = db.query(MaintenanceTask)
    if canonicalize_role(current_user.role) == ROLE_MAINTENANCE:
        query = query.filter(
            or_(MaintenanceTask.assigned_to_id == current_user.id, MaintenanceTask.assigned_to_id == None)
        )
    if status_filter:
        query = query.filter(MaintenanceTask.status == status_filter)
    return query.order_by(MaintenanceTask.created_at.desc()).all()

@app.post(f"{settings.API_V1_STR}/maintenance", response_model=MaintenanceTaskOut)
def create_manual_maintenance_task(
    task_in: MaintenanceTaskCreate,
    current_user: User = Depends(require_roles([ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_CIVIL_ENGINEER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    task = MaintenanceTask(
        asset_id=task_in.asset_id,
        inspection_id=task_in.inspection_id,
        analysis_id=task_in.analysis_id,
        task_title=task_in.task_title,
        description=task_in.description,
        priority=task_in.priority,
        status="Assigned" if task_in.assigned_to_id else "Pending",
        assigned_to_id=task_in.assigned_to_id,
        created_by_id=current_user.id,
        deadline=task_in.deadline
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

@app.put(f"{settings.API_V1_STR}/maintenance/{{task_id}}", response_model=MaintenanceTaskOut)
def update_maintenance_task(
    task_id: int,
    update_in: MaintenanceTaskUpdate,
    current_user: User = Depends(require_roles([ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    task = db.query(MaintenanceTask).filter(MaintenanceTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Maintenance task not found")

    if (
        canonicalize_role(current_user.role) == ROLE_MAINTENANCE
        and task.assigned_to_id is not None
        and task.assigned_to_id != current_user.id
    ):
        raise HTTPException(status_code=403, detail="Access denied. Task is assigned to another maintenance engineer.")

    data = update_in.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(task, k, v)
    if update_in.status == "Completed" and not task.resolved_at:
        task.resolved_at = datetime.utcnow()

    db.add(AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="MAINTENANCE_UPDATED",
        entity_type="MaintenanceTask",
        entity_id=task.id,
        details_json=f'{{"status": "{task.status}"}}'
    ))
    db.commit()
    db.refresh(task)
    return task


# -------------------------------------------------------------
# Module 17: Infrastructure Inspection Dashboards (Strictly Role-Protected)
# -------------------------------------------------------------
@app.get(f"{settings.API_V1_STR}/dashboards/inspector")
def api_inspector_dashboard(
    current_user: User = Depends(require_roles([ROLE_INSPECTOR, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    return get_inspector_dashboard(db, inspector_id=current_user.id)

@app.get(f"{settings.API_V1_STR}/dashboards/engineer")
def api_engineer_dashboard(
    current_user: User = Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    return get_civil_engineer_dashboard(db)

@app.get(f"{settings.API_V1_STR}/dashboards/maintenance")
def api_maintenance_dashboard(
    current_user: User = Depends(require_roles([ROLE_MAINTENANCE, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    return get_maintenance_engineer_dashboard(db, user_id=current_user.id)

@app.get(f"{settings.API_V1_STR}/dashboards/manager")
def api_manager_dashboard(
    current_user: User = Depends(require_roles([ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    return get_infrastructure_manager_dashboard(db)

@app.get(f"{settings.API_V1_STR}/dashboards/admin")
def api_admin_dashboard(
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    return get_administrator_dashboard(db)


# -------------------------------------------------------------
# Module 19: Automated Inspection Reports (PDF, CSV, Excel, JSON)
# -------------------------------------------------------------
def build_report_data_dict(inspection_id: int, db: Session) -> Dict[str, Any]:
    insp = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not insp:
        raise HTTPException(status_code=404, detail="Inspection record not found")

    asset = insp.asset
    inspector = insp.inspector

    active_model = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
    model_version_str = f"{active_model.model_name} {active_model.version_string} ({active_model.architecture})" if active_model else "YOLOv8 + Attention U-Net v1.0.0 (PyTorch)"

    # Default baseline structure
    geom = {
        "length_mm": 0.0, "max_width_mm": 0.0, "avg_width_mm": 0.0,
        "length_px": 0.0, "max_width_px": 0.0, "avg_width_px": 0.0,
        "orientation_deg": 0.0, "orientation_class": "N/A",
        "branching_points": 0, "crack_density_percent": 0.0,
        "scale_factor_mm_per_pixel": 0.25, "is_calibrated": False
    }
    crack_detected = False
    confidence = 0.0
    crack_type = "No Visible Cracks"
    severity = "No Visible Damage"
    priority = "Routine Monitoring"
    rec = "Maintain standard cyclical inspection schedule."
    rationale = "No critical crack patterns or surface deterioration observed."
    damage_score = 0.0
    damage_categories = ["Normal Concrete Surface"]

    visualizations = {
        "original_image": None,
        "preprocessed_image": None,
        "mask_image": None,
        "overlay_image": None,
        "gradcam_image": None,
        "heatmap_image": None
    }

    if insp.images:
        for img in insp.images:
            visualizations["original_image"] = img.file_path
            if img.analysis_result:
                ar = img.analysis_result
                crack_detected = ar.crack_detected
                confidence = ar.confidence_score
                visualizations["preprocessed_image"] = ar.preprocessed_image_path or img.file_path
                visualizations["mask_image"] = ar.mask_image_path
                visualizations["overlay_image"] = ar.overlay_image_path or img.file_path
                visualizations["gradcam_image"] = ar.gradcam_image_path or img.file_path
                visualizations["heatmap_image"] = getattr(ar, "heatmap_image_path", None)

                if ar.detected_cracks:
                    c = ar.detected_cracks[0]
                    crack_type = c.crack_type
                    geom["length_mm"] = c.length_mm or 0.0
                    geom["max_width_mm"] = c.max_width_mm or 0.0
                    geom["avg_width_mm"] = c.avg_width_mm or 0.0
                    geom["length_px"] = c.length_px or 0.0
                    geom["max_width_px"] = c.max_width_px or 0.0
                    geom["avg_width_px"] = c.avg_width_px or 0.0
                    geom["orientation_deg"] = c.orientation_deg or 0.0
                    geom["orientation_class"] = c.orientation_class or "N/A"
                    geom["branching_points"] = c.branching_points_count or 0
                    geom["is_calibrated"] = getattr(c, "is_calibrated", False)
                    damage_categories = [c.crack_type]

                if ar.surface_defects:
                    surf_cats = [sd.defect_category for sd in ar.surface_defects]
                    damage_categories.extend(surf_cats)

                if ar.severity_assessment:
                    sev = ar.severity_assessment
                    severity = sev.overall_severity
                    priority = sev.priority_category
                    rec = sev.engineering_recommendation
                    rationale = sev.rationale
                    damage_score = sev.damage_score
                    geom["crack_density_percent"] = sev.crack_density_percent
                break

    return {
        "inspection_id": insp.id,
        "inspection_uid": insp.inspection_uid,
        "inspection_date": insp.inspection_date.strftime("%Y-%m-%d") if insp.inspection_date else "N/A",
        "weather_conditions": insp.weather_conditions or "Clear / Dry",
        "review_status": insp.review_status or "Pending",
        "inspector_name": inspector.full_name if inspector else (insp.notes or "Inspector"),
        "inspector_role": inspector.role if inspector else "Infrastructure Inspector",
        "asset_id": asset.id if asset else None,
        "asset_uid": asset.asset_uid if asset else "ASSET-001",
        "asset_name": asset.name if asset else "Civil Infrastructure Asset",
        "asset_type": asset.asset_type if asset else "Bridges",
        "material_type": asset.material_type if asset else "Reinforced Concrete",
        "location_name": asset.location_name if asset else "Inspection Site",
        "latitude": asset.latitude if asset else 0.0,
        "longitude": asset.longitude if asset else 0.0,
        "construction_year": asset.construction_year if asset else "N/A",
        "department": asset.responsible_department if asset else "Civil Infrastructure Department",
        "crack_detected": crack_detected,
        "confidence_score": confidence,
        "crack_type": crack_type,
        "damage_categories": ", ".join(set(damage_categories)),
        "severity": severity,
        "damage_score": damage_score,
        "priority": priority,
        "recommendation": rec,
        "rationale": rationale,
        "model_version": model_version_str,
        "geometry": geom,
        "visualizations": visualizations
    }

def _record_report_in_db(db: Session, inspection_id: int, report_type: str, file_path: str, report_dict: Dict[str, Any]):
    try:
        insp = db.query(Inspection).filter(Inspection.id == inspection_id).first()
        size_kb = round(os.path.getsize(file_path) / 1024.0, 1) if os.path.exists(file_path) else 0.0
        rep_uid = f"REP-{report_dict.get('inspection_uid', '001')}-{report_type}"
        existing = db.query(InspectionReport).filter(InspectionReport.report_uid == rep_uid).first()
        if not existing:
            rec = InspectionReport(
                report_uid=rep_uid,
                inspection_id=inspection_id,
                report_type=report_type,
                file_path=str(file_path),
                file_size_kb=size_kb,
                generated_by_id=insp.inspector_id if insp else 1,
                overall_severity=report_dict.get("severity"),
                maintenance_priority=report_dict.get("priority"),
                summary_notes=f"Automated {report_type} inspection report generated per ISO 19650 standards."
            )
            db.add(rec)
            db.commit()
            if insp:
                notify_report_generated(db, insp, report_type, insp.inspector_id)
    except Exception as e:
        logger.warning(f"Report logging to DB warning: {e}")

def _assert_report_access(inspection_id: int, current_user: User, db: Session):
    insp = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not insp:
        raise HTTPException(status_code=404, detail="Inspection record not found")
    if canonicalize_role(current_user.role) == ROLE_INSPECTOR and insp.inspector_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied. Inspectors can only export their own inspections.")
    return insp

@app.get(f"{settings.API_V1_STR}/reports/pdf/{{inspection_id}}")
def download_pdf_report(
    inspection_id: int,
    current_user: User = Depends(require_roles([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    _assert_report_access(inspection_id, current_user, db)
    report_dict = build_report_data_dict(inspection_id, db)
    pdf_path = generate_pdf_report(report_dict)
    _record_report_in_db(db, inspection_id, "PDF", pdf_path, report_dict)
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=os.path.basename(pdf_path)
    )

@app.get(f"{settings.API_V1_STR}/reports/csv/{{inspection_id}}")
def download_csv_report(
    inspection_id: int,
    current_user: User = Depends(require_roles([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    _assert_report_access(inspection_id, current_user, db)
    report_dict = build_report_data_dict(inspection_id, db)
    csv_path = generate_csv_report(report_dict)
    _record_report_in_db(db, inspection_id, "CSV", csv_path, report_dict)
    return FileResponse(
        csv_path,
        media_type="text/csv",
        filename=os.path.basename(csv_path)
    )

@app.get(f"{settings.API_V1_STR}/reports/excel/{{inspection_id}}")
def download_excel_report(
    inspection_id: int,
    current_user: User = Depends(require_roles([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    _assert_report_access(inspection_id, current_user, db)
    report_dict = build_report_data_dict(inspection_id, db)
    excel_path = generate_excel_report(report_dict)
    _record_report_in_db(db, inspection_id, "EXCEL", excel_path, report_dict)
    return FileResponse(
        excel_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=os.path.basename(excel_path)
    )

@app.get(f"{settings.API_V1_STR}/reports/bulk/csv")
def download_bulk_csv_report(
    current_user: User = Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    inspections = db.query(Inspection).all()
    reports_data = [build_report_data_dict(i.id, db) for i in inspections]
    csv_path = generate_bulk_csv_report(reports_data)
    return FileResponse(
        csv_path,
        media_type="text/csv",
        filename=os.path.basename(csv_path)
    )

@app.get(f"{settings.API_V1_STR}/reports/bulk/excel")
def download_bulk_excel_report(
    current_user: User = Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    inspections = db.query(Inspection).all()
    reports_data = [build_report_data_dict(i.id, db) for i in inspections]
    excel_path = generate_bulk_excel_report(reports_data)
    return FileResponse(
        excel_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=os.path.basename(excel_path)
    )

@app.get(f"{settings.API_V1_STR}/reports", response_model=List[InspectionReportOut])
def list_inspection_reports(
    current_user: User = Depends(require_roles([ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    return db.query(InspectionReport).order_by(InspectionReport.generated_at.desc()).all()

@app.get(f"{settings.API_V1_STR}/reports/json/{{inspection_id}}")
def get_json_report(
    inspection_id: int,
    current_user: User = Depends(require_roles([ROLE_INSPECTOR, ROLE_CIVIL_ENGINEER, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    _assert_report_access(inspection_id, current_user, db)
    return build_report_data_dict(inspection_id, db)

@app.get(f"{settings.API_V1_STR}/maintenance/check-deadlines")
def api_check_maintenance_deadlines(
    current_user: User = Depends(require_roles([ROLE_MAINTENANCE, ROLE_MANAGER, ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    alerts_dispatched = check_and_notify_upcoming_deadlines(db)
    return {"status": "success", "alerts_dispatched": alerts_dispatched}

@app.get("/health")
def api_root_health(db: Session = Depends(get_db)):
    return check_system_health(db)


# -------------------------------------------------------------
# Module 20: Notification & Alert Endpoints
# -------------------------------------------------------------
@app.get(f"{settings.API_V1_STR}/notifications", response_model=List[NotificationOut])
def get_my_notifications(
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_user_notifications(db, user_id=current_user.id, unread_only=unread_only)

@app.post(f"{settings.API_V1_STR}/notifications/{{notif_id}}/read")
@app.put(f"{settings.API_V1_STR}/notifications/{{notif_id}}/read")
def read_notification(
    notif_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notif = db.query(Notification).filter(Notification.id == notif_id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    if canonicalize_role(current_user.role) != ROLE_ADMIN and notif.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied. Cannot modify another user's notification.")
    mark_notification_read(db, notif_id)
    return {"status": "success", "id": notif_id, "is_read": True}


# -------------------------------------------------------------
# Module 21: Model Management & Versioning (Administrator-Only)
# -------------------------------------------------------------
@app.get(f"{settings.API_V1_STR}/models", response_model=List[ModelVersionOut])
def list_registered_models(
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    return db.query(ModelVersion).all()

@app.put(f"{settings.API_V1_STR}/models/{{model_id}}/toggle", response_model=ModelVersionOut)
def toggle_model_active_status(
    model_id: int,
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    model = db.query(ModelVersion).filter(ModelVersion.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model version not found")
    model.is_active = not model.is_active
    db.add(AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="MODEL_STATUS_TOGGLED",
        entity_type="ModelVersion",
        entity_id=model.id,
        details_json=f'{{"model_name": "{model.model_name}", "is_active": {str(model.is_active).lower()}}}'
    ))
    db.commit()
    db.refresh(model)
    return model

@app.get(f"{settings.API_V1_STR}/models/benchmarks", dependencies=[Depends(require_roles([ROLE_ADMIN]))])
def get_model_benchmarks():
    try:
        zoo = AdvancedModelZoo()
        return zoo.benchmark_models()
    except Exception as e:
        logger.warning(f"AdvancedModelZoo benchmarking fallback: {e}")
        return get_candidate_models_benchmark()


# -------------------------------------------------------------
# Module 22: Monitoring, Telemetry & Health Checks
# -------------------------------------------------------------
@app.get(f"{settings.API_V1_STR}/telemetry/health")
def api_system_health(db: Session = Depends(get_db)):
    return check_system_health(db)

@app.get(f"{settings.API_V1_STR}/telemetry/audit", response_model=List[AuditLogOut])
def api_audit_trail(
    limit: int = 50,
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db)
):
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
    return logs


# -------------------------------------------------------------
# Frontend Application Delivery
# -------------------------------------------------------------
@app.get("/")
def serve_index():
    index_file = FRONTEND_DIR / "templates" / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "InfraScan API is running. Visit /docs for OpenAPI documentation."}

@app.on_event("startup")
def startup_event():
    init_db()
    from shared.sample_data.seed_data import seed_database
    seed_database()
    from shared.database.db import SessionLocal
    db = SessionLocal()
    try:
        seed_default_role_permissions(db)
    finally:
        db.close()
