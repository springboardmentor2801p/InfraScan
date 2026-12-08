import os
import shutil
import time
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MANIFEST_PATH = PROJECT_ROOT / "docs" / "milestone1_pipeline" / "manifests" / "crackseg_yolo_audit_manifest.csv"
SUBSET_MANIFEST_PATH = PROJECT_ROOT / "docs" / "milestone1_pipeline" / "manifests" / "crackseg_yolo_train_subset2000_manifest.csv"
YOLO_BASE_DIR = Path(__file__).resolve().parent / "datasets" / "yolo_crack"
YAML_SUBSET_PATH = YOLO_BASE_DIR / "crack_yolo_subset2000.yaml"

SEED = 42
TARGET_SUBSET_SIZE = 2000

def link_or_copy(src: Path, dst: Path):
    if dst.exists():
        return
    try:
        os.link(src, dst)
    except Exception:
        shutil.copy2(src, dst)

def build_subset():
    print("=" * 80)
    print("   STAGE 4 - STEP 2: DETERMINISTIC STRATIFIED 2,000-IMAGE TRAINING SUBSET")
    print("=" * 80)
    print(f"Timestamp: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")
    print(f"Random Seed: {SEED}")
    print(f"Target Subset Size: {TARGET_SUBSET_SIZE}")
    print(f"Source Manifest: {MANIFEST_PATH}")
    print("=" * 80)

    assert MANIFEST_PATH.exists(), f"Source manifest missing: {MANIFEST_PATH}"
    df = pd.read_csv(MANIFEST_PATH)

    train_df = df[df["assigned_split"] == "train"].copy()
    val_df = df[df["assigned_split"] == "validation"].copy()
    test_df = df[df["assigned_split"] == "test"].copy()

    print(f"Available clean training pool: {len(train_df)} images")
    print(f"Full validation set:           {len(val_df)} images")
    print(f"Isolated holdout test set:     {len(test_df)} images")

    # Define stratum: (dataset_prefix, is_empty_mask)
    train_df["stratum"] = train_df["dataset_prefix"].astype(str) + "__" + train_df["is_empty_mask"].astype(str)
    strata_counts = train_df["stratum"].value_counts().sort_index()

    total_train = len(train_df)
    strata_allocations = {}
    current_total = 0

    print("\n--- Stratum Allocation Table ---")
    for stratum, count in strata_counts.items():
        ratio = count / float(total_train)
        target = int(round(ratio * TARGET_SUBSET_SIZE))
        strata_allocations[stratum] = target
        current_total += target

    # Adjust rounding discrepancy on largest stratum
    largest_stratum = strata_counts.idxmax()
    discrepancy = current_total - TARGET_SUBSET_SIZE
    strata_allocations[largest_stratum] -= discrepancy
    print(f"Adjusted largest stratum '{largest_stratum}' by {-discrepancy} for exact sum = {TARGET_SUBSET_SIZE}.")

    for stratum, count in strata_counts.items():
        alloc = strata_allocations[stratum]
        print(f"  {stratum:<25}: Pool={count:<5} | Target={alloc:<4} ({alloc/TARGET_SUBSET_SIZE*100:.2f}%)")

    # Deterministic sampling per stratum
    selected_rows = []
    np.random.seed(SEED)

    for stratum, target in strata_allocations.items():
        stratum_df = train_df[train_df["stratum"] == stratum].sort_values("sha256")  # canonical sort
        if target > len(stratum_df):
            print(f"  [WARNING] Stratum {stratum} has only {len(stratum_df)} available, cannot meet target {target}.")
            target = len(stratum_df)
        if target > 0:
            sample = stratum_df.sample(n=target, random_state=SEED)
            selected_rows.append(sample)

    subset_df = pd.concat(selected_rows, ignore_index=True)
    assert len(subset_df) == TARGET_SUBSET_SIZE, f"Subset size {len(subset_df)} != {TARGET_SUBSET_SIZE}"
    print(f"\n[+] Successfully selected exactly {len(subset_df)} stratified images!")

    # Verify Hash Isolation
    subset_hashes = set(subset_df["sha256"])
    val_hashes = set(val_df["sha256"])
    test_hashes = set(test_df["sha256"])

    ov_sv = len(subset_hashes & val_hashes)
    ov_st = len(subset_hashes & test_hashes)
    print("\n--- Hash Overlap Verification ---")
    print(f"  Subset & Validation Overlap: {ov_sv} hashes --> {'[PASS ZERO LEAKAGE]' if ov_sv == 0 else '[FAIL]'}")
    print(f"  Subset & Test Overlap:       {ov_st} hashes --> {'[PASS ZERO LEAKAGE]' if ov_st == 0 else '[FAIL]'}")
    assert ov_sv == 0, "Subset and validation must have 0 overlap"
    assert ov_st == 0, "Subset and test must have 0 overlap"

    # Save experiment subset manifest
    subset_df["subset_assigned_split"] = "train_subset2000"
    subset_df.to_csv(SUBSET_MANIFEST_PATH, index=False)
    print(f"Saved subset manifest: {SUBSET_MANIFEST_PATH}")

    # Build directory structure: images/train_subset2000 and labels/train_subset2000
    sub_img_dir = YOLO_BASE_DIR / "images" / "train_subset2000"
    sub_lbl_dir = YOLO_BASE_DIR / "labels" / "train_subset2000"
    sub_img_dir.mkdir(parents=True, exist_ok=True)
    sub_lbl_dir.mkdir(parents=True, exist_ok=True)

    print("\nLinking/copying 2,000 images and label files...")
    linked_imgs = 0
    linked_lbls = 0

    for idx, row in subset_df.iterrows():
        fname = row["filename"]
        stem = Path(fname).stem
        
        src_img = YOLO_BASE_DIR / "images" / "train" / fname
        src_lbl = YOLO_BASE_DIR / "labels" / "train" / f"{stem}.txt"
        
        dst_img = sub_img_dir / fname
        dst_lbl = sub_lbl_dir / f"{stem}.txt"

        assert src_img.exists(), f"Source image missing: {src_img}"
        assert src_lbl.exists(), f"Source label missing: {src_lbl}"

        link_or_copy(src_img, dst_img)
        link_or_copy(src_lbl, dst_lbl)
        linked_imgs += 1
        linked_lbls += 1

    print(f"Linked {linked_imgs} images into: {sub_img_dir}")
    print(f"Linked {linked_lbls} labels into: {sub_lbl_dir}")

    # Generate crack_yolo_subset2000.yaml
    yaml_target_path = YOLO_BASE_DIR.resolve().as_posix()
    yaml_content = f"""# InfraScan YOLO Object Detection Dataset Configuration (2,000-Image Stratified Subset)
# Generated: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
# Random Seed: {SEED}
# Training Split: 2,000 images (stratified by sub-dataset and defect presence)
# Validation Split: 1,372 images (full validation set)
# Test Split: 1,695 images (full holdout test set)

path: {yaml_target_path}
train: images/train_subset2000
val: images/val
test: images/test

# Classes
names:
  0: crack
"""
    with open(YAML_SUBSET_PATH, "w", encoding="utf-8") as yf:
        yf.write(yaml_content)
    print(f"\nWrote subset YAML configuration to: {YAML_SUBSET_PATH}")
    print("=" * 80)
    print("STEP 2 COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    build_subset()
