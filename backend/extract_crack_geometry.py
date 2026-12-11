import os
import cv2
import numpy as np
import pandas as pd

# --------------------------------
# PATHS
# --------------------------------

PREDICTED_DIR = (
    r"D:\infrascan\models\unet_predictions\predicted_masks"
)

OUTPUT_DIR = r"D:\infrascan\models\crack_geometry"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# --------------------------------
# GEOMETRY EXTRACTION
# --------------------------------

def extract_geometry(mask_path):

    # Load predicted mask
    mask = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)

    if mask is None:
        raise ValueError(f"Cannot read mask: {mask_path}")

    # Convert to binary
    binary = (mask >= 128).astype(np.uint8)

    # Crack area in pixels
    crack_area = int(np.sum(binary))

    if crack_area == 0:
        return {
            "crack_area_pixels": 0,
            "crack_length_pixels": 0.0,
            "average_width_pixels": 0.0,
            "maximum_width_pixels": 0.0
        }

    # Skeletonization
    skeleton = cv2.ximgproc.thinning(
        binary * 255
    )

    skeleton_binary = skeleton > 0

    # Approximate skeleton length
    crack_length = float(np.sum(skeleton_binary))

    # Distance transform
    distance = cv2.distanceTransform(
        binary,
        cv2.DIST_L2,
        5
    )

    # Estimate width along skeleton
    widths = 2.0 * distance[skeleton_binary]

    average_width = (
        float(np.mean(widths)) if len(widths) else 0.0
    )

    maximum_width = (
        float(np.max(widths)) if len(widths) else 0.0
    )

    return {
        "crack_area_pixels": crack_area,
        "crack_length_pixels": crack_length,
        "average_width_pixels": average_width,
        "maximum_width_pixels": maximum_width
    }


# --------------------------------
# PROCESS ALL PREDICTED MASKS
# --------------------------------

mask_files = sorted([
    f for f in os.listdir(PREDICTED_DIR)
    if f.lower().endswith(".png")
])

print("Predicted masks found:", len(mask_files))

results = []

for filename in mask_files:

    mask_path = os.path.join(PREDICTED_DIR, filename)

    try:
        measurements = extract_geometry(mask_path)

        measurements["image_name"] = filename

        results.append(measurements)

    except Exception as error:
        print("Error processing", filename, ":", error)

# --------------------------------
# SAVE RESULTS
# --------------------------------

df = pd.DataFrame(results)

output_path = os.path.join(
    OUTPUT_DIR,
    "crack_geometry_results.csv"
)

df.to_csv(output_path, index=False)

print("\n========== CRACK GEOMETRY RESULTS ==========")

print("Successfully processed:", len(results))

if len(df) > 0:
    print("\nAverage measurements:")
    print(df[
        [
            "crack_area_pixels",
            "crack_length_pixels",
            "average_width_pixels",
            "maximum_width_pixels"
        ]
    ].mean().round(2))

print("\nResults saved to:", output_path)