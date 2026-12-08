"""
InfraScan Milestone 2 - Task 6: Crack Geometry Extraction Module
Extracts geometric properties from binary crack masks:
- Crack pixel area and percentage of image area
- Skeleton length in pixels (via morphological thinning)
- Average and maximum crack width in pixels (via Euclidean distance transform)
- Bounding rectangle and connected crack branches
- Orientation angle of principal crack axis
- Infrastructure damage severity classification

NOTE: All measurements are strictly reported in pixels.
No real-world metric units (cm, mm) are reported without a calibrated reference scale.
"""

from pathlib import Path
from typing import Dict, Any, Union, List, Tuple, Optional
import math
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, label, find_objects, convolve


def compute_skeleton(binary_mask: np.ndarray) -> np.ndarray:
    """
    Computes a one-pixel-wide skeleton with the vectorized Zhang-Suen
    thinning algorithm. This preserves diagonal crack centerlines better
    than the former cross-shaped erosion approximation.
    """
    image = np.pad(np.asarray(binary_mask, dtype=bool), 1, mode="constant")
    if image.size == 0 or not image.any():
        return np.zeros_like(binary_mask, dtype=np.uint8)

    changed = True
    while changed:
        changed = False
        for second_pass in (False, True):
            p2 = image[:-2, 1:-1]
            p3 = image[:-2, 2:]
            p4 = image[1:-1, 2:]
            p5 = image[2:, 2:]
            p6 = image[2:, 1:-1]
            p7 = image[2:, :-2]
            p8 = image[1:-1, :-2]
            p9 = image[:-2, :-2]
            center = image[1:-1, 1:-1]
            neighbors = (p2.astype(np.uint8) + p3 + p4 + p5 + p6 + p7 + p8 + p9)
            transitions = (
                ((~p2) & p3).astype(np.uint8)
                + ((~p3) & p4) + ((~p4) & p5) + ((~p5) & p6)
                + ((~p6) & p7) + ((~p7) & p8) + ((~p8) & p9)
                + ((~p9) & p2)
            )
            remove = center & (neighbors >= 2) & (neighbors <= 6) & (transitions == 1)
            if second_pass:
                remove &= ~(p2 & p4 & p8) & ~(p2 & p6 & p8)
            else:
                remove &= ~(p2 & p4 & p6) & ~(p4 & p6 & p8)
            if np.any(remove):
                image[1:-1, 1:-1][remove] = False
                changed = True

    return image[1:-1, 1:-1].astype(np.uint8)


def resolve_calibration(calibration: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Validate a user-provided scalar image-plane millimetre-per-pixel scale."""
    result = {
        "status": "uncalibrated",
        "method": None,
        "mm_per_pixel": None,
        "reference_pixels": None,
        "reference_mm": None,
        "reason": "No valid image scale was supplied; physical dimensions are unavailable.",
    }
    if not isinstance(calibration, dict):
        return result

    method = str(calibration.get("method", "")).strip().lower()
    if method not in {"reference_object", "pixel_to_mm", "camera_calibration"}:
        result["status"] = "invalid"
        result["reason"] = "Calibration method is missing or unsupported."
        return result

    def positive_number(value: Any) -> Optional[float]:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if math.isfinite(number) and number > 0 else None

    reference_pixels = positive_number(calibration.get("reference_pixels"))
    reference_mm = positive_number(calibration.get("reference_mm"))
    scale = positive_number(calibration.get("mm_per_pixel"))
    input_reference_pixels = positive_number(calibration.get("input_reference_pixels"))
    if method == "reference_object":
        if reference_pixels is None or reference_mm is None:
            result["status"] = "invalid"
            result["reason"] = "A valid reference length in pixels and millimetres is required."
            return result
        scale = reference_mm / reference_pixels
    elif method == "camera_calibration" and scale is None:
        result["status"] = "invalid"
        result["reason"] = "Camera calibration must provide a valid local mm_per_pixel scale."
        return result

    # Reject implausible numerical inputs while allowing broad camera setups.
    if scale is None or not 1e-6 <= scale <= 100.0:
        result["status"] = "invalid"
        result["reason"] = "Calibration scale is outside the supported range (0.000001–100 mm/px)."
        return result

    return {
        "status": "calibrated",
        "method": method,
        "mm_per_pixel": round(scale, 9),
        "reference_pixels": reference_pixels,
        "reference_mm": reference_mm,
        "input_reference_pixels": input_reference_pixels or reference_pixels,
        "input_pixel_space": calibration.get("input_pixel_space"),
        "pixel_space": calibration.get("pixel_space", "processed_inspection_image"),
        "resize_scale_x": calibration.get("resize_scale_x"),
        "resize_scale_y": calibration.get("resize_scale_y"),
        "camera_metadata": calibration.get("camera_metadata") if method == "camera_calibration" else None,
        "reason": None,
    }


def extract_crack_geometry(
    mask_input: Union[np.ndarray, Image.Image, str, Path],
    calibration: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Extracts geometric properties from a binary crack mask.
    Mask must be a 2D array or grayscale image where > 0 represents crack pixels.
    """
    if isinstance(mask_input, (str, Path)):
        with Image.open(mask_input) as m_img:
            arr = np.array(m_img.convert("L"))
    elif isinstance(mask_input, Image.Image):
        arr = np.array(mask_input.convert("L"))
    elif isinstance(mask_input, np.ndarray):
        arr = mask_input
    else:
        raise ValueError(f"Unsupported mask input type: {type(mask_input)}")

    # Ensure 2D binary uint8 {0, 1}
    if arr.ndim == 3:
        arr = arr[..., 0]
    if arr.ndim != 2 or arr.size == 0:
        raise ValueError("Crack mask must be a non-empty 2D image or 2D array.")
    binary_mask = (arr > 0).astype(np.uint8)

    height, width = binary_mask.shape
    total_image_pixels = height * width
    crack_pixel_area = int(np.sum(binary_mask))
    area_percentage = round((crack_pixel_area / max(total_image_pixels, 1)) * 100.0, 3)
    calibration_info = resolve_calibration(calibration)

    if crack_pixel_area == 0:
        return {
            "crack_detected": False,
            "unit": "pixels",
            "physical_unit": "mm" if calibration_info["status"] == "calibrated" else None,
            "crack_pixel_area": 0,
            "area_percentage": 0.0,
            "skeleton_length_px": 0.0,
            "mean_width_px": 0.0,
            "min_width_px": 0.0,
            "max_width_px": 0.0,
            "width_distribution_px": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
            "num_branches": 0,
            "skeleton_pixel_count": 0,
            "connected_region_count": 0,
            "region_statistics": [],
            "bounding_box": [0, 0, 0, 0],
            "orientation_deg": 0.0,
            "severity": "None",
            "dimensions": {"width_px": width, "height_px": height},
            "calibration": calibration_info,
            "crack_length_mm": 0.0 if calibration_info["status"] == "calibrated" else None,
            "mean_width_mm": 0.0 if calibration_info["status"] == "calibrated" else None,
            "min_width_mm": 0.0 if calibration_info["status"] == "calibrated" else None,
            "max_width_mm": 0.0 if calibration_info["status"] == "calibrated" else None,
            "measurement_method": "binary-mask pixel count, Zhang-Suen skeleton, and Euclidean distance transform",
        }

    # 1. Bounding box of all crack pixels
    rows = np.any(binary_mask, axis=1)
    cols = np.any(binary_mask, axis=0)
    rmin, rmax = np.where(rows)[0][[0, -1]]
    cmin, cmax = np.where(cols)[0][[0, -1]]
    bbox = [int(cmin), int(rmin), int(cmax - cmin + 1), int(rmax - rmin + 1)]  # [x, y, w, h]

    # 2. Distance transform for width estimation
    # distance_transform_edt computes distance to nearest background pixel (half-width)
    dist_map = distance_transform_edt(binary_mask)

    # 3. Skeleton length
    skeleton = compute_skeleton(binary_mask)
    skeleton_pixels = int(np.sum(skeleton))
    # Pixel-count length estimate on the one-pixel medial axis. This is a
    # documented image-space estimate, not a calibrated engineering length.
    skeleton_length_px = float(skeleton_pixels)

    # 4. Crack width along skeleton
    if skeleton_pixels > 0:
        skeleton_widths = dist_map[skeleton > 0] * 2.0  # Full width = 2 * radius
        mean_width_px = float(np.mean(skeleton_widths))
        min_width_px = float(np.min(skeleton_widths))
        max_width_px = float(np.max(skeleton_widths))
    else:
        mean_width_px = float(crack_pixel_area / max(skeleton_length_px, 1.0))
        min_width_px = float(np.min(dist_map[binary_mask > 0]) * 2.0)
        max_width_px = float(np.max(dist_map) * 2.0)
        skeleton_widths = dist_map[binary_mask > 0] * 2.0
    width_distribution_px = {
        "p10": round(float(np.percentile(skeleton_widths, 10)), 2),
        "p50": round(float(np.percentile(skeleton_widths, 50)), 2),
        "p90": round(float(np.percentile(skeleton_widths, 90)), 2),
    }

    # 5. Connected branches / components
    structure = np.ones((3, 3), dtype=int)
    labeled_branches, num_components = label(binary_mask, structure=structure)
    neighbor_counts = convolve(skeleton.astype(np.uint8), np.ones((3, 3), dtype=np.uint8), mode="constant") - skeleton
    branch_point_count = int(np.sum((skeleton > 0) & (neighbor_counts >= 3)))
    region_statistics = []
    for region_id, region_slice in enumerate(find_objects(labeled_branches), start=1):
        if region_slice is None:
            continue
        region = labeled_branches[region_slice] == region_id
        y_slice, x_slice = region_slice
        region_area = int(region.sum())
        region_statistics.append({
            "region_id": region_id,
            "area_px": region_area,
            "area_percentage": round(region_area / max(total_image_pixels, 1) * 100.0, 3),
            "bounding_box": [int(x_slice.start), int(y_slice.start),
                             int(x_slice.stop - x_slice.start), int(y_slice.stop - y_slice.start)],
        })

    # 6. Principal orientation angle (via second-order central moments)
    y_coords, x_coords = np.nonzero(binary_mask)
    if len(x_coords) > 1:
        x_mean = np.mean(x_coords)
        y_mean = np.mean(y_coords)
        mu20 = np.mean((x_coords - x_mean) ** 2)
        mu02 = np.mean((y_coords - y_mean) ** 2)
        mu11 = np.mean((x_coords - x_mean) * (y_coords - y_mean))
        # Orientation angle in degrees (-90 to +90)
        theta_rad = 0.5 * np.arctan2(2 * mu11, mu20 - mu02)
        orientation_deg = round(float(np.degrees(theta_rad)), 1)
    else:
        orientation_deg = 0.0

    # Severity is assessed by ml/severity.py using documented provisional
    # scoring. This geometry module reports measurements only.
    length_mm = round(skeleton_length_px * calibration_info["mm_per_pixel"], 3) if calibration_info["status"] == "calibrated" else None
    mean_width_mm = round(mean_width_px * calibration_info["mm_per_pixel"], 3) if calibration_info["status"] == "calibrated" else None
    max_width_mm = round(max_width_px * calibration_info["mm_per_pixel"], 3) if calibration_info["status"] == "calibrated" else None

    return {
        "crack_detected": True,
        "unit": "pixels",
        "physical_unit": "mm" if calibration_info["status"] == "calibrated" else None,
        "crack_pixel_area": crack_pixel_area,
        "area_percentage": area_percentage,
        "skeleton_length_px": round(skeleton_length_px, 1),
        "mean_width_px": round(mean_width_px, 2),
        "min_width_px": round(min_width_px, 2),
        "max_width_px": round(max_width_px, 2),
        "width_distribution_px": width_distribution_px,
        "num_branches": branch_point_count,
        "skeleton_pixel_count": skeleton_pixels,
        "connected_region_count": int(num_components),
        "region_statistics": region_statistics,
        "bounding_box": bbox,
        "orientation_deg": orientation_deg,
        "severity": "Pending severity assessment",
        "dimensions": {"width_px": width, "height_px": height},
        "bounding_box_width_px": int(bbox[2]),
        "bounding_box_height_px": int(bbox[3]),
        "crack_length_mm": length_mm,
        "mean_width_mm": mean_width_mm,
        "min_width_mm": round(min_width_px * calibration_info["mm_per_pixel"], 3) if calibration_info["status"] == "calibrated" else None,
        "max_width_mm": max_width_mm,
        "calibration": calibration_info,
        "measurement_method": "binary-mask pixel count, Zhang-Suen skeleton pixel count, and Euclidean distance transform",
    }


def visualize_geometry(
    image: Union[Image.Image, np.ndarray],
    mask: np.ndarray,
    geometry: Dict[str, Any]
) -> Image.Image:
    """
    Renders an overlay highlighting crack mask, bounding box, and geometry summary text.
    """
    if isinstance(image, np.ndarray):
        pil_img = Image.fromarray(image).convert("RGB")
    else:
        pil_img = image.convert("RGB")

    w, h = pil_img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw_overlay = ImageDraw.Draw(overlay)

    # Highlight crack pixels in semi-transparent red
    red_mask = np.zeros((h, w, 4), dtype=np.uint8)
    # Ensure mask has matching dimensions
    if mask.shape != (h, w):
        mask_resized = np.array(Image.fromarray(mask).resize((w, h), Image.Resampling.NEAREST))
    else:
        mask_resized = mask

    red_mask[mask_resized > 0] = [230, 57, 70, 140]  # Red overlay
    crack_layer = Image.fromarray(red_mask, "RGBA")
    pil_img = Image.alpha_composite(pil_img.convert("RGBA"), crack_layer).convert("RGB")

    draw = ImageDraw.Draw(pil_img)

    # Draw bounding box
    bbox = geometry.get("bounding_box", [0, 0, 0, 0])
    if len(bbox) == 4 and any(v > 0 for v in bbox):
        x, y, bw, bh = bbox
        draw.rectangle([x, y, x + bw, y + bh], outline="#f4a261", width=2)

    # Text banner
    sev = geometry.get("severity", "Unknown")
    area_pct = geometry.get("area_percentage", 0.0)
    skel_len = geometry.get("skeleton_length_px", 0.0)
    max_w = geometry.get("max_width_px", 0.0)

    summary_text = f"Severity: {sev} | Area: {area_pct}% | Len: {skel_len}px | MaxW: {max_w}px"
    draw.rectangle([0, 0, w, 26], fill="#1e293b")
    draw.text((10, 5), summary_text, fill="#ffffff")

    return pil_img


def main():
    base_dir = Path(__file__).resolve().parent
    mask_sample_dir = base_dir / "data" / "segmentation_sample" / "masks"
    outputs_dir = base_dir / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    if not mask_sample_dir.exists():
        print(f"Mask sample directory not found at: {mask_sample_dir}")
        return

    sample_masks = list(mask_sample_dir.glob("*.png"))[:5]
    print(f"Testing crack geometry extraction on {len(sample_masks)} sample masks...")

    results = []
    for m_path in sample_masks:
        geo = extract_crack_geometry(m_path)
        geo["filename"] = m_path.name
        results.append(geo)

    report_path = outputs_dir / "geometry_extraction_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("\n" + "=" * 60)
    print("CRACK GEOMETRY EXTRACTION SAMPLE RESULTS")
    print("=" * 60)
    for r in results:
        print(
            f"File: {r['filename']:<12} | "
            f"Area: {r['crack_pixel_area']:>6} px ({r['area_percentage']:>5}%) | "
            f"Length: {r['skeleton_length_px']:>6} px | "
            f"Width: {r['mean_width_px']:>4} px | "
            f"Severity: {r['severity']}"
        )
    print("=" * 60)
    print(f"Report saved to: {report_path}")


if __name__ == "__main__":
    main()
