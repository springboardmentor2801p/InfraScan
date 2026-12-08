import os
import random
import csv
from pathlib import Path
from collections import Counter, defaultdict

# Deterministic seed
RANDOM_SEED = 42
random.seed(RANDOM_SEED)

RDD_ROOT = Path(r"C:\Users\kande\Downloads\archive (5)\RDD_SPLIT")
TRAIN_LBL_DIR = RDD_ROOT / "train" / "labels"
TRAIN_IMG_DIR = RDD_ROOT / "train" / "images"
VAL_LBL_DIR = RDD_ROOT / "val" / "labels"
VAL_IMG_DIR = RDD_ROOT / "val" / "images"

OUT_DIR = Path(r"D:\InfraScan\backend\app\ai\datasets")
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_TRAIN_COUNT = 2500
TARGET_VAL_COUNT = 500

print(f"Building RDD2022 multi-class-aware training subset ({TARGET_TRAIN_COUNT} images)...")

# 1. Index all training labels and their classes
image_classes = defaultdict(list)
image_boxes = defaultdict(int)

train_txts = sorted(list(TRAIN_LBL_DIR.glob("*.txt")))

for txt_p in train_txts:
    img_name = f"{txt_p.stem}.jpg"
    img_p = TRAIN_IMG_DIR / img_name
    if not img_p.exists():
        continue
    
    with open(txt_p, "r") as f:
        lines = [l.strip() for l in f if l.strip()]
        
    for l in lines:
        parts = l.split()
        if len(parts) == 5:
            try:
                cls_id = int(parts[0])
                if 0 <= cls_id <= 4:
                    image_classes[img_name].append(cls_id)
                    image_boxes[img_name] += 1
            except ValueError:
                pass

# Prioritize multi-class images and rare classes (Class 4 Pothole, Class 3 Other, Class 2 Alligator)
class_to_imgs = defaultdict(list)
for img_name, cls_list in image_classes.items():
    for c in set(cls_list):
        class_to_imgs[c].append(img_name)

for c in class_to_imgs:
    random.shuffle(class_to_imgs[c])

selected_train_imgs = set()

# Quota-based sampling across classes to ensure strong representation for all 5 classes
# Class order: 4 (Pothole), 3 (Other Corruption), 2 (Alligator), 1 (Transverse), 0 (Longitudinal)
class_order = [4, 3, 2, 1, 0]
per_class_target = 600

for c in class_order:
    added = 0
    for img_name in class_to_imgs[c]:
        if img_name not in selected_train_imgs:
            selected_train_imgs.add(img_name)
            added += 1
            if added >= per_class_target or len(selected_train_imgs) >= TARGET_TRAIN_COUNT:
                break
    if len(selected_train_imgs) >= TARGET_TRAIN_COUNT:
        break

# If still under target, fill from remaining damaged images
if len(selected_train_imgs) < TARGET_TRAIN_COUNT:
    remaining = [img for img in image_classes if img not in selected_train_imgs]
    random.shuffle(remaining)
    for img in remaining:
        selected_train_imgs.add(img)
        if len(selected_train_imgs) >= TARGET_TRAIN_COUNT:
            break

selected_train_list = sorted(list(selected_train_imgs))

# 2. Compute exact subset bounding box and image statistics
train_box_counts = Counter()
train_img_per_class = Counter()

for img_name in selected_train_list:
    classes_in_img = set()
    txt_p = TRAIN_LBL_DIR / f"{Path(img_name).stem}.txt"
    with open(txt_p, "r") as f:
        for l in f:
            parts = l.strip().split()
            if len(parts) == 5:
                try:
                    cls_id = int(parts[0])
                    train_box_counts[cls_id] += 1
                    classes_in_img.add(cls_id)
                except ValueError:
                    pass
    for c in classes_in_img:
        train_img_per_class[c] += 1

print("\n--- Selected Training Subset (2,500 Images) Statistics ---")
class_names = {
    0: "Longitudinal Crack (D00)",
    1: "Transverse Crack (D10)",
    2: "Alligator Crack (D20)",
    3: "Other Corruption (D44)",
    4: "Pothole (D40)"
}
for c in range(5):
    print(f"  Class {c} ({class_names[c]}): {train_img_per_class[c]:,} images, {train_box_counts[c]:,} bounding boxes")
total_boxes = sum(train_box_counts.values())
print(f"  Total Bounding Boxes in Train Subset: {total_boxes:,}")

# 3. Create representative validation subset (500 images) from official val split
val_candidates = []
val_txts = sorted(list(VAL_LBL_DIR.glob("*.txt")))
for txt_p in val_txts:
    img_name = f"{txt_p.stem}.jpg"
    img_p = VAL_IMG_DIR / img_name
    if img_p.exists() and txt_p.stat().st_size > 0:
        val_candidates.append(img_name)

random.shuffle(val_candidates)
selected_val_imgs = sorted(val_candidates[:TARGET_VAL_COUNT])

val_box_counts = Counter()
for img_name in selected_val_imgs:
    txt_p = VAL_LBL_DIR / f"{Path(img_name).stem}.txt"
    with open(txt_p, "r") as f:
        for l in f:
            p = l.strip().split()
            if len(p) == 5:
                val_box_counts[int(p[0])] += 1

print(f"\n--- Selected Validation Subset ({len(selected_val_imgs)} Images) Statistics ---")
for c in range(5):
    print(f"  Class {c}: {val_box_counts[c]:,} bounding boxes")

# 4. Write path lists with absolute POSIX paths for Ultralytics
train_txt_out = OUT_DIR / "rdd2022_train_subset2500.txt"
val_txt_out = OUT_DIR / "rdd2022_val_subset500.txt"

with open(train_txt_out, "w", encoding="utf-8") as f:
    for img_name in selected_train_list:
        p = (TRAIN_IMG_DIR / img_name).as_posix()
        f.write(f"{p}\n")

with open(val_txt_out, "w", encoding="utf-8") as f:
    for img_name in selected_val_imgs:
        p = (VAL_IMG_DIR / img_name).as_posix()
        f.write(f"{p}\n")

# 5. Create YAML configuration for training
yaml_out = OUT_DIR / "rdd2022_subset2500.yaml"
yaml_content = f"""# RDD2022 Multi-Class Training Subset Configuration (2,500 train, 500 val)
# Deterministic subset created with seed={RANDOM_SEED}
train: {train_txt_out.as_posix()}
val: {val_txt_out.as_posix()}
test: {(RDD_ROOT / 'test' / 'images').as_posix()}

nc: 5

names:
  0: Longitudinal Crack (D00)
  1: Transverse Crack (D10)
  2: Alligator Crack (D20)
  3: Other Corruption (D44)
  4: Pothole (D40)
"""

with open(yaml_out, "w", encoding="utf-8") as f:
    f.write(yaml_content)

# 6. Save reproducible manifest CSV
manifest_out = Path(r"D:\InfraScan\docs\milestone1_pipeline\manifests\rdd2022_train_subset2500_manifest.csv")
manifest_out.parent.mkdir(parents=True, exist_ok=True)

manifest_rows = []
for img_name in selected_train_list:
    txt_p = TRAIN_LBL_DIR / f"{Path(img_name).stem}.txt"
    classes = set()
    b_count = 0
    with open(txt_p, "r") as f:
        for l in f:
            p = l.strip().split()
            if len(p) == 5:
                classes.add(p[0])
                b_count += 1
    parts = Path(img_name).stem.split("_")
    country = "_".join(parts[:-1]) if len(parts) >= 2 else "Unknown"
    manifest_rows.append({
        "filename": img_name,
        "country": country,
        "box_count": b_count,
        "classes_present": ";".join(sorted(list(classes))),
        "assigned_split": "train_subset2500",
        "img_path": (TRAIN_IMG_DIR / img_name).as_posix(),
        "lbl_path": txt_p.as_posix()
    })

fieldnames = ["filename", "country", "box_count", "classes_present", "assigned_split", "img_path", "lbl_path"]
with open(manifest_out, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(manifest_rows)

print(f"\nSaved path lists and YAML:")
print(f"  Train TXT: {train_txt_out} ({len(selected_train_list)} lines)")
print(f"  Val TXT:   {val_txt_out} ({len(selected_val_imgs)} lines)")
print(f"  YAML:      {yaml_out}")
print(f"  Manifest:  {manifest_out} ({manifest_out.stat().st_size:,} bytes)")
