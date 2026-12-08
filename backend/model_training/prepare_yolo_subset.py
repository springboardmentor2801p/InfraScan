from pathlib import Path
from collections import defaultdict
import random
import shutil

ROOT = Path("datasets/RDD2022")
OUTPUT = Path("datasets/RDD2022_YOLO_small")
RANDOM_SEED = 42

QUOTAS = {
    "train": {"per_class": 250, "background": 100},
    "val":   {"per_class": 60,  "background": 40},
    "test":  {"per_class": 60,  "background": 40},
}

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
random.seed(RANDOM_SEED)


def valid_box(parts):
    try:
        class_id = int(parts[0])
        x, y, w, h = map(float, parts[1:])
        return (
            0 <= class_id <= 4
            and 0 <= x <= 1
            and 0 <= y <= 1
            and 0 < w <= 1
            and 0 < h <= 1
        )
    except (ValueError, IndexError):
        return False


def prepare_split(split):
    image_dir = ROOT / split / "images"
    label_dir = ROOT / split / "labels"

    images = {
        p.stem: p for p in image_dir.iterdir()
        if p.is_file() and p.suffix.lower() in EXTENSIONS
    }

    class_images = defaultdict(list)
    background_images = []

    for label in label_dir.glob("*.txt"):
        if label.stem not in images:
            continue

        target_classes = set()

        for line in label.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) == 5 and valid_box(parts):
                class_id = int(parts[0])
                if class_id in range(4):
                    target_classes.add(class_id)

        if target_classes:
            for class_id in target_classes:
                class_images[class_id].append(label.stem)
        else:
            background_images.append(label.stem)

    selected = set()
    quota = QUOTAS[split]

    for class_id in range(4):
        candidates = list(set(class_images[class_id]))
        count = min(quota["per_class"], len(candidates))
        selected.update(random.sample(candidates, count))

    bg_count = min(quota["background"], len(background_images))
    selected.update(random.sample(background_images, bg_count))

    out_images = OUTPUT / split / "images"
    out_labels = OUTPUT / split / "labels"
    out_images.mkdir(parents=True, exist_ok=True)
    out_labels.mkdir(parents=True, exist_ok=True)

    for stem in sorted(selected):
        source_image = images[stem]
        source_label = label_dir / f"{stem}.txt"

        shutil.copy2(source_image, out_images / source_image.name)

        clean_lines = []
        for line in source_label.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) == 5 and valid_box(parts):
                if int(parts[0]) in range(4):
                    clean_lines.append(" ".join(parts))

        (out_labels / f"{stem}.txt").write_text(
            "\n".join(clean_lines),
            encoding="utf-8"
        )

    total_size = sum(p.stat().st_size for p in out_images.iterdir())

    print(f"\n{split.upper()}")
    print(f"Selected images: {len(selected)}")
    print(f"Background images: {bg_count}")
    print(f"Image storage: {total_size / (1024**2):.2f} MB")


def main():
    if not ROOT.exists():
        raise FileNotFoundError(f"Dataset not found: {ROOT}")

    if OUTPUT.exists():
        raise FileExistsError(
            f"{OUTPUT} already exists. Not overwriting existing files."
        )

    for split in ["train", "val", "test"]:
        prepare_split(split)

    yaml_text = """path: C:/InfraScan/datasets/RDD2022_YOLO_small
train: train/images
val: val/images
test: test/images

names:
  0: longitudinal_crack
  1: transverse_crack
  2: alligator_crack
  3: pothole
"""

    (OUTPUT / "data.yaml").write_text(yaml_text, encoding="utf-8")
    print("\nYOLO subset created successfully.")
    print(f"Dataset configuration: {OUTPUT / 'data.yaml'}")


if __name__ == "__main__":
    main()
