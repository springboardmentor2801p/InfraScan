import os
import sys
import json
import time
import shutil
from pathlib import Path
from typing import Dict, Any, List, Tuple
import cv2
import numpy as np
import pandas as pd

# Paths
AI_DIR = Path(__file__).resolve().parent
BACKEND_DIR = AI_DIR.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
MANIFEST_PATH = PROJECT_ROOT / "docs" / "milestone1_pipeline" / "manifests" / "crackseg_yolo_audit_manifest.csv"
DATASET_ROOT = Path(r"C:\Users\kande\Downloads\archive (2)\crack_segmentation_dataset")

YOLO_DATASET_DIR = AI_DIR / "datasets" / "yolo_crack"
REPORTS_DIR = AI_DIR / "reports"
VISUAL_CHECKS_DIR = REPORTS_DIR / "visual_checks"

# Documented exporter parameters
THRESHOLD_T = 128       # Pixel binarization threshold (isolates true crack from JPEG DCT ripples)
MIN_AREA_PX = 30        # Minimum connected-component area in pixels (suppresses noise artifacts)
CLASS_ID = 0            # Single class ID for crack detection
CLASS_NAME = "crack"


def extract_synthetic_bounding_boxes(
    mask: np.ndarray,
    threshold_t: int = THRESHOLD_T,
    min_area_px: int = MIN_AREA_PX
) -> Tuple[List[Tuple[float, float, float, float]], int]:
    """
    Extract normalized YOLO bounding boxes from a binary/grayscale crack mask.
    Returns:
        boxes: List of (x_center, y_center, width, height) normalized to [0.0, 1.0].
        raw_contour_count: Total raw contours discovered before area filtering.
    """
    H, W = mask.shape[:2]
    if H == 0 or W == 0:
        return [], 0

    # 1. Binarize using verified threshold T=128
    clean_mask = (mask >= threshold_t).astype(np.uint8) * 255

    # 2. Extract external contours
    contours, _ = cv2.findContours(clean_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    raw_count = len(contours)

    valid_boxes = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area_px:
            continue

        x, y, w, h = cv2.boundingRect(cnt)
        if w <= 0 or h <= 0:
            continue

        # Normalized coordinates
        xc = (x + w / 2.0) / float(W)
        yc = (y + h / 2.0) / float(H)
        wn = float(w) / float(W)
        hn = float(h) / float(H)

        # Strict clamping to [0.0, 1.0] for safety against subpixel rounding
        xc = max(0.0, min(1.0, float(xc)))
        yc = max(0.0, min(1.0, float(yc)))
        wn = max(0.0, min(1.0, float(wn)))
        hn = max(0.0, min(1.0, float(hn)))

        valid_boxes.append((round(xc, 6), round(yc, 6), round(wn, 6), round(hn, 6)))

    return valid_boxes, raw_count


def link_or_copy(src: Path, dst: Path):
    """Hardlink if possible, fallback to copy2."""
    if dst.exists():
        return
    try:
        os.link(src, dst)
    except Exception:
        shutil.copy2(src, dst)


def export_crackseg_to_yolo():
    print("=" * 80)
    print("   STAGE 3: REPRODUCIBLE MASK-TO-YOLO ANNOTATION EXPORTER")
    print("=" * 80)
    print(f"Timestamp: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")
    print(f"Source Manifest: {MANIFEST_PATH.resolve()}")
    print(f"Dataset Root:    {DATASET_ROOT.resolve()}")
    print(f"Output Target:   {YOLO_DATASET_DIR.resolve()}")
    print(f"Parameters:      Threshold T={THRESHOLD_T}, Min Component Area={MIN_AREA_PX} px")
    print("=" * 80)

    assert MANIFEST_PATH.exists(), f"YOLO manifest missing: {MANIFEST_PATH}"
    assert DATASET_ROOT.exists(), f"CrackSeg dataset root missing: {DATASET_ROOT}"

    df = pd.read_csv(MANIFEST_PATH)
    total_manifest_rows = len(df)
    print(f"\n[1/5] Loaded manifest with {total_manifest_rows} rows.")

    # Create target directories
    for split in ["train", "val", "test"]:
        (YOLO_DATASET_DIR / "images" / split).mkdir(parents=True, exist_ok=True)
        (YOLO_DATASET_DIR / "labels" / split).mkdir(parents=True, exist_ok=True)
    VISUAL_CHECKS_DIR.mkdir(parents=True, exist_ok=True)

    split_stats = {
        "train": {"total": 0, "positive": 0, "negative": 0, "boxes": 0, "images_linked": 0, "labels_written": 0},
        "val":   {"total": 0, "positive": 0, "negative": 0, "boxes": 0, "images_linked": 0, "labels_written": 0},
        "test":  {"total": 0, "positive": 0, "negative": 0, "boxes": 0, "images_linked": 0, "labels_written": 0}
    }

    errors = []
    box_coords_audit = {
        "all_xc": [], "all_yc": [], "all_w": [], "all_h": []
    }

    # Map manifest split names ('validation' -> 'val')
    split_map = {"train": "train", "validation": "val", "test": "test"}

    visual_samples_to_save = {}

    print("\n[2/5] Exporting images and generating YOLO normalized bounding boxes...")
    t0 = time.time()

    for idx, row in df.iterrows():
        assigned = str(row["assigned_split"]).strip()
        if assigned not in split_map:
            continue  # Excluded leaked copies or unassigned rows

        yolo_split = split_map[assigned]
        stats = split_stats[yolo_split]
        stats["total"] += 1

        img_rel = row["img_rel_path"]
        mask_rel = row["mask_rel_path"]
        img_p = DATASET_ROOT / img_rel
        mask_p = DATASET_ROOT / mask_rel

        # Verification of file existence
        if not img_p.exists():
            errors.append(f"Image not found on disk: {img_p}")
            continue
        if not mask_p.exists():
            errors.append(f"Mask not found on disk: {mask_p}")
            continue

        # Load image & mask
        img = cv2.imread(str(img_p))
        if img is None:
            errors.append(f"Unreadable image: {img_p}")
            continue

        mask = cv2.imread(str(mask_p), cv2.IMREAD_GRAYSCALE)
        if mask is None:
            errors.append(f"Unreadable mask: {mask_p}")
            continue

        if img.shape[:2] != mask.shape[:2]:
            errors.append(f"Dimension mismatch between {img_p.name} ({img.shape}) and {mask_p.name} ({mask.shape})")
            continue

        # Extract synthetic YOLO bounding boxes
        boxes, raw_cnt_count = extract_synthetic_bounding_boxes(mask, THRESHOLD_T, MIN_AREA_PX)

        # Output file paths
        filename = row["filename"]
        stem = Path(filename).stem
        out_img_p = YOLO_DATASET_DIR / "images" / yolo_split / filename
        out_lbl_p = YOLO_DATASET_DIR / "labels" / yolo_split / f"{stem}.txt"

        # Link/copy image
        link_or_copy(img_p, out_img_p)
        stats["images_linked"] += 1

        # Write label file
        with open(out_lbl_p, "w", encoding="utf-8") as lf:
            if boxes:
                stats["positive"] += 1
                stats["boxes"] += len(boxes)
                for b in boxes:
                    lf.write(f"{CLASS_ID} {b[0]:.6f} {b[1]:.6f} {b[2]:.6f} {b[3]:.6f}\n")
                    box_coords_audit["all_xc"].append(b[0])
                    box_coords_audit["all_yc"].append(b[1])
                    box_coords_audit["all_w"].append(b[2])
                    box_coords_audit["all_h"].append(b[3])
            else:
                stats["negative"] += 1
                # Empty .txt file for negative sample
                pass
        stats["labels_written"] += 1

        # Keep a few visual check candidates across dataset prefixes
        pfx = str(row.get("dataset_prefix", "unknown"))
        if pfx not in visual_samples_to_save and len(boxes) > 0:
            visual_samples_to_save[pfx] = (img.copy(), mask.copy(), boxes, filename, yolo_split)

        if stats["total"] % 2000 == 0:
            print(f"  Processed {stats['total']} samples for split '{yolo_split}'...")

    export_duration = round(time.time() - t0, 2)
    print(f"\nExport complete in {export_duration}s.")
    print("Split Statistics:")
    for s_name, s_data in split_stats.items():
        print(f"  {s_name:<6}: {s_data['total']} total images | {s_data['positive']} positive ({s_data['boxes']} boxes) | {s_data['negative']} negative | {s_data['images_linked']} linked | {s_data['labels_written']} labels")

    # 3. Create crack_yolo.yaml
    print("\n[3/5] Generating crack_yolo.yaml dataset descriptor...")
    # Use forward slashes for cross-platform YOLO paths
    yaml_target_path = YOLO_DATASET_DIR.resolve().as_posix()
    yaml_content = f"""# InfraScan YOLO Object Detection Dataset Configuration
# Generated: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
# Ground Truth Type: Contour-Derived Synthetic Bounding Boxes (Experimental Baseline)

path: {yaml_target_path}
train: images/train
val: images/val
test: images/test

# Classes
names:
  0: {CLASS_NAME}
"""
    yaml_file = YOLO_DATASET_DIR / "crack_yolo.yaml"
    with open(yaml_file, "w", encoding="utf-8") as yf:
        yf.write(yaml_content)
    print(f"Wrote YAML config to: {yaml_file}")

    # 4. Generate Visual Verification Overlay Images
    print(f"\n[4/5] Generating visual verification overlay checks ({len(visual_samples_to_save)} sub-datasets)...")
    for pfx, (v_img, v_mask, v_boxes, v_fname, v_split) in visual_samples_to_save.items():
        vis_canvas = v_img.copy()
        H, W = vis_canvas.shape[:2]
        # Overlay semi-transparent red mask over true crack pixels
        mask_bgr = np.zeros_like(vis_canvas)
        mask_bgr[v_mask >= THRESHOLD_T] = [0, 0, 255]
        cv2.addWeighted(mask_bgr, 0.45, vis_canvas, 1.0, 0, vis_canvas)

        # Draw green bounding boxes with thin stroke
        for b in v_boxes:
            xc, yc, wn, hn = b
            x1 = int((xc - wn / 2.0) * W)
            y1 = int((yc - hn / 2.0) * H)
            x2 = int((xc + wn / 2.0) * W)
            y2 = int((yc + hn / 2.0) * H)
            cv2.rectangle(vis_canvas, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(vis_canvas, "crack", (x1, max(15, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)

        vis_out_path = VISUAL_CHECKS_DIR / f"verify_{pfx}_{v_split}_{v_fname}"
        cv2.imwrite(str(vis_out_path), vis_canvas)
    print(f"Saved {len(visual_samples_to_save)} visual verification images to: {VISUAL_CHECKS_DIR}")

    # 5. Validation and QA Checks
    print("\n[5/5] Performing rigorous dataset validation...")
    all_xc = np.array(box_coords_audit["all_xc"])
    all_yc = np.array(box_coords_audit["all_yc"])
    all_w = np.array(box_coords_audit["all_w"])
    all_h = np.array(box_coords_audit["all_h"])

    oob_count = int(
        np.sum((all_xc < 0.0) | (all_xc > 1.0)) +
        np.sum((all_yc < 0.0) | (all_yc > 1.0)) +
        np.sum((all_w <= 0.0) | (all_w > 1.0)) +
        np.sum((all_h <= 0.0) | (all_h > 1.0))
    )
    non_finite_count = int(
        np.sum(~np.isfinite(all_xc)) +
        np.sum(~np.isfinite(all_yc)) +
        np.sum(~np.isfinite(all_w)) +
        np.sum(~np.isfinite(all_h))
    )

    # Hash isolation verification from exported dataset
    yolo_train_hashes = set(df[df["assigned_split"] == "train"]["sha256"])
    yolo_val_hashes = set(df[df["assigned_split"] == "validation"]["sha256"])
    yolo_test_hashes = set(df[df["assigned_split"] == "test"]["sha256"])

    validation_report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "stage": "Stage 3 - Reproducible Mask-to-YOLO Annotation Export and Validation",
        "dataset_name": "InfraScan-CrackSeg-YOLO",
        "annotation_nature": "Contour-Derived Synthetic Bounding Boxes (Experimental Baseline)",
        "source_manifest": str(MANIFEST_PATH),
        "source_dataset_root": str(DATASET_ROOT),
        "yolo_dataset_root": str(YOLO_DATASET_DIR),
        "yaml_config_path": str(yaml_file),
        "export_parameters": {
            "threshold_t": THRESHOLD_T,
            "min_component_area_px": MIN_AREA_PX,
            "class_id": CLASS_ID,
            "class_name": CLASS_NAME
        },
        "split_counts": split_stats,
        "coordinate_bounds_audit": {
            "total_boxes_audited": len(all_xc),
            "xc_range": [round(float(all_xc.min()), 6), round(float(all_xc.max()), 6)] if len(all_xc) else None,
            "yc_range": [round(float(all_yc.min()), 6), round(float(all_yc.max()), 6)] if len(all_yc) else None,
            "w_range":  [round(float(all_w.min()), 6), round(float(all_w.max()), 6)] if len(all_w) else None,
            "h_range":  [round(float(all_h.min()), 6), round(float(all_h.max()), 6)] if len(all_h) else None,
            "out_of_bounds_count": oob_count,
            "non_finite_count": non_finite_count,
            "coordinates_valid": bool(oob_count == 0 and non_finite_count == 0)
        },
        "hash_isolation_audit": {
            "train_val_overlap": len(yolo_train_hashes & yolo_val_hashes),
            "train_test_overlap": len(yolo_train_hashes & yolo_test_hashes),
            "val_test_overlap": len(yolo_val_hashes & yolo_test_hashes),
            "test_isolation_verified": bool(len(yolo_train_hashes & yolo_test_hashes) == 0 and len(yolo_val_hashes & yolo_test_hashes) == 0)
        },
        "file_integrity_audit": {
            "missing_file_errors": len(errors),
            "error_details": errors[:10]  # list first 10 if any
        },
        "visual_checks_generated": list(visual_samples_to_save.keys())
    }

    report_save_path = REPORTS_DIR / "yolo_export_validation_report.json"
    with open(report_save_path, "w", encoding="utf-8") as rf:
        json.dump(validation_report, rf, indent=2)

    print(f"\n[DONE] Validation report written to: {report_save_path}")
    print(f"Coordinates Valid: {validation_report['coordinate_bounds_audit']['coordinates_valid']}")
    print(f"Test Isolation Verified: {validation_report['hash_isolation_audit']['test_isolation_verified']}")
    print("=" * 80)
    return validation_report

if __name__ == "__main__":
    export_crackseg_to_yolo()
