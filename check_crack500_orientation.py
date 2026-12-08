from pathlib import Path
from PIL import Image, ImageOps

base = Path(r"C:\InfraScan\datasets\crack500\traindata\traindata")

files = [
    "20160326_144512.jpg",
    "20160326_150319.jpg",
    "20160330_170428.jpg",
]

for name in files:
    image_path = base / name
    mask_path = base / (image_path.stem + "_mask.png")

    print("\nFile:", name)

    with Image.open(image_path) as img:
        print("Image stored size:", img.size)
        print("Image EXIF orientation:", img.getexif().get(274))
        corrected = ImageOps.exif_transpose(img)
        print("Image size after EXIF correction:", corrected.size)

    with Image.open(mask_path) as mask:
        print("Mask size:", mask.size)