import os
import numpy as np
from PIL import Image

# Dataset paths
DATASET_PATH = r"D:\infrascan\datasets\DeepCrack\dataset\extracted"

TRAIN_IMAGES = os.path.join(DATASET_PATH, "train_img")
TRAIN_MASKS = os.path.join(DATASET_PATH, "train_lab")

OUTPUT_SIZE = (256, 256)


def load_dataset(image_folder, mask_folder):

    images = []
    masks = []

    image_files = sorted(
        [f for f in os.listdir(image_folder) if f.lower().endswith(".jpg")]
    )

    for filename in image_files:

        image_path = os.path.join(image_folder, filename)
        mask_path = os.path.join(
            mask_folder, os.path.splitext(filename)[0] + ".png"
        )

        if not os.path.exists(mask_path):
            print("Missing mask:", filename)
            continue

        # Load image
        image = Image.open(image_path).convert("RGB")
        image = image.resize(OUTPUT_SIZE, Image.Resampling.BILINEAR)

        # Load corresponding mask
        mask = Image.open(mask_path).convert("L")
        mask = mask.resize(OUTPUT_SIZE, Image.Resampling.NEAREST)

        # Normalize image to 0-1
        image_array = np.asarray(image, dtype=np.float32) / 255.0

        # Convert mask to binary 0 or 1
        mask_array = np.asarray(mask, dtype=np.uint8)
        mask_array = (mask_array > 127).astype(np.float32)

        images.append(image_array)
        masks.append(mask_array[..., np.newaxis])

    return np.array(images), np.array(masks)


if __name__ == "__main__":

    print("Loading DeepCrack training dataset...")

    X_train, Y_train = load_dataset(TRAIN_IMAGES, TRAIN_MASKS)

    print("\nDataset preparation completed!")
    print("Images shape:", X_train.shape)
    print("Masks shape:", Y_train.shape)
    print("Image data type:", X_train.dtype)
    print("Mask data type:", Y_train.dtype)
    print("Image pixel range:", X_train.min(), "to", X_train.max())
    print("Mask values:", np.unique(Y_train))