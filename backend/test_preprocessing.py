from pathlib import Path
from app.services.image_preprocessing import preprocess_image

# Change this path to an existing image in your project
image_path = Path(r"uploads\original")

# Find the first uploaded image
images = list(image_path.glob("*"))

if not images:
    print("No uploaded images found!")
else:
    image_bytes = images[0].read_bytes()

    result = preprocess_image(image_bytes)

    print("Preprocessing successful!")
    print("Output shape:", result.shape)
    print("Data type:", result.dtype)
    print("Minimum pixel value:", result.min())
    print("Maximum pixel value:", result.max())