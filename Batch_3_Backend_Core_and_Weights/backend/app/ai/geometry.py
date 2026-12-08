from typing import Dict, Any, List, Tuple, Optional
import cv2
import numpy as np

def extract_crack_geometry(
    binary_mask: np.ndarray,
    pixel_scale_mm: Optional[float] = None
) -> Dict[str, Any]:
    """
    Extract forensic geometric dimensions from a binary crack segmentation mask.
    Only reports millimeter measurements when a valid physical calibration scale is provided.
    
    Parameters:
    - binary_mask: 2D uint8 numpy array where 255 indicates crack pixels.
    - pixel_scale_mm: Millimeters per pixel if optical calibration bar is verified; otherwise None.
    
    Returns:
    - Dictionary with calibrated or pixel-based geometry, crack orientation, and structural classification.
    """
    is_calibrated = bool(pixel_scale_mm is not None and pixel_scale_mm > 0)
    
    if binary_mask is None or np.sum(binary_mask > 0) == 0:
        return {
            "has_defect": False,
            "crack_type": "None",
            "is_calibrated": is_calibrated,
            "length_px": 0.0,
            "length_mm": 0.0 if is_calibrated else None,
            "mean_width_px": 0.0,
            "mean_width_mm": 0.0 if is_calibrated else None,
            "max_width_px": 0.0,
            "max_width_mm": 0.0 if is_calibrated else None,
            "area_px": 0,
            "area_mm2": 0.0 if is_calibrated else None,
            "crack_density_pct": 0.0,
            "dominant_angle": 0.0,
            "branching_count": 0,
            "bounding_boxes": [],
            "severity": "Normal",
            "confidence": 0.0
        }

    # Ensure binary uint8
    mask = (binary_mask > 128).astype(np.uint8) * 255
    total_area_px = int(np.sum(mask > 0))

    # 1. Morphological Thinning / Skeletonization
    dist_transform = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    
    skel = np.zeros(mask.shape, np.uint8)
    element = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    temp_mask = mask.copy()
    
    iterations = 0
    while True and iterations < 100:
        eroded = cv2.erode(temp_mask, element)
        temp = cv2.dilate(eroded, element)
        temp = cv2.subtract(temp_mask, temp)
        skel = cv2.bitwise_or(skel, temp)
        temp_mask = eroded.copy()
        iterations += 1
        if cv2.countNonZero(temp_mask) == 0:
            break

    skeleton_pixels = int(np.sum(skel > 0))
    if skeleton_pixels == 0:
        skeleton_pixels = max(1, int(np.sqrt(total_area_px)))

    # Crack Length (arc-length along skeleton)
    length_px = float(skeleton_pixels)
    length_mm = round(length_px * pixel_scale_mm, 2) if is_calibrated else None

    # 2. Crack Width via Distance Transform along Skeleton
    skeleton_dists = dist_transform[skel > 0]
    if len(skeleton_dists) > 0:
        widths_px = skeleton_dists * 2.0
        mean_width_px = float(np.mean(widths_px))
        max_width_px = float(np.percentile(widths_px, 98))
    else:
        mean_width_px = float(total_area_px / max(1, skeleton_pixels))
        max_width_px = mean_width_px * 1.5

    mean_width_mm = round(mean_width_px * pixel_scale_mm, 2) if is_calibrated else None
    max_width_mm = round(max_width_px * pixel_scale_mm, 2) if is_calibrated else None
    area_mm2 = round(total_area_px * (pixel_scale_mm ** 2), 2) if is_calibrated else None

    # 3. Contour Detection & Bounding Boxes
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    bounding_boxes: List[Dict[str, int]] = []
    
    dominant_angle = 0.0
    aspect_ratio = 1.0
    if len(contours) > 0:
        contours = sorted(contours, key=cv2.contourArea, reverse=True)
        for c in contours:
            if cv2.contourArea(c) > 20:
                x, y, w, h = cv2.boundingRect(c)
                bounding_boxes.append({"x": int(x), "y": int(y), "width": int(w), "height": int(h)})

        largest_contour = contours[0]
        x, y, w, h = cv2.boundingRect(largest_contour)
        aspect_ratio = max(w, h) / max(1.0, min(w, h))
        dominant_angle = 0.0 if h > w else 90.0

        if len(largest_contour) >= 5:
            try:
                ellipse = cv2.fitEllipse(largest_contour)
                dominant_angle = float(ellipse[2])
                w_box, h_box = ellipse[1]
                aspect_ratio = max(w_box, h_box) / max(1.0, min(w_box, h_box))
            except Exception:
                pass

    # 4. Crack Pattern Classification
    # In OpenCV fitEllipse, angle is measured relative to the vertical axis (y-axis):
    # ~0 deg / ~180 deg indicates vertical orientation; ~90 deg indicates horizontal orientation.
    if len(bounding_boxes) > 4 and aspect_ratio < 2.5:
        crack_type = "Alligator (Map) Cracking"
    elif dominant_angle < 25 or dominant_angle > 155:
        crack_type = "Vertical Crack"
    elif 65 <= dominant_angle <= 115:
        crack_type = "Horizontal / Longitudinal Crack"
    elif (25 <= dominant_angle < 65) or (115 < dominant_angle <= 155):
        crack_type = "Diagonal / Shear Crack"
    else:
        crack_type = "Structural Surface Crack"

    # 5. Crack Density & Skeleton Branching Nodes
    surface_area_px = max(1, mask.shape[0] * mask.shape[1])
    crack_density_pct = round((total_area_px / surface_area_px) * 100, 3)

    skel_bin = (skel > 0).astype(np.uint8)
    kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.uint8)
    neighbor_count = cv2.filter2D(skel_bin, -1, kernel)
    branch_points = (skel_bin == 1) & (neighbor_count >= 3)
    num_branch_labels, _ = cv2.connectedComponents(branch_points.astype(np.uint8))
    branching_count = max(0, int(num_branch_labels - 1))

    # 6. Engineering Severity Assessment
    if is_calibrated and max_width_mm is not None:
        # Calibrated physical damage severity (ACI 224R structural damage criteria)
        if max_width_mm < 0.35:
            severity = "Low"
        elif max_width_mm < 1.0:
            severity = "Medium"
        elif max_width_mm < 2.5:
            severity = "High"
        else:
            severity = "Critical"
    else:
        # Uncalibrated optical estimation: scale-independent crack surface density (%)
        if crack_density_pct < 1.0:
            severity = "Low"
        elif crack_density_pct < 5.0:
            severity = "Medium"
        elif crack_density_pct < 15.0:
            severity = "High"
        else:
            severity = "Critical"

    return {
        "has_defect": True,
        "crack_type": crack_type,
        "is_calibrated": is_calibrated,
        "length_px": round(length_px, 1),
        "length_mm": length_mm,
        "mean_width_px": round(mean_width_px, 2),
        "mean_width_mm": mean_width_mm,
        "max_width_px": round(max_width_px, 2),
        "max_width_mm": max_width_mm,
        "area_px": total_area_px,
        "area_mm2": area_mm2,
        "crack_density_pct": crack_density_pct,
        "dominant_angle": round(dominant_angle, 1),
        "branching_count": branching_count,
        "bounding_boxes": bounding_boxes[:5],
        "severity": severity
    }
