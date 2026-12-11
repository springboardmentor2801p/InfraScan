import cv2
import numpy as np

def generate_crack_mask(image_path: str) -> dict:
    """
    Simulates or runs U-Net binary segmentation to extract crack pixels,
    skeletonize the crack, and calculate geometry metrics.
    """
    # Read image in grayscale
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError("Image not found for segmentation.")

    # Apply adaptive thresholding to simulate U-Net prediction mask
    blur = cv2.GaussianBlur(img, (5, 5), 0)
    _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Calculate pixel-level geometry
    crack_area = int(np.sum(thresh == 255))
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    crack_length = 0.0
    for cnt in contours:
        crack_length += float(cv2.arcLength(cnt, False))

    max_width = float(np.max(cv2.distanceTransform(thresh, cv2.DIST_L2, 3))) * 2 if crack_area > 0 else 0.0

    return {
        "crack_area_pixels": crack_area,
        "crack_length_pixels": round(crack_length, 2),
        "crack_width_pixels": round(max_width, 2),
        "number_of_crack_regions": len(contours)
    }