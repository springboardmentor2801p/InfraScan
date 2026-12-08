import cv2
import numpy as np
from pathlib import Path
from typing import Dict, Any, Optional, List


def compute_structural_roi_mask(gray: np.ndarray, asset_type: str = "Road") -> np.ndarray:
    """
    Isolates the true structural surface ROI and suppresses sky, power-line lattices,
    horizon vegetation, and smooth vehicle bodies across ALL asset types (Road, Bridge, Tunnel).
    """
    h, w = gray.shape[:2]
    roi = np.ones((h, w), dtype=np.uint8) * 255

    # Close-up surface patches (e.g., 227x227 concrete slabs) are 100% structural surface
    if max(h, w) <= 400:
        return roi

    # Detect outdoor horizon/sky scenes regardless of whether user selected Road or Bridge:
    # Sky in the upper 45% has bright luminance (>145) and low local texture variance compared to pavement/concrete
    upper_h = int(h * 0.48)
    upper_strip = gray[:upper_h, :]
    lower_strip = gray[int(h * 0.55):, :]

    upper_mean = float(np.mean(upper_strip))
    lower_mean = float(np.mean(lower_strip))
    # Sky is noticeably brighter than the ground/roadway surface below
    has_outdoor_sky = (upper_mean > 140.0 and upper_mean > lower_mean + 15.0) or (
        str(asset_type or "").lower() in ("road", "highway", "pavement")
    )

    if has_outdoor_sky:
        # Mask out the upper 52% sky / horizon / power-tower / roadside tree zone
        horizon_y = int(h * 0.52)
        roi[:horizon_y, :] = 0

        # Mask out bottom 8% vehicle hood / dashboard lip if present in dashcam frames
        roi[int(h * 0.92):, :] = 0

        # Suppress large smooth specular regions (vehicles / windshields) in lower roadway
        blur = cv2.GaussianBlur(gray, (15, 15), 0)
        local_std = cv2.absdiff(gray, blur)
        _, smooth_mask = cv2.threshold(local_std, 3, 255, cv2.THRESH_BINARY_INV)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (29, 29))
        large_smooth = cv2.morphologyEx(smooth_mask, cv2.MORPH_OPEN, kernel)
        roi[large_smooth > 0] = 0

    if np.count_nonzero(roi) < (h * w * 0.12):
        roi = np.zeros((h, w), dtype=np.uint8)
        roi[int(h * 0.52): int(h * 0.92), :] = 255

    return roi


def extract_crack_geometry(
    mask_path: str,
    mm_per_pixel: float = 0.5,
    raw_image_path: Optional[str] = None,
    asset_type: str = "Road",
    calibration_mode: str = "default_fallback_0.5mm_px",
) -> Dict[str, Any]:
    is_est = "fallback" in calibration_mode or "default" in calibration_mode
    mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return {
            "crack_detected": False,
            "effective_mm_per_px": mm_per_pixel,
            "calibration_mode": calibration_mode,
            "is_estimated_calibration": is_est,
            "sample_count": 0,
            "width_profile": [],
        }

    h, w = mask.shape[:2]
    _, binary = cv2.threshold(mask, 127, 255, cv2.THRESH_BINARY)

    roi_pixels = max(1, h * w)
    if raw_image_path and Path(raw_image_path).exists():
        raw_gray = cv2.imread(str(raw_image_path), cv2.IMREAD_GRAYSCALE)
        if raw_gray is not None:
            if raw_gray.shape[:2] != (h, w):
                raw_gray = cv2.resize(raw_gray, (w, h), interpolation=cv2.INTER_NEAREST)
            roi_mask = compute_structural_roi_mask(raw_gray, asset_type=asset_type)
            binary = cv2.bitwise_and(binary, roi_mask)
            roi_pixels = max(1, int(np.count_nonzero(roi_mask)))

    # Bridge small gaps along continuous cracks and remove isolated speckle noise
    close_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    open_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, close_kernel)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, open_kernel)

    crack_pixels = int(np.count_nonzero(binary))
    crack_density_pct = round((crack_pixels / float(roi_pixels)) * 100.0, 3)

    if crack_pixels < 45:
        return {
            "crack_detected": False,
            "crack_pixels": crack_pixels,
            "roi_pixels": roi_pixels,
            "structural_roi_pixels": roi_pixels,
            "crack_density_pct": crack_density_pct,
            "effective_mm_per_px": mm_per_pixel,
            "calibration_mode": calibration_mode,
            "is_estimated_calibration": is_est,
            "sample_count": 0,
            "width_profile": [],
        }

    dist_transform = cv2.distanceTransform(binary, cv2.DIST_L2, 5)

    skel = np.zeros_like(binary)
    temp = binary.copy()
    cross = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    while True:
        eroded = cv2.erode(temp, cross)
        opened = cv2.dilate(eroded, cross)
        subset = cv2.subtract(temp, opened)
        skel = cv2.bitwise_or(skel, subset)
        temp = eroded.copy()
        if cv2.countNonZero(temp) == 0:
            break

    ys, xs = np.where(skel > 0)
    if len(xs) == 0:
        ys, xs = np.where(binary > 0)

    coords = np.column_stack((xs, ys)).astype(np.float64)
    mean_xy = np.mean(coords, axis=0)
    centered = coords - mean_xy
    cov = np.cov(centered.T) if len(coords) > 1 else np.eye(2)
    eigvals, eigvecs = np.linalg.eigh(cov)
    principal_vec = eigvecs[:, np.argmax(eigvals)]
    orientation_deg = round(float(abs(np.degrees(np.arctan2(principal_vec[1], principal_vec[0])))), 1)
    if orientation_deg > 90.0:
        orientation_deg = round(180.0 - orientation_deg, 1)

    projections = centered @ principal_vec
    order_idx = np.argsort(projections)
    ordered_coords = coords[order_idx]

    num_pts = len(ordered_coords)
    step = max(1, num_pts // 40)
    sampled_indices = list(range(0, num_pts, step))

    width_profile: List[Dict[str, Any]] = []
    widths_mm: List[float] = []
    cumulative_px = 0.0
    prev_pt = ordered_coords[sampled_indices[0]]

    max_frame_diag_mm = float(np.hypot(w, h) * mm_per_pixel)
    max_frame_dim_mm = float(max(w, h) * mm_per_pixel)

    for idx in sampled_indices:
        pt = ordered_coords[idx]
        cumulative_px += float(np.hypot(pt[0] - prev_pt[0], pt[1] - prev_pt[1]))
        prev_pt = pt

        px_x = int(np.clip(round(pt[0]), 0, w - 1))
        px_y = int(np.clip(round(pt[1]), 0, h - 1))
        aperture_px = max(1.0, float(dist_transform[px_y, px_x]) * 2.0)
        aperture_mm = min(max_frame_dim_mm * 0.25, aperture_px * mm_per_pixel)
        dist_mm = min(max_frame_diag_mm, cumulative_px * mm_per_pixel)

        widths_mm.append(aperture_mm)
        width_profile.append({
            "distance_mm": round(dist_mm, 2),
            "width_mm": round(aperture_mm, 2),
            "x": px_x,
            "y": px_y,
        })

    raw_length_mm = max(cumulative_px * mm_per_pixel, float(len(sampled_indices)) * mm_per_pixel)
    length_mm = round(min(max_frame_diag_mm, raw_length_mm), 2)

    widths_arr = np.array(widths_mm, dtype=np.float64)
    return {
        "crack_detected": True,
        "crack_pixels": crack_pixels,
        "roi_pixels": roi_pixels,
        "structural_roi_pixels": roi_pixels,
        "crack_density_pct": crack_density_pct,
        "length_mm": length_mm,
        "min_width_mm": round(float(np.min(widths_arr)), 2),
        "max_width_mm": round(float(np.max(widths_arr)), 2),
        "avg_width_mm": round(float(np.mean(widths_arr)), 2),
        "median_width_mm": round(float(np.median(widths_arr)), 2),
        "std_width_mm": round(float(np.std(widths_arr)), 2),
        "orientation_deg": orientation_deg,
        "crack_area_mm2": round(float(crack_pixels) * (mm_per_pixel ** 2), 2),
        "sample_count": len(width_profile),
        "width_profile": width_profile,
        "effective_mm_per_px": mm_per_pixel,
        "calibration_mode": calibration_mode,
        "is_estimated_calibration": is_est,
        "frame_physical_bounds_mm": {
            "width_mm": round(w * mm_per_pixel, 1),
            "height_mm": round(h * mm_per_pixel, 1),
            "diagonal_mm": round(max_frame_diag_mm, 1),
        },
    }