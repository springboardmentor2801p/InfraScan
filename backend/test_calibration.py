
from pathlib import Path
from PIL import Image, ImageDraw

from geometry_extraction.crack_geometry import extract_crack_geometry

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "processed_images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

mask_path = OUTPUT_DIR / "test_mask.png"

mask = Image.new("L", (400, 300), 0)
draw = ImageDraw.Draw(mask)
draw.line((100, 150, 300, 150), fill=255, width=10)
mask.save(mask_path)

result = extract_crack_geometry(
    str(mask_path),
    known_distance_mm=100,
    reference_distance_pixels=100
)

print("\nCALIBRATION TEST RESULTS")

for key, value in result.items():
    print(f"{key}: {value}")

if result["status"] == "Success":
    print("\nGeometry extraction: PASS")
else:
    print("\nGeometry extraction: FAIL")

if result.get("calibration_status") == "Calibrated":
    print("Calibration: PASS")
else:
    print("Calibration: FAIL")
