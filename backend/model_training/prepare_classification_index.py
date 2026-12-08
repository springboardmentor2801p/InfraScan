from pathlib import Path
import csv

ROOT = Path("datasets/RDD2022")
OUTPUT = Path("backend/model_training/rdd2022_classification_index.csv")

CLASS_NAMES = {
    0: "Longitudinal Crack",
    1: "Transverse Crack",
    2: "Alligator Crack",
    3: "Pothole"
}

IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png"]

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

rows = []
invalid_count = 0
excluded_other = 0

for split in ["train", "val", "test"]:

    label_dir = ROOT / split / "labels"
    image_dir = ROOT / split / "images"

    split_counts = {class_id: 0 for class_id in CLASS_NAMES}

    for label_path in sorted(label_dir.glob("*.txt")):

        image_path = None

        for ext in IMAGE_EXTENSIONS:
            candidate = image_dir / (label_path.stem + ext)
            if candidate.exists():
                image_path = candidate
                break

        if image_path is None:
            continue

        for line in label_path.read_text().splitlines():

            parts = line.split()

            if len(parts) != 5:
                invalid_count += 1
                continue

            try:
                class_id = int(parts[0])
                xc, yc, width, height = map(float, parts[1:])

                if class_id == 4:
                    excluded_other += 1
                    continue

                if class_id not in CLASS_NAMES:
                    invalid_count += 1
                    continue

                if not all(0 <= v <= 1 for v in [xc, yc, width, height]):
                    invalid_count += 1
                    continue

                if width <= 0 or height <= 0:
                    invalid_count += 1
                    continue

                rows.append({
                    "split": split,
                    "image_path": image_path.as_posix(),
                    "class_id": class_id,
                    "class_name": CLASS_NAMES[class_id],
                    "x_center": xc,
                    "y_center": yc,
                    "width": width,
                    "height": height
                })

                split_counts[class_id] += 1

            except (ValueError, TypeError):
                invalid_count += 1

    print(f"\n===== {split.upper()} =====")
    for class_id, name in CLASS_NAMES.items():
        print(f"{name}: {split_counts[class_id]}")
    print(f"Four-class samples: {sum(split_counts.values())}")

with OUTPUT.open("w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=[
        "split", "image_path", "class_id", "class_name",
        "x_center", "y_center", "width", "height"
    ])
    writer.writeheader()
    writer.writerows(rows)

print("\n===== INDEX SUMMARY =====")
print("Total four-class samples:", len(rows))
print("Excluded Other annotations:", excluded_other)
print("Invalid annotations skipped:", invalid_count)
print("CSV saved to:", OUTPUT.resolve())
