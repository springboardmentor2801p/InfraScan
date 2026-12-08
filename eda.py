
from pathlib import Path
from collections import Counter
import time
import warnings

import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image, ImageFile

# Allow PIL to handle some truncated images where possible.
ImageFile.LOAD_TRUNCATED_IMAGES = True
warnings.filterwarnings("ignore")

# --------------------------------------------------
# 1. PROJECT PATHS AND SETTINGS
# --------------------------------------------------

BASE_DIR = Path(r"C:\InfraScan")
DATASETS_DIR = BASE_DIR / "datasets"
OUTPUT_DIR = BASE_DIR / "eda_results"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DATASETS = {
    "SDNET2018": DATASETS_DIR / "sdnet",
    "RDD2022": DATASETS_DIR / "rdd2022",
    "Crack500": DATASETS_DIR / "crack500",
}

IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp",
    ".tif", ".tiff", ".webp"
}

PROGRESS_INTERVAL = 500


# --------------------------------------------------
# 2. FIND IMAGE FILES
# --------------------------------------------------

def find_images(dataset_path):
    """Find image files recursively inside a dataset folder."""
    if not dataset_path.exists():
        return []

    return [
        file_path
        for file_path in dataset_path.rglob("*")
        if file_path.is_file()
        and file_path.suffix.lower() in IMAGE_EXTENSIONS
    ]


# --------------------------------------------------
# 3. SCAN ONE DATASET
# --------------------------------------------------

def scan_dataset(
    dataset_name,
    dataset_path,
    all_metadata,
    all_folder_counts,
    all_errors
):
    print("\n" + "=" * 60)
    print(f"Scanning {dataset_name}...")
    print(f"Dataset path: {dataset_path}")
    print("=" * 60)

    if not dataset_path.exists():
        print("WARNING: Dataset folder not found!")

        return {
            "dataset": dataset_name,
            "dataset_path": str(dataset_path),
            "images_found": 0,
            "images_read": 0,
            "unreadable_images": 0,
            "status": "Folder not found",
        }

    image_files = find_images(dataset_path)
    total_images = len(image_files)

    print(f"Images found: {total_images}")

    if total_images == 0:
        print("No supported image files found.")

        return {
            "dataset": dataset_name,
            "dataset_path": str(dataset_path),
            "images_found": 0,
            "images_read": 0,
            "unreadable_images": 0,
            "status": "No images found",
        }

    readable_count = 0
    unreadable_count = 0
    start_time = time.time()

    folder_counter = Counter()

    for index, image_path in enumerate(image_files, start=1):
        try:
            with Image.open(image_path) as image:
                width, height = image.size
                image_format = image.format or image_path.suffix.lower()

            relative_path = image_path.relative_to(dataset_path)

            if len(relative_path.parts) > 1:
                folder_name = relative_path.parts[0]
            else:
                folder_name = "(root)"

            folder_counter[folder_name] += 1
            readable_count += 1

            all_metadata.append({
                "dataset": dataset_name,
                "file_name": image_path.name,
                "relative_path": str(relative_path),
                "folder": folder_name,
                "width": width,
                "height": height,
                "format": image_format,
                "file_size_kb": round(
                    image_path.stat().st_size / 1024, 2
                ),
                "status": "OK",
            })

        except Exception as error:
            unreadable_count += 1

            all_errors.append({
                "dataset": dataset_name,
                "file_path": str(image_path),
                "error": str(error),
            })

        if (
            index % PROGRESS_INTERVAL == 0
            or index == total_images
        ):
            elapsed = time.time() - start_time
            percent = index / total_images * 100

            print(
                f"\rProgress: {index:,}/{total_images:,} "
                f"({percent:.1f}%) | "
                f"Readable: {readable_count:,} | "
                f"Errors: {unreadable_count:,} | "
                f"Elapsed: {elapsed:.1f}s",
                end="",
                flush=True,
            )

    print()

    for folder_name, count in folder_counter.items():
        all_folder_counts.append({
            "dataset": dataset_name,
            "folder": folder_name,
            "image_count": count,
        })

    elapsed = round(time.time() - start_time, 2)

    print(f"Finished {dataset_name} in {elapsed} seconds.")

    return {
        "dataset": dataset_name,
        "dataset_path": str(dataset_path),
        "images_found": total_images,
        "images_read": readable_count,
        "unreadable_images": unreadable_count,
        "scan_time_seconds": elapsed,
        "status": "Completed",
    }


# --------------------------------------------------
# 4. SAVE CSV FILES
# --------------------------------------------------

def save_csv_files(summaries, metadata, folders, errors):
    """Save the EDA results to CSV files."""

    pd.DataFrame(summaries).to_csv(
        OUTPUT_DIR / "dataset_summary.csv",
        index=False
    )

    pd.DataFrame(metadata).to_csv(
        OUTPUT_DIR / "image_metadata.csv",
        index=False
    )

    pd.DataFrame(folders).to_csv(
        OUTPUT_DIR / "folder_distribution.csv",
        index=False
    )

    pd.DataFrame(errors).to_csv(
        OUTPUT_DIR / "unreadable_images.csv",
        index=False
    )


# --------------------------------------------------
# 5. GENERATE GRAPHS
# --------------------------------------------------

def create_graphs(summaries, metadata, folders):

    # Dataset image counts
    summary_df = pd.DataFrame(summaries)

    if not summary_df.empty:
        plt.figure(figsize=(10, 6))

        plt.bar(
            summary_df["dataset"],
            summary_df["images_found"]
        )

        plt.title("Number of Images in Each Dataset")
        plt.xlabel("Dataset")
        plt.ylabel("Number of Images")
        plt.xticks(rotation=15)
        plt.tight_layout()

        plt.savefig(
            OUTPUT_DIR / "dataset_image_counts.png",
            dpi=200
        )
        plt.close()

        print("Created dataset_image_counts.png")

    metadata_df = pd.DataFrame(metadata)
    folders_df = pd.DataFrame(folders)

    if metadata_df.empty:
        print("No readable images available for graphs.")
        return

    # --------------------------------------------------
    # Overall Image Dimensions
    # --------------------------------------------------

    plt.figure(figsize=(10, 6))

    for dataset_name in metadata_df["dataset"].unique():
        subset = metadata_df[
            metadata_df["dataset"] == dataset_name
        ]

        plt.scatter(
            subset["width"],
            subset["height"],
            alpha=0.4,
            s=8,
            label=dataset_name
        )

    plt.title("Image Dimensions Distribution")
    plt.xlabel("Width (pixels)")
    plt.ylabel("Height (pixels)")
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "image_dimensions.png",
        dpi=200
    )
    plt.close()

    print("Created image_dimensions.png")

    # --------------------------------------------------
    # Brightness Distribution
    # --------------------------------------------------

    brightness_records = []

    print("\nCalculating image brightness...")
    print("This may take some time for large datasets.")

    for dataset_name, subset in metadata_df.groupby("dataset"):
        dataset_path = DATASETS[dataset_name]
        total = len(subset)

        for index, (_, row) in enumerate(
            subset.iterrows(), start=1
        ):
            image_path = dataset_path / row["relative_path"]

            try:
                with Image.open(image_path) as image:
                    # Convert to grayscale and resize for efficiency.
                    gray_image = image.convert("L").resize((64, 64))

                    # Calculate mean pixel intensity from 0 to 255.
                    brightness = sum(
                        gray_image.getdata()
                    ) / (64 * 64)

                brightness_records.append({
                    "dataset": dataset_name,
                    "brightness": brightness,
                })

            except Exception:
                # Skip images that fail during brightness calculation.
                continue

            if (
                index % PROGRESS_INTERVAL == 0
                or index == total
            ):
                print(
                    f"\r{dataset_name}: "
                    f"{index:,}/{total:,} images processed",
                    end="",
                    flush=True
                )

        print()

    brightness_df = pd.DataFrame(brightness_records)

    if not brightness_df.empty:
        plt.figure(figsize=(10, 6))

        for dataset_name in brightness_df["dataset"].unique():
            values = brightness_df.loc[
                brightness_df["dataset"] == dataset_name,
                "brightness"
            ]

            plt.hist(
                values,
                bins=30,
                alpha=0.45,
                label=dataset_name
            )

        plt.title("Brightness Distribution of Images")
        plt.xlabel("Average Grayscale Brightness (0-255)")
        plt.ylabel("Number of Images")
        plt.legend()
        plt.tight_layout()

        plt.savefig(
            OUTPUT_DIR / "brightness_distribution.png",
            dpi=200
        )
        plt.close()

        print("Created brightness_distribution.png")

        # Save actual brightness measurements for reference.
        brightness_df.to_csv(
            OUTPUT_DIR / "brightness_values.csv",
            index=False
        )

        print("Created brightness_values.csv")

    else:
        print("No brightness values available.")

    # --------------------------------------------------
    # Dataset-wise Image Dimensions
    # --------------------------------------------------

    for dataset_name in metadata_df["dataset"].unique():
        subset = metadata_df[
            metadata_df["dataset"] == dataset_name
        ]

        plt.figure(figsize=(8, 5))

        plt.hist(
            subset["width"],
            bins=30,
            alpha=0.7,
            label="Width"
        )

        plt.hist(
            subset["height"],
            bins=30,
            alpha=0.7,
            label="Height"
        )

        plt.title(f"Image Dimensions: {dataset_name}")
        plt.xlabel("Pixels")
        plt.ylabel("Number of Images")
        plt.legend()
        plt.tight_layout()

        output_name = f"{dataset_name.lower()}_dimensions.png"

        plt.savefig(
            OUTPUT_DIR / output_name,
            dpi=200
        )
        plt.close()

        print(f"Created {output_name}")

    # --------------------------------------------------
    # Folder Distribution
    # --------------------------------------------------

    if not folders_df.empty:
        for dataset_name in folders_df["dataset"].unique():
            subset = folders_df[
                folders_df["dataset"] == dataset_name
            ].sort_values(
                "image_count",
                ascending=False
            )

            plt.figure(figsize=(10, 6))

            plt.bar(
                subset["folder"],
                subset["image_count"]
            )

            plt.title(f"Folder Distribution: {dataset_name}")
            plt.xlabel("Folder")
            plt.ylabel("Number of Images")
            plt.xticks(rotation=45, ha="right")
            plt.tight_layout()

            output_name = f"{dataset_name.lower()}_folders.png"

            plt.savefig(
                OUTPUT_DIR / output_name,
                dpi=200
            )
            plt.close()

            print(f"Created {output_name}")

    # --------------------------------------------------
    # Sample Images
    # --------------------------------------------------

    sample_items = []

    for dataset_name in metadata_df["dataset"].unique():
        subset = metadata_df[
            metadata_df["dataset"] == dataset_name
        ].head(3)

        for _, row in subset.iterrows():
            full_path = (
                DATASETS[dataset_name] / row["relative_path"]
            )

            sample_items.append(
                (dataset_name, full_path, row["folder"])
            )

    if sample_items:
        columns = 3
        rows = (len(sample_items) + columns - 1) // columns

        fig, axes = plt.subplots(
            rows,
            columns,
            figsize=(12, 4 * rows),
            squeeze=False
        )

        for ax in axes.flat:
            ax.axis("off")

        for ax, (dataset_name, path, folder) in zip(
            axes.flat, sample_items
        ):
            try:
                with Image.open(path) as image:
                    ax.imshow(image.convert("RGB"))

                ax.set_title(f"{dataset_name}\n{folder}")
                ax.axis("off")

            except Exception:
                ax.set_title("Unable to display image")

        plt.tight_layout()

        plt.savefig(
            OUTPUT_DIR / "sample_images.png",
            dpi=200
        )
        plt.close()

        print("Created sample_images.png")


# --------------------------------------------------
# 6. CREATE TEXT REPORT
# --------------------------------------------------

def create_report(summaries, metadata, errors):

    report_path = OUTPUT_DIR / "eda_report.txt"
    metadata_df = pd.DataFrame(metadata)

    with open(report_path, "w", encoding="utf-8") as report:
        report.write(
            "InfraScan - Exploratory Data Analysis Report\n"
        )
        report.write("=" * 55 + "\n\n")

        report.write("DATASET SUMMARY\n")
        report.write("-" * 55 + "\n")

        for item in summaries:
            report.write(f"\nDataset: {item['dataset']}\n")
            report.write(f"Path: {item['dataset_path']}\n")
            report.write(f"Images found: {item['images_found']}\n")
            report.write(f"Readable images: {item['images_read']}\n")
            report.write(
                f"Unreadable images: {item['unreadable_images']}\n"
            )
            report.write(f"Status: {item['status']}\n")

        report.write("\n\nIMAGE DIMENSION SUMMARY\n")
        report.write("-" * 55 + "\n")

        if not metadata_df.empty:
            dimension_summary = metadata_df[
                ["dataset", "width", "height", "file_size_kb"]
            ].groupby("dataset").agg(
                ["count", "mean", "min", "max"]
            ).round(2)

            report.write(dimension_summary.to_string())

        else:
            report.write("No readable images were found.")

        report.write("\n\nEDA NOTES\n")
        report.write("-" * 55 + "\n")
        report.write(
            "Image counts describe files found in the local folders.\n"
        )
        report.write(
            "Folder labels are based on the first subfolder level.\n"
        )
        report.write(
            "Check dataset documentation before interpreting labels.\n"
        )
        report.write(
            f"Unreadable image files recorded: {len(errors)}\n"
        )

    print(f"Text report saved: {report_path}")


# --------------------------------------------------
# 7. MAIN PROGRAM
# --------------------------------------------------

def main():

    print("\nInfraScan - EDA Started")
    print(f"Results folder: {OUTPUT_DIR}")

    summaries = []
    all_metadata = []
    all_folder_counts = []
    all_errors = []

    for dataset_name, dataset_path in DATASETS.items():

        result = scan_dataset(
            dataset_name,
            dataset_path,
            all_metadata,
            all_folder_counts,
            all_errors
        )

        summaries.append(result)

        # Save progress after every dataset.
        save_csv_files(
            summaries,
            all_metadata,
            all_folder_counts,
            all_errors
        )

    print("\nGenerating graphs...")

    create_graphs(
        summaries,
        all_metadata,
        all_folder_counts
    )

    create_report(
        summaries,
        all_metadata,
        all_errors
    )

    # Save final CSV files.
    save_csv_files(
        summaries,
        all_metadata,
        all_folder_counts,
        all_errors
    )

    print("\n" + "=" * 60)
    print("EDA PROCESS COMPLETED!")
    print(f"Results saved in: {OUTPUT_DIR}")
    print("=" * 60)

    print("\nDataset counts:")

    for item in summaries:
        print(
            f"{item['dataset']}: "
            f"{item['images_found']:,} images found, "
            f"{item['images_read']:,} readable"
        )


if __name__ == "__main__":
    main()
