import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from sklearn.model_selection import train_test_split

# Source paths
BASE_DIR = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan")
RDD_INDIA_TRAIN = BASE_DIR / "Rda200" / "India" / "train"
IMAGES_SRC = RDD_INDIA_TRAIN / "images"
XMLS_SRC = RDD_INDIA_TRAIN / "annotations" / "xmls"

# Target YOLO dataset destination
TARGET_DATASET = BASE_DIR / "rdd_yolo_dataset"
TRAIN_IMG = TARGET_DATASET / "images" / "train"
VAL_IMG = TARGET_DATASET / "images" / "val"
TRAIN_LBL = TARGET_DATASET / "labels" / "train"
VAL_LBL = TARGET_DATASET / "labels" / "val"

for p in [TRAIN_IMG, VAL_IMG, TRAIN_LBL, VAL_LBL]:
    p.mkdir(parents=True, exist_ok=True)

# Defect class mapping per RDD specification
CLASS_NAMES = ["D00", "D10", "D20", "D40"]
CLASS_MAP = {
    "D00": 0,  # Longitudinal Crack
    "D10": 1,  # Transverse Crack
    "D20": 2,  # Alligator Crack
    "D40": 3   # Pothole
}

def convert_box(size, box):
    """Normalizes VOC [xmin, ymin, xmax, ymax] into YOLO [x_center, y_center, width, height]."""
    dw = 1.0 / size[0]
    dh = 1.0 / size[1]
    x_center = (box[0] + box[2]) / 2.0
    y_center = (box[1] + box[3]) / 2.0
    w = box[2] - box[0]
    h = box[3] - box[1]
    return (x_center * dw, y_center * dh, w * dw, h * dh)

print("=" * 60)
print("INFRASCAN: CONVERTING VOC XML TO YOLO FORMAT")
print(f"Source XMLs   : {XMLS_SRC}")
print(f"Source Images : {IMAGES_SRC}")
print(f"Target Dataset: {TARGET_DATASET}")
print("=" * 60)

xml_files = list(XMLS_SRC.glob("*.xml"))
print(f"Found {len(xml_files)} annotation files to process.")

# Match XMLs with existing image files
valid_pairs = []
for xml_file in xml_files:
    img_name = f"{xml_file.stem}.jpg"
    img_path = IMAGES_SRC / img_name
    if img_path.exists():
        valid_pairs.append((xml_file, img_path))

print(f"Verified {len(valid_pairs)} paired image-annotation matches.")

# 85% Train / 15% Validation split
train_pairs, val_pairs = train_test_split(valid_pairs, test_size=0.15, random_state=42)
print(f"Training set: {len(train_pairs)} images | Validation set: {len(val_pairs)} images")

def process_and_copy(pairs, img_dest, lbl_dest, split_name):
    skipped_boxes = 0
    total_boxes = 0
    for idx, (xml_file, img_path) in enumerate(pairs):
        tree = ET.parse(xml_file)
        root = tree.getroot()

        size_elem = root.find("size")
        if size_elem is not None:
            width = float(size_elem.find("width").text)
            height = float(size_elem.find("height").text)
        else:
            width, height = 720.0, 720.0

        yolo_lines = []
        for obj in root.findall("object"):
            cls_name = obj.find("name").text.strip() if obj.find("name") is not None else ""
            if cls_name not in CLASS_MAP:
                skipped_boxes += 1
                continue

            cls_id = CLASS_MAP[cls_name]
            bndbox = obj.find("bndbox")
            xmin = float(bndbox.find("xmin").text)
            ymin = float(bndbox.find("ymin").text)
            xmax = float(bndbox.find("xmax").text)
            ymax = float(bndbox.find("ymax").text)

            # Clamp coordinates to image boundaries
            xmin = max(0.0, min(xmin, width))
            xmax = max(0.0, min(xmax, width))
            ymin = max(0.0, min(ymin, height))
            ymax = max(0.0, min(ymax, height))

            if xmax <= xmin or ymax <= ymin:
                continue

            bb = convert_box((width, height), (xmin, ymin, xmax, ymax))
            yolo_lines.append(f"{cls_id} {bb[0]:.6f} {bb[1]:.6f} {bb[2]:.6f} {bb[3]:.6f}")
            total_boxes += 1

        # Copy image
        shutil.copy(img_path, img_dest / img_path.name)
        # Write YOLO label file
        txt_out = lbl_dest / f"{xml_file.stem}.txt"
        with open(txt_out, "w") as f:
            f.write("\n".join(yolo_lines))

        if (idx + 1) % 1000 == 0 or (idx + 1) == len(pairs):
            print(f"  [{split_name}] Processed {idx + 1}/{len(pairs)} records...")

    return total_boxes, skipped_boxes

print("\nGenerating training split...")
tr_boxes, _ = process_and_copy(train_pairs, TRAIN_IMG, TRAIN_LBL, "TRAIN")

print("\nGenerating validation split...")
val_boxes, _ = process_and_copy(val_pairs, VAL_IMG, VAL_LBL, "VAL")

# Create dataset.yaml for Ultralytics YOLOv8
yaml_path = TARGET_DATASET / "rdd_india.yaml"
yaml_content = f"""path: {TARGET_DATASET.as_posix()}
train: images/train
val: images/val

names:
  0: D00_Longitudinal_Crack
  1: D10_Transverse_Crack
  2: D20_Alligator_Crack
  3: D40_Pothole
"""

with open(yaml_path, "w") as f:
    f.write(yaml_content)

print("=" * 60)
print(f"Dataset successfully built at: {TARGET_DATASET}")
print(f"YOLO Configuration file      : {yaml_path}")
print(f"Total distress bounding boxes : {tr_boxes + val_boxes} annotated")
print("=" * 60)