
import os
import random
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

DATASET_ROOT = Path(
    r"D:\21431547\RDD2022_released_through_CRDDC2022\RDD2022"
)

OUTPUT_ROOT = Path(r"D:\infrascan\datasets\rdd2022_yolo")

COUNTRIES = {
    "India": DATASET_ROOT / "India" / "India",
    "Japan": DATASET_ROOT / "Japan" / "Japan",
}

# --------------------------------------------------
# 2. CLASS MAPPING
# --------------------------------------------------

CLASS_NAMES = [
    "D00", "D01", "D0w0", "D10", "D11",
    "D20", "D40", "D43", "D44", "D50"
]

CLASS_TO_ID = {
    name: index for index, name in enumerate(CLASS_NAMES)
}

# --------------------------------------------------
# 3. SETTINGS
# --------------------------------------------------

VALIDATION_RATIO = 0.20
RANDOM_SEED = 42

random.seed(RANDOM_SEED)

# --------------------------------------------------
# 4. CONVERT XML TO YOLO FORMAT
# --------------------------------------------------

def convert_annotation(xml_path):

    root = ET.parse(xml_path).getroot()

    size = root.find("size")

    width = int(size.findtext("width"))
    height = int(size.findtext("height"))

    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid image dimensions: {xml_path}")

    yolo_labels = []

    for obj in root.findall("object"):

        class_name = obj.findtext("name")

        if class_name not in CLASS_TO_ID:
            raise ValueError(
                f"Unknown class '{class_name}' in {xml_path}"
            )

        box = obj.find("bndbox")

        xmin = float(box.findtext("xmin"))
        ymin = float(box.findtext("ymin"))
        xmax = float(box.findtext("xmax"))
        ymax = float(box.findtext("ymax"))

                # Skip invalid or zero-area bounding boxes
        if not (
            0 <= xmin < xmax <= width
            and 0 <= ymin < ymax <= height
        ):
            print(
                f"Skipping invalid box: {xml_path.name} "
                f"class={class_name}, "
                f"box=({xmin}, {ymin}, {xmax}, {ymax})"
            )
            continue

        # Convert Pascal VOC coordinates to YOLO format
        x_center = ((xmin + xmax) / 2) / width
        y_center = ((ymin + ymax) / 2) / height

        box_width = (xmax - xmin) / width
        box_height = (ymax - ymin) / height

        class_id = CLASS_TO_ID[class_name]

        yolo_labels.append(
            f"{class_id} {x_center:.6f} {y_center:.6f} "
            f"{box_width:.6f} {box_height:.6f}"
        )

    return yolo_labels


# --------------------------------------------------
# 5. COLLECT ANNOTATED IMAGES
# --------------------------------------------------

samples = []
total_objects = 0
class_counts = {name: 0 for name in CLASS_NAMES}

for country, country_path in COUNTRIES.items():

    image_dir = country_path / "train" / "images"
    xml_dir = country_path / "train" / "annotations" / "xmls"

    print(f"\nReading {country} dataset...")

    xml_files = sorted(xml_dir.glob("*.xml"))

    for xml_path in xml_files:

        root = ET.parse(xml_path).getroot()

        objects = root.findall("object")

        # Skip images without annotated defects
        if not objects:
            continue

        filename = root.findtext("filename")

        if not filename:
            raise ValueError(f"Missing filename in {xml_path}")

        image_path = image_dir / filename

        if not image_path.exists():
            raise FileNotFoundError(image_path)

        labels = convert_annotation(xml_path)

        samples.append({
            "image": image_path,
            "labels": labels,
            "country": country,
        })

        total_objects += len(labels)

        for obj in objects:
            class_name = obj.findtext("name")
            class_counts[class_name] += 1

    print(f"{country}: completed")


# --------------------------------------------------
# 6. SPLIT INTO TRAIN AND VALIDATION
# --------------------------------------------------

random.shuffle(samples)

split_index = int(len(samples) * (1 - VALIDATION_RATIO))

train_samples = samples[:split_index]
val_samples = samples[split_index:]

print("\nDataset split:")
print("Training images:", len(train_samples))
print("Validation images:", len(val_samples))
print("Total annotated images:", len(samples))


# --------------------------------------------------
# 7. CREATE YOLO DATASET
# --------------------------------------------------

def create_hard_link(source, destination):

    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists():
        destination.unlink()

    try:
        os.link(source, destination)

    except OSError:
        # Fall back to copying if hard links are unavailable
        shutil.copy2(source, destination)


def save_samples(sample_list, split):

    image_output = OUTPUT_ROOT / "images" / split
    label_output = OUTPUT_ROOT / "labels" / split

    image_output.mkdir(parents=True, exist_ok=True)
    label_output.mkdir(parents=True, exist_ok=True)

    for index, sample in enumerate(sample_list):

        source_image = sample["image"]

        # Unique filenames prevent India/Japan name conflicts
        new_name = (
            f"{sample['country']}_{source_image.stem}"
            f"{source_image.suffix.lower()}"
        )

        destination_image = image_output / new_name
        destination_label = label_output / f"{Path(new_name).stem}.txt"

        create_hard_link(source_image, destination_image)

        with open(destination_label, "w", encoding="utf-8") as file:
            file.write("\n".join(sample["labels"]))

        if (index + 1) % 1000 == 0:
            print(f"{split}: processed {index + 1} images")


save_samples(train_samples, "train")
save_samples(val_samples, "val")


# --------------------------------------------------
# 8. CREATE YOLO CONFIGURATION FILE
# --------------------------------------------------

yaml_path = OUTPUT_ROOT / "data.yaml"

yaml_content = [
    f"path: {OUTPUT_ROOT.as_posix()}",
    "train: images/train",
    "val: images/val",
    "names:",
]

for index, name in enumerate(CLASS_NAMES):
    yaml_content.append(f"  {index}: {name}")

with open(yaml_path, "w", encoding="utf-8") as file:
    file.write("\n".join(yaml_content) + "\n")


# --------------------------------------------------
# 9. FINAL SUMMARY
# --------------------------------------------------

print("\n========== YOLO DATASET SUMMARY ==========")

print("Total annotated images:", len(samples))
print("Training images:", len(train_samples))
print("Validation images:", len(val_samples))
print("Total defect objects:", total_objects)

print("\nClass distribution:")

for name, count in class_counts.items():
    print(f"{name}: {count}")

print("\nYOLO dataset created at:", OUTPUT_ROOT)
print("Configuration file:", yaml_path)
print("\nDataset preparation completed!")

