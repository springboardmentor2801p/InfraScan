
from pathlib import Path

DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}

if not DATASET_DIR.exists():
    print(f"Dataset folder not found: {DATASET_DIR}")
else:
    for dataset in sorted(DATASET_DIR.iterdir()):
        if not dataset.is_dir():
            continue

        print(f"\n{'=' * 55}")
        print(f"DATASET: {dataset.name}")
        print(f"PATH: {dataset}")

        image_count = 0
        other_files = 0
        examples = []

        for file in dataset.rglob("*"):
            if not file.is_file():
                continue

            if file.suffix.lower() in IMAGE_EXTENSIONS:
                image_count += 1
                if len(examples) < 5:
                    examples.append(file.relative_to(dataset))
            else:
                other_files += 1

        print(f"Images found: {image_count}")
        print(f"Other files: {other_files}")
        print("Sample image paths:")

        for example in examples:
            print(f"  - {example}")

        print("Top-level contents:")
        for item in list(dataset.iterdir())[:15]:
            kind = "Folder" if item.is_dir() else "File"
            print(f"  [{kind}] {item.name}")
