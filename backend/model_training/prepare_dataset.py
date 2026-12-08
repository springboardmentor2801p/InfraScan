
import csv
import random
from pathlib import Path

from sklearn.model_selection import train_test_split


# Project directory
BASE_DIR = Path(__file__).resolve().parents[2]

# SDNET dataset directory
DATASET_DIR = BASE_DIR / "datasets" / "SDNET"

# Output CSV file
OUTPUT_FILE = Path(__file__).resolve().parent / "splits.csv"

# Reproducibility
RANDOM_STATE = 42

# Folder-to-class mapping
CLASS_FOLDERS = {
    "D/CD": ("Crack", 1),
    "P/CP": ("Crack", 1),
    "W/CW": ("Crack", 1),
    "D/UD": ("Non-Crack", 0),
    "P/UP": ("Non-Crack", 0),
    "W/UW": ("Non-Crack", 0),
}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def collect_images():
    records = []

    for folder, (class_name, label) in CLASS_FOLDERS.items():

        image_folder = DATASET_DIR / folder

        if not image_folder.exists():
            raise FileNotFoundError(
                f"Dataset folder not found: {image_folder}"
            )

        images = [
            path for path in image_folder.rglob("*")
            if path.is_file()
            and path.suffix.lower() in IMAGE_EXTENSIONS
        ]

        print(f"{folder}: {len(images)} images")

        for image_path in images:
            records.append({
                "image_path": image_path.relative_to(
                    BASE_DIR
                ).as_posix(),
                "label": label,
                "class_name": class_name
            })

    return records


def prepare_splits(records):

    if not records:
        raise ValueError("No images found in the dataset.")

    paths = [item["image_path"] for item in records]
    labels = [item["label"] for item in records]

    # First split: 85% training + validation, 15% testing
    train_val_paths, test_paths, train_val_labels, test_labels = (
        train_test_split(
            paths,
            labels,
            test_size=0.15,
            random_state=RANDOM_STATE,
            stratify=labels
        )
    )

    # Second split: 70% training, 15% validation
    train_paths, val_paths, train_labels, val_labels = (
        train_test_split(
            train_val_paths,
            train_val_labels,
            test_size=0.15 / 0.85,
            random_state=RANDOM_STATE,
            stratify=train_val_labels
        )
    )

    splits = []

    for paths_list, labels_list, split_name in [
        (train_paths, train_labels, "train"),
        (val_paths, val_labels, "validation"),
        (test_paths, test_labels, "test")
    ]:

        for path, label in zip(paths_list, labels_list):
            splits.append({
                "image_path": path,
                "label": label,
                "class_name": "Crack" if label == 1 else "Non-Crack",
                "split": split_name
            })

    return splits


def save_splits(splits):

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "image_path",
                "label",
                "class_name",
                "split"
            ]
        )

        writer.writeheader()
        writer.writerows(splits)


def print_summary(splits):

    print("\n===== DATASET SPLIT SUMMARY =====")

    for split_name in ["train", "validation", "test"]:

        split_records = [
            item for item in splits
            if item["split"] == split_name
        ]

        crack_count = sum(
            item["label"] == 1 for item in split_records
        )

        non_crack_count = sum(
            item["label"] == 0 for item in split_records
        )

        print(f"\n{split_name.upper()}")
        print(f"Total images : {len(split_records)}")
        print(f"Crack images : {crack_count}")
        print(f"Non-Crack    : {non_crack_count}")

    print("\nCSV saved at:")
    print(OUTPUT_FILE)


def main():

    print("Collecting SDNET images...\n")

    records = collect_images()

    print(f"\nTotal images collected: {len(records)}")

    splits = prepare_splits(records)

    save_splits(splits)

    print_summary(splits)


if __name__ == "__main__":
    main()
