
import os
import numpy as np
import tensorflow as tf
from PIL import Image

# -----------------------------
# PATHS
# -----------------------------

BASE_DIR = r"D:\infrascan\datasets\DeepCrack\dataset\extracted"

TEST_IMAGES = os.path.join(BASE_DIR, "test_img")
TEST_MASKS = os.path.join(BASE_DIR, "test_lab")

MODEL_PATH = r"D:\infrascan\models\unet_deepcrack.keras"

OUTPUT_DIR = r"D:\infrascan\models\unet_predictions"
PREDICTED_MASKS_DIR = os.path.join(OUTPUT_DIR, "predicted_masks")

os.makedirs(PREDICTED_MASKS_DIR, exist_ok=True)

# -----------------------------
# LOAD TRAINED MODEL
# -----------------------------

print("Loading trained U-Net model...")

model = tf.keras.models.load_model(
    MODEL_PATH,
    compile=False
)

print("Model loaded successfully!")

# -----------------------------
# GET TEST IMAGE FILES
# -----------------------------

image_files = sorted([
    f for f in os.listdir(TEST_IMAGES)
    if f.lower().endswith((".jpg", ".jpeg", ".png"))
])

mask_files = sorted([
    f for f in os.listdir(TEST_MASKS)
    if f.lower().endswith((".jpg", ".jpeg", ".png"))
])

print("Test images:", len(image_files))
print("Test masks:", len(mask_files))

if len(image_files) != len(mask_files):
    raise ValueError("Test image and mask counts do not match!")

# -----------------------------
# GENERATE PREDICTED MASKS
# -----------------------------

successful = 0

for index, filename in enumerate(image_files):

    image_path = os.path.join(TEST_IMAGES, filename)

    # Load and preprocess image
    image = Image.open(image_path).convert("RGB")
    image = image.resize((256, 256), Image.Resampling.BILINEAR)

    image_array = np.array(image, dtype=np.float32) / 255.0
    image_array = np.expand_dims(image_array, axis=0)

    # Predict crack mask
    prediction = model.predict(image_array, verbose=0)

    predicted_mask = prediction[0, :, :, 0]

    # Convert probabilities to binary mask
    binary_mask = (predicted_mask >= 0.5).astype(np.uint8) * 255

    # Save predicted mask
    output_path = os.path.join(
        PREDICTED_MASKS_DIR,
        os.path.splitext(filename)[0] + ".png"
    )

    Image.fromarray(binary_mask).save(output_path)

    successful += 1

    if successful % 25 == 0:
        print(f"Processed {successful}/{len(image_files)} images")

print("\nPrediction completed!")
print("Successfully processed:", successful)
print("Predicted masks saved in:", PREDICTED_MASKS_DIR)

