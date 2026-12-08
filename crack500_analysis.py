
from pathlib import Path
from collections import Counter
import csv

from PIL import Image
import numpy as np

BASE = Path(r"C:\InfraScan\datasets\crack500")
OUT = Path(r"C:\InfraScan\eda_results\crack500")

OUT.mkdir(parents=True, exist_ok=True)

IMAGE_EXTS = {".jpg", ".jpeg"}
MASK_EXTS = {".png"}

image_rows = []
mask_rows = []
pair_rows = []
issues = []

def inspect_image(path):
    try:
        with Image.open(path) as img:
            img.verify()

        with Image.open(path) as img:
            return img.size, img.mode, None

    except Exception as exc:
        return None, None, str(exc)


# Inspect image and PNG files in data/crop folders.
folders = [
    "traindata/traindata",
    "valdata/valdata",
    "testdata/testdata",
    "traincrop/traincrop",
    "valcrop/valcrop",
    "testcrop/testcrop",
]

for folder_name in folders:
    folder = BASE / folder_name

    if not folder.exists():
        issues.append({
            "folder": folder_name,
            "file": "",
            "issue": "Folder not found"
        })
        continue

    files = sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS | MASK_EXTS
    )

    for path in files:
        size, mode, error = inspect_image(path)

        is_mask = (
            path.suffix.lower() == ".png"
            and "_mask" in path.stem.lower()
        )

        row = {
            "folder": folder_name,
            "file": path.name,
            "width": size[0] if size else "",
            "height": size[1] if size else "",
            "mode": mode or "",
            "readable": error is None,
        }

        if is_mask:
            mask_rows.append(row)
        elif path.suffix.lower() in IMAGE_EXTS:
            image_rows.append(row)

        if error:
            issues.append({
                "folder": folder_name,
                "file": path.name,
                "issue": "Unreadable image: " + error
            })


# Match original images with masks by filename.
for split in ["traindata", "valdata", "testdata"]:
    folder = BASE / split / split

    if not folder.exists():
        continue

    images = {
        p.stem: p
        for p in folder.glob("*.jpg")
    }

    masks = {
        p.name[:-9]: p
        for p in folder.glob("*_mask.png")
    }

    for stem, image_path in sorted(images.items()):
        mask_path = masks.get(stem)

        result = {
            "split": split,
            "image": image_path.name,
            "mask": mask_path.name if mask_path else "",
            "matched": mask_path is not None,
            "image_width": "",
            "image_height": "",
            "mask_width": "",
            "mask_height": "",
            "mask_foreground_pixels": "",
            "mask_total_pixels": "",
            "crack_pixel_percent": "",
        }

        if mask_path is None:
            pair_rows.append(result)
            continue

        image_size, _, image_error = inspect_image(image_path)
        mask_size, _, mask_error = inspect_image(mask_path)

        if image_error or mask_error:
            issues.append({
                "folder": split,
                "file": image_path.name,
                "issue": "Image or mask unreadable during matching"
            })
            pair_rows.append(result)
            continue

        result["image_width"], result["image_height"] = image_size
        result["mask_width"], result["mask_height"] = mask_size

        if image_size != mask_size:
            issues.append({
                "folder": split,
                "file": image_path.name,
                "issue": (
                    f"Dimension mismatch: image={image_size}, "
                    f"mask={mask_size}"
                )
            })

        with Image.open(mask_path) as mask_image:
            mask_array = np.asarray(mask_image.convert("L"))

        foreground = int(np.count_nonzero(mask_array > 0))
        total = int(mask_array.size)

        result["mask_foreground_pixels"] = foreground
        result["mask_total_pixels"] = total
        result["crack_pixel_percent"] = round(
            foreground * 100 / total, 4
        ) if total else 0

        if foreground == 0:
            issues.append({
                "folder": split,
                "file": mask_path.name,
                "issue": "Empty mask: no non-zero pixels"
            })

        pair_rows.append(result)


def save_csv(filename, rows):
    if not rows:
        print(f"No records to write: {filename}")
        return

    with open(OUT / filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


save_csv("image_inventory.csv", image_rows)
save_csv("mask_inventory.csv", mask_rows)
save_csv("image_mask_matching.csv", pair_rows)
save_csv("validation_issues.csv", issues)

print("\n===== CRACK500 EDA SUMMARY =====")
print("Image files inspected:", len(image_rows))
print("Mask files inspected:", len(mask_rows))
print("Image-mask pairs checked:", len(pair_rows))

matched = sum(row["matched"] for row in pair_rows)
unmatched = len(pair_rows) - matched

print("Matched pairs:", matched)
print("Images without matching masks:", unmatched)
print("Validation issues:", len(issues))

if pair_rows:
    dimension_mismatches = sum(
        row["matched"]
        and row["image_width"] != row["mask_width"]
        or row["matched"]
        and row["image_height"] != row["mask_height"]
        for row in pair_rows
    )
    print("Dimension mismatch pairs:", dimension_mismatches)

print("\nReports saved to:", OUT)
print("Original dataset files were not modified.")
