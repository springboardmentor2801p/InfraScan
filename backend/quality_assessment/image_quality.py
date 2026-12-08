import cv2
import os
from PIL import Image


def assess_image_quality(image_path):
    """
    Assess an infrastructure image before crack detection.
    Returns image quality metrics and an overall quality status.
    """

    if not os.path.isfile(image_path):
        return {
            "status": "Poor",
            "error": "Image file not found"
        }

    try:
        # Open image and verify that it is valid
        with Image.open(image_path) as image:
            image.verify()

        # Read image using OpenCV
        img = cv2.imread(image_path)

        if img is None:
            return {
                "status": "Poor",
                "error": "Unable to read image"
            }

        # Image dimensions
        height, width = img.shape[:2]

        # Convert image to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # 1. Blur detection
        blur_score = cv2.Laplacian(
            gray, cv2.CV_64F
        ).var()

        # 2. Brightness assessment
        brightness = gray.mean()

        # 3. Contrast assessment
        contrast = gray.std()

        # Quality issues
        issues = []

        if width < 224 or height < 224:
            issues.append("Low image resolution")

        if blur_score < 50:
            issues.append("Image may be blurry")

        if brightness < 40:
            issues.append("Image is too dark")
        elif brightness > 215:
            issues.append("Image is too bright")

        if contrast < 20:
            issues.append("Low image contrast")

        # Overall quality status
        if len(issues) >= 3:
            status = "Poor"
        elif len(issues) > 0:
            status = "Warning"
        else:
            status = "Good"

        return {
            "status": status,
            "width": width,
            "height": height,
            "blur_score": round(float(blur_score), 2),
            "brightness": round(float(brightness), 2),
            "contrast": round(float(contrast), 2),
            "issues": issues
        }

    except Exception as error:
        return {
            "status": "Poor",
            "error": str(error)
        }
