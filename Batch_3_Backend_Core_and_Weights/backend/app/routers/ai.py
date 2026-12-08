import os
import json
import uuid
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import cv2
import numpy as np
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, AIModelRecord, AuditLog, ModelTrainingLog
from app.schemas import (
    AIModelOut, AIInferResponse, AIInferRequest,
    ModelRollbackIn, ModelTrainingLogOut, ImageQualityResponse, GradCAMResponse
)
from app.auth import get_current_user, require_role
from app.ai.inference_pipeline import InfraScanInferenceEngine
from app.ai.quality_assessment import ImageQualityAssessment

router = APIRouter(prefix="/ai", tags=["AI Pipeline & Models"])

EVAL_REPORT_PATH = Path(__file__).resolve().parent.parent / "ai" / "evaluation_results.json"
UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

def resolve_image_disk_path(image_url: str) -> Path:
    clean = image_url.strip()
    if clean.startswith("/uploads/"):
        rel_name = clean.replace("/uploads/", "")
        return UPLOAD_DIR / rel_name
    elif clean.startswith("/assets/"):
        rel_name = clean.replace("/assets/", "")
        backend_root = Path(__file__).resolve().parents[2]
        proj_root = backend_root.parent
        for candidate in [
            backend_root / "static_assets" / rel_name,
            proj_root / "public" / "assets" / rel_name,
            proj_root / "src" / "assets" / "images" / rel_name,
        ]:
            if candidate.exists():
                return candidate
        return proj_root / "public" / "assets" / rel_name
    return Path(clean)

@router.post("/quality", response_model=ImageQualityResponse)
async def assess_image_quality_endpoint(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    user: User = Depends(get_current_user)
):
    """
    Evaluates raw infrastructure image capture quality before committing to deep learning:
    - Resolution and aspect ratio validation
    - Motion / optical blur detection via Laplacian variance
    - Mean illumination (underexposed vs overexposed / glare)
    - RMS surface contrast estimation
    - Overall quality scoring and recommendation
    """
    if file is not None:
        contents = await file.read()
        res = ImageQualityAssessment.evaluate(contents, filename_hint=file.filename or "uploaded.jpg")
    elif image_url:
        target_path = resolve_image_disk_path(image_url)
        res = ImageQualityAssessment.evaluate(target_path)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either a file upload or an image_url must be provided for quality evaluation."
        )
    return res

@router.post("/gradcam", response_model=GradCAMResponse)
async def generate_gradcam_endpoint(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    target_class: Optional[int] = Form(None),
    user: User = Depends(get_current_user)
):
    """
    Computes genuine Gradient-weighted Class Activation Mapping (Grad-CAM)
    on an infrastructure capture, revealing neural feature attribution and focus regions.
    """
    engine = InfraScanInferenceEngine.get_instance()
    if not engine.explainer:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Grad-CAM explainability engine is not initialized."
        )

    if file is not None:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not decode uploaded image for Grad-CAM."
            )
    elif image_url:
        target_path = resolve_image_disk_path(image_url)
        if not target_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Image file not found: {image_url}"
            )
        img = cv2.imread(str(target_path))
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either file or image_url must be provided for Grad-CAM generation."
        )

    try:
        res = engine.explainer.generate(img, target_class=target_class, save_visual=True)
        return res
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Grad-CAM generation failed: {str(e)}"
        )

@router.post("/infer", response_model=AIInferResponse)
async def run_ai_inference(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    pixel_scale_mm: Optional[float] = Form(None),
    asset_id: Optional[str] = Form(None),
    infrastructure_type: Optional[str] = Form(None),
    rotate_deg: float = Form(0.0),
    crop_box: Optional[str] = Form(None),
    shadow_reduction: bool = Form(False),
    perspective_correct: bool = Form(False),
    tile_large: bool = Form(False),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """
    Executes asset-aware deep learning crack classification, U-Net segmentation,
    and forensic geometry extraction on an infrastructure capture across
    Roads, Bridges, Buildings, Concrete Walls, Tunnels, and Other Concrete Structures.
    """
    engine = InfraScanInferenceEngine.get_instance()
    image_disk_path = None

    if file is not None:
        file_ext = os.path.splitext(file.filename)[1].lower() or ".jpg"
        unique_name = f"{uuid.uuid4().hex}{file_ext}"
        image_disk_path = UPLOAD_DIR / unique_name
        contents = await file.read()
        with open(image_disk_path, "wb") as f:
            f.write(contents)
    elif image_url:
        image_disk_path = resolve_image_disk_path(image_url)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either a file upload or an image_url must be provided for AI inference."
        )

    if not os.path.exists(str(image_disk_path)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target image for inference not found on disk: {image_disk_path}"
        )

    # Resolve infrastructure type from asset record if asset_id is provided
    resolved_infra_type = infrastructure_type
    if asset_id:
        from app.models import InfrastructureAsset
        asset_obj = None
        clean_id_str = str(asset_id).replace("ast-", "").strip()
        if clean_id_str.isdigit():
            asset_obj = db.query(InfrastructureAsset).filter(InfrastructureAsset.id == int(clean_id_str)).first()
        if not asset_obj:
            asset_obj = db.query(InfrastructureAsset).filter(InfrastructureAsset.code == str(asset_id).strip()).first()
        if not asset_obj and str(asset_id).isdigit():
            asset_obj = db.query(InfrastructureAsset).filter(InfrastructureAsset.id == int(asset_id)).first()

        if asset_obj:
            if not resolved_infra_type or resolved_infra_type in ("General Civil", "Civil Infrastructure", "ALL"):
                resolved_infra_type = asset_obj.infrastructure_type
            elif resolved_infra_type.strip().lower() != asset_obj.infrastructure_type.strip().lower():
                print(f"[AI ROUTER] Ingested asset_id={asset_id} -> Reconciling passed '{resolved_infra_type}' to asset record '{asset_obj.infrastructure_type}'")
                resolved_infra_type = asset_obj.infrastructure_type

    print(f"[AI ROUTER] Ingested asset_id={asset_id}, incoming type='{infrastructure_type}' -> resolved_infra_type='{resolved_infra_type}'")

    parsed_crop = None
    if crop_box:
        try:
            parsed_crop = json.loads(crop_box)
        except Exception:
            parsed_crop = None

    try:
        results = engine.infer(
            str(image_disk_path),
            pixel_scale_mm=pixel_scale_mm,
            asset_id=asset_id,
            infrastructure_type=resolved_infra_type,
            rotate_deg=rotate_deg,
            crop_box=parsed_crop,
            shadow_reduction=shadow_reduction,
            perspective_correct=perspective_correct,
            tile_large=tile_large,
        )
    except Exception as e:
        print(f"[AI ROUTER] Execution failure: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI Inference pipeline execution failed: {str(e)}"
        )

    # Log to audit trail
    audit = AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{user.id}",
        user_name=user.full_name,
        user_role=user.role,
        action="AI Damage Inference Executed",
        entity_type="AIModel",
        entity_id=results.get("active_detection_model", results["model_version"]),
        details=f"Inference performed on {os.path.basename(str(image_disk_path))} [Category: {results.get('infrastructure_type', 'General')}]: Defect={results['has_defect']}, Type={results['crack_pattern']}, Severity={results['severity']}, Conf={results['confidence_score']}."
    )
    db.add(audit)
    db.commit()

    return results


@router.get("/health")
def ai_engine_health(db: Session = Depends(get_db)):
    """Returns real model loading health, active weights, and registry readiness."""
    engine = InfraScanInferenceEngine.get_instance()
    registered = db.query(AIModelRecord).all()
    return {
        "status": "operational",
        "device": str(engine.device),
        "weights_loaded": {
            "unet": engine.unet_model is not None,
            "classifier": engine.classifier_model is not None,
            "gradcam": engine.explainer is not None,
            "general_yolo": engine.yolo_model is not None,
            "rdd2022_yolo": engine.rdd_model is not None,
        },
        "active_checkpoints": {
            "unet": engine.unet_weights_name,
            "classifier": engine.cls_weights_name,
            "general_yolo": engine.yolo_weights_name,
            "rdd2022_yolo": engine.rdd_weights_name,
        },
        "registered_models_count": len(registered),
        "validated_or_prod_count": sum(1 for m in registered if m.status in ("Production", "Active", "Validated")),
    }


@router.post("/preprocess")
async def preprocess_image_endpoint(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    rotate_deg: float = Form(0.0),
    crop_box: Optional[str] = Form(None),
    shadow_reduction: bool = Form(False),
    perspective_correct: bool = Form(False),
    denoise: bool = Form(True),
    clahe: bool = Form(True),
    sharpen: bool = Form(True),
    tile_large: bool = Form(False),
    exif_correct: bool = Form(True),
    user: User = Depends(get_current_user),
):
    """Non-destructive image preprocessing preview (EXIF orientation, crop, rotate, perspective, shadow reduction, CLAHE, tiling, duplicate check)."""
    engine = InfraScanInferenceEngine.get_instance()
    prep = engine.preprocessing_pipeline

    raw_bytes = None
    filename_hint = "image.jpg"
    if file is not None:
        raw_bytes = await file.read()
        filename_hint = file.filename or "uploaded.jpg"
    elif image_url:
        p = resolve_image_disk_path(image_url)
        if not p.exists():
            raise HTTPException(status_code=404, detail=f"Image file not found: {image_url}")
        raw_bytes = p.read_bytes()
        filename_hint = p.name
    else:
        raise HTTPException(status_code=400, detail="Provide file or image_url for preprocessing.")

    exif_rotated = False
    if exif_correct:
        try:
            bgr_img, exif_rotated = prep.correct_exif_orientation(raw_bytes)
        except Exception:
            nparr = np.frombuffer(raw_bytes, np.uint8)
            bgr_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    else:
        nparr = np.frombuffer(raw_bytes, np.uint8)
        bgr_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if bgr_img is None:
        raise HTTPException(status_code=400, detail="Could not decode image stream.")

    parsed_crop = None
    if crop_box:
        try:
            parsed_crop = json.loads(crop_box)
        except Exception:
            parsed_crop = None

    res = prep.preprocess_full_pipeline(
        bgr_img,
        save_visual=True,
        file_prefix="prep",
        rotate_deg=rotate_deg,
        crop_box=parsed_crop,
        shadow_reduction=shadow_reduction,
        perspective_correct=perspective_correct,
        denoise=denoise,
        clahe=clahe,
        sharpen=sharpen,
    )
    ops = (["EXIF Orientation Correction"] if exif_rotated else []) + res["operations_applied"]
    quality_res = ImageQualityAssessment.evaluate(res["enhanced_bgr"], filename_hint=filename_hint)
    dup_res = prep.check_duplicate_against_directory(bgr_img, [UPLOAD_DIR], raw_bytes=raw_bytes)

    tiles = []
    if tile_large or max(res["enhanced_shape"][:2]) > 1024:
        tiles = prep.generate_tiles(res["enhanced_bgr"], tile_size=512, overlap=64, save_tiles=bool(tile_large))

    return {
        "processed_url": res["processed_url"],
        "original_shape": list(res["original_shape"]),
        "enhanced_shape": list(res["enhanced_shape"]),
        "exif_orientation_corrected": exif_rotated,
        "operations_applied": ops,
        "quality_assessment": quality_res,
        "duplicate_check": dup_res,
        "tile_count": len(tiles),
        "tiles": tiles[:9],
    }

@router.get("/models", response_model=List[AIModelOut])
def list_ai_models(db: Session = Depends(get_db)):
    """Lists registered AI models with verified empirical metrics from training/evaluation reports."""
    models = db.query(AIModelRecord).order_by(AIModelRecord.id.asc()).all()
    existing_keys = {m.model_key for m in models}

    # Ensure only genuinely trained and audited models are seeded if missing
    verified_models = [
        AIModelRecord(
            model_key="resnet18-classifier",
            name="InfraScan ResNet18 Crack Classifier v3.0",
            version="v3.0.1",
            architecture="ResNet18 (ImageNet Transfer Learning, 11.18M params)",
            task="Binary Crack Presence Detection",
            training_dataset="SDNET2018 (39,252 train / 8,408 val / 8,417 test)",
            m_ap50=0.9038,
            dice_score=0.0,
            f1_score=0.7024,
            inference_time_ms=28,
            status="Validated",
            description="ResNet18 classifier trained with WeightedRandomSampler and AdamW. Achieved 90.38% test accuracy, 66.02% crack precision, 75.04% recall, 70.24% crack F1, and 91.97% ROC-AUC on 8,417 untouched SDNET2018 samples.",
            is_benchmark_reference=False
        ),
        AIModelRecord(
            model_key="cnn-sdnet2018",
            name="InfraScan SDNET Concrete Classifier (Baseline)",
            version="v2.0-SDNet",
            architecture="4-Stage Deep CNN with Adaptive Pooling (504K params)",
            task="Binary Crack Presence Detection",
            training_dataset="SDNET2018 (56,077 deduplicated patches)",
            m_ap50=0.7469,
            dice_score=0.0,
            f1_score=0.2675,
            inference_time_ms=12,
            status="Production",
            description="Production baseline rollback classifier evaluated on 8,417 test samples (74.69% accuracy, 23.81% precision, 30.53% recall, 26.75% crack F1).",
            is_benchmark_reference=False
        ),
        AIModelRecord(
            model_key="unet-crackseg",
            name="InfraScan CrackUNet v1.0",
            version="v2.0-CrackSeg",
            architecture="U-Net Encoder-Decoder (482K params, 256x256)",
            task="Pixel-Level Crack Segmentation",
            training_dataset="CrackSeg Multi-Source (11,298 pairs; 1,695 held-out test)",
            m_ap50=0.2871,
            dice_score=0.3907,
            f1_score=0.4158,
            inference_time_ms=38,
            status="Production",
            description="Primary PyTorch U-Net model for civil structural crack pixel segmentation and morphological geometry extraction (mIoU: 28.71%, Dice: 39.07%, F1: 41.58%).",
            is_benchmark_reference=False
        ),
        AIModelRecord(
            model_key="unet-ccss-road",
            name="InfraScan Road-Crack U-Net (CCSS)",
            version="v2.0-CCSS",
            architecture="U-Net Encoder-Decoder (482K params, 256x256)",
            task="Road Crack Pixel Segmentation",
            training_dataset="CCSS Road-Crack Benchmark (721 train / 181 val / 226 test)",
            m_ap50=0.1874,
            dice_score=0.2838,
            f1_score=0.3146,
            inference_time_ms=38,
            status="Validated",
            description="CCSS road-crack benchmark U-Net evaluated on 226 held-out test pairs (mIoU: 18.74%, Dice: 28.38%, Recall: 61.51%, F1: 31.46%).",
            is_benchmark_reference=False
        ),
        AIModelRecord(
            model_key="yolo-crack-general",
            name="InfraScan General Civil Crack YOLOv8n",
            version="v1.0-Baseline",
            architecture="YOLOv8n (3.15M params, 448x448)",
            task="General Civil Crack Localization",
            training_dataset="CrackSeg YOLO Subset (2,000 train / 1,372 val / 1,695 test)",
            m_ap50=0.0399,
            dice_score=0.0,
            f1_score=0.108,
            inference_time_ms=38,
            status="Production",
            description="General civil concrete crack detector dispatched for Bridges, Buildings, Walls, Tunnels, and Dams (Precision: 7.1%, Recall: 22.7%, mAP@50: 3.99% on contour boxes).",
            is_benchmark_reference=False
        ),
        AIModelRecord(
            model_key="rdd2022-yolov8n",
            name="InfraScan RDD2022 YOLOv8n Multi-Class Detector",
            version="v2.0.0",
            architecture="YOLOv8n (5 road damage classes: D00, D10, D20, D40, D44)",
            task="Multi-Class Road Damage Detection",
            training_dataset="RDD2022 Multi-Country (2,500 subset / held-out test split)",
            m_ap50=0.0081,
            dice_score=0.0,
            f1_score=0.033,
            inference_time_ms=58,
            status="Production",
            description="Active road-only distress detector identifying D00 Longitudinal, D10 Transverse, D20 Alligator, D40 Pothole, and D44 Other Corruption (Precision: 64.13%, Recall: 1.70%, mAP@50: 0.81%).",
            is_benchmark_reference=False
        ),
        AIModelRecord(
            model_key="rdd2022-yolov8n-v2",
            name="InfraScan RDD2022 YOLOv8n Finetuned v2.1",
            version="v2.1-Finetuned",
            architecture="YOLOv8n (COCO Pretrained Transfer Learning, 5 classes)",
            task="Multi-Class Road Damage Detection",
            training_dataset="RDD2022 Held-Out Test (5,758 imgs / 9,675 instances)",
            m_ap50=0.1675,
            dice_score=0.0,
            f1_score=0.2456,
            inference_time_ms=40,
            status="Candidate",
            description="Transfer-learned RDD2022 candidate evaluated on 5,758 test images (Precision: 23.37%, Recall: 25.88%, mAP@50: 16.75%).",
            is_benchmark_reference=False
        )
    ]

    new_to_add = [m for m in verified_models if m.model_key not in existing_keys]
    if new_to_add:
        db.add_all(new_to_add)
        db.commit()
        models = db.query(AIModelRecord).order_by(AIModelRecord.id.asc()).all()

    return models

def _resolve_model_record(db: Session, model_id: str) -> Optional[AIModelRecord]:
    clean = str(model_id).strip()
    if clean.isdigit():
        rec = db.query(AIModelRecord).filter(AIModelRecord.id == int(clean)).first()
        if rec:
            return rec
    if clean.startswith("mdl-") and clean[4:].isdigit():
        rec = db.query(AIModelRecord).filter(AIModelRecord.id == int(clean[4:])).first()
        if rec:
            return rec
    return db.query(AIModelRecord).filter(AIModelRecord.model_key == clean).first()

@router.post("/models/{model_id}/validate", response_model=AIModelOut)
def validate_candidate_model(
    model_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["ADMIN"]))
):
    """Marks a Candidate model as empirically Validated after checking non-zero evaluation metrics (Admin only)."""
    target = _resolve_model_record(db, model_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model record not found.")
    if (target.m_ap50 <= 0 and target.dice_score <= 0 and target.f1_score <= 0) or target.is_benchmark_reference:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot validate a model without documented empirical evaluation metrics."
        )
    if target.status in ("Production", "Active"):
        return target
    target.status = "Validated"
    db.add(AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{user.id}",
        user_name=user.full_name,
        user_role=user.role,
        action="AI Model Empirically Validated",
        entity_type="AIModel",
        entity_id=str(target.id),
        details=f"Model '{target.name}' ({target.version}) marked Validated by {user.full_name}."
    ))
    db.commit()
    db.refresh(target)
    return target

@router.post("/models/{model_id}/promote", response_model=AIModelOut)
def promote_model_to_production(
    model_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["ADMIN"]))
):
    """Promotes an empirically Validated or Archived model to Production status (Admin only)."""
    target = _resolve_model_record(db, model_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model record not found.")
    if target.status not in ("Validated", "Production", "Active", "Archived"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unvalidated '{target.status}' model '{target.name}' cannot replace a production model. Run empirical validation first."
        )

    # Archive existing model with same task
    existing_prod = db.query(AIModelRecord).filter(
        AIModelRecord.task == target.task,
        AIModelRecord.status == "Production",
        AIModelRecord.id != target.id
    ).all()
    for m in existing_prod:
        m.status = "Archived"

    target.status = "Production"
    db.commit()
    db.refresh(target)

    audit = AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{user.id}",
        user_name=user.full_name,
        user_role=user.role,
        action="AI Model Promoted to Production",
        entity_type="AIModel",
        entity_id=str(target.id),
        details=f"Model '{target.name}' ({target.version}) promoted to Production by {user.full_name}."
    )
    db.add(audit)
    db.commit()

    return target

@router.post("/models/{model_id}/rollback", response_model=AIModelOut)
def rollback_model_version(
    data: ModelRollbackIn,
    model_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["ADMIN"]))
):
    """Rolls back an operational model to an archived or previous target version (Admin only)."""
    current_model = _resolve_model_record(db, model_id)
    if not current_model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model record not found.")

    target_model = None
    if data.target_version:
        target_model = db.query(AIModelRecord).filter(AIModelRecord.version == data.target_version).first()

    if not target_model:
        target_model = db.query(AIModelRecord).filter(
            AIModelRecord.task == current_model.task,
            AIModelRecord.id != current_model.id
        ).first()
    if not target_model:
        target_model = db.query(AIModelRecord).filter(AIModelRecord.id != current_model.id).first()

    if not target_model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rollback target version '{data.target_version}' not found."
        )

    current_model.status = "Archived"
    target_model.status = "Production"
    db.commit()
    db.refresh(target_model)

    audit = AuditLog(
        timestamp=datetime.now(timezone.utc).isoformat(),
        user_id=f"usr-{user.id}",
        user_name=user.full_name,
        user_role=user.role,
        action="AI Model Version Rolled Back",
        entity_type="AIModel",
        entity_id=str(target_model.id),
        details=f"Model '{current_model.name}' rolled back to version '{target_model.version}' by {user.full_name}."
    )
    db.add(audit)
    db.commit()

    return target_model

@router.get("/evaluation-report")
def get_evaluation_report():
    """Returns genuine empirical model evaluation reports from evaluation_results.json and reports/*.json."""
    reports_dir = Path(__file__).resolve().parent.parent / "ai" / "reports"
    report_files = {
        "resnet18_sdnet": "resnet18_improved_evaluation_report.json",
        "cnn4_sdnet_baseline": "sdnet_evaluation_report.json",
        "crackseg_unet": "crackseg_evaluation_report.json",
        "ccss_unet": "ccss_evaluation_report.json",
        "yolo_crack_baseline": "yolo_baseline_experiment_report.json",
        "rdd2022_yolov8n_v1": "rdd2022_evaluation_report.json",
        "rdd2022_yolov8n_v2_finetuned": "rdd2022_v2_finetuned_test_report.json",
    }
    detailed = {}
    for key, fname in report_files.items():
        fpath = reports_dir / fname
        if fpath.exists():
            try:
                detailed[key] = json.loads(fpath.read_text(encoding="utf-8"))
            except Exception:
                pass

    if EVAL_REPORT_PATH.exists():
        with open(EVAL_REPORT_PATH, "r", encoding="utf-8") as f:
            base = json.load(f)
        if detailed:
            base["detailed_reports"] = detailed
        return base

    if detailed:
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "source": "Genuine empirical evaluation reports on untouched test splits",
            "models": detailed,
        }
    raise HTTPException(status_code=404, detail="Empirical evaluation report files not found on disk.")

@router.get("/training-history")
def get_training_history(db: Session = Depends(get_db)):
    """Returns genuine historical epoch metrics from AI training logs or reports."""
    logs = db.query(ModelTrainingLog).order_by(ModelTrainingLog.id.asc()).all()
    if logs:
        return [
            {
                "model_key": l.model_key,
                "epoch": l.epoch,
                "train_loss": round(l.train_loss, 4),
                "val_loss": round(l.val_loss, 4),
                "mIoU": round(l.metric_score, 4),
                "metric_score": round(l.metric_score, 4),
                "timestamp": l.created_at.isoformat() if l.created_at else None
            }
            for l in logs
        ]

    resnet_report = Path(__file__).resolve().parent.parent / "ai" / "reports" / "resnet18_improved_evaluation_report.json"
    if resnet_report.exists():
        with open(resnet_report, "r") as f:
            data = json.load(f)
            return [
                {
                    "model_key": "resnet18-classifier",
                    "epoch": h["epoch"],
                    "train_loss": h["train_loss"],
                    "val_loss": h["val_loss"],
                    "mIoU": h.get("val_macro_f1", h.get("val_accuracy", 0.0)),
                    "metric_score": h.get("val_accuracy", 0.0)
                }
                for h in data.get("training_history", [])
            ]
    return []
