import csv
from pathlib import Path
from collections import Counter

from crack_geometry import extract_crack_geometry

ROOT = Path("datasets/CRACK500/generated_masks")
OUTPUT = Path("backend/geometry_extraction/crack_geometry_results.csv")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

fields = [
    "split",
    "image",
    "status",
    "area_pixels",
    "perimeter_pixels",
    "length_pixels",
    "average_width_pixels",
    "maximum_width_pixels",
    "orientation_degrees",
    "connected_components",
    "coverage_percent",
    "error"
]

total = 0
success = 0
failed = 0

with OUTPUT.open("w", newline="", encoding="utf-8") as file:

    writer = csv.DictWriter(file, fieldnames=fields)
    writer.writeheader()

    for split in ["train", "val", "test"]:

        mask_dir = ROOT / split / "masks"
        masks = sorted(mask_dir.glob("*.png"))

        print(f"\n===== {split.upper()} =====")
        print("Masks found:", len(masks))

        status_counts = Counter()

        for index, mask_path in enumerate(masks, start=1):

            result = extract_crack_geometry(mask_path)

            row = {
                "split": split,
                **result
            }

            writer.writerow(row)

            total += 1
            status_counts[result["status"]] += 1

            if result["status"] == "Success":
                success += 1
            else:
                failed += 1

            if index % 100 == 0 or index == len(masks):
                print(
                    f"Processed {index}/{len(masks)}"
                )

        print("Successful:", status_counts["Success"])
        print("Failed:", status_counts["Failed"])

print("\n===== FINAL GEOMETRY SUMMARY =====")
print("Total masks processed:", total)
print("Successful:", success)
print("Failed:", failed)
print("Results saved to:", OUTPUT.resolve())
