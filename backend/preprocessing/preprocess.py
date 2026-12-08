
from pathlib import Path
import argparse

import numpy as np
from PIL import Image, ImageOps


IMAGE_SIZE = (224, 224)

SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".webp"}


def preprocess_image(input_path, output_dir):
    input_path = Path(input_path)
    output_dir = Path(output_dir)

    if not input_path.exists() or not input_path.is_file():
        raise FileNotFoundError(f"Image not found: {input_path}")

    if input_path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError("Unsupported image format.")

    output_dir.mkdir(parents=True, exist_ok=True)

    # Load image safely and convert it to RGB.
    with Image.open(input_path) as image:
        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        original_width, original_height = image.size

        if original_width < 1 or original_height < 1:
            raise ValueError("Invalid image dimensions.")

        # Resize while preserving aspect ratio, then pad to 224x224.
        image.thumbnail(IMAGE_SIZE, Image.Resampling.LANCZOS)

        canvas = Image.new("RGB", IMAGE_SIZE, (0, 0, 0))
        x = (IMAGE_SIZE[0] - image.width) // 2
        y = (IMAGE_SIZE[1] - image.height) // 2
        canvas.paste(image, (x, y))

        # Convert pixels to float values in the range [0, 1].
        image_array = np.asarray(canvas, dtype=np.float32) / 255.0

    # Save resized image for visual inspection.
    output_image = output_dir / f"{input_path.stem}_processed.png"
    canvas.save(output_image)

    # Save normalized pixel values for later model use.
    output_array = output_dir / f"{input_path.stem}_normalized.npy"
    np.save(output_array, image_array)

    print("Preprocessing successful!")
    print(f"Original dimensions: {original_width} x {original_height}")
    print(f"Processed dimensions: {IMAGE_SIZE[0]} x {IMAGE_SIZE[1]}")
    print(f"Array shape: {image_array.shape}")
    print(f"Pixel range: {image_array.min():.3f} to {image_array.max():.3f}")
    print(f"Processed image: {output_image}")
    print(f"Normalized array: {output_array}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="InfraScan initial image preprocessing pipeline"
    )
    parser.add_argument("image", help="Path to the input image")
    parser.add_argument(
        "--output",
        default="backend/processed_images",
        help="Output directory"
    )
    args = parser.parse_args()

    try:
        preprocess_image(args.image, args.output)
    except (FileNotFoundError, ValueError, OSError) as error:
        print(f"Preprocessing failed: {error}")
