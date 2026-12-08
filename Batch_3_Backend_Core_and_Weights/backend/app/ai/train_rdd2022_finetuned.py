"""
InfraScan RDD2022 YOLOv8n Multi-Class Damage Detector Fine-Tuning Script
Stage 1 Improvement: Fine-tunes YOLOv8n using COCO pretrained weights on the 2,500-image RDD2022 subset.

Classes:
0: Longitudinal Crack (D00)
1: Transverse Crack (D10)
2: Alligator Crack (D20)
3: Other Corruption (D44)
4: Pothole (D40)

Preserves ALL existing checkpoints:
- experimental_crack_yolov8n_baseline.pt (untouched)
- rdd2022_yolov8n_production.pt (untouched)

Saves new candidate checkpoint to:
- backend/app/ai/weights/rdd2022_yolov8n_v2_finetuned.pt

Evaluates on validation split for model selection before test evaluation.
"""

import os
import sys
import time
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
import torch

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from ultralytics import YOLO

RANDOM_SEED = 42
EPOCHS = 3
BATCH_SIZE = 16
IMGSZ = 512
DEVICE = "cpu"

AI_DIR = Path(__file__).resolve().parent
WEIGHTS_DIR = AI_DIR / "weights"
REPORTS_DIR = AI_DIR / "reports"
DATASETS_DIR = AI_DIR / "datasets"
WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

YAML_PATH = DATASETS_DIR / "rdd2022_subset2500.yaml"
PRETRAINED_WEIGHTS = WEIGHTS_DIR / "yolov8n_coco_pretrained.pt"
OUTPUT_WEIGHTS_PATH = WEIGHTS_DIR / "rdd2022_yolov8n_v2_finetuned.pt"
VAL_REPORT_PATH = REPORTS_DIR / "rdd2022_v2_finetuned_val_report.json"
EXP_DIR = AI_DIR / "experiments" / "rdd2022_yolov8n_v2_finetuned"
EXP_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = [
    "Longitudinal Crack (D00)",
    "Transverse Crack (D10)",
    "Alligator Crack (D20)",
    "Other Corruption (D44)",
    "Pothole (D40)"
]


def train_and_evaluate_validation():
    print("=" * 80)
    print("INFRASCAN: RDD2022 YOLOV8n PRETRAINED FINE-TUNING PIPELINE (STAGE 1)")
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print(f"Random Seed: {RANDOM_SEED} | Epochs: {EPOCHS} | Batch Size: {BATCH_SIZE} | ImgSz: {IMGSZ}")
    print(f"Device: {DEVICE} (PyTorch: {torch.__version__}, CUDA available: {torch.cuda.is_available()})")
    print(f"Pretrained Weights: {PRETRAINED_WEIGHTS}")
    print(f"Dataset YAML: {YAML_PATH}")
    print(f"Target Checkpoint: {OUTPUT_WEIGHTS_PATH}")
    print("=" * 80)

    assert PRETRAINED_WEIGHTS.exists(), f"Pretrained weights missing at {PRETRAINED_WEIGHTS}"
    assert YAML_PATH.exists(), f"Dataset YAML missing at {YAML_PATH}"

    start_time = time.time()

    # 1. Initialize YOLOv8n from COCO pretrained weights
    print("\n[STAGE 1.1] Loading pretrained YOLOv8n weights...")
    model = YOLO(str(PRETRAINED_WEIGHTS))

    # 2. Fine-tune on the 2,500-image subset
    print(f"\n[STAGE 1.2] Starting CPU Fine-Tuning for {EPOCHS} epochs on 2,500 images (batch={BATCH_SIZE})...")
    train_results = model.train(
        data=str(YAML_PATH),
        epochs=EPOCHS,
        batch=BATCH_SIZE,
        imgsz=IMGSZ,
        device=DEVICE,
        seed=RANDOM_SEED,
        project=str(EXP_DIR),
        name="run_finetuned_v2",
        exist_ok=True,
        plots=True,
        verbose=True,
        workers=8
    )

    training_duration = time.time() - start_time
    print(f"\n[STAGE 1.2 COMPLETE] Training completed in {training_duration:.2f}s ({training_duration / 60:.2f} mins).")

    # 3. Locate best checkpoint and copy to separate candidate weights path
    best_pt = EXP_DIR / "run_finetuned_v2" / "weights" / "best.pt"
    if not best_pt.exists():
        best_pt = EXP_DIR / "run_finetuned_v2" / "weights" / "last.pt"

    assert best_pt.exists(), f"Trained weights not found at {best_pt}"
    shutil.copy2(str(best_pt), str(OUTPUT_WEIGHTS_PATH))
    print(f"\n[STAGE 1.3] Candidate checkpoint saved to: {OUTPUT_WEIGHTS_PATH} ({OUTPUT_WEIGHTS_PATH.stat().st_size:,} bytes)")

    # 4. Rigorous Evaluation on the Validation Split (for Model Selection)
    print("\n[STAGE 1.4] Evaluating candidate model on RDD2022 validation split (500 samples)...")
    eval_model = YOLO(str(OUTPUT_WEIGHTS_PATH))

    val_metrics = eval_model.val(
        data=str(YAML_PATH),
        split="val",
        imgsz=IMGSZ,
        batch=BATCH_SIZE,
        device=DEVICE,
        plots=False,
        verbose=True,
        workers=8
    )

    box = val_metrics.box
    precision = float(box.mp)
    recall = float(box.mr)
    map50 = float(box.map50)
    map50_95 = float(box.map)
    speed_ms = val_metrics.speed

    per_class_metrics = {}
    if hasattr(box, "p") and len(box.p) == 5:
        for idx, cname in enumerate(CLASS_NAMES):
            per_class_metrics[cname] = {
                "precision": round(float(box.p[idx]), 4),
                "recall": round(float(box.r[idx]), 4),
                "mAP50": round(float(box.ap50[idx]), 4),
                "mAP50_95": round(float(box.ap[idx]), 4)
            }

    print("\n--- Candidate Model Validation Metrics ---")
    print(f"  Precision:       {precision:.4f} ({precision * 100:.2f}%)")
    print(f"  Recall:          {recall:.4f} ({recall * 100:.2f}%)")
    print(f"  mAP@50:          {map50:.4f} ({map50 * 100:.2f}%)")
    print(f"  mAP@50:95:       {map50_95:.4f} ({map50_95 * 100:.2f}%)")
    print(f"  Inference Speed: {speed_ms['inference']:.2f} ms/image")

    report_data = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model_architecture": "YOLOv8n (nano, 5 classes, pretrained transfer learning)",
        "model_key": "rdd2022_yolov8n_v2_finetuned",
        "checkpoint_file": OUTPUT_WEIGHTS_PATH.name,
        "checkpoint_path": str(OUTPUT_WEIGHTS_PATH),
        "random_seed": RANDOM_SEED,
        "base_weights": PRETRAINED_WEIGHTS.name,
        "evaluation_split": "val",
        "evaluation_samples": 500,
        "training_configuration": {
            "epochs": EPOCHS,
            "batch_size": BATCH_SIZE,
            "image_size": IMGSZ,
            "training_samples": 2500,
            "validation_samples": 500,
            "duration_seconds": round(training_duration, 2),
            "duration_minutes": round(training_duration / 60, 2)
        },
        "evaluation_metrics": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "mAP50": round(map50, 4),
            "mAP50_95": round(map50_95, 4),
            "per_class": per_class_metrics,
            "speed_per_image_ms": {k: round(v, 2) for k, v in speed_ms.items()}
        }
    }

    with open(VAL_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)

    print(f"\n[REPORT SAVED] Validation report saved to: {VAL_REPORT_PATH}")
    print("=" * 80)
    return report_data


if __name__ == "__main__":
    train_and_evaluate_validation()
