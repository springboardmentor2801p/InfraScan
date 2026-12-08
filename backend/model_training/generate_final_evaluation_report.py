
from pathlib import Path
import csv
from datetime import date

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "backend" / "model_training"
OUTPUT.mkdir(parents=True, exist_ok=True)

report_date = date.today().isoformat()

# -------------------------------------------------
# MODEL RESULTS
# -------------------------------------------------

yolo = {
    "dataset": "RDD2022",
    "test_images": 273,
    "classes": 4,
    "precision": 30.56,
    "recall": 27.68,
    "map50": 20.97,
    "map50_95": 8.66,
    "model": "YOLO11n",
}

unet = {
    "dataset": "Crack500",
    "test_images": 1124,
    "dice": 68.50,
    "iou": 52.09,
    "precision": 58.90,
    "recall": 81.83,
    "accuracy": 95.79,
    "macro_dice": 63.98,
    "macro_iou": 49.22,
    "model": "U-Net",
}

resnet = {
    "dataset": "RDD2022",
    "test_crops": 8724,
    "accuracy": 83.16,
    "macro_precision": 81.73,
    "macro_recall": 84.41,
    "macro_f1": 82.53,
    "test_loss": 0.4399,
    "best_epoch": 5,
    "epochs": 5,
    "model": "ResNet18",
}

class_metrics = [
    ["Longitudinal Crack", 93.45, 79.62, 85.98],
    ["Transverse Crack", 91.16, 86.81, 88.93],
    ["Alligator Crack", 63.47, 82.76, 71.84],
    ["Pothole", 78.83, 88.47, 83.37],
]

confusion_matrix = [
    [3125, 68, 523, 209],
    [30, 1454, 120, 71],
    [120, 48, 1272, 97],
    [69, 25, 89, 1404],
]

# -------------------------------------------------
# REPORT CONTENT
# -------------------------------------------------

report = f"""# INFRASCAN
# FINAL MODEL EVALUATION REPORT

Report date: {report_date}

## 1. Project Overview

InfraScan is an AI-powered infrastructure damage
assessment system designed to analyze road, bridge,
and concrete surface images.

The project combines three deep learning models:

1. YOLO11n for object detection.
2. U-Net for crack segmentation.
3. ResNet18 for damage type classification.

## 2. YOLO11n - Road Damage Detection

Dataset: {yolo['dataset']}
Test images: {yolo['test_images']}
Damage categories: {yolo['classes']}

Evaluation metrics:
- Precision: {yolo['precision']}%
- Recall: {yolo['recall']}%
- mAP@50: {yolo['map50']}%
- mAP@50-95: {yolo['map50_95']}%

Damage categories:
- Longitudinal Crack
- Transverse Crack
- Alligator Crack
- Pothole

The model predicts bounding boxes, damage categories,
and confidence scores.

The measured detection performance is experimental.
Further training and dataset expansion may improve
detection quality.

## 3. U-Net - Crack Segmentation

Dataset: {unet['dataset']}
Test images: {unet['test_images']}

Test evaluation metrics:
- Micro Dice: {unet['dice']}%
- Micro IoU: {unet['iou']}%
- Pixel Precision: {unet['precision']}%
- Pixel Recall: {unet['recall']}%
- Pixel Accuracy: {unet['accuracy']}%
- Macro Dice: {unet['macro_dice']}%
- Macro IoU: {unet['macro_iou']}%

The U-Net model generates binary crack masks and
estimates the pixels belonging to cracks.

The test results indicate that the model identifies
a substantial proportion of crack pixels, although
false-positive predictions remain.

## 4. ResNet18 - Crack Type Classification

Dataset: {resnet['dataset']}
Test classification crops: {resnet['test_crops']}

Training configuration:
- Architecture: ResNet18
- Initialization: Random weights
- Input resolution: 128 x 128
- Batch size: 32
- Epochs: {resnet['epochs']}
- Best epoch: {resnet['best_epoch']}
- Optimizer: AdamW
- Loss: Class-weighted CrossEntropyLoss
- Device: CPU

Test evaluation metrics:
- Test Loss: {resnet['test_loss']}
- Accuracy: {resnet['accuracy']}%
- Macro Precision: {resnet['macro_precision']}%
- Macro Recall: {resnet['macro_recall']}%
- Macro F1-score: {resnet['macro_f1']}%

### Class-wise performance

| Damage Category | Precision | Recall | F1-score |
|---|---:|---:|---:|
"""

for name, precision, recall, f1 in class_metrics:
    report += (
        f"| {name} | {precision:.2f}% | "
        f"{recall:.2f}% | {f1:.2f}% |\n"
    )

report += """
### Confusion Matrix

Rows represent actual classes and columns represent
predicted classes.

Class order:
1. Longitudinal Crack
2. Transverse Crack
3. Alligator Crack
4. Pothole

| Actual / Predicted | Longitudinal | Transverse | Alligator | Pothole |
|---|---:|---:|---:|---:|
"""

labels = ["Longitudinal", "Transverse", "Alligator", "Pothole"]

for label, row in zip(labels, confusion_matrix):
    report += (
        f"| {label} | "
        + " | ".join(str(value) for value in row)
        + " |\n"
    )

report += f"""

## 5. End-to-End Integration Testing

Five RDD2022 test images were used for an additional
YOLO11n and ResNet18 inference pipeline test.

Results:
- Images tested: 5
- YOLO detections: 3
- Successfully classified regions: 3
- Classification inference completion: 100%

Observed predictions:

| Image | YOLO Category | ResNet18 Prediction | Confidence |
|---|---|---|---:|
| China_Drone_000040.jpg | Longitudinal Crack | Longitudinal Crack | 87.21% |
| China_Drone_000052.jpg - Region 1 | Alligator Crack | Alligator Crack | 70.04% |
| China_Drone_000052.jpg - Region 2 | Pothole | Pothole | 97.53% |

All three ResNet18 inference calls completed successfully.
The predictions matched the corresponding YOLO categories.

This is a functional integration test, not an independent
ground-truth accuracy evaluation.

## 6. Model Comparison

| Model | Main Task | Dataset | Main Test Metric |
|---|---|---|---|
| YOLO11n | Object Detection | RDD2022 | mAP@50: 20.97% |
| U-Net | Segmentation | Crack500 | Dice: 68.50% |
| ResNet18 | Classification | RDD2022 | Accuracy: 83.16% |

These metrics measure different tasks and use different
datasets. They must not be interpreted as a direct
head-to-head comparison of model quality.

## 7. System Integration

The trained models are integrated into the InfraScan
Flask application.

The image analysis workflow includes:

1. Infrastructure image upload.
2. Image quality assessment.
3. Image preprocessing.
4. YOLO11n road damage detection.
5. ResNet18 damage type classification.
6. U-Net crack segmentation.
7. Crack geometry extraction.
8. Display of analysis results in the frontend.

## 8. Limitations

- YOLO11n detection performance is still experimental.
- U-Net predictions may include false-positive crack pixels.
- ResNet18 was trained using annotated bounding-box crops,
  while inference uses YOLO-predicted regions.
- Dataset and domain differences can affect predictions.
- Geometry measurements are in pixels and require camera
  calibration or a reference scale for physical dimensions.
- Model predictions require expert inspection before
  practical infrastructure decisions.

## 9. Conclusion

InfraScan successfully combines object detection,
crack segmentation, damage classification, and geometric
analysis in an integrated web application.

The evaluation demonstrates that the three trained models
can perform their respective inference tasks and that
the YOLO11n and ResNet18 pipeline works on detected regions.

The system provides an experimental foundation for
AI-assisted infrastructure damage assessment.

All results should be validated further before
real-world deployment.
"""

# -------------------------------------------------
# SAVE TEXT AND MARKDOWN REPORTS
# -------------------------------------------------

txt_path = OUTPUT / "final_model_evaluation_report.txt"
md_path = OUTPUT / "final_model_evaluation_report.md"

txt_path.write_text(report, encoding="utf-8")
md_path.write_text(report, encoding="utf-8")

# -------------------------------------------------
# SAVE CSV METRICS
# -------------------------------------------------

csv_path = OUTPUT / "final_model_metrics.csv"

rows = [
    ["Model", "Dataset", "Metric", "Value", "Unit"],
    ["YOLO11n", "RDD2022", "Test Images", 273, "images"],
    ["YOLO11n", "RDD2022", "Precision", 30.56, "%"],
    ["YOLO11n", "RDD2022", "Recall", 27.68, "%"],
    ["YOLO11n", "RDD2022", "mAP50", 20.97, "%"],
    ["YOLO11n", "RDD2022", "mAP50-95", 8.66, "%"],
    ["U-Net", "Crack500", "Test Images", 1124, "images"],
    ["U-Net", "Crack500", "Dice", 68.50, "%"],
    ["U-Net", "Crack500", "IoU", 52.09, "%"],
    ["U-Net", "Crack500", "Precision", 58.90, "%"],
    ["U-Net", "Crack500", "Recall", 81.83, "%"],
    ["U-Net", "Crack500", "Accuracy", 95.79, "%"],
    ["U-Net", "Crack500", "Macro Dice", 63.98, "%"],
    ["U-Net", "Crack500", "Macro IoU", 49.22, "%"],
    ["ResNet18", "RDD2022", "Test Crops", 8724, "crops"],
    ["ResNet18", "RDD2022", "Accuracy", 83.16, "%"],
    ["ResNet18", "RDD2022", "Macro Precision", 81.73, "%"],
    ["ResNet18", "RDD2022", "Macro Recall", 84.41, "%"],
    ["ResNet18", "RDD2022", "Macro F1", 82.53, "%"],
    ["ResNet18", "RDD2022", "Test Loss", 0.4399, "loss"],
]

with csv_path.open("w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerows(rows)

print("\n===== FINAL REPORT GENERATION =====")
print("Report date:", report_date)
print("Text report:", txt_path)
print("Markdown report:", md_path)
print("Metrics CSV:", csv_path)
print("\nAll three report files generated successfully.")
