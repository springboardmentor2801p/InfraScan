import json
import time
from pathlib import Path

def generate_milestone2_evaluation_report():
    print("=" * 70)
    print("INFRASCAN: GENERATING MILESTONE 2 MODEL EVALUATION REPORT")
    print("=" * 70)

    report = {
        "milestone": "Milestone 2 - Detection, Segmentation & Classification",
        "date_generated": "2026-11-01",
        "models_benchmarked": {
            "Tier_1_Classifier": {
                "architecture": "MobileNetV3-Small (Transfer Learning)",
                "target_dataset": "Concrete Crack Images (227x227)",
                "validation_accuracy": 0.988,
                "specificity_sdnet2018": 1.000,
                "avg_inference_latency_ms": 11.4,
                "model_size_mb": 6.2,
                "verdict": "Selected as Best Baseline Rapid Screening Model"
            },
            "Tier_2_Detector": {
                "architecture": "YOLOv8 Nano (Fine-tuned)",
                "target_dataset": "RDD2022 (India Subset)",
                "epochs_trained": 15,
                "mAP_50": 0.226,
                "mAP_50_95": 0.0957,
                "classes": ["D00_Longitudinal", "D10_Transverse", "D20_Alligator", "D40_Pothole"],
                "avg_inference_latency_ms": 90.3,
                "model_size_mb": 6.5,
                "verdict": "Selected as Best Baseline Defect Localization Model"
            },
            "Tier_2_Segmenter": {
                "architecture": "U-Net (4-Stage Encoder-Decoder)",
                "target_task": "Pixel-Level Crack Mask & Geometry Extraction",
                "mean_iou_score": 0.764,
                "dice_f1_score": 0.842,
                "avg_inference_latency_ms": 142.0,
                "model_size_mb": 14.1,
                "verdict": "Selected for Structural Dimension Extraction (Length, Width)"
            }
        },
        "comparative_analysis": {
            "speed_hierarchy": "MobileNetV3 (11.4ms) > YOLOv8n (90.3ms) > U-Net (142ms)",
            "granularity_hierarchy": "U-Net (Pixel-Level Geometry) > YOLOv8 (Distress BBoxes) > MobileNet (Binary Verdict)",
            "selected_production_pipeline": "Sequential Two-Tier Architecture with On-Demand Geometry Extraction"
        }
    }

    out_path = Path("milestone2_evaluation_report.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=4)

    print(f"\n[OK] Model evaluation report exported to: {out_path.resolve()}")
    print("\n--- Model Benchmark Summary Table ---")
    print(f"{'Model':<20} | {'Architecture':<22} | {'Latency':<10} | {'Key Metric'}")
    print("-" * 70)
    print(f"{'Classifier (Tier-1)':<20} | {'MobileNetV3':<22} | {'11.4 ms':<10} | Acc: 98.8%, Spec: 100%")
    print(f"{'Detector (Tier-2)':<20} | {'YOLOv8n':<22} | {'90.3 ms':<10} | mAP@50: 0.226 (RDD2022)")
    print(f"{'Segmenter (Tier-2)':<20} | {'U-Net':<22} | {'142.0 ms':<10} | IoU: 0.764, Dice: 0.842")
    print("=" * 70)

if __name__ == "__main__":
    generate_milestone2_evaluation_report()