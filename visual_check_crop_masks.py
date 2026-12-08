
from pathlib import Path
from PIL import Image
import numpy as np

folder = Path(
    r"C:\InfraScan\datasets\crack500\traincrop\traincrop"
)

output_folder = Path(
    r"C:\InfraScan\eda_results\crack500\crop_overlays"
)
output_folder.mkdir(parents=True, exist_ok=True)

jpg_files = sorted(folder.glob("*.jpg"))[:5]

for jpg in jpg_files:
    png = jpg.with_suffix(".png")

    if not png.exists():
        print(f"PNG missing: {jpg.name}")
        continue

    image = Image.open(jpg).convert("RGB")
    mask = Image.open(png).convert("L")

    if image.size != mask.size:
        print(f"Size mismatch: {jpg.name}")
        continue

    image_array = np.array(image).copy()
    mask_array = np.array(mask)

    # Mark mask pixels in red for visual inspection
    crack_pixels = mask_array > 0
    image_array[crack_pixels] = (
        0.5 * image_array[crack_pixels]
        + 0.5 * np.array([255, 0, 0])
    ).astype(np.uint8)

    overlay = Image.fromarray(image_array)
    output_path = output_folder / f"{jpg.stem}_overlay.png"
    overlay.save(output_path)

    print(f"Saved: {output_path}")

print("Overlay generation completed.")
