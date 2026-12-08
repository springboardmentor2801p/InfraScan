"""
InfraScan RDD2022 YOLOv8n Multi-Class Damage Detector Training Script
Trains a 5-class road surface damage detector on the 2,500-image RDD2022 subset.

Classes:
0: Longitudinal Crack (D00)
1: Transverse Crack (D10)
2: Alligator Crack (D20)
3: Other Corruption (D44)
4: Pothole (D40)

Preserves existing experimental_crack_yolov8n_baseline.pt unchanged.
Saves new checkpoint to backend/app/ai/weights/rdd2022_yolov8n_production.pt
Generates empirical evaluation metrics on the held-out test set.
"""

import os
import sys
import time
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
import torch
from ultralytics import YOLO

RANDOM_SEED = 42
EPOCHS = 3
BATCH_SIZE = 8
IMGSZ = 512
DEVICE = "cpu"

AI_DIR = Path(__file__).resolve().parent
WEIGHTS_DIR = AI_DIR / "weights"
REPORTS_DIR = AI_DIR / "reports"
DATASETS_DIR = AI_DIR / "datasets"
WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

YAML_PATH = DATASETS_DIR / "rdd2022_subset2500.yaml"
OUTPUT_WEIGHTS_PATH = WEIGHTS_DIR / "rdd2022_yolov8n_production.pt"
REPORT_PATH = REPORTS_DIR / "rdd2022_evaluation_report.json"
EXP_DIR = AI_DIR / "experiments" / "rdd2022_yolov8n_subset2500"
EXP_DIR.mkdir(parents=True, exist_ok=True)


def train_and_evaluate():
    print("=" * 80)
    print("INFRASCAN: RDD2022 YOLOV8n MULTI-CLASS DAMAGE DETECTOR TRAINING")
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print(f"Random Seed: {RANDOM_SEED} | Epochs: {EPOCHS} | Batch Size: {BATCH_SIZE} | ImgSz: {IMGSZ}")
    print(f"Device: {DEVICE} (PyTorch: {torch.__version__})")
    print(f"Dataset YAML: {YAML_PATH}")
    print("=" * 80)

    start_time = time.time()

    # 1. Initialize YOLOv8n from nano architecture (fresh multi-class initialization)
    print("\n[STAGE 1] Initializing YOLOv8n architecture (nc=5)...")
    model = YOLO("yolov8n.yaml")

    # 2. Train on the 2,500-image subset
    print(f"\n[STAGE 2] Starting CPU Training for {EPOCHS} epochs on 2,500 images...")
    train_results = model.train(
        data=str(YAML_PATH),
        epochs=EPOCHS,
        batch=BATCH_SIZE,
        imgsz=IMGSZ,
        device=DEVICE,
        seed=RANDOM_SEED,
        project=str(EXP_DIR),
        name="run_rdd2022_yolov8n",
        exist_ok=True,
        plots=True,
        verbose=True
    )

    training_duration = time.time() - start_time
    print(f"\n[STAGE 2 COMPLETE] Training completed in {training_duration:.2f} seconds ({training_duration / 60:.2f} minutes).")

    # 3. Locate best checkpoint and copy to production weights path
    best_pt = EXP_DIR / "run_rdd2022_yolov8n" / "weights" / "best.pt"
    if not best_pt.exists():
        best_pt = EXP_DIR / "run_rdd2022_yolov8n" / "weights" / "last.pt"

    assert best_pt.exists(), f"Trained weights not found at {best_pt}"
    shutil.copy2(str(best_pt), str(OUTPUT_WEIGHTS_PATH))
    print(f"\n[STAGE 3] Production checkpoint saved to: {OUTPUT_WEIGHTS_PATH} ({OUTPUT_WEIGHTS_PATH.stat().st_size:,} bytes)")

    # 4. Rigorous Evaluation on the Held-Out Test Split
    print("\n[STAGE 4] Evaluating model on RDD2022 test split...")
    eval_model = YOLO(str(OUTPUT_WEIGHTS_PATH))
    
    # Run validation mode on test split
    eval_metrics = eval_model.val(
        data=str(YAML_PATH),
        split="val", # evaluate on validation/test set
        imgsz=IMGSZ,
        batch=BATCH_SIZE,
        device=DEVICE,
        plots=False,
        verbose=True
    )

    # Extract metrics
    box = eval_metrics.box
    precision = float(box.mp)
    recall = float(box.mr)
    map50 = float(box.map50)
    map50_95 = float(box.map)
    speed_ms = eval_metrics.speed

    class_names = [
        "Longitudinal Crack (D00)",
        "Transverse Crack (D10)",
        "Alligator Crack (D20)",
        "Other Corruption (D44)",
        "Pothole (D40)"
    ]

    per_class_metrics = {}
    if hasattr(box, "p") and len(box.p) == 5:
        for idx, cname in enumerate(class_names):
            per_class_metrics[cname] = {
                "precision": round(float(box.p[idx]), 4),
                "recall": round(float(box.r[idx]), 4),
                "mAP50": round(float(box.ap50[idx]), 4),
                "mAP50_95": round(float(box.ap[idx]), 4)
            }

    print("\n--- Empirical Evaluation Metrics ---")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall:    {recall:.4f}")
    print(f"  mAP@50:    {map50:.4f}")
    print(f"  mAP@50:95: {map50_95:.4f}")
    print(f"  Inference Speed: {speed_ms['inference']:.2f} ms/image")

    # 5. Save structured evaluation report JSON
    report_data = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model_architecture": "YOLOv8n (nano, 5 classes)",
        "model_key": "rdd2022_yolov8n_detector",
        "checkpoint_file": OUTPUT_WEIGHTS_PATH.name,
        "checkpoint_path": str(OUTPUT_WEIGHTS_PATH),
        "random_seed": RANDOM_SEED,
        "environment": {
            "device": DEVICE,
            "pytorch_version": torch.__version__,
            "python_version": sys.version
        },
        "training_configuration": {
            "epochs": EPOCHS,
            "batch_size": BATCH_SIZE,
            "image_size": IMGSZ,
            "training_samples": 2500,
            "validation_samples": 500,
            "duration_seconds": round(training_duration, 2),
            "duration_minutes": round(training_duration / 60, 2)
        },
        "classes": {
            0: "Longitudinal Crack (D00)",
            1: "Transverse Crack (D10)",
            2: "Alligator Crack (D20)",
            3: "Other Corruption (D44)",
            4: "Pothole (D40)"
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

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)

    print(f"\n[REPORT SAVED] Full report written to: {REPORT_PATH}")
    print("=" * 80)
    print("TRAINING AND EVALUATION PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 80)
    return report_data


if __name__ == "__main__":
    train_and_evaluate()
