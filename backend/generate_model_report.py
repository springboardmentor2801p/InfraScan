import os
import pandas as pd
from datetime import datetime

BASE_DIR = r"D:\infrascan\models"
OUTPUT_DIR = os.path.join(BASE_DIR, "final_evaluation_report")

os.makedirs(OUTPUT_DIR, exist_ok=True)

report = []

def add(text=""):
    report.append(str(text))

add("=" * 65)
add("INFRASCAN - MODEL EVALUATION REPORT")
add("=" * 65)
add(f"Generated on: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}")

# 1. Classification
add("\n1. CRACK CLASSIFICATION")
add("-" * 40)

classification_file = os.path.join(
    BASE_DIR, "classification_evaluation.txt"
)

with open(classification_file, "r", encoding="utf-8") as file:
    add(file.read())

add("\nCNN BASELINE")
add("Test Accuracy: 50.99%")

# 2. YOLO detection
add("\n2. ROAD-DEFECT DETECTION - YOLO11n")
add("-" * 40)

for stage in ["stage1", "stage2"]:
    csv_path = os.path.join(
        BASE_DIR,
        "yolo_training",
        f"rdd2022_yolo11n_full_{stage}",
        "results.csv"
    )

    df = pd.read_csv(csv_path)
    last = df.iloc[-1]

    add(f"\nYOLO {stage.upper()}")
    add(f"Epoch: {last['epoch']}")
    add(f"Precision: {last['metrics/precision(B)']:.4f}")
    add(f"Recall: {last['metrics/recall(B)']:.4f}")
    add(f"mAP@50: {last['metrics/mAP50(B)']:.4f}")
    add(f"mAP@50-95: {last['metrics/mAP50-95(B)']:.4f}")

# 3. U-Net segmentation
add("\n3. CRACK SEGMENTATION - U-NET")
add("-" * 40)

unet_file = os.path.join(
    BASE_DIR,
    "unet_evaluation",
    "unet_evaluation_summary.csv"
)

unet_df = pd.read_csv(unet_file)

for _, row in unet_df.iterrows():
    for column, value in row.items():
        if column == "Test_Images_Evaluated":
            add(f"{column}: {int(value)}")
        else:
            add(f"{column}: {value * 100:.2f}%")

# 4. Severity summary
add("\n4. CRACK SEVERITY DISTRIBUTION")
add("-" * 40)

severity_file = os.path.join(
    BASE_DIR,
    "crack_severity",
    "crack_severity_results.csv"
)

severity_df = pd.read_csv(severity_file)

for category, count in severity_df["severity"].value_counts().items():
    percentage = count / len(severity_df) * 100
    add(f"{category}: {count} ({percentage:.2f}%)")

add("\n" + "=" * 65)
add("END OF REPORT")
add("=" * 65)

# Save report
output_file = os.path.join(
    OUTPUT_DIR,
    "InfraScan_Model_Evaluation_Report.txt"
)

with open(output_file, "w", encoding="utf-8") as file:
    file.write("\n".join(report))

print("\nModel evaluation report generated successfully!")
print(f"Saved at: {output_file}")