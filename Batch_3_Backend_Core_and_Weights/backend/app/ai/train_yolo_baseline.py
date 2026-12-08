import os
import sys
import json
import time
import shutil
from pathlib import Path
import torch
import torchvision
import ultralytics
from ultralytics import YOLO

# Paths
AI_DIR = Path(__file__).resolve().parent
BACKEND_DIR = AI_DIR.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

DATASET_YAML = AI_DIR / "datasets" / "yolo_crack" / "crack_yolo_subset2000.yaml"
SUBSET_MANIFEST = PROJECT_ROOT / "docs" / "milestone1_pipeline" / "manifests" / "crackseg_yolo_train_subset2000_manifest.csv"
EXPERIMENTS_DIR = AI_DIR / "experiments" / "yolo_baseline_subset2000"
REPORTS_DIR = AI_DIR / "reports"
WEIGHTS_DIR = AI_DIR / "weights"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)
WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)

EXPERIMENT_WEIGHTS_PATH = WEIGHTS_DIR / "experimental_crack_yolov8n_baseline.pt"
REPORT_SAVE_PATH = REPORTS_DIR / "yolo_baseline_experiment_report.json"

# Fixed Hyperparameters
SEED = 42
EPOCHS = 5
BATCH_SIZE = 16
IMGSZ = 448
DEVICE = "cpu"
OPTIMIZER = "AdamW"


def run_yolo_baseline_experiment():
    print("=" * 80)
    print("   INFRASCAN MILESTONE 2: YOLOv8n EXPERIMENTAL CRACK DETECTION BASELINE")
    print("=" * 80)
    print(f"Timestamp:             {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")
    print(f"Random Seed:           {SEED}")
    print(f"Architecture:          YOLOv8n (randomly initialized from yolov8n.yaml)")
    print(f"Pretrained Weights:    NONE (trained from scratch)")
    print(f"Dataset Descriptor:    {DATASET_YAML}")
    print(f"Subset Manifest:       {SUBSET_MANIFEST}")
    print(f"Training Split:        2,000 images (stratified subset)")
    print(f"Validation Split:      1,372 images (full validation set)")
    print(f"Holdout Test Split:    1,695 images (untouched test set)")
    print(f"Epochs:                {EPOCHS}")
    print(f"Batch Size:            {BATCH_SIZE}")
    print(f"Image Size:            {IMGSZ}x{IMGSZ}")
    print(f"Optimizer:             {OPTIMIZER}")
    print(f"Compute Device:        {DEVICE}")
    print(f"Experiment Output Dir: {EXPERIMENTS_DIR}")
    print("=" * 80)

    assert DATASET_YAML.exists(), f"Dataset config missing: {DATASET_YAML}"
    assert SUBSET_MANIFEST.exists(), f"Subset manifest missing: {SUBSET_MANIFEST}"

    t_start = time.time()

    # 1. Model Initialization
    print("\n--- [1/4] Initializing YOLOv8n Architecture from YAML (Zero Pretrained Weights) ---")
    model = YOLO("yolov8n.yaml")
    param_count = sum(p.numel() for p in model.model.parameters())
    print(f"  Initialized model task: {model.task}")
    print(f"  Total Parameter Count:  {param_count:,}")

    # 2. Training Loop
    print(f"\n--- [2/4] Training YOLOv8n Baseline for {EPOCHS} Epochs on {DEVICE} ---")
    run_output_dir = EXPERIMENTS_DIR / "run_yolov8n_subset2000"
    
    train_results = model.train(
        data=str(DATASET_YAML),
        epochs=EPOCHS,
        batch=BATCH_SIZE,
        imgsz=IMGSZ,
        device=DEVICE,
        optimizer=OPTIMIZER,
        seed=SEED,
        project=str(EXPERIMENTS_DIR),
        name="run_yolov8n_subset2000",
        exist_ok=True,
        workers=0,
        plots=True,
        val=True,
        save=True,
        verbose=True
    )

    training_duration_s = round(time.time() - t_start, 2)
    print(f"\nTraining completed in {training_duration_s}s (~{training_duration_s/60:.2f} mins).")

    # Locate best checkpoint
    best_pt = run_output_dir / "weights" / "best.pt"
    last_pt = run_output_dir / "weights" / "last.pt"
    assert best_pt.exists() or last_pt.exists(), "No checkpoint was saved during training!"
    target_pt = best_pt if best_pt.exists() else last_pt
    print(f"Best checkpoint found at: {target_pt}")

    # Copy checkpoint to weights directory with clearly designated experimental name
    shutil.copy2(target_pt, EXPERIMENT_WEIGHTS_PATH)
    print(f"Saved experimental checkpoint to: {EXPERIMENT_WEIGHTS_PATH}")

    # 3. Final Evaluation on Isolated Holdout Test Set (1,695 images)
    print("\n--- [3/4] Final Evaluation on Untouched Isolated Test Set (1,695 images) ---")
    eval_model = YOLO(str(EXPERIMENT_WEIGHTS_PATH))
    
    test_eval = eval_model.val(
        data=str(DATASET_YAML),
        split="test",
        imgsz=IMGSZ,
        batch=BATCH_SIZE,
        device=DEVICE,
        plots=True,
        project=str(EXPERIMENTS_DIR),
        name="test_eval",
        exist_ok=True,
        workers=0
    )

    # Extract test metrics
    p = float(test_eval.box.mp) if hasattr(test_eval.box, 'mp') else float(test_eval.box.p[0])
    r = float(test_eval.box.mr) if hasattr(test_eval.box, 'mr') else float(test_eval.box.r[0])
    map50 = float(test_eval.box.map50)
    map50_95 = float(test_eval.box.map)
    speed_ms = test_eval.speed if hasattr(test_eval, 'speed') else {}

    print(f"  Test Precision (mp): {p:.4f}")
    print(f"  Test Recall (mr):    {r:.4f}")
    print(f"  Test mAP@0.50:       {map50:.4f}")
    print(f"  Test mAP@0.50:0.95:  {map50_95:.4f}")
    print(f"  Inference Speed:     {speed_ms}")

    # 4. Generate Sample Prediction Visualizations on Sample Images
    print("\n--- [4/4] Generating Sample Detection Visualizations ---")
    pred_dir = EXPERIMENTS_DIR / "prediction_samples"
    pred_dir.mkdir(parents=True, exist_ok=True)
    
    test_img_dir = AI_DIR / "datasets" / "yolo_crack" / "images" / "test"
    sample_images = sorted(list(test_img_dir.glob("*.jpg")))[:6]
    sample_preds = []

    for simg in sample_images:
        preds = eval_model.predict(
            source=str(simg),
            conf=0.25,
            device=DEVICE,
            save=True,
            project=str(pred_dir),
            name="preds",
            exist_ok=True
        )
        sample_preds.append(simg.name)

    # 5. Verify Checkpoint Loadability
    print("\nVerifying that experimental checkpoint can be loaded and run independently...")
    verify_m = YOLO(str(EXPERIMENT_WEIGHTS_PATH))
    dummy_x = torch.randn(1, 3, IMGSZ, IMGSZ)
    test_out = verify_m.model(dummy_x)
    print("Checkpoint load and dummy inference verification: PASSED!")

    # 6. Structured Experiment Report
    total_time = round(time.time() - t_start, 2)
    report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "stage": "Stage 4 - YOLO Baseline Training and Evaluation (Option B)",
        "model_architecture": "YOLOv8n (nano)",
        "parameter_count": param_count,
        "initialization": "Random initialization from yolov8n.yaml (Zero pretrained weights)",
        "weights_saved_path": str(EXPERIMENT_WEIGHTS_PATH),
        "experiment_dir": str(EXPERIMENTS_DIR),
        "random_seed": SEED,
        "environment": {
            "python_executable": sys.executable,
            "python_version": sys.version.split()[0],
            "torch_version": torch.__version__,
            "torchvision_version": torchvision.__version__,
            "ultralytics_version": ultralytics.__version__,
            "device": DEVICE
        },
        "dataset_configuration": {
            "yaml_path": str(DATASET_YAML),
            "subset_manifest": str(SUBSET_MANIFEST),
            "train_samples": 2000,
            "val_samples": 1372,
            "test_samples": 1695,
            "sampling_method": "Deterministic stratified sampling (seed=42) by dataset_prefix and defect status"
        },
        "hyperparameters": {
            "epochs": EPOCHS,
            "batch_size": BATCH_SIZE,
            "image_size": [IMGSZ, IMGSZ],
            "optimizer": OPTIMIZER,
            "device": DEVICE
        },
        "training_duration_seconds": training_duration_s,
        "final_test_metrics": {
            "precision": round(p, 4),
            "recall": round(r, 4),
            "mAP50": round(map50, 4),
            "mAP50_95": round(map50_95, 4),
            "speed_per_image_ms": speed_ms,
            "test_samples_evaluated": 1695
        },
        "methodology_disclaimers": {
            "ground_truth_nature": "Contour-derived synthetic bounding boxes (T=128, min_area=30px), NOT manual ground-truth boxes.",
            "metrics_meaning": "Metrics measure detection agreement with synthetic bounding boxes. They do not establish real-world crack-detection accuracy on manual annotations.",
            "training_subset": "Trained on a representative stratified 2,000-image subset rather than the full 8,113-image pool.",
            "production_status": "RESEARCH BASELINE ONLY. Model is saved separately and NOT integrated into the production inference engine."
        },
        "sample_prediction_images": sample_preds
    }

    with open(REPORT_SAVE_PATH, "w", encoding="utf-8") as rf:
        json.dump(report, rf, indent=2)

    print(f"\n[DONE] Full experiment report written to: {REPORT_SAVE_PATH}")
    print(f"Total Experiment Time: {total_time}s (~{total_time/60:.2f} mins)")
    print("=" * 80)
    return report


if __name__ == "__main__":
    run_yolo_baseline_experiment()
