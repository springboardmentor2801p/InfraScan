import os
import shutil
import random
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO

RAW_IMAGES_DIR = Path("datasets/close_up_cracks/images")
RAW_MASKS_DIR = Path("datasets/close_up_cracks/masks")
YOLO_OUT_DIR = Path("datasets/yolo_closeup_cracks")


def classify_mask_component(w: int, h: int) -> int:
    if w > h * 1.5:
        return 1  # D10_Transverse_Crack
    elif h > w * 1.5:
        return 0  # D00_Longitudinal_Crack
    else:
        return 2  # D20_Alligator_Crack


def build_yolo_dataset(train_ratio: float = 0.8):
    if YOLO_OUT_DIR.exists():
        shutil.rmtree(YOLO_OUT_DIR)

    for split in ["train", "val"]:
        (YOLO_OUT_DIR / split / "images").mkdir(parents=True, exist_ok=True)
        (YOLO_OUT_DIR / split / "labels").mkdir(parents=True, exist_ok=True)

    image_files = [
        f for f in RAW_IMAGES_DIR.iterdir()
        if f.suffix.lower() in {".jpg", ".jpeg", ".png"}
    ]
    random.seed(42)
    random.shuffle(image_files)

    split_idx = int(len(image_files) * train_ratio)
    splits = {"train": image_files[:split_idx], "val": image_files[split_idx:]}

    # Morphological kernel bridges 1-2px hairline fractures into unified crack boxes
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
    total_boxes = 0

    for split_name, files in splits.items():
        for img_path in files:
            mask_path = RAW_MASKS_DIR / f"{img_path.stem}.png"
            if not mask_path.exists():
                continue

            mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
            if mask is None:
                continue

            img_h, img_w = mask.shape[:2]
            _, binary = cv2.threshold(mask, 127, 255, cv2.THRESH_BINARY)
            bridged = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            num_labels, _, stats, _ = cv2.connectedComponentsWithStats(bridged)

            yolo_lines = []
            for label_id in range(1, num_labels):
                x, y, w, h, area = stats[label_id]
                if area < 20:
                    continue

                cls_id = classify_mask_component(w, h)
                x_center = (x + w / 2.0) / img_w
                y_center = (y + h / 2.0) / img_h
                w_norm = w / img_w
                h_norm = h / img_h
                yolo_lines.append(f"{cls_id} {x_center:.6f} {y_center:.6f} {w_norm:.6f} {h_norm:.6f}")
                total_boxes += 1

            shutil.copy2(img_path, YOLO_OUT_DIR / split_name / "images" / img_path.name)
            with open(YOLO_OUT_DIR / split_name / "labels" / f"{img_path.stem}.txt", "w") as f:
                f.write("\n".join(yolo_lines))

    print(f"[INFO] Generated {total_boxes} verified bounding boxes across {len(image_files)} images.")
    if total_boxes == 0:
        raise RuntimeError("Zero bounding boxes generated. Check mask pixel values.")

    yaml_content = f"""path: {YOLO_OUT_DIR.resolve()}
train: train/images
val: val/images
names:
  0: D00_Longitudinal_Crack
  1: D10_Transverse_Crack
  2: D20_Alligator_Crack
  3: D40_Pothole
"""
    yaml_path = YOLO_OUT_DIR / "closeup_cracks.yaml"
    yaml_path.write_text(yaml_content)
    return yaml_path


if __name__ == "__main__":
    yaml_file = build_yolo_dataset(train_ratio=0.8)
    base_weights = "rdd2022_yolov8n.pt" if os.path.exists("rdd2022_yolov8n.pt") else "yolov8n.pt"
    model = YOLO(base_weights)
    model.train(
        data=str(yaml_file),
        epochs=25,
        imgsz=512,
        batch=8,
        project="runs_closeup",
        name="infrascan_crack500_cfd",
        exist_ok=True
    )
    best_pt = Path("runs_closeup/infrascan_crack500_cfd/weights/best.pt")
    if best_pt.exists():
        shutil.copy2(best_pt, "rdd2022_yolov8n.pt")
        print("[SUCCESS] Updated rdd2022_yolov8n.pt with fine-tuned close-up crack weights!")