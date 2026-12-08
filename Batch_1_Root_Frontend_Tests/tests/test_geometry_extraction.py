
import cv2
import json
import os
import sys
sys.path.insert(0, r"D:\InfraScan\backend")

from app.ai.geometry import extract_crack_geometry

# Use an existing U-Net diagnostic image
image_path = (
    r"D:\InfraScan\docs\diagnostics"
    r"\unet_visual_samples\unet_diagnostic_sample_1.png"
)

image = cv2.imread(image_path)

if image is None:
    raise FileNotFoundError(f"Image not found: {image_path}")

# Convert image to grayscale and create a binary test mask.
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
_, binary_mask = cv2.threshold(
    gray, 127, 255, cv2.THRESH_BINARY
)

# Extract geometry (no physical calibration supplied).
result = extract_crack_geometry(binary_mask)

print("\n===== INFRASCAN CRACK GEOMETRY RESULTS =====")
print(json.dumps(result, indent=4))
