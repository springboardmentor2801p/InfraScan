
from pathlib import Path
from PIL import Image
import csv

ROOT = Path(r"C:\InfraScan")
DATA = ROOT / "datasets"
OUT = ROOT / "eda_results"
CRACK = DATA / "crack500"
CRACK_OUT = OUT / "crack500"
CORRECTED = CRACK_OUT / "corrected_masks"

CRACK_OUT.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

issues = []
crop_rows = []
mask_rows = []

def image_info(path):
    try:
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            return im.size, None
    except Exception as exc:
        return None, str(exc)

# 1. Validate corrected copies against original images.
for name in [
    "20160326_144512.jpg",
    "20160326_150319.jpg",
    "20160330_170428.jpg",
]:
    image_path = CRACK / "traindata" / "traindata" / name
    mask_path = CORRECTED / (Path(name).stem + "_mask.png")

    row = {"image": name, "corrected_mask": mask_path.name}
    image_size, image_error = image_info(image_path)
    mask_size, mask_error = image_info(mask_path)

    row["image_size"] = str(image_size)
    row["mask_size"] = str(mask_size)
    row["dimensions_match"] = (
        image_size is not None and image_size == mask_size
    )
    row["status"] = "OK" if row["dimensions_match"] else "CHECK"
    mask_rows.append(row)

    if image_error or mask_error or not row["dimensions_match"]:
        issues.append({
            "area": "corrected_masks",
            "file": name,
            "issue": "Unreadable file or dimensions do not match"
        })

# 2. Audit crop JPG/PNG files sharing the same filename stem.
# Treat these as candidate pairs, not confirmed masks, until verified.
for split in ["traincrop", "valcrop", "testcrop"]:
    folder = CRACK / split / split

    if not folder.exists():
        issues.append({
            "area": "crop_pairs",
            "file": split,
            "issue": "Crop folder not found"
        })
        continue

    jpgs = {
        p.stem: p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg"}
    }
    pngs = {
        p.stem: p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() == ".png"
    }

    for stem, image_path in sorted(jpgs.items()):
        png_path = pngs.get(stem)
        row = {
            "split": split,
            "stem": stem,
            "image": image_path.name,
            "png_candidate": png_path.name if png_path else "",
            "candidate_pair_found": png_path is not None,
            "image_size": "",
            "png_size": "",
            "dimensions_match": "",
            "png_nonzero_pixels": "",
            "status": "",
        }

        image_size, image_error = image_info(image_path)
        row["image_size"] = str(image_size)

        if image_error:
            row["status"] = "IMAGE_UNREADABLE"
            issues.append({
                "area": split,
                "file": image_path.name,
                "issue": "Unreadable crop image"
            })
        elif png_path is None:
            row["status"] = "PNG_NOT_FOUND"
            issues.append({
                "area": split,
                "file": image_path.name,
                "issue": "No same-stem PNG candidate"
            })
        else:
            png_size, png_error = image_info(png_path)
            row["png_size"] = str(png_size)
            row["dimensions_match"] = image_size == png_size

            if png_error:
                row["status"] = "PNG_UNREADABLE"
                issues.append({
                    "area": split,
                    "file": png_path.name,
                    "issue": "Unreadable PNG candidate"
                })
            else:
                with Image.open(png_path) as im:
                    gray = im.convert("L")
                    row["png_nonzero_pixels"] = sum(
                        1 for value in gray.getdata() if value > 0
                    )

                row["status"] = (
                    "DIMENSIONS_MATCH"
                    if image_size == png_size
                    else "DIMENSION_MISMATCH"
                )

                if image_size != png_size:
                    issues.append({
                        "area": split,
                        "file": stem,
                        "issue": (
                            f"Crop image size {image_size}; "
                            f"PNG size {png_size}"
                        )
                    })

        crop_rows.append(row)

    # PNG files without a matching JPG are also recorded.
    for stem, png_path in sorted(pngs.items()):
        if stem not in jpgs:
            crop_rows.append({
                "split": split,
                "stem": stem,
                "image": "",
                "png_candidate": png_path.name,
                "candidate_pair_found": False,
                "image_size": "",
                "png_size": str(image_info(png_path)[0]),
                "dimensions_match": "",
                "png_nonzero_pixels": "",
                "status": "JPG_NOT_FOUND",
            })
            issues.append({
                "area": split,
                "file": png_path.name,
                "issue": "No same-stem JPG candidate"
            })

# 3. Save reports.
def save_csv(path, rows):
    if not rows:
        path.write_text("No records\n", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

save_csv(CRACK_OUT / "corrected_mask_validation.csv", mask_rows)
save_csv(CRACK_OUT / "crop_pair_audit.csv", crop_rows)
save_csv(OUT / "remaining_eda_issues.csv", issues)

# 4. Read existing RDD2022 reports, if available.
rdd_out = OUT / "rdd2022"
rdd_issue_file = rdd_out / "validation_issues.csv"
rdd_issue_count = None

if rdd_issue_file.exists():
    with rdd_issue_file.open(
        newline="", encoding="utf-8-sig"
    ) as f:
        rdd_issue_count = sum(1 for _ in csv.DictReader(f))

# 5. Write a combined report from previously verified counts.
report = [
    "INFRASCAN - COMBINED EDA STATUS",
    "",
    "SDNET2018",
    "Images inspected: 56,092",
    "Unreadable images reported: 0",
    "",
    "RDD2022",
    "Images: 38,385",
    "Annotations: 65,712",
    "Invalid bounding boxes previously reported: 1",
    f"Current RDD validation issue records: {rdd_issue_count}",
    "Note: Verify class ID mapping against the dataset's official metadata.",
    "",
    "CRACK500",
    "Images inspected by earlier script: 3,868",
    "Original image-mask pairs checked: 500",
    "Original dimension mismatches found: 3",
    "Corrected mask copies created: 3",
    f"Corrected masks with matching dimensions: "
    f"{sum(r['dimensions_match'] for r in mask_rows)} of {len(mask_rows)}",
    f"Crop JPG/PNG candidate pairs audited: {len(crop_rows)}",
    "",
    "IMPORTANT",
    "- Crop JPG/PNG matches are candidates, not confirmed mask pairs.",
    "- Confirm crop annotations and visual alignment before training.",
    "- A matching size does not prove pixel-level alignment.",
    "- Original datasets were not modified by this script.",
    "",
    "See crop_pair_audit.csv, corrected_mask_validation.csv,",
    "and remaining_eda_issues.csv for detailed results."
]

(OUT / "combined_eda_report.txt").write_text(
    "\n".join(report), encoding="utf-8"
)

print("===== REMAINING EDA CHECKS =====")
print("Corrected masks checked:", len(mask_rows))
print("Corrected mask dimension matches:",
      sum(r["dimensions_match"] for r in mask_rows))
print("Crop JPG/PNG candidate records:", len(crop_rows))
print("New issue records:", len(issues))
print("RDD issue records:", rdd_issue_count)
print("\nReports saved to:", OUT)
print("Original dataset files were not modified.")
