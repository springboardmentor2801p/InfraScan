import os
import hashlib
import base64
import numpy as np
import cv2
from PIL import Image, ImageOps
from typing import Tuple, Dict, Any, List

def compute_image_hash(image_bytes: bytes) -> str:
    """Computes MD5 hash to detect duplicate uploads."""
    return hashlib.md5(image_bytes).hexdigest()

def assess_image_quality(cv_image: np.ndarray, blur_threshold: float = 100.0, low_light_threshold: float = 45.0) -> Dict[str, Any]:
    """
    Assesses image quality using:
    - Laplacian variance for blur detection
    - Mean grayscale luminance for low-light detection
    - Resolution validation
    """
    h, w = cv_image.shape[:2]
    if len(cv_image.shape) == 3:
        gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    else:
        gray = cv_image

    # Blur score
    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    is_blurry = laplacian_var < blur_threshold

    # Luminance score
    brightness = float(np.mean(gray))
    is_low_light = brightness < low_light_threshold

    # Resolution check
    is_sufficient_res = (w >= 224 and h >= 224)

    errors = []
    if is_blurry:
        errors.append(f"Image is too blurry (Laplacian variance {laplacian_var:.1f} < threshold {blur_threshold:.1f})")
    if is_low_light:
        errors.append(f"Image is underexposed/low-light (Mean luminance {brightness:.1f} < threshold {low_light_threshold:.1f})")
    if not is_sufficient_res:
        errors.append(f"Resolution {w}x{h} is below minimum 224x224 standard")

    return {
        "width": w,
        "height": h,
        "blur_score": laplacian_var,
        "is_blurry": is_blurry,
        "brightness_score": brightness,
        "is_low_light": is_low_light,
        "quality_passed": (len(errors) == 0),
        "errors": "; ".join(errors) if errors else "Passed quality validation"
    }

def apply_clahe_enhancement(cv_image: np.ndarray) -> np.ndarray:
    """Enhances local contrast using Contrast Limited Adaptive Histogram Equalization."""
    if len(cv_image.shape) == 3:
        lab = cv2.cvtColor(cv_image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        cl = clahe.apply(l)
        enhanced_lab = cv2.merge((cl, a, b))
        return cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)
    else:
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        return clahe.apply(cv_image)

def apply_image_sharpening(cv_image: np.ndarray) -> np.ndarray:
    """Applies unsharp masking to enhance crack micro-edges."""
    gaussian = cv2.GaussianBlur(cv_image, (0, 0), 2.0)
    sharpened = cv2.addWeighted(cv_image, 1.5, gaussian, -0.5, 0)
    return sharpened

def reduce_noise_bilateral(cv_image: np.ndarray) -> np.ndarray:
    """Applies bilateral filtering to smooth surface texture while preserving sharp edges."""
    return cv2.bilateralFilter(cv_image, d=9, sigmaColor=75, sigmaSpace=75)

def preprocess_infrastructure_image(cv_image: np.ndarray, target_size: Tuple[int, int] = (640, 640)) -> Tuple[np.ndarray, np.ndarray]:
    """
    Comprehensive preprocessing pipeline:
    Raw Image -> Resize -> Noise Reduction -> CLAHE Contrast -> Sharpening -> Normalized Image
    """
    resized = cv2.resize(cv_image, target_size, interpolation=cv2.INTER_AREA)
    denoised = reduce_noise_bilateral(resized)
    enhanced = apply_clahe_enhancement(denoised)
    sharpened = apply_image_sharpening(enhanced)
    normalized = sharpened.astype(np.float32) / 255.0
    return sharpened, normalized

def extract_skeleton_morphology(binary_mask: np.ndarray) -> np.ndarray:
    """
    Extracts 1-pixel wide morphological crack skeleton using morphological thinning.
    """
    skeleton = np.zeros(binary_mask.shape, np.uint8)
    element = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    temp_img = binary_mask.copy()

    while True:
        eroded = cv2.erode(temp_img, element)
        temp = cv2.dilate(eroded, element)
        temp = cv2.subtract(temp_img, temp)
        skeleton = cv2.bitwise_or(skeleton, temp)
        temp_img = eroded.copy()
        if cv2.countNonZero(temp_img) == 0:
            break
    return skeleton

def calculate_crack_geometry(binary_mask: np.ndarray, mm_per_pixel: float = 0.25) -> Dict[str, Any]:
    """
    Estimates geometric properties:
    - Crack length (from skeleton contours)
    - Maximum and average crack width (from distance transform)
    - Crack orientation angle and class
    - Branching intersection points
    - Crack density = (crack_area / surface_area) * 100
    """
    h, w = binary_mask.shape[:2]
    total_surface_area_px = float(h * w)
    total_crack_area_px = float(cv2.countNonZero(binary_mask))
    crack_density = (total_crack_area_px / total_surface_area_px) * 100.0 if total_surface_area_px > 0 else 0.0

    if total_crack_area_px == 0:
        return {
            "length_px": 0.0,
            "max_width_px": 0.0,
            "avg_width_px": 0.0,
            "length_mm": 0.0,
            "max_width_mm": 0.0,
            "avg_width_mm": 0.0,
            "orientation_deg": 0.0,
            "orientation_class": "None",
            "branching_points": 0,
            "crack_density_percent": 0.0,
            "total_crack_area_px": 0.0,
            "surface_area_px": total_surface_area_px
        }

    # Skeleton
    skeleton = extract_skeleton_morphology(binary_mask)
    
    # Calculate crack length along principal axis from contours
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        total_len = 0.0
        for c in contours:
            if len(c) >= 3:
                rect = cv2.minAreaRect(c)
                total_len += max(rect[1])
            else:
                total_len += float(cv2.arcLength(c, True) / 2.0)
        length_px = float(total_len)
    else:
        length_px = float(cv2.countNonZero(skeleton))

    # Distance transform on mask gives local half-widths
    dist_transform = cv2.distanceTransform(binary_mask, cv2.DIST_L2, 5)
    # Sample width along skeleton
    skeleton_widths = dist_transform[skeleton > 0] * 2.0  # full diameter/width
    if len(skeleton_widths) > 0:
        max_width_px = float(np.max(skeleton_widths))
        avg_width_px = float(np.mean(skeleton_widths))
    else:
        max_width_px = 0.0
        avg_width_px = 0.0

    # Branching points detection: Count 8-neighbors on skeleton
    kernel = np.array([[1, 1, 1], [1, 10, 1], [1, 1, 1]], dtype=np.uint8)
    # skeleton values 0 and 1
    skel_binary = (skeleton > 0).astype(np.uint8)
    neighbor_count = cv2.filter2D(skel_binary, -1, kernel)
    # A branching point on skeleton has center=10 and >= 3 neighbors (sum >= 13)
    branching_points = int(np.sum((neighbor_count >= 13) & (skel_binary == 1)))

    # Orientation via principal contour or minAreaRect
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    orientation_deg = 0.0
    orientation_class = "Irregular"

    if contours:
        largest_c = max(contours, key=cv2.contourArea)
        if len(largest_c) >= 5:
            # Fit ellipse or minAreaRect
            rect = cv2.minAreaRect(largest_c)
            # rect[2] is angle
            angle = rect[2]
            width, height = rect[1]
            if width < height:
                angle += 90.0
            orientation_deg = float(abs(angle) % 180.0)

            # Classify orientation
            if 0 <= orientation_deg <= 20 or 160 <= orientation_deg <= 180:
                orientation_class = "Horizontal"
            elif 70 <= orientation_deg <= 110:
                orientation_class = "Vertical"
            elif (20 < orientation_deg < 70) or (110 < orientation_deg < 160):
                orientation_class = "Diagonal"
            else:
                orientation_class = "Random/irregular"

    # Scale conversions
    length_mm = length_px * mm_per_pixel
    max_width_mm = max_width_px * mm_per_pixel
    avg_width_mm = avg_width_px * mm_per_pixel

    return {
        "length_px": round(length_px, 1),
        "max_width_px": round(max_width_px, 1),
        "avg_width_px": round(avg_width_px, 1),
        "length_mm": round(length_mm, 2),
        "max_width_mm": round(max_width_mm, 2),
        "avg_width_mm": round(avg_width_mm, 2),
        "orientation_deg": round(orientation_deg, 1),
        "orientation_class": orientation_class,
        "branching_points": branching_points,
        "crack_density_percent": round(crack_density, 3),
        "total_crack_area_px": round(total_crack_area_px, 1),
        "surface_area_px": round(total_surface_area_px, 1)
    }

def generate_overlay_visualizations(
    original_bgr: np.ndarray,
    binary_mask: np.ndarray,
    bboxes: List[Dict[str, Any]],
    gradcam_weights: np.ndarray = None
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generates:
    1. Detection & segmentation overlay (mask overlay in transparent red + bbox with labels)
    2. Grad-CAM visual attention heatmap overlay
    Ensures safe alignment regardless of image and mask dimension differences.
    """
    h, w = original_bgr.shape[:2]
    overlay = original_bgr.copy()

    # Align mask to original image dimensions if needed
    aligned_mask = None
    if binary_mask is not None and np.any(binary_mask > 0):
        mh, mw = binary_mask.shape[:2]
        if (mh, mw) != (h, w):
            aligned_mask = cv2.resize(binary_mask, (w, h), interpolation=cv2.INTER_NEAREST)
        else:
            aligned_mask = binary_mask

    # Mask overlay: Tint crack pixels red
    if aligned_mask is not None and np.any(aligned_mask > 0):
        red_mask = np.zeros_like(original_bgr)
        red_mask[:, :] = (0, 0, 235)  # BGR Red
        crack_region = (aligned_mask > 0)
        overlay[crack_region] = cv2.addWeighted(original_bgr[crack_region], 0.45, red_mask[crack_region], 0.55, 0)

        # Draw contour boundary in bright yellow
        contours, _ = cv2.findContours(aligned_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contour_thick = max(1, int(round(min(h, w) / 500.0)))
        cv2.drawContours(overlay, contours, -1, (0, 235, 255), contour_thick)

    # Scale and draw bounding boxes
    src_h = binary_mask.shape[0] if binary_mask is not None else h
    src_w = binary_mask.shape[1] if binary_mask is not None else w
    scale_x = w / float(src_w) if src_w > 0 else 1.0
    scale_y = h / float(src_h) if src_h > 0 else 1.0
    box_thick = max(2, int(round(min(h, w) / 400.0)))
    font_scale = max(0.45, min(h, w) / 1000.0)

    for b in (bboxes or []):
        bx = int(round(b.get("x", 0) * scale_x))
        by = int(round(b.get("y", 0) * scale_y))
        bw = int(round(b.get("w", 0) * scale_x))
        bh = int(round(b.get("h", 0) * scale_y))
        label = b.get("label", "Crack")
        conf = b.get("conf", 0.95)
        color = b.get("color", (0, 140, 255))  # Orange/Amber

        cv2.rectangle(overlay, (bx, by), (bx + bw, by + bh), color, box_thick)
        tag = f"{label} {conf*100:.1f}%"
        tag_w = int(len(tag) * 9 * font_scale)
        tag_h = int(20 * font_scale)
        cv2.rectangle(overlay, (bx, max(0, by - tag_h - 4)), (bx + tag_w, by), color, -1)
        cv2.putText(overlay, tag, (bx + 3, max(tag_h, by - 4)), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), max(1, int(font_scale * 1.5)), cv2.LINE_AA)

    # Grad-CAM heatmap
    if gradcam_weights is not None:
        cam_resized = cv2.resize(gradcam_weights, (w, h))
        cam_normalized = np.uint8(255 * (cam_resized - np.min(cam_resized)) / (np.max(cam_resized) - np.min(cam_resized) + 1e-8))
        heatmap = cv2.applyColorMap(cam_normalized, cv2.COLORMAP_JET)
        gradcam_overlay = cv2.addWeighted(original_bgr, 0.5, heatmap, 0.5, 0)
    else:
        # Default synthesized attention from mask and gradients
        gray = cv2.cvtColor(original_bgr, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (21, 21), 0)
        grad_x = cv2.Sobel(blurred, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(blurred, cv2.CV_64F, 0, 1, ksize=3)
        grad_mag = np.sqrt(grad_x**2 + grad_y**2)
        if aligned_mask is not None and np.any(aligned_mask > 0):
            dilated_mask = cv2.dilate(aligned_mask, cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15)))
            grad_mag[dilated_mask > 0] *= 2.5
        norm_grad = cv2.normalize(grad_mag, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
        heatmap = cv2.applyColorMap(norm_grad, cv2.COLORMAP_JET)
        gradcam_overlay = cv2.addWeighted(original_bgr, 0.55, heatmap, 0.45, 0)

    return overlay, gradcam_overlay
