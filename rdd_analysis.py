
from pathlib import Path
from collections import Counter
from PIL import Image
import csv
import math

# Project paths
BASE = Path(r"C:\InfraScan\datasets\rdd2022")
OUT = Path(r"C:\InfraScan\eda_results\rdd2022")
OUT.mkdir(parents=True, exist_ok=True)

# IMPORTANT:
# Verify these class names against the exact dataset configuration.
# This mapping is provisional, not confirmed.
CLASS_NAMES = {
    0: "D00",
    1: "D10",
    2: "D20",
    3: "D40",
    4: "Repair",
}

# Small tolerance for floating-point rounding errors
TOLERANCE = 1e-5

IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp"
}

class_counts = Counter()
split_counts = Counter()
issues = []
image_label_rows = []
box_rows = []

image_total = 0
label_total = 0
annotation_total = 0


def write_csv(filename, rows, headers):
    with open(
        OUT / filename,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


for split in ["train", "val", "test"]:

    image_dir = BASE / split / "images"
    label_dir = BASE / split / "labels"

    if not image_dir.exists() or not label_dir.exists():
        issues.append({
            "split": split,
            "file": str(BASE / split),
            "issue": "Missing images or labels directory"
        })
        continue

    images = {
        p.stem: p
        for p in image_dir.iterdir()
        if p.is_file()
        and p.suffix.lower() in IMAGE_EXTENSIONS
    }

    labels = {
        p.stem: p
        for p in label_dir.glob("*.txt")
        if p.is_file()
    }

    image_total += len(images)
    label_total += len(labels)

    # Check images without labels
    for stem in sorted(images.keys() - labels.keys()):
        issues.append({
            "split": split,
            "file": str(images[stem]),
            "issue": "Image has no matching label file"
        })

    # Check labels without images
    for stem in sorted(labels.keys() - images.keys()):
        issues.append({
            "split": split,
            "file": str(labels[stem]),
            "issue": "Label has no matching image"
        })

    # Analyse images that have matching labels
    for stem, image_path in images.items():

        label_path = labels.get(stem)

        if label_path is None:
            continue

        try:
            with Image.open(image_path) as im:
                img_w, img_h = im.size
                im.verify()

        except Exception as e:
            issues.append({
                "split": split,
                "file": str(image_path),
                "issue": f"Unreadable image: {e}"
            })
            continue

        try:
            lines = label_path.read_text(
                encoding="utf-8-sig"
            ).splitlines()

        except Exception as e:
            issues.append({
                "split": split,
                "file": str(label_path),
                "issue": f"Cannot read label: {e}"
            })
            continue

        valid_boxes = 0
        nonempty_annotations = 0

        for line_no, line in enumerate(lines, start=1):

            line = line.strip()

            if not line:
                continue

            nonempty_annotations += 1
            annotation_total += 1

            parts = line.split()

            if len(parts) != 5:
                issues.append({
                    "split": split,
                    "file": str(label_path),
                    "issue": (
                        f"Line {line_no}: expected 5 values"
                    )
                })
                continue

            try:
                class_value = float(parts[0])
                xc, yc, bw, bh = map(float, parts[1:])

            except ValueError:
                issues.append({
                    "split": split,
                    "file": str(label_path),
                    "issue": (
                        f"Line {line_no}: non-numeric value"
                    )
                })
                continue

            values = [class_value, xc, yc, bw, bh]

            if not all(math.isfinite(v) for v in values):
                issues.append({
                    "split": split,
                    "file": str(label_path),
                    "issue": (
                        f"Line {line_no}: non-finite value"
                    )
                })
                continue

            if not class_value.is_integer():
                issues.append({
                    "split": split,
                    "file": str(label_path),
                    "issue": (
                        f"Line {line_no}: class ID is not an integer"
                    )
                })
                continue

            class_id = int(class_value)

            class_counts[class_id] += 1
            split_counts[(split, class_id)] += 1

            reasons = []

            if class_id not in CLASS_NAMES:
                reasons.append("Unknown class ID")

            # Normalized centre coordinates
            if not (
                -TOLERANCE <= xc <= 1 + TOLERANCE
                and -TOLERANCE <= yc <= 1 + TOLERANCE
            ):
                reasons.append(
                    "Center outside normalized range"
                )

            # Width and height must be positive and no greater than 1
            if not (
                0 < bw <= 1 + TOLERANCE
                and 0 < bh <= 1 + TOLERANCE
            ):
                reasons.append(
                    "Width/height outside valid range"
                )

            # Check box boundaries, allowing tiny rounding differences
            x_min = xc - bw / 2
            x_max = xc + bw / 2
            y_min = yc - bh / 2
            y_max = yc + bh / 2

            if (
                x_min < -TOLERANCE
                or x_max > 1 + TOLERANCE
            ):
                reasons.append(
                    "Box exceeds horizontal image boundary"
                )

            if (
                y_min < -TOLERANCE
                or y_max > 1 + TOLERANCE
            ):
                reasons.append(
                    "Box exceeds vertical image boundary"
                )

            is_valid = len(reasons) == 0

            if is_valid:
                valid_boxes += 1
            else:
                issues.append({
                    "split": split,
                    "file": str(label_path),
                    "issue": (
                        f"Line {line_no}: "
                        + "; ".join(reasons)
                    )
                })

            box_rows.append({
                "split": split,
                "image": image_path.name,
                "label": label_path.name,
                "line": line_no,
                "class_id": class_id,
                "class_name": CLASS_NAMES.get(
                    class_id, "UNKNOWN"
                ),
                "x_center": xc,
                "y_center": yc,
                "width": bw,
                "height": bh,
                "image_width": img_w,
                "image_height": img_h,
                "valid_box": is_valid
            })

        image_label_rows.append({
            "split": split,
            "image": image_path.name,
            "label": label_path.name,
            "image_width": img_w,
            "image_height": img_h,
            "annotations": nonempty_annotations,
            "valid_boxes": valid_boxes
        })


# Build class distribution report
class_rows = []

for class_id in sorted(set(class_counts) | set(CLASS_NAMES)):
    class_rows.append({
        "class_id": class_id,
        "class_name": CLASS_NAMES.get(
            class_id, "UNKNOWN"
        ),
        "annotation_count": class_counts[class_id]
    })


# Write reports
write_csv(
    "class_distribution.csv",
    class_rows,
    ["class_id", "class_name", "annotation_count"]
)

write_csv(
    "bounding_boxes.csv",
    box_rows,
    [
        "split", "image", "label", "line",
        "class_id", "class_name",
        "x_center", "y_center", "width", "height",
        "image_width", "image_height", "valid_box"
    ]
)

write_csv(
    "image_label_matching.csv",
    image_label_rows,
    [
        "split", "image", "label",
        "image_width", "image_height",
        "annotations", "valid_boxes"
    ]
)

write_csv(
    "validation_issues.csv",
    issues,
    ["split", "file", "issue"]
)


# Print summary
print("\n===== RDD2022 ANALYSIS SUMMARY =====")
print("Images found:", image_total)
print("Label files found:", label_total)
print("Annotations read:", annotation_total)

print("\nClass counts (mapping must be verified):")

for row in class_rows:
    print(
        f"ID {row['class_id']} ({row['class_name']}): "
        f"{row['annotation_count']} annotations"
    )

print("\nImage-label matching:")

for split in ["train", "val", "test"]:
    matched = sum(
        1 for row in image_label_rows
        if row["split"] == split
    )

    print(
        f"{split}: {matched} images have "
        "readable matching labels"
    )

print("\nValid bounding boxes:", sum(
    1 for row in box_rows if row["valid_box"]
))

print("Invalid bounding boxes:", sum(
    1 for row in box_rows if not row["valid_box"]
))

print("Validation issue records:", len(issues))
print("Reports saved to:", OUT)
