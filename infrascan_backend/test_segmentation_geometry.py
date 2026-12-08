import cv2
import numpy as np
from unet_segmentation import segmentation_engine
from crack_geometry import extract_crack_geometry
from pathlib import Path

# Create a sample synthetic crack capture
test_img_path = "test_crack_sample.jpg"
test_mask_path = "test_mask_output.png"

canvas = np.full((512, 512, 3), 180, dtype=np.uint8)
cv2.line(canvas, (100, 80), (420, 430), (40, 40, 40), thickness=6)
cv2.imwrite(test_img_path, canvas)

# Run segmentation
seg_result = segmentation_engine.segment(test_img_path, test_mask_path)
print(f"Mask Generated: {seg_result['mask_path']} | Crack Pixels: {seg_result['crack_pixels']}")

# Run geometry extraction
geo = extract_crack_geometry(test_mask_path, mm_per_pixel=0.5)
print(f"Extracted Geometry:")
print(f"  Length     : {geo['length_mm']} mm ({geo['length_px']} px)")
print(f"  Max Width  : {geo['max_width_mm']} mm")
print(f"  Avg Width  : {geo['avg_width_mm']} mm")
print(f"  Orientation: {geo['orientation_deg']} deg")

assert geo['crack_detected'] is True, "Geometry pipeline failed to detect crack"
print("[VERIFIED] U-Net segmentation and geometry extraction functional.")