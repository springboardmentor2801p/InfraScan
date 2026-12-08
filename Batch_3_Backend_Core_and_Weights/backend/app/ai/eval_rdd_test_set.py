"""
InfraScan RDD2022 Multi-Class Damage Detector Evaluation Script
Evaluates the trained YOLOv8n detector on the RDD2022 validation / test split.
Outputs empirical metrics: Precision, Recall, mAP@50, mAP@50:95,
per-class breakdowns, and inference latency.
"""

import os
import sys
import json
import time
from pathlib import Path
from datetime import datetime, timezone

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from ultralytics import YOLO

AI_DIR = Path(__file__).resolve().parent
WEIGHTS_PATH = AI_DIR / "weights" / "rdd2022_yolov8n_production.pt"
DATASET_YAML = AI_DIR / "datasets" / "rdd2022_subset2500.yaml"
REPORT_PATH = AI_DIR / "reports" / "rdd2022_evaluation_report.json"

CLASS_NAMES = [
    "Longitudinal Crack (D00)",
    "Transverse Crack (D10)",
    "Alligator Crack (D20)",
    "Other Corruption (D44)",
    "Pothole (D40)"
]


def run_evaluation(weights_path: Path = WEIGHTS_PATH, yaml_path: Path = DATASET_YAML, split: str = "val"):
    print("=" * 80)
    print("INFRASCAN RDD2022 MULTI-CLASS DAMAGE DETECTOR EVALUATION")
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print(f"Weights Checkpoint: {weights_path}")
    print(f"Dataset YAML: {yaml_path}")
    print(f"Evaluation Split: {split}")
    print("=" * 80)

    if not weights_path.exists():
        raise FileNotFoundError(f"Checkpoint not found at: {weights_path}")
    if not yaml_path.exists():
        raise FileNotFoundError(f"Dataset YAML not found at: {yaml_path}")

    model = YOLO(str(weights_path))

    print("\n[EVAL] Running YOLOv8 validation pass...")
    t0 = time.time()
    results = model.val(
        data=str(yaml_path),
        split=split,
        imgsz=512,
        batch=16,
        workers=8,
        device="cpu",
        plots=False,
        verbose=True
    )
    eval_duration = time.time() - t0

    box = results.box
    precision = float(box.mp)
    recall = float(box.mr)
    map50 = float(box.map50)
    map50_95 = float(box.map)
    speed = results.speed

    per_class = {}
    if hasattr(box, "p") and len(box.p) == 5:
        for idx, name in enumerate(CLASS_NAMES):
            per_class[name] = {
                "precision": round(float(box.p[idx]), 4),
                "recall": round(float(box.r[idx]), 4),
                "mAP50": round(float(box.ap50[idx]), 4),
                "mAP50_95": round(float(box.ap[idx]), 4)
            }

    print("\n" + "=" * 80)
    print("EMPIRICAL EVALUATION RESULTS SUMMARY")
    print("=" * 80)
    print(f"  Precision:       {precision:.4f} ({precision * 100:.2f}%)")
    print(f"  Recall:          {recall:.4f} ({recall * 100:.2f}%)")
    print(f"  mAP@50:          {map50:.4f} ({map50 * 100:.2f}%)")
    print(f"  mAP@50:95:       {map50_95:.4f} ({map50_95 * 100:.2f}%)")
    print(f"  Inference Speed: {speed.get('inference', 0.0):.2f} ms/image")
    print(f"  Total Eval Time: {eval_duration:.2f}s")
    print("-" * 80)
    print("  Per-Class Metrics:")
    for cname, cmetrics in per_class.items():
        print(f"    - {cname.ljust(30)}: P={cmetrics['precision']:.4f}, R={cmetrics['recall']:.4f}, mAP50={cmetrics['mAP50']:.4f}, mAP50-95={cmetrics['mAP50_95']:.4f}")
    print("=" * 80)

    report_payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model_architecture": "YOLOv8n (5 damage classes)",
        "model_key": "rdd2022_yolov8n_detector",
        "checkpoint_file": weights_path.name,
        "evaluation_split": split,
        "classes": {idx: name for idx, name in enumerate(CLASS_NAMES)},
        "evaluation_metrics": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "mAP50": round(map50, 4),
            "mAP50_95": round(map50_95, 4),
            "per_class": per_class,
            "speed_per_image_ms": {k: round(v, 2) for k, v in speed.items()}
        }
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report_payload, f, indent=2)

    print(f"\n[REPORT UPDATED] Serialized report saved to: {REPORT_PATH}")
    return report_payload


if __name__ == "__main__":
    split_arg = "test" if "--test" in sys.argv or "test" in sys.argv else "val"
    custom_weights = None
    custom_report = None
    for i, arg in enumerate(sys.argv):
        if arg == "--weights" and i + 1 < len(sys.argv):
            custom_weights = Path(sys.argv[i + 1])
        elif arg == "--report" and i + 1 < len(sys.argv):
            custom_report = Path(sys.argv[i + 1])

    w_path = custom_weights if custom_weights else WEIGHTS_PATH
    if custom_report:
        REPORT_PATH = custom_report
    run_evaluation(weights_path=w_path, split=split_arg)
