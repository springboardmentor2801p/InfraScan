
import csv
from pathlib import Path

import numpy as np
from PIL import Image

from model_training.unet_segmenter import load_unet_model, IMAGE_SIZE, DEVICE
import torch


BASE_DIR = Path(__file__).resolve().parents[2]
DATASET_DIR = BASE_DIR / "datasets" / "CRACK500"

OUTPUT_DIR = DATASET_DIR / "generated_masks"

SPLITS = {
    "train": DATASET_DIR / "traincrop" / "traincrop",
    "val": DATASET_DIR / "valcrop" / "valcrop",
    "test": DATASET_DIR / "testcrop" / "testcrop",
}

THRESHOLD = 0.5
IMAGE_EXTENSIONS = {".jpg", ".jpeg"}


def generate_mask(image_path, model):
    original = Image.open(image_path).convert("RGB")
    original_width, original_height = original.size

    resized = original.resize(
        (IMAGE_SIZE, IMAGE_SIZE),
        Image.Resampling.BILINEAR
    )

    image_array = np.asarray(
        resized, dtype=np.float32
    ) / 255.0

    image_tensor = torch.from_numpy(
        image_array.transpose(2, 0, 1).copy()
    ).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        logits = model(image_tensor)
        probabilities = torch.sigmoid(logits)
        prediction = (probabilities >= THRESHOLD).float()

    mask_array = (
        prediction.squeeze().cpu().numpy() * 255
    ).astype(np.uint8)

    mask = Image.fromarray(mask_array, mode="L")

    mask = mask.resize(
        (original_width, original_height),
        Image.Resampling.NEAREST
    )

    mask_array = np.asarray(mask)

    # Create red overlay on the original image
    original_array = np.asarray(original).copy()
    overlay = original_array.copy()

    crack_pixels = mask_array > 0

    overlay[crack_pixels] = (
        0.5 * original_array[crack_pixels]
        + 0.5 * np.array([255, 0, 0])
    ).astype(np.uint8)

    crack_count = int(np.count_nonzero(crack_pixels))
    total_pixels = original_width * original_height

    coverage = (
        crack_count / total_pixels * 100
    ) if total_pixels else 0

    return mask, Image.fromarray(overlay), crack_count, total_pixels, coverage


def main():
    print("Loading trained U-Net model...")
    model = load_unet_model()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary_rows = []

    for split, image_dir in SPLITS.items():
        if not image_dir.exists():
            print(f"Missing folder: {image_dir}")
            continue

        mask_dir = OUTPUT_DIR / split / "masks"
        overlay_dir = OUTPUT_DIR / split / "overlays"

        mask_dir.mkdir(parents=True, exist_ok=True)
        overlay_dir.mkdir(parents=True, exist_ok=True)

        images = sorted(
            p for p in image_dir.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        )

        print(f"\nProcessing {split}: {len(images)} images")

        for index, image_path in enumerate(images, start=1):
            try:
                mask, overlay, crack_count, total, coverage = (
                    generate_mask(image_path, model)
                )

                output_name = image_path.stem + "_mask.png"

                mask.save(mask_dir / output_name)
                overlay.save(
                    overlay_dir / (image_path.stem + "_overlay.png")
                )

                summary_rows.append({
                    "split": split,
                    "image": image_path.name,
                    "mask": output_name,
                    "crack_pixels": crack_count,
                    "total_pixels": total,
                    "crack_coverage_percent": round(coverage, 2),
                    "status": "Success"
                })

            except Exception as error:
                summary_rows.append({
                    "split": split,
                    "image": image_path.name,
                    "mask": "",
                    "crack_pixels": 0,
                    "total_pixels": 0,
                    "crack_coverage_percent": 0,
                    "status": f"Failed: {error}"
                })

            if index % 100 == 0 or index == len(images):
                print(f"Processed {index}/{len(images)}")

    csv_path = OUTPUT_DIR / "crack_mask_summary.csv"

    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "split",
                "image",
                "mask",
                "crack_pixels",
                "total_pixels",
                "crack_coverage_percent",
                "status"
            ]
        )
        writer.writeheader()
        writer.writerows(summary_rows)

    successful = sum(
        row["status"] == "Success" for row in summary_rows
    )

    failed = len(summary_rows) - successful

    print("\n===== CRACK MASK GENERATION SUMMARY =====")
    print(f"Total images: {len(summary_rows)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Output folder: {OUTPUT_DIR}")
    print(f"CSV summary: {csv_path}")


if __name__ == "__main__":
    main()
