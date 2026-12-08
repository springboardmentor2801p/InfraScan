
import os
import csv
import cv2
import numpy as np

# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

DATASET_DIR = os.path.join(BASE_DIR, "datasets", "CRACK500")
GENERATED_DIR = os.path.join(DATASET_DIR, "generated_masks")

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

PER_IMAGE_CSV = os.path.join(
    OUTPUT_DIR, "segmentation_metrics_per_image.csv"
)

SUMMARY_CSV = os.path.join(
    OUTPUT_DIR, "segmentation_metrics_summary.csv"
)

SPLITS = {
    "train": (
        os.path.join(DATASET_DIR, "traincrop", "traincrop"),
        os.path.join(GENERATED_DIR, "train", "masks")
    ),
    "val": (
        os.path.join(DATASET_DIR, "valcrop", "valcrop"),
        os.path.join(GENERATED_DIR, "val", "masks")
    ),
    "test": (
        os.path.join(DATASET_DIR, "testcrop", "testcrop"),
        os.path.join(GENERATED_DIR, "test", "masks")
    )
}


# --------------------------------------------------
# METRIC CALCULATION
# --------------------------------------------------

def calculate_metrics(ground_truth, prediction):

    gt = ground_truth > 0
    pred = prediction > 0

    tp = int(np.logical_and(gt, pred).sum())
    fp = int(np.logical_and(~gt, pred).sum())
    fn = int(np.logical_and(gt, ~pred).sum())
    tn = int(np.logical_and(~gt, ~pred).sum())

    total = tp + fp + fn + tn

    dice_denominator = 2 * tp + fp + fn
    iou_denominator = tp + fp + fn
    precision_denominator = tp + fp
    recall_denominator = tp + fn

    dice = (
        2 * tp / dice_denominator
        if dice_denominator > 0 else 1.0
    )

    iou = (
        tp / iou_denominator
        if iou_denominator > 0 else 1.0
    )

    precision = (
        tp / precision_denominator
        if precision_denominator > 0 else 0.0
    )

    recall = (
        tp / recall_denominator
        if recall_denominator > 0 else 0.0
    )

    accuracy = (
        (tp + tn) / total
        if total > 0 else 0.0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall > 0 else 0.0
    )

    return {
        "dice": dice,
        "iou": iou,
        "precision": precision,
        "recall": recall,
        "accuracy": accuracy,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn
    }
# --------------------------------------------------
# AGGREGATE METRIC HELPERS
# --------------------------------------------------

def calculate_metrics_from_arrays(tp, fp, fn, tn):

    total = tp + fp + fn + tn

    dice_den = 2 * tp + fp + fn
    iou_den = tp + fp + fn

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0

    return {
        "dice": 2 * tp / dice_den if dice_den else 1.0,
        "iou": tp / iou_den if iou_den else 1.0,
        "precision": precision,
        "recall": recall,
        "accuracy": (tp + tn) / total if total else 0.0,
        "f1": (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
    }


def calculate_metrics_from_counts(tp, fp, fn, tn):
    return calculate_metrics_from_arrays(tp, fp, fn, tn)

# --------------------------------------------------
# PROCESS DATASET
# --------------------------------------------------

per_image_results = []
summary_results = []

for split, folders in SPLITS.items():

    gt_dir, pred_dir = folders

    print("\nProcessing:", split.upper())
    print("Ground-truth folder:", gt_dir)
    print("Prediction folder:", pred_dir)

    if not os.path.isdir(gt_dir):
        print("Ground-truth folder not found!")
        continue

    if not os.path.isdir(pred_dir):
        print("Prediction folder not found!")
        continue

    pred_files = sorted([
        f for f in os.listdir(pred_dir)
        if f.lower().endswith(".png")
    ])

    split_metrics = []
    total_tp = total_fp = total_fn = total_tn = 0

    successful = 0
    failed = 0

    for index, pred_filename in enumerate(pred_files, start=1):

        # Generated filename:
        # image_name_mask.png
        # Ground truth filename:
        # image_name.png

        image_stem = pred_filename[:-9]
        gt_filename = image_stem + ".png"

        gt_path = os.path.join(gt_dir, gt_filename)
        pred_path = os.path.join(pred_dir, pred_filename)

        if not os.path.isfile(gt_path):
            failed += 1
            print("Missing ground truth:", gt_filename)
            continue

        gt = cv2.imread(gt_path, cv2.IMREAD_GRAYSCALE)
        pred = cv2.imread(pred_path, cv2.IMREAD_GRAYSCALE)

        if gt is None or pred is None:
            failed += 1
            print("Unable to read:", pred_filename)
            continue

        # Ensure both masks have identical dimensions.
        if pred.shape != gt.shape:
            pred = cv2.resize(
                pred,
                (gt.shape[1], gt.shape[0]),
                interpolation=cv2.INTER_NEAREST
            )

        metrics = calculate_metrics(gt, pred)

        metrics["split"] = split
        metrics["image"] = image_stem

        per_image_results.append(metrics)
        split_metrics.append(metrics)

        total_tp += metrics["tp"]
        total_fp += metrics["fp"]
        total_fn += metrics["fn"]
        total_tn += metrics["tn"]

        successful += 1

        if index % 100 == 0:
            print("Processed:", index, "/", len(pred_files))

    # Calculate dataset-level metrics from total pixel counts.
    aggregate = calculate_metrics_from_counts(
        total_tp, total_fp, total_fn, total_tn
    ) if successful > 0 else None

    if aggregate is not None:

        # Calculate mean of individual image metrics.
        macro = {
            key: float(np.mean([m[key] for m in split_metrics]))
            for key in [
                "dice", "iou", "precision",
                "recall", "accuracy", "f1"
            ]
        }

        summary_results.append({
            "split": split,
            "images_processed": successful,
            "failed": failed,
            "micro_dice": aggregate["dice"],
            "micro_iou": aggregate["iou"],
            "micro_precision": aggregate["precision"],
            "micro_recall": aggregate["recall"],
            "micro_accuracy": aggregate["accuracy"],
            "micro_f1": aggregate["f1"],
            "macro_dice": macro["dice"],
            "macro_iou": macro["iou"],
            "macro_precision": macro["precision"],
            "macro_recall": macro["recall"],
            "macro_accuracy": macro["accuracy"],
            "macro_f1": macro["f1"]
        })

        print("\n", split.upper(), "RESULTS")
        print("Images processed:", successful)
        print("Failed:", failed)
        print("Micro Dice:", round(aggregate["dice"], 4))
        print("Micro IoU:", round(aggregate["iou"], 4))
        print("Micro Precision:", round(aggregate["precision"], 4))
        print("Micro Recall:", round(aggregate["recall"], 4))
        print("Micro Accuracy:", round(aggregate["accuracy"], 4))
        print("Micro F1:", round(aggregate["f1"], 4))
        print("Macro Dice:", round(macro["dice"], 4))
        print("Macro IoU:", round(macro["iou"], 4))


# --------------------------------------------------
# AGGREGATE METRIC HELPER
# --------------------------------------------------

def calculate_metrics_from_counts(tp, fp, fn, tn):

    return calculate_metrics_from_arrays(tp, fp, fn, tn)


def calculate_metrics_from_arrays(tp, fp, fn, tn):

    total = tp + fp + fn + tn

    dice_den = 2 * tp + fp + fn
    iou_den = tp + fp + fn

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0

    return {
        "dice": 2 * tp / dice_den if dice_den else 1.0,
        "iou": tp / iou_den if iou_den else 1.0,
        "precision": precision,
        "recall": recall,
        "accuracy": (tp + tn) / total if total else 0.0,
        "f1": (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
    }


# --------------------------------------------------
# SAVE CSV FILES
# --------------------------------------------------

if per_image_results:

    with open(PER_IMAGE_CSV, "w", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=per_image_results[0].keys()
        )
        writer.writeheader()
        writer.writerows(per_image_results)

    print("\nPer-image metrics saved:", PER_IMAGE_CSV)


if summary_results:

    with open(SUMMARY_CSV, "w", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=summary_results[0].keys()
        )
        writer.writeheader()
        writer.writerows(summary_results)

    print("Summary metrics saved:", SUMMARY_CSV)


print("\n========== FINAL SUMMARY ==========")
print("Total images evaluated:", len(per_image_results))
print("Total split summaries:", len(summary_results))
print("Segmentation metrics calculation completed.")
