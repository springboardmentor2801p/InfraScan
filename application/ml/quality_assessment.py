"""
InfraScan Milestone 2 - Task 1: Image Quality Assessment
Validates image decodability, dimensions, format, file size, brightness, and sharpness.
Detects corrupted, unreadable, or excessively small images.
"""

from pathlib import Path
from typing import Dict, Any, Union, List, Optional
import io
import pandas as pd
import numpy as np
from PIL import Image, UnidentifiedImageError

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def compute_sharpness_score(pil_img: Image.Image) -> float:
    """
    Computes a blurriness/sharpness score using Laplacian variance.
    Higher values mean sharper images; very low values indicate blur or solid fill.
    """
    gray = pil_img.convert("L")
    arr = np.array(gray, dtype=np.float32)

    if HAS_CV2:
        laplacian = cv2.Laplacian(arr, cv2.CV_32F)
        score = float(laplacian.var())
    else:
        # High-pass filter approximation using 2D discrete Laplacian kernel
        kernel = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float32)
        # Fast 2D convolution for variance estimation
        h, w = arr.shape
        if h < 3 or w < 3:
            return 0.0
        # Discrete difference approximation
        diff_y = np.diff(arr, n=2, axis=0)[:, 1:-1]
        diff_x = np.diff(arr, n=2, axis=1)[1:-1, :]
        lap = diff_y[:, :diff_x.shape[1]] + diff_x[:diff_y.shape[0], :]
        score = float(lap.var()) if lap.size > 0 else 0.0

    return round(score, 2)


def assess_image_quality(
    image_input: Union[str, Path, bytes, io.BytesIO, Image.Image],
    min_dimension: int = 32,
    min_size_bytes: int = 100,
    blur_threshold: float = 15.0,
    dark_threshold: float = 15.0,
    bright_threshold: float = 245.0,
    contrast_threshold: float = 10.0,
    recommended_dimension: int = 64,
) -> Dict[str, Any]:
    """
    Validates that an image can be opened, decoded, and satisfies minimum quality criteria.
    Returns a dictionary containing quality metrics and status.
    """
    file_size_bytes = 0
    filename = "in_memory"

    # Handle string or Path input
    if isinstance(image_input, (str, Path)):
        path = Path(image_input)
        filename = path.name
        if not path.is_file():
            return {
                "filename": filename,
                "is_valid": False,
                "status": "REJECTED",
                "reason": "File does not exist or is not a regular file",
                "width": 0,
                "height": 0,
                "format": "UNKNOWN",
                "mode": "UNKNOWN",
                "file_size_kb": 0.0,
                "brightness": 0.0,
                "contrast": 0.0,
                "sharpness": 0.0,
            }
        file_size_bytes = path.stat().st_size
        try:
            with open(path, "rb") as f:
                content = f.read()
        except OSError as e:
            return {
                "filename": filename,
                "is_valid": False,
                "status": "REJECTED",
                "reason": f"Cannot read file: {e}",
                "width": 0,
                "height": 0,
                "format": "UNKNOWN",
                "mode": "UNKNOWN",
                "file_size_kb": 0.0,
                "brightness": 0.0,
                "contrast": 0.0,
                "sharpness": 0.0,
            }
        stream = io.BytesIO(content)
    elif isinstance(image_input, bytes):
        file_size_bytes = len(image_input)
        stream = io.BytesIO(image_input)
    elif isinstance(image_input, io.BytesIO):
        image_input.seek(0, io.SEEK_END)
        file_size_bytes = image_input.tell()
        image_input.seek(0)
        stream = image_input
    elif isinstance(image_input, Image.Image):
        # Direct PIL object
        buf = io.BytesIO()
        image_input.save(buf, format=image_input.format or "PNG")
        file_size_bytes = buf.tell()
        stream = io.BytesIO(buf.getvalue())
    else:
        return {
            "filename": filename,
            "is_valid": False,
            "status": "REJECTED",
            "reason": f"Unsupported input type: {type(image_input)}",
            "width": 0,
            "height": 0,
            "format": "UNKNOWN",
            "mode": "UNKNOWN",
            "file_size_kb": 0.0,
            "brightness": 0.0,
            "contrast": 0.0,
            "sharpness": 0.0,
        }

    file_size_kb = round(file_size_bytes / 1024, 2)

    if file_size_bytes < min_size_bytes:
        return {
            "filename": filename,
            "is_valid": False,
            "status": "REJECTED",
            "reason": f"File size too small ({file_size_bytes} bytes < {min_size_bytes} bytes)",
            "width": 0,
            "height": 0,
            "format": "UNKNOWN",
            "mode": "UNKNOWN",
            "file_size_kb": file_size_kb,
            "brightness": 0.0,
            "contrast": 0.0,
            "sharpness": 0.0,
        }

    # Attempt to open and verify image with PIL
    try:
        stream.seek(0)
        with Image.open(stream) as img:
            img.verify()
            img_format = img.format or "UNKNOWN"
    except ModuleNotFoundError as err:
        return {
            "filename": filename,
            "is_valid": False,
            "status": "REJECTED",
            "reason": f"Image decoder dependency unavailable: {err}",
            "width": 0,
            "height": 0,
            "format": "UNKNOWN",
            "mode": "UNKNOWN",
            "file_size_kb": file_size_kb,
            "brightness": 0.0,
            "contrast": 0.0,
            "sharpness": 0.0,
        }
    except (UnidentifiedImageError, OSError, ValueError) as err:
        return {
            "filename": filename,
            "is_valid": False,
            "status": "REJECTED",
            "reason": f"Corrupted or invalid image: {err}",
            "width": 0,
            "height": 0,
            "format": "UNKNOWN",
            "mode": "UNKNOWN",
            "file_size_kb": file_size_kb,
            "brightness": 0.0,
            "contrast": 0.0,
            "sharpness": 0.0,
        }

    # Reload image data for pixel inspection
    try:
        stream.seek(0)
        with Image.open(stream) as img:
            width, height = img.size
            mode = img.mode

            if width < min_dimension or height < min_dimension:
                return {
                    "filename": filename,
                    "is_valid": False,
                    "status": "REJECTED",
                    "reason": f"Excessively small dimensions ({width}x{height} < {min_dimension}px)",
                    "width": width,
                    "height": height,
                    "format": img_format,
                    "mode": mode,
                    "file_size_kb": file_size_kb,
                    "brightness": 0.0,
                    "contrast": 0.0,
                    "sharpness": 0.0,
                }

            # Pixel analysis
            rgb_img = img.convert("RGB")
            np_arr = np.array(rgb_img, dtype=np.float32)
            brightness = float(np.mean(np_arr))
            contrast = float(np.std(np_arr))
            sharpness = compute_sharpness_score(img)

    except Exception as err:
        return {
            "filename": filename,
            "is_valid": False,
            "status": "REJECTED",
            "reason": f"Failed during pixel analysis: {err}",
            "width": 0,
            "height": 0,
            "format": img_format,
            "mode": "UNKNOWN",
            "file_size_kb": file_size_kb,
            "brightness": 0.0,
            "contrast": 0.0,
            "sharpness": 0.0,
        }

    # Evaluate warnings vs passes
    reasons = []
    status = "PASSED"

    if brightness < dark_threshold:
        reasons.append("Very dark image (underexposed)")
        status = "WARNING"
    elif brightness > bright_threshold:
        reasons.append("Very bright image (overexposed)")
        status = "WARNING"

    if contrast < contrast_threshold:
        reasons.append("Very low contrast (washed out or solid tone)")
        status = "WARNING"

    if sharpness < blur_threshold:
        reasons.append(f"Low sharpness score ({sharpness:.1f} < {blur_threshold})")
        status = "WARNING"

    resolution_ok = min(width, height) >= recommended_dimension
    if not resolution_ok:
        reasons.append(
            f"Low resolution ({width}x{height}; recommended minimum side is {recommended_dimension}px)"
        )
        status = "WARNING"

    # Continuous, interpretable quality score. Warnings reduce confidence but
    # do not reject a decodable image unless it fails hard validity checks.
    brightness_score = max(0.0, 1.0 - max(0.0, dark_threshold - brightness, brightness - bright_threshold) / 64.0)
    contrast_score = min(1.0, contrast / max(contrast_threshold * 2.0, 1.0))
    sharpness_score = min(1.0, sharpness / max(blur_threshold * 4.0, 1.0))
    resolution_score = min(1.0, min(width, height) / max(recommended_dimension, 1))
    quality_score = round(100.0 * (
        0.30 * brightness_score + 0.25 * contrast_score +
        0.30 * sharpness_score + 0.15 * resolution_score
    ), 1)
    reason_str = "; ".join(reasons) if reasons else "Quality criteria satisfied"

    return {
        "filename": filename,
        "is_valid": True,
        "status": status,
        "reason": reason_str,
        "width": width,
        "height": height,
        "format": img_format,
        "mode": mode,
        "file_size_kb": file_size_kb,
        "brightness": round(brightness, 1),
        "contrast": round(contrast, 1),
        "sharpness": round(sharpness, 1),
        "quality_score": quality_score,
        "quality_metrics": {
            "brightness": round(brightness, 1),
            "contrast": round(contrast, 1),
            "sharpness": round(sharpness, 1),
            "resolution_score": round(resolution_score, 3),
        },
        "warnings": reasons,
        "recommendation": "recapture" if status == "WARNING" and quality_score < 35 else "proceed_with_caution" if status == "WARNING" else "proceed",
        "thresholds": {
            "min_dimension": min_dimension,
            "recommended_dimension": recommended_dimension,
            "blur_threshold": blur_threshold,
            "dark_threshold": dark_threshold,
            "bright_threshold": bright_threshold,
            "contrast_threshold": contrast_threshold,
        },
    }


def assess_image_batch(
    image_paths: List[Path],
    output_csv: Optional[Path] = None
) -> pd.DataFrame:
    """
    Assesses a batch of image paths, prints a summary, and optionally saves a CSV report.
    """
    records = []
    for p in image_paths:
        res = assess_image_quality(p)
        records.append(res)

    df = pd.DataFrame(records)

    total = len(df)
    passed = len(df[df["status"] == "PASSED"])
    warnings = len(df[df["status"] == "WARNING"])
    rejected = len(df[df["status"] == "REJECTED"])

    print("\n" + "=" * 60)
    print("IMAGE QUALITY ASSESSMENT SUMMARY")
    print("=" * 60)
    print(f"Total images checked : {total}")
    print(f"Valid (Passed)       : {passed} ({passed / max(total, 1) * 100:.1f}%)")
    print(f"Valid (With Warnings): {warnings} ({warnings / max(total, 1) * 100:.1f}%)")
    print(f"Rejected             : {rejected} ({rejected / max(total, 1) * 100:.1f}%)")
    print("=" * 60)

    if output_csv:
        output_csv.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_csv, index=False)
        print(f"Saved quality assessment report to: {output_csv}")

    return df


def main():
    base_dir = Path(__file__).resolve().parent
    datasets_dir = base_dir.parent / "datasets"
    outputs_dir = base_dir / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    # Collect up to 150 images across available datasets
    candidate_paths = []

    # 1. CrackForest images
    cf_dir = datasets_dir / "crackforest" / "CrackForest-dataset-master" / "image"
    if cf_dir.exists():
        candidate_paths.extend(list(cf_dir.glob("*.jpg"))[:50])

    # 2. RDD images
    rdd_dir = datasets_dir / "rdd" / "RDD_SPLIT" / "train" / "images"
    if rdd_dir.exists():
        candidate_paths.extend(list(rdd_dir.glob("*.jpg"))[:50])

    # 3. Processed uploads if any
    backend_uploads = base_dir.parent / "backend" / "uploads" / "processed"
    if backend_uploads.exists():
        candidate_paths.extend(list(backend_uploads.glob("*.jpg"))[:20])

    print(f"Collected {len(candidate_paths)} images for quality assessment test.")
    report_csv = outputs_dir / "quality_assessment_report.csv"
    assess_image_batch(candidate_paths, output_csv=report_csv)


if __name__ == "__main__":
    main()
