from preprocessor import assess_image_quality
import cv2
import numpy as np

# Create synthetic sharp and blurry test patches
sharp = np.random.randint(0, 255, (256, 256), dtype=np.uint8)
blurry = cv2.GaussianBlur(sharp, (21, 21), 0)

q_sharp = assess_image_quality(sharp)
q_blurry = assess_image_quality(blurry)

print(f"Sharp Patch  -> Blur Score: {q_sharp['blur_score']} | Status: {q_sharp['quality_status']}")
print(f"Blurry Patch -> Blur Score: {q_blurry['blur_score']} | Status: {q_blurry['quality_status']}")
assert q_blurry['is_blurry'] is True, "Quality check failed to flag blurry input"
print("[VERIFIED] Image quality assessment is functioning.")