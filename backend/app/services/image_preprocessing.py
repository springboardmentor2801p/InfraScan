import numpy as np
from PIL import Image, ImageOps
from io import BytesIO

from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

def preprocess_image(
    image_bytes: bytes,
    target_size=(224, 224),
    model_type="mobilenet"
):
    """
    Prepare uploaded infrastructure images
    using model-specific preprocessing.
    """

    try:
        # Load image
        image = Image.open(BytesIO(image_bytes))

        # Correct EXIF orientation
        image = ImageOps.exif_transpose(image)

        # Convert to RGB
        image = image.convert("RGB")

        # Resize image
        image = image.resize(
            target_size,
            Image.Resampling.LANCZOS
        )

        # Convert to NumPy array
        image_array = np.array(
            image,
            dtype=np.float32
        )

        # Apply model-specific preprocessing
        if model_type in ["mobilenet", "mobilenet_multilabel"]:

            image_array = preprocess_input(image_array)

        elif model_type in ["unet", "cnn"]:

            image_array = image_array / 255.0

        else:
            raise ValueError(
                f"Unsupported model type: {model_type}"
            )

        return image_array

    except Exception as error:
        raise ValueError(
            f"Image preprocessing failed: {error}"
        )


def preprocess_batch(
    images,
    target_size=(224, 224),
    model_type="mobilenet"
):
    processed_images = []

    for image_bytes in images:

        processed = preprocess_image(
            image_bytes,
            target_size,
            model_type
        )

        processed_images.append(processed)

    return np.array(
        processed_images,
        dtype=np.float32
    )