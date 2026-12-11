
import os
import random
import matplotlib.pyplot as plt
from PIL import Image

BASE_DIR = r"D:\infrascan\datasets\DeepCrack\dataset\extracted"

IMAGE_DIR = os.path.join(BASE_DIR, "test_img")
ACTUAL_DIR = os.path.join(BASE_DIR, "test_lab")

PREDICTED_DIR = (
    r"D:\infrascan\models\unet_predictions\predicted_masks"
)

OUTPUT_DIR = r"D:\infrascan\models\unet_visual_results"
os.makedirs(OUTPUT_DIR, exist_ok=True)

image_files = sorted([
    f for f in os.listdir(IMAGE_DIR)
    if f.lower().endswith((".jpg", ".jpeg", ".png"))
])

random.seed(42)
selected_files = random.sample(image_files, min(5, len(image_files)))

for filename in selected_files:

    base_name = os.path.splitext(filename)[0]

    # Original image
    image = Image.open(
        os.path.join(IMAGE_DIR, filename)
    ).convert("RGB")

    # Actual mask uses PNG extension
    actual = Image.open(
        os.path.join(ACTUAL_DIR, base_name + ".png")
    ).convert("L")

    # Predicted mask
    predicted = Image.open(
        os.path.join(PREDICTED_DIR, base_name + ".png")
    ).convert("L")

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))

    axes[0].imshow(image)
    axes[0].set_title("Original Image")

    axes[1].imshow(actual, cmap="gray")
    axes[1].set_title("Ground Truth Mask")

    axes[2].imshow(predicted, cmap="gray")
    axes[2].set_title("Predicted Mask")

    for ax in axes:
        ax.axis("off")

    plt.suptitle("U-Net Crack Segmentation: " + filename)
    plt.tight_layout()

    output_path = os.path.join(
        OUTPUT_DIR, base_name + "_comparison.png"
    )

    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    print("Saved:", output_path)

print("\nVisual comparison completed!")
print("Output folder:", OUTPUT_DIR)

