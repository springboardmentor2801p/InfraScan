
from pathlib import Path
from PIL import Image
import matplotlib.pyplot as plt
import numpy as np

base = Path(
    r"C:\InfraScan\datasets\crack500\traindata\traindata"
)

files = [
    "20160326_144512.jpg",
    "20160326_150319.jpg",
    "20160330_170428.jpg",
]

fig, axes = plt.subplots(3, 3, figsize=(12, 15))

for i, name in enumerate(files):
    image_path = base / name
    mask_path = base / (Path(name).stem + "_mask.png")

    with Image.open(image_path) as im:
        image = im.convert("RGB")

    with Image.open(mask_path) as m:
        mask = m.convert("L")

    rotated90 = mask.rotate(90, expand=True)
    rotated270 = mask.rotate(270, expand=True)

    axes[i, 0].imshow(image)
    axes[i, 0].set_title("Original image")
    axes[i, 0].axis("off")

    axes[i, 1].imshow(image)
    axes[i, 1].imshow(
        np.array(rotated90), cmap="Reds", alpha=0.45
    )
    axes[i, 1].set_title("Overlay: 90-degree rotation")
    axes[i, 1].axis("off")

    axes[i, 2].imshow(image)
    axes[i, 2].imshow(
        np.array(rotated270), cmap="Reds", alpha=0.45
    )
    axes[i, 2].set_title("Overlay: 270-degree rotation")
    axes[i, 2].axis("off")

plt.tight_layout()
plt.show()
