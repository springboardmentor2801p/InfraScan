from pathlib import Path
import pandas as pd

BASE_DIR = Path(r"D:\infrascan\datasets\rdd2022_yolo")

SPLITS = ["train", "val"]

# Main crack categories
CRACK_CLASSES = {
    0: "longitudinal",
    3: "transverse",
    5: "alligator"
}

rows = []

for split in SPLITS:
    image_dir = BASE_DIR / "images" / split
    label_dir = BASE_DIR / "labels" / split

    for image_path in image_dir.iterdir():
        if not image_path.is_file():
            continue

        label_path = label_dir / f"{image_path.stem}.txt"

        if not label_path.exists():
            print(f"Missing label: {image_path.name}")
            continue

        present_classes = set()

        for line in label_path.read_text().splitlines():
            parts = line.strip().split()

            if not parts:
                continue

            class_id = int(parts[0])

            if class_id in CRACK_CLASSES:
                present_classes.add(class_id)

        row = {
            "image_path": str(image_path),
            "split": split
        }

        for class_id, class_name in CRACK_CLASSES.items():
            row[class_name] = int(class_id in present_classes)

        rows.append(row)

df = pd.DataFrame(rows)

OUTPUT_DIR = Path(r"D:\infrascan\datasets\crack_type")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

output_file = OUTPUT_DIR / "crack_type_dataset.csv"
df.to_csv(output_file, index=False)

print("\nDataset preparation completed!")
print("Total images:", len(df))
print("\nSplit counts:")
print(df["split"].value_counts())

print("\nCrack category image counts:")
for class_name in CRACK_CLASSES.values():
    print(class_name, ":", df[class_name].sum())

print("\nImages with no selected crack category:",
      (df[list(CRACK_CLASSES.values())].sum(axis=1) == 0).sum())

print("\nImages with multiple crack categories:",
      (df[list(CRACK_CLASSES.values())].sum(axis=1) > 1).sum())

print("\nSaved:", output_file)