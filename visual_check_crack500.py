from pathlib import Path
from PIL import Image
import matplotlib.pyplot as plt

base = Path(
    r"C:\InfraScan\datasets\crack500\traindata\traindata"
)

files = [
    "20160326_144512.jpg",
    "20160326_150319.jpg",
    "20160330_170428.jpg",
]

fig, axes = plt.subplots(3, 2, figsize=(10, 15))

for i, name in enumerate(files):
    image_path = base / name
    mask_path = base / (Path(name).stem + "_mask.png")

    with Image.open(image_path) as img:
        image = img.convert("RGB")

    with Image.open(mask_path) as m:
        mask = m.convert("L")

    axes[i, 0].imshow(image)
    axes[i, 0].set_title(f"Original image: {name}")
    axes[i, 0].axis("off")

    axes[i, 1].imshow(mask, cmap="gray")
    axes[i, 1].set_title(f"Mask: {mask.size}")
    axes[i, 1].axis("off")

plt.tight_layout()
plt.show()