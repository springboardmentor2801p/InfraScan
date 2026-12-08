"""
Milestone 2: Infrastructure Image Preprocessing Engine
Implements:
- Resizing & standardization
- Pixel normalization [0, 1]
- Bilateral noise reduction
- CLAHE (Contrast Limited Adaptive Histogram Equalization)
- Unsharp mask sharpening
- Shadow reduction & illumination compensation
- Image tiling for preserving micro-cracks
- Data augmentation transformations
"""

from typing import Tuple, List, Dict, Any, Optional
import cv2
import numpy as np

class PreprocessingPipeline:
    def __init__(self, target_size: Tuple[int, int] = (640, 640)):
        self.target_size = target_size

    def resize_standardize(self, img: np.ndarray) -> np.ndarray:
        return cv2.resize(img, self.target_size, interpolation=cv2.INTER_AREA)

    def denoise_bilateral(self, img: np.ndarray) -> np.ndarray:
        return cv2.bilateralFilter(img, d=9, sigmaColor=75, sigmaSpace=75)

    def enhance_clahe(self, img: np.ndarray) -> np.ndarray:
        if len(img.shape) == 3:
            lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
            cl = clahe.apply(l)
            merged = cv2.merge((cl, a, b))
            return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
        else:
            clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
            return clahe.apply(img)

    def unsharp_mask_sharpen(self, img: np.ndarray, strength: float = 1.5) -> np.ndarray:
        gaussian = cv2.GaussianBlur(img, (0, 0), 2.0)
        sharpened = cv2.addWeighted(img, strength, gaussian, -(strength - 1.0), 0)
        return sharpened

    def shadow_reduction(self, img: np.ndarray) -> np.ndarray:
        """Suppresses hard shadows through morphological background estimation."""
        if len(img.shape) == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img
        dilated = cv2.dilate(gray, np.ones((7, 7), np.uint8))
        bg = cv2.medianBlur(dilated, 21)
        diff = 255 - cv2.absdiff(gray, bg)
        norm = cv2.normalize(diff, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8U)
        if len(img.shape) == 3:
            return cv2.cvtColor(norm, cv2.COLOR_GRAY2BGR)
        return norm

    def extract_roi(self, img: np.ndarray) -> Tuple[np.ndarray, Tuple[int, int, int, int]]:
        """Extracts Region-of-Interest based on edge density and gradient variance."""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
        edges = cv2.Canny(gray, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        h, w = gray.shape
        if not contours:
            return img, (0, 0, w, h)

        # Merge bounding rects of major edge contours
        all_pts = np.vstack(contours)
        x, y, bw, bh = cv2.boundingRect(all_pts)
        # Add 10% padding
        pad_x, pad_y = int(bw * 0.1), int(bh * 0.1)
        x1 = max(0, x - pad_x)
        y1 = max(0, y - pad_y)
        x2 = min(w, x + bw + pad_x)
        y2 = min(h, y + bh + pad_y)

        roi = img[y1:y2, x1:x2]
        return roi, (x1, y1, x2 - x1, y2 - y1)

    def tile_image(self, img: np.ndarray, tile_size: int = 640, overlap: int = 64) -> List[Dict[str, Any]]:
        """Tiles high-resolution drone/SLR images into overlapping sub-patches."""
        h, w = img.shape[:2]
        stride = tile_size - overlap
        tiles = []
        for y in range(0, h, stride):
            for x in range(0, w, stride):
                x_end = min(x + tile_size, w)
                y_end = min(y + tile_size, h)
                x_start = max(0, x_end - tile_size)
                y_start = max(0, y_end - tile_size)
                patch = img[y_start:y_end, x_start:x_end]
                tiles.append({
                    "tile_image": patch,
                    "coords": (x_start, y_start, x_end - x_start, y_end - y_start)
                })
        return tiles

    def process(self, img: np.ndarray) -> Dict[str, Any]:
        """Full pipeline execution returning enhanced image and normalized float array."""
        standardized = self.resize_standardize(img)
        denoised = self.denoise_bilateral(standardized)
        contrast_enhanced = self.enhance_clahe(denoised)
        sharpened = self.unsharp_mask_sharpen(contrast_enhanced)
        normalized = sharpened.astype(np.float32) / 255.0

        return {
            "processed_bgr": sharpened,
            "normalized_tensor": normalized,
            "height": self.target_size[1],
            "width": self.target_size[0]
        }

    def generate_augmentations(self, img: np.ndarray) -> Dict[str, Dict[str, Any]]:
        """
        Generates realistic data augmentations applied in civil defect model training:
        1. Rotation (90 degrees clockwise)
        2. Horizontal Flip
        3. Vertical Flip
        4. Brightness Variation (+35% exposure boost)
        5. Contrast Adjustment (Gamma 0.65 dark fissure emphasis)
        6. Zoom / Central Crop (1.25x close-up inspection scale)
        7. Sensor Noise Injection (Zero-mean Gaussian noise)
        """
        h, w = img.shape[:2]
        augs: Dict[str, Dict[str, Any]] = {}

        # 1. 90-degree Rotation
        rot90 = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        if (rot90.shape[0], rot90.shape[1]) != (h, w):
            rot90 = cv2.resize(rot90, (w, h), interpolation=cv2.INTER_AREA)
        augs["rotation"] = {
            "title": "90\u00b0 Clockwise Rotation",
            "transform_type": "Geometric Transformation",
            "description": "Simulates alternate inspection angle / camera pitch.",
            "image": rot90
        }

        # 2. Horizontal Flip
        h_flip = cv2.flip(img, 1)
        augs["horizontal_flip"] = {
            "title": "Horizontal Reflection",
            "transform_type": "Geometric Transformation",
            "description": "Mirrors horizontal crack vector for directional invariance.",
            "image": h_flip
        }

        # 3. Vertical Flip
        v_flip = cv2.flip(img, 0)
        augs["vertical_flip"] = {
            "title": "Vertical Reflection",
            "transform_type": "Geometric Transformation",
            "description": "Inverts gravity vector for vertical spall invariance.",
            "image": v_flip
        }

        # 4. Brightness Variation (+35 luminance)
        bright = cv2.convertScaleAbs(img, alpha=1.0, beta=40)
        augs["brightness"] = {
            "title": "Illumination Variation (+35%)",
            "transform_type": "Photometric Transformation",
            "description": "Simulates direct midday sunlight and bright field conditions.",
            "image": bright
        }

        # 5. Contrast Adjustment (Power-law gamma compression)
        norm_float = img.astype(np.float32) / 255.0
        gamma_img = np.power(norm_float, 0.68)
        contrast_adjusted = (gamma_img * 255.0).clip(0, 255).astype(np.uint8)
        augs["contrast"] = {
            "title": "Contrast Adjustment (Gamma 0.68)",
            "transform_type": "Photometric Transformation",
            "description": "Amplifies contrast gradients in low-reflection fissures.",
            "image": contrast_adjusted
        }

        # 6. Zoom / Central Crop (1.25x scale)
        crop_h, crop_w = int(h / 1.25), int(w / 1.25)
        start_y, start_x = (h - crop_h) // 2, (w - crop_w) // 2
        cropped = img[start_y:start_y + crop_h, start_x:start_x + crop_w]
        zoomed = cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)
        augs["zoom"] = {
            "title": "Optical Zoom Crop (1.25x)",
            "transform_type": "Scale Transformation",
            "description": "Simulates close-up telephoto inspection of micro-cracks.",
            "image": zoomed
        }

        # 7. Gaussian Noise Injection (simulates high-ISO sensor noise in dark tunnel/bridge interiors)
        np.random.seed(42)
        gauss_noise = np.random.normal(0, 14, img.shape).astype(np.float32)
        noisy = np.clip(img.astype(np.float32) + gauss_noise, 0, 255).astype(np.uint8)
        augs["noise"] = {
            "title": "Sensor Noise Injection (\u03c3 = 14)",
            "transform_type": "Noise Augmentation",
            "description": "Simulates sensor noise in dark tunnel / pier interiors.",
            "image": noisy
        }

        return augs
