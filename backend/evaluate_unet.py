
import os
import numpy as np
import pandas as pd
from PIL import Image

# Folder paths
BASE_DIR = r"D:\infrascan\datasets\DeepCrack\dataset\extracted"

ACTUAL_MASKS_DIR = os.path.join(BASE_DIR, "test_lab")

PREDICTED_MASKS_DIR = (
    r"D:\infrascan\models\unet_predictions\predicted_masks"
)

OUTPUT_DIR = r"D:\infrascan\models\unet_evaluation"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Metric totals
total_tp = 0
total_fp = 0
total_fn = 0
total_tn = 0

results = []

# Get actual test masks
mask_files = sorted([
    f for f in os.listdir(ACTUAL_MASKS_DIR)
    if f.lower().endswith((".jpg", ".jpeg", ".png"))
])

print("Actual test masks:", len(mask_files))

for filename in mask_files:

    actual_path = os.path.join(ACTUAL_MASKS_DIR, filename)

    predicted_name = os.path.splitext(filename)[0] + ".png"
    predicted_path = os.path.join(
        PREDICTED_MASKS_DIR, predicted_name
    )

    if not os.path.exists(predicted_path):
        print("Missing prediction:", predicted_name)
        continue

    # Load masks and resize to common dimensions
    actual = Image.open(actual_path).convert("L")
    predicted = Image.open(predicted_path).convert("L")

    actual = actual.resize((256, 256), Image.Resampling.NEAREST)
    predicted = predicted.resize((256, 256), Image.Resampling.NEAREST)

    actual = np.array(actual) >= 128
    predicted = np.array(predicted) >= 128

    # Calculate confusion counts
    tp = np.sum(actual & predicted)
    fp = np.sum(~actual & predicted)
    fn = np.sum(actual & ~predicted)
    tn = np.sum(~actual & ~predicted)

    total_tp += tp
    total_fp += fp
    total_fn += fn
    total_tn += tn

    # Per-image metrics
    dice = (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 1.0
    iou = tp / (tp + fp + fn) if (tp + fp + fn) else 1.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    accuracy = (tp + tn) / (tp + tn + fp + fn)

    results.append({
        "image": filename,
        "IoU": iou,
        "Dice": dice,
        "Precision": precision,
        "Recall": recall,
        "Pixel_Accuracy": accuracy
    })

# Overall metrics from all pixels
dice = (
    2 * total_tp / (2 * total_tp + total_fp + total_fn)
    if (2 * total_tp + total_fp + total_fn) else 1.0
)

iou = (
    total_tp / (total_tp + total_fp + total_fn)
    if (total_tp + total_fp + total_fn) else 1.0
)

precision = (
    total_tp / (total_tp + total_fp)
    if (total_tp + total_fp) else 0.0
)

recall = (
    total_tp / (total_tp + total_fn)
    if (total_tp + total_fn) else 0.0
)

accuracy = (
    (total_tp + total_tn) /
    (total_tp + total_tn + total_fp + total_fn)
)

# Save per-image results
df = pd.DataFrame(results)
csv_path = os.path.join(OUTPUT_DIR, "unet_per_image_metrics.csv")
df.to_csv(csv_path, index=False)

# Save overall results
summary = pd.DataFrame([{
    "Test_Images_Evaluated": len(results),
    "IoU": iou,
    "Dice": dice,
    "Precision": precision,
    "Recall": recall,
    "Pixel_Accuracy": accuracy
}])

summary_path = os.path.join(OUTPUT_DIR, "unet_evaluation_summary.csv")
summary.to_csv(summary_path, index=False)

print("\n========== U-NET EVALUATION RESULTS ==========")
print("Images evaluated:", len(results))
print(f"IoU:            {iou:.4f}")
print(f"Dice:           {dice:.4f}")
print(f"Precision:      {precision:.4f}")
print(f"Recall:         {recall:.4f}")
print(f"Pixel Accuracy: {accuracy:.4f}")

print("\nResults saved in:", OUTPUT_DIR)

