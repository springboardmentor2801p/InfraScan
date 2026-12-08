import cv2
import numpy as np

def assess_image_quality(gray_img: np.ndarray) -> dict:
    """Computes blur variance (Laplacian), brightness, and exposure score."""
    # Laplacian variance: < 100 usually indicates blur/motion artifact
    laplacian_var = float(cv2.Laplacian(gray_img, cv2.CV_64F).var())
    norm_blur = laplacian_var * ((1280 * 720) / max(1, gray_img.shape[0] * gray_img.shape[1]))
    mean_val = float(np.mean(gray_img))
    std_val = float(np.std(gray_img))
    
    is_blurry = norm_blur < 80.0
    is_underexposed = mean_val < 40.0
    is_overexposed = mean_val > 220.0
    
    quality_status = "Acceptable"
    if is_blurry:
        quality_status = "Degraded (Blur Detected)"
    elif is_underexposed:
        quality_status = "Degraded (Underexposed)"
    elif is_overexposed:
        quality_status = "Degraded (Overexposed)"
        
    return {
        "blur_score": round(norm_blur, 2),
        "is_blurry": is_blurry,
        "mean_brightness": round(mean_val, 2),
        "contrast_std": round(std_val, 2),
        "quality_status": quality_status
    }

def preprocess_infrastructure_image(raw_path: str, processed_path: str) -> dict:
    img = cv2.imread(raw_path)
    if img is None:
        raise ValueError(f"Could not open or decode image: {raw_path}")

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 1. Quality Assessment
    quality = assess_image_quality(gray)

    # 2. CLAHE illumination correction
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    equalized = clahe.apply(gray)

    # 3. Gaussian Bilateral filtering (preserves crack edges while removing concrete grain)
    denoised = cv2.bilateralFilter(equalized, d=5, sigmaColor=50, sigmaSpace=50)

    # Convert back to 3-channel for downstream model inference
    processed_bgr = cv2.cvtColor(denoised, cv2.COLOR_GRAY2BGR)
    cv2.imwrite(processed_path, processed_bgr)

    return {
        "width": w,
        "height": h,
        **quality
    }
