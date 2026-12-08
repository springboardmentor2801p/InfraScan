
from pathlib import Path
from collections import Counter

DATASET_DIR = Path(__file__).resolve().parents[2] / "datasets" / "RDD2022"

SPLITS = ["train", "val", "test"]

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

NUM_CLASSES = 5

total_images = 0
total_labels = 0
total_boxes = 0
total_empty_labels = 0
total_errors = 0

class_counts = Counter()


def validate_split(split):

    global total_images, total_labels
    global total_boxes, total_empty_labels, total_errors

    print(f"\n===== {split.upper()} VALIDATION =====")

    image_dir = DATASET_DIR / split / "images"
    label_dir = DATASET_DIR / split / "labels"

    images = {
        p.stem: p for p in image_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    }

    labels = {
        p.stem: p for p in label_dir.glob("*.txt")
    }

    print("Images found:", len(images))
    print("Labels found:", len(labels))

    total_images += len(images)
    total_labels += len(labels)

    missing_labels = set(images) - set(labels)
    missing_images = set(labels) - set(images)

    print("Images without labels:", len(missing_labels))
    print("Labels without images:", len(missing_images))

    errors = 0
    boxes = 0
    empty_labels = 0

    for stem, image_path in images.items():

        if stem not in labels:
            continue

        label_path = labels[stem]

        try:
            lines = label_path.read_text().splitlines()

            if not lines:
                empty_labels += 1
                continue

            for line_number, line in enumerate(lines, start=1):

                values = line.split()

                if len(values) != 5:
                    print(
                        f"Invalid annotation: {label_path.name}, "
                        f"line {line_number}"
                    )
                    errors += 1
                    continue

                try:
                    class_id = int(values[0])
                    x, y, width, height = map(float, values[1:])
                except ValueError:
                    errors += 1
                    continue

                if not 0 <= class_id < NUM_CLASSES:
                    print("Invalid class ID:", class_id,
                          "in", label_path.name)
                    errors += 1
                    continue

                if not all(0 <= v <= 1 for v in
                           [x, y, width, height]):
                    print("Invalid coordinate in:", label_path.name)
                    errors += 1
                    continue

                if width <= 0 or height <= 0:
                    print("Invalid box dimensions:", label_path.name)
                    errors += 1
                    continue

                class_counts[class_id] += 1
                boxes += 1

        except Exception as error:
            print("Could not read:", label_path.name, error)
            errors += 1

    total_boxes += boxes
    total_empty_labels += empty_labels
    total_errors += errors

    print("Valid bounding boxes:", boxes)
    print("Empty label files:", empty_labels)
    print("Annotation errors:", errors)


def main():

    print("RDD2022 YOLO DATASET VALIDATION")

    for split in SPLITS:
        validate_split(split)

    print("\n===== FINAL SUMMARY =====")
    print("Total images:", total_images)
    print("Total label files:", total_labels)
    print("Total bounding boxes:", total_boxes)
    print("Empty label files:", total_empty_labels)
    print("Annotation errors:", total_errors)

    print("\n===== CLASS DISTRIBUTION =====")

    for class_id in range(NUM_CLASSES):
        print(
            f"Class {class_id}: "
            f"{class_counts[class_id]} bounding boxes"
        )


if __name__ == "__main__":
    main()
