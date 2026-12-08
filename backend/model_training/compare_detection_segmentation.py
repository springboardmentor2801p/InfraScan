
import os
import csv

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

CSV_PATH = os.path.join(OUTPUT_DIR, "model_comparison.csv")
REPORT_PATH = os.path.join(
    OUTPUT_DIR, "model_comparison_report.txt"
)

comparison = [
    {
        "Aspect": "Model",
        "YOLO11n": "YOLO11n",
        "U-Net": "U-Net"
    },
    {
        "Aspect": "Task",
        "YOLO11n": "Object Detection",
        "U-Net": "Semantic Segmentation"
    },
    {
        "Aspect": "Dataset",
        "YOLO11n": "RDD2022",
        "U-Net": "Crack500"
    },
    {
        "Aspect": "Test Images",
        "YOLO11n": "273",
        "U-Net": "1124"
    },
    {
        "Aspect": "Output",
        "YOLO11n": "Bounding boxes and defect classes",
        "U-Net": "Pixel-level binary crack masks"
    },
    {
        "Aspect": "Classes",
        "YOLO11n": "4 categories",
        "U-Net": "Crack and background"
    },
    {
        "Aspect": "Precision",
        "YOLO11n": "30.56%",
        "U-Net": "58.90%"
    },
    {
        "Aspect": "Recall",
        "YOLO11n": "27.68%",
        "U-Net": "81.83%"
    },
    {
        "Aspect": "Primary Metric",
        "YOLO11n": "mAP@50: 20.97%",
        "U-Net": "Dice: 68.50%"
    },
    {
        "Aspect": "Additional Metric",
        "YOLO11n": "mAP@50-95: 8.66%",
        "U-Net": "IoU: 52.09%"
    },
    {
        "Aspect": "Main Advantage",
        "YOLO11n": "Identifies and localizes different road damage categories",
        "U-Net": "Provides detailed crack shape and pixel-level regions"
    },
    {
        "Aspect": "Limitation",
        "YOLO11n": "Experimental detection performance needs improvement",
        "U-Net": "May produce extra crack pixels and false positives"
    },
    {
        "Aspect": "Application",
        "YOLO11n": "Road damage identification and localization",
        "U-Net": "Crack visualization and geometry extraction"
    }
]

# Save CSV comparison
with open(CSV_PATH, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=["Aspect", "YOLO11n", "U-Net"]
    )
    writer.writeheader()
    writer.writerows(comparison)

# Generate detailed text report
report = """
INFRASCAN
DETECTION AND SEGMENTATION MODEL COMPARISON
============================================

1. OBJECTIVE

The objective is to compare the YOLO11n object detection
model and U-Net crack segmentation model developed for
the InfraScan project.

2. YOLO11n OBJECT DETECTION MODEL

Dataset: RDD2022
Test images: 273
Classes: 4

The YOLO11n model detects and localizes road damage
using bounding boxes.

Test Results:
- Precision: 30.56%
- Recall: 27.68%
- mAP@50: 20.97%
- mAP@50-95: 8.66%

3. U-NET SEGMENTATION MODEL

Dataset: Crack500
Test images: 1,124

The U-Net model performs pixel-level crack segmentation
and generates binary masks representing crack regions.

Test Results:
- Dice Coefficient: 68.50%
- IoU: 52.09%
- Pixel Precision: 58.90%
- Pixel Recall: 81.83%
- Pixel Accuracy: 95.79%

4. KEY DIFFERENCES

YOLO11n:
- Performs object detection.
- Identifies different road damage categories.
- Produces bounding boxes around detected defects.
- Useful for locating and classifying road damage.

U-Net:
- Performs semantic segmentation.
- Identifies individual crack pixels.
- Produces detailed binary segmentation masks.
- Useful for visualizing crack shapes and boundaries.

5. COMPARISON AND ANALYSIS

YOLO11n is useful for identifying and locating different
types of road damage, such as longitudinal cracks,
transverse cracks, alligator cracks, and potholes.

U-Net provides more detailed information about crack
regions through pixel-level segmentation. Its predicted
masks can also be used for crack geometry extraction.

The U-Net test recall of 81.83% indicates that it detects
a substantial proportion of actual crack pixels, although
its precision of 58.90% indicates the presence of false
positive crack pixels.

YOLO11n achieved a test mAP@50 of 20.97%, indicating
that its detection performance requires further improvement.

6. COMBINED APPLICATION IN INFRASCAN

Both models serve complementary purposes.

- YOLO11n identifies and localizes road damage.
- U-Net generates detailed crack segmentation masks.
- Geometry extraction calculates crack area, perimeter,
  estimated length, width, orientation, and coverage.

Combining detection and segmentation provides a more
comprehensive road damage assessment workflow.

7. CONCLUSION

The comparison demonstrates that object detection and
semantic segmentation solve different but complementary
problems.

YOLO11n identifies and localizes different road damage
categories, whereas U-Net provides detailed pixel-level
crack segmentation.

Both models are integrated into the InfraScan project
to support automated road damage analysis.

Note:
The models were evaluated on different datasets using
different evaluation metrics. Therefore, their numerical
scores should not be interpreted as a direct
head-to-head performance ranking.

Task Status: COMPLETED
"""

with open(REPORT_PATH, "w", encoding="utf-8") as file:
    file.write(report.strip())

print("\nMODEL COMPARISON COMPLETED")
print("--------------------------------")
print("CSV report:", CSV_PATH)
print("Text report:", REPORT_PATH)
print("Models compared: YOLO11n and U-Net")
print("Comparison aspects:", len(comparison))
