
from pathlib import Path
from PIL import Image

base = Path(
    r"C:\InfraScan\datasets\crack500\traindata\traindata"
)

out = Path(
    r"C:\InfraScan\eda_results\crack500\corrected_masks"
)
out.mkdir(parents=True, exist_ok=True)

files = [
    "20160326_144512_mask.png",
    "20160326_150319_mask.png",
    "20160330_170428_mask.png",
]

for name in files:
    source = base / name

    with Image.open(source) as img:
        mask = img.convert("L")
        corrected = mask.rotate(270, expand=True)

        destination = out / name
        corrected.save(destination)

        print(f"Saved: {destination}")
        print(f"Original size: {mask.size}")
        print(f"Corrected size: {corrected.size}")
        print()

print("Original masks were not modified.")
