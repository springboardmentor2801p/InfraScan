# INFRASCAN
# FINAL MODEL EVALUATION REPORT

Report date: 2026-11-11

## 1. Project Overview

InfraScan is an AI-powered infrastructure damage
assessment system designed to analyze road, bridge,
and concrete surface images.

The project combines three deep learning models:

1. YOLO11n for object detection.
2. U-Net for crack segmentation.
3. ResNet18 for damage type classification.

## 2. YOLO11n - Road Damage Detection

Dataset: RDD2022
Test images: 273
Damage categories: 4

Evaluation metrics:
- Precision: 30.56%
- Recall: 27.68%
- mAP@50: 20.97%
- mAP@50-95: 8.66%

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

Dataset: Crack500
Test images: 1124

Test evaluation metrics:
- Micro Dice: 68.5%
- Micro IoU: 52.09%
- Pixel Precision: 58.9%
- Pixel Recall: 81.83%
- Pixel Accuracy: 95.79%
- Macro Dice: 63.98%
- Macro IoU: 49.22%

The U-Net model generates binary crack masks and
estimates the pixels belonging to cracks.

The test results indicate that the model identifies
a substantial proportion of crack pixels, although
false-positive predictions remain.

## 4. ResNet18 - Crack Type Classification

Dataset: RDD2022
Test classification crops: 8724

Training configuration:
- Architecture: ResNet18
- Initialization: Random weights
- Input resolution: 128 x 128
- Batch size: 32
- Epochs: 5
- Best epoch: 5
- Optimizer: AdamW
- Loss: Class-weighted CrossEntropyLoss
- Device: CPU

Test evaluation metrics:
- Test Loss: 0.4399
- Accuracy: 83.16%
- Macro Precision: 81.73%
- Macro Recall: 84.41%
- Macro F1-score: 82.53%

### Class-wise performance

| Damage Category | Precision | Recall | F1-score |
|---|---:|---:|---:|
| Longitudinal Crack | 93.45% | 79.62% | 85.98% |
| Transverse Crack | 91.16% | 86.81% | 88.93% |
| Alligator Crack | 63.47% | 82.76% | 71.84% |
| Pothole | 78.83% | 88.47% | 83.37% |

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
| Longitudinal | 3125 | 68 | 523 | 209 |
| Transverse | 30 | 1454 | 120 | 71 |
| Alligator | 120 | 48 | 1272 | 97 |
| Pothole | 69 | 25 | 89 | 1404 |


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
