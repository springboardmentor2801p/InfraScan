from pathlib import Path
from PIL import Image

base = Path(
    r"C:\InfraScan\datasets\crack500\traindata\traindata"
)

files = [
    "20160326_144512.jpg",
    "20160326_150319.jpg",
    "20160330_170428.jpg",
]

for name in files:
    image_path = base / name
    mask_path = base / (Path(name).stem + "_mask.png")

    with Image.open(image_path) as img:
        image_size = img.size

    with Image.open(mask_path) as mask:
        original_mask = mask.convert("L")
        mask_size = original_mask.size

        rotated_90 = original_mask.rotate(90, expand=True)
        rotated_270 = original_mask.rotate(270, expand=True)

    print("\nFile:", name)
    print("Image size:", image_size)
    print("Original mask size:", mask_size)
    print("90-degree rotated mask size:", rotated_90.size)
    print("270-degree rotated mask size:", rotated_270.size)
    print("Dimensions match after rotation:",
          rotated_90.size == image_size)