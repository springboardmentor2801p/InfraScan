
from pathlib import Path
from PIL import Image
import numpy as np

folder = Path(r"C:\InfraScan\datasets\crack500\traincrop\traincrop")
jpg_files = sorted(folder.glob("*.jpg"))[:50]

matched = 0
binary_masks = 0
empty_masks = 0
dimension_mismatch = 0

for jpg in jpg_files:
    png = jpg.with_suffix(".png")

    if not png.exists():
        continue

    with Image.open(jpg) as img:
        image_size = img.size

    with Image.open(png) as mask:
        mask_size = mask.size
        arr = np.array(mask.convert("L"))

    matched += 1

    if image_size != mask_size:
        dimension_mismatch += 1

    if set(np.unique(arr).tolist()).issubset({0, 255}):
        binary_masks += 1

    if np.count_nonzero(arr) == 0:
        empty_masks += 1

print("JPG files checked:", len(jpg_files))
print("Matching PNG files:", matched)
print("Binary-format PNGs:", binary_masks)
print("Empty masks:", empty_masks)
print("Dimension mismatches:", dimension_mismatch)
