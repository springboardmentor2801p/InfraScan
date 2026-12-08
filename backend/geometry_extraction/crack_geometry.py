
from pathlib import Path
import math

import cv2
import numpy as np


# --------------------------------------------------
# STEP 1: Zhang-Suen Skeletonization
# --------------------------------------------------

def create_skeleton(binary_mask):
    """
    Convert a binary crack mask into a one-pixel-wide skeleton
    using Zhang-Suen thinning.
    """

    image = (binary_mask > 0).astype(np.uint8)

    if image.size == 0:
        return np.zeros_like(image, dtype=np.uint8)

    changed = True

    while changed:
        changed = False

        for phase in (0, 1):

            p2 = image[:-2, 1:-1]
            p3 = image[:-2, 2:]
            p4 = image[1:-1, 2:]
            p5 = image[2:, 2:]
            p6 = image[2:, 1:-1]
            p7 = image[2:, :-2]
            p8 = image[1:-1, :-2]
            p9 = image[:-2, :-2]

            center = image[1:-1, 1:-1]

            neighbors = (
                p2 + p3 + p4 + p5 +
                p6 + p7 + p8 + p9
            )

            transitions = (
                ((p2 == 0) & (p3 == 1)).astype(np.uint8) +
                ((p3 == 0) & (p4 == 1)).astype(np.uint8) +
                ((p4 == 0) & (p5 == 1)).astype(np.uint8) +
                ((p5 == 0) & (p6 == 1)).astype(np.uint8) +
                ((p6 == 0) & (p7 == 1)).astype(np.uint8) +
                ((p7 == 0) & (p8 == 1)).astype(np.uint8) +
                ((p8 == 0) & (p9 == 1)).astype(np.uint8) +
                ((p9 == 0) & (p2 == 1)).astype(np.uint8)
            )

            condition = (
                (center == 1) &
                (neighbors >= 2) &
                (neighbors <= 6) &
                (transitions == 1)
            )

            if phase == 0:
                condition &= (
                    (p2 * p4 * p6 == 0) &
                    (p4 * p6 * p8 == 0)
                )
            else:
                condition &= (
                    (p2 * p4 * p8 == 0) &
                    (p2 * p6 * p8 == 0)
                )

            if np.any(condition):
                center[condition] = 0
                changed = True

    return (image * 255).astype(np.uint8)


# --------------------------------------------------
# STEP 2: Calculate Skeleton Length
# --------------------------------------------------

def calculate_skeleton_length(skeleton):
    """
    Calculate skeleton length using unique neighboring
    connections.

    Horizontal and vertical edges = 1 pixel.
    Diagonal edges = sqrt(2) pixels.

    Diagonal connections are ignored when an orthogonal
    connection already links the same neighboring pixels.
    """

    points = skeleton > 0

    height, width = points.shape

    if height < 2 or width < 2:
        return 0.0

    # Horizontal connections
    horizontal = np.sum(
        points[:, :-1] & points[:, 1:]
    )

    # Vertical connections
    vertical = np.sum(
        points[:-1, :] & points[1:, :]
    )

    # Diagonal connections
    down_right = (
        points[:-1, :-1] &
        points[1:, 1:]
    )

    down_left = (
        points[:-1, 1:] &
        points[1:, :-1]
    )

    # Avoid counting diagonal shortcuts when an
    # orthogonal connecting pixel is already present.

    right_orthogonal = points[:-1, 1:]
    down_orthogonal = points[1:, :-1]

    diagonal_1_valid = (
        down_right &
        ~right_orthogonal &
        ~down_orthogonal
    )

    left_orthogonal = points[:-1, :-1]
    down_left_orthogonal = points[1:, 1:]

    diagonal_2_valid = (
        down_left &
        ~left_orthogonal &
        ~down_left_orthogonal
    )

    diagonal_length = (
        np.sum(diagonal_1_valid) +
        np.sum(diagonal_2_valid)
    ) * math.sqrt(2)

    length = (
        horizontal +
        vertical +
        diagonal_length
    )

    return float(length)


# --------------------------------------------------
# STEP 3: Calculate Crack Orientation
# --------------------------------------------------

def calculate_orientation(skeleton):
    """
    Calculate dominant crack orientation using PCA.
    """

    y, x = np.where(skeleton > 0)

    if len(x) < 2:
        return None

    points = np.column_stack((x, y)).astype(np.float64)

    centered = points - points.mean(axis=0)

    covariance = np.cov(centered, rowvar=False)

    eigenvalues, eigenvectors = np.linalg.eigh(covariance)

    direction = eigenvectors[:, np.argmax(eigenvalues)]

    angle = np.degrees(
        np.arctan2(direction[1], direction[0])
    )

    return float(angle % 180)


# --------------------------------------------------
# STEP 4: Calibration Validation
# --------------------------------------------------

def _get_calibration(
    known_distance_mm,
    reference_distance_pixels
):
    """
    Calculate millimetres per pixel.

    Both values must be supplied or both must be empty.
    """

    if (
        known_distance_mm is None
        and reference_distance_pixels is None
    ):
        return None

    if (
        known_distance_mm is None
        or reference_distance_pixels is None
    ):
        raise ValueError(
            "Provide both known_distance_mm and "
            "reference_distance_pixels, or leave both empty."
        )

    known_distance_mm = float(known_distance_mm)

    reference_distance_pixels = float(
        reference_distance_pixels
    )

    if (
        not math.isfinite(known_distance_mm)
        or not math.isfinite(reference_distance_pixels)
        or known_distance_mm <= 0
        or reference_distance_pixels <= 0
    ):
        raise ValueError(
            "Calibration measurements must be positive finite numbers."
        )

    return known_distance_mm / reference_distance_pixels


# --------------------------------------------------
# STEP 5: Main Crack Geometry Extraction
# --------------------------------------------------

def extract_crack_geometry(
    mask_path,
    min_component_area=3,
    known_distance_mm=None,
    reference_distance_pixels=None,
):
    """
    Extract crack geometry from a binary segmentation mask.

    Always returns pixel measurements.

    If calibration values are supplied, additionally returns
    real-world measurements in millimetres.

    IMPORTANT:
    Reference pixel distance must be measured in the same
    coordinate system as the supplied mask.
    """

    mask_path = Path(mask_path)

    result = {
        "status": "Failed",
        "image": mask_path.name,

        "area_pixels": 0,
        "perimeter_pixels": 0.0,
        "length_pixels": 0.0,

        "average_width_pixels": 0.0,
        "maximum_width_pixels": 0.0,

        "length_mm": None,
        "average_width_mm": None,
        "maximum_width_mm": None,

        "scale_mm_per_pixel": None,
        "calibration_status": "Not Calibrated",

        "orientation_degrees": None,
        "connected_components": 0,
        "coverage_percent": 0.0,

        "error": None,
    }

    try:

        # Validate calibration
        scale_mm_per_pixel = _get_calibration(
            known_distance_mm,
            reference_distance_pixels
        )

        if scale_mm_per_pixel is not None:

            result["scale_mm_per_pixel"] = round(
                scale_mm_per_pixel, 8
            )

            result["calibration_status"] = "Calibrated"

        # Check mask path
        if not mask_path.exists():
            raise FileNotFoundError(
                f"Mask not found: {mask_path}"
            )

        # Read mask
        mask = cv2.imread(
            str(mask_path),
            cv2.IMREAD_GRAYSCALE
        )

        if mask is None:
            raise ValueError(
                "Unable to read mask image."
            )

        height, width = mask.shape

        total_pixels = height * width

        binary = np.where(
            mask > 0,
            255,
            0
        ).astype(np.uint8)

        # Remove small connected components
        count, labels, stats, _ = (
            cv2.connectedComponentsWithStats(
                binary,
                connectivity=8
            )
        )

        cleaned = np.zeros_like(binary)

        component_count = 0

        for component_id in range(1, count):

            component_area = stats[
                component_id,
                cv2.CC_STAT_AREA
            ]

            if component_area >= min_component_area:

                cleaned[labels == component_id] = 255

                component_count += 1

        # Calculate crack area
        area = int(cv2.countNonZero(cleaned))

        if area == 0:

            result.update({
                "status": "Success",
                "error": None
            })

            return result

        # Calculate perimeter
        contours, _ = cv2.findContours(
            cleaned,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_NONE
        )

        perimeter = sum(
            cv2.arcLength(contour, True)
            for contour in contours
        )

        # Generate one-pixel-wide skeleton
        skeleton = create_skeleton(cleaned)

        # Calculate crack length
        length = calculate_skeleton_length(skeleton)

        # Calculate crack width using distance transform
        distance = cv2.distanceTransform(
            cleaned,
            cv2.DIST_L2,
            5
        )

        skeleton_pixels = distance[skeleton > 0]

        if len(skeleton_pixels) > 0:

            widths = skeleton_pixels * 2.0

            average_width = float(
                np.mean(widths)
            )

            maximum_width = float(
                np.max(widths)
            )

        else:

            average_width = 0.0
            maximum_width = 0.0

        # Calculate orientation
        orientation = calculate_orientation(skeleton)

        # Calculate crack coverage
        coverage = (
            area / total_pixels
        ) * 100.0

        # Update pixel measurements
        result.update({

            "status": "Success",

            "area_pixels": area,

            "perimeter_pixels": round(
                float(perimeter), 2
            ),

            "length_pixels": round(
                length, 2
            ),

            "average_width_pixels": round(
                average_width, 2
            ),

            "maximum_width_pixels": round(
                maximum_width, 2
            ),

            "orientation_degrees": (
                round(orientation, 2)
                if orientation is not None
                else None
            ),

            "connected_components": component_count,

            "coverage_percent": round(
                coverage, 4
            ),

            "error": None,
        })

        # Calculate calibrated measurements
        if scale_mm_per_pixel is not None:

            result.update({

                "length_mm": round(
                    length * scale_mm_per_pixel,
                    2
                ),

                "average_width_mm": round(
                    average_width * scale_mm_per_pixel,
                    2
                ),

                "maximum_width_mm": round(
                    maximum_width * scale_mm_per_pixel,
                    2
                ),

            })

        return result

    except Exception as error:

        result["status"] = "Failed"

        result["error"] = str(error)

        return result
