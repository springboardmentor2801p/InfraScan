"""
InfraScan Image Preprocessing Pipeline
Prepares civil infrastructure surface images for deep learning inference and training.

Techniques:
1. EXIF Orientation Correction (Pillow ImageOps.exif_transpose)
2. Geometric Transforms (Rotation, ROI Cropping, 4-Point Perspective Rectification)
3. Shadow & Uneven Illumination Reduction (Morphological background normalization in LAB space)
4. Edge-Preserving Noise Reduction (Bilateral filtering) & Contrast Enhancement (CLAHE)
5. High-Frequency Sharpening & Pixel Resizing / Normalization
6. Overlapping Large-Image Tiling (for dense high-resolution captures)
7. Content & Perceptual Duplicate-Image Hashing (SHA-256 + 64-bit dHash)
8. Segmentation Mask Preprocessing (DCT ringing artifact suppression threshold T=128)
"""

import hashlib
import io
import uuid
from pathlib import Path
from typing import Tuple, Dict, Any, Optional, List
import cv2
import numpy as np
from PIL import Image, ImageOps


class ImagePreprocessingPipeline:
    def __init__(self, processed_dir: Optional[Path] = None):
        self.processed_dir = processed_dir or (Path(__file__).resolve().parent.parent.parent / "uploads" / "processed")
        self.processed_dir.mkdir(parents=True, exist_ok=True)

        # Configure CLAHE (Contrast Limited Adaptive Histogram Equalization)
        self.clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

    @staticmethod
    def correct_exif_orientation(raw_bytes: bytes) -> Tuple[np.ndarray, bool]:
        """
        Reads image bytes using Pillow ImageOps.exif_transpose so mobile/drone photos
        with EXIF orientation tags are oriented upright cleanly.
        Returns (BGR numpy array, orientation_was_modified).
        """
        with Image.open(io.BytesIO(raw_bytes)) as pil_img:
            exif = pil_img.getexif()
            orig_orientation = exif.get(274, 1) if exif else 1
            transposed = ImageOps.exif_transpose(pil_img)
            if transposed.mode != "RGB":
                transposed = transposed.convert("RGB")
            rgb_arr = np.array(transposed)
            bgr_arr = cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2BGR)
            return bgr_arr, (orig_orientation != 1)

    @staticmethod
    def rotate_image(bgr_img: np.ndarray, angle_deg: float) -> np.ndarray:
        """Rotates BGR image accurately without unnecessary quality degradation."""
        norm_angle = angle_deg % 360.0
        if abs(norm_angle) < 1e-3:
            return bgr_img
        if abs(norm_angle - 90.0) < 1e-3:
            return cv2.rotate(bgr_img, cv2.ROTATE_90_CLOCKWISE)
        if abs(norm_angle - 180.0) < 1e-3:
            return cv2.rotate(bgr_img, cv2.ROTATE_180)
        if abs(norm_angle - 270.0) < 1e-3:
            return cv2.rotate(bgr_img, cv2.ROTATE_90_COUNTERCLOCKWISE)

        h, w = bgr_img.shape[:2]
        center = (w / 2.0, h / 2.0)
        mat = cv2.getRotationMatrix2D(center, -angle_deg, 1.0)
        cos_v = abs(mat[0, 0])
        sin_v = abs(mat[0, 1])
        new_w = int((h * sin_v) + (w * cos_v))
        new_h = int((h * cos_v) + (w * sin_v))
        mat[0, 2] += (new_w / 2.0) - center[0]
        mat[1, 2] += (new_h / 2.0) - center[1]
        return cv2.warpAffine(bgr_img, mat, (new_w, new_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    @staticmethod
    def crop_roi(
        bgr_img: np.ndarray,
        x: float,
        y: float,
        width: float,
        height: float,
        normalized: bool = True,
    ) -> np.ndarray:
        """Crops a region of interest cleanly with safe minimum dimension clamping."""
        h_img, w_img = bgr_img.shape[:2]
        if normalized:
            px = max(0, min(w_img - 1, int(round(x * w_img))))
            py = max(0, min(h_img - 1, int(round(y * h_img))))
            pw = max(32, min(w_img - px, int(round(width * w_img))))
            ph = max(32, min(h_img - py, int(round(height * h_img))))
        else:
            px = max(0, min(w_img - 1, int(round(x))))
            py = max(0, min(h_img - 1, int(round(y))))
            pw = max(32, min(w_img - px, int(round(width))))
            ph = max(32, min(h_img - py, int(round(height))))
        return bgr_img[py : py + ph, px : px + pw].copy()

    @staticmethod
    def correct_perspective(
        bgr_img: np.ndarray,
        src_points_norm: Optional[List[List[float]]] = None,
    ) -> np.ndarray:
        """
        Applies 4-point planar homography rectification (top-left, top-right, bottom-right, bottom-left)
        to deskew oblique structural façade or bridge-deck photographs.
        If src_points_norm is omitted, applies gentle default keystone normalization (5% top inset).
        """
        h, w = bgr_img.shape[:2]
        if src_points_norm and len(src_points_norm) == 4:
            pts = np.array([[p[0] * w, p[1] * h] for p in src_points_norm], dtype=np.float32)
        else:
            pts = np.array([
                [0.04 * w, 0.02 * h],
                [0.96 * w, 0.02 * h],
                [0.99 * w, 0.98 * h],
                [0.01 * w, 0.98 * h],
            ], dtype=np.float32)

        width_top = float(np.linalg.norm(pts[1] - pts[0]))
        width_bot = float(np.linalg.norm(pts[2] - pts[3]))
        out_w = max(64, int(round(max(width_top, width_bot))))
        height_left = float(np.linalg.norm(pts[3] - pts[0]))
        height_right = float(np.linalg.norm(pts[2] - pts[1]))
        out_h = max(64, int(round(max(height_left, height_right))))

        dst = np.array([
            [0, 0],
            [out_w - 1, 0],
            [out_w - 1, out_h - 1],
            [0, out_h - 1],
        ], dtype=np.float32)
        mat = cv2.getPerspectiveTransform(pts, dst)
        return cv2.warpPerspective(bgr_img, mat, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    @staticmethod
    def reduce_shadows(bgr_img: np.ndarray) -> np.ndarray:
        """
        Color-preserving shadow & uneven illumination suppression using large-kernel
        morphological illumination estimation and luminance ratio normalization.
        """
        lab = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        l_float = l_ch.astype(np.float32)

        # Estimate slowly varying background illumination across structural plane
        ksize = max(15, min(61, (min(bgr_img.shape[:2]) // 10) | 1))
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))
        dilated = cv2.dilate(l_ch, kernel)
        bg_illum = cv2.medianBlur(dilated, ksize).astype(np.float32)
        bg_illum = np.maximum(bg_illum, 25.0)

        norm_l = (l_float / bg_illum) * 180.0
        norm_l = np.clip(norm_l, 0, 255).astype(np.uint8)
        # Blend gently with original luminance so surface cracks retain natural depth cues
        blended_l = cv2.addWeighted(l_ch, 0.30, norm_l, 0.70, 0)
        return cv2.cvtColor(cv2.merge([blended_l, a_ch, b_ch]), cv2.COLOR_LAB2BGR)

    def generate_tiles(
        self,
        bgr_img: np.ndarray,
        tile_size: int = 512,
        overlap: int = 64,
        save_tiles: bool = False,
        prefix: str = "tile",
    ) -> List[Dict[str, Any]]:
        """
        Splits high-resolution infrastructure imagery into overlapping spatial tiles
        to preserve fine crack details without excessive downsampling.
        """
        h, w = bgr_img.shape[:2]
        stride = max(64, tile_size - overlap)
        tiles: List[Dict[str, Any]] = []

        y_starts = list(range(0, max(1, h - tile_size + 1), stride))
        if len(y_starts) == 0 or (y_starts[-1] + tile_size < h):
            y_starts.append(max(0, h - tile_size))

        x_starts = list(range(0, max(1, w - tile_size + 1), stride))
        if len(x_starts) == 0 or (x_starts[-1] + tile_size < w):
            x_starts.append(max(0, w - tile_size))

        idx = 0
        for y0 in y_starts:
            for x0 in x_starts:
                x1 = min(w, x0 + tile_size)
                y1 = min(h, y0 + tile_size)
                tile_bgr = bgr_img[y0:y1, x0:x1]
                tile_url = None
                if save_tiles and idx < 9:
                    tname = f"{prefix}_{idx}_{uuid.uuid4().hex[:8]}.jpg"
                    cv2.imwrite(str(self.processed_dir / tname), tile_bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])
                    tile_url = f"/uploads/processed/{tname}"
                tiles.append({
                    "tile_index": idx,
                    "x": int(x0),
                    "y": int(y0),
                    "width": int(x1 - x0),
                    "height": int(y1 - y0),
                    "tile_url": tile_url,
                })
                idx += 1
        return tiles

    @staticmethod
    def compute_dhash(bgr_img: np.ndarray) -> str:
        """Computes 64-bit perceptual difference hash (dHash) as 16-char hex string."""
        gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY) if len(bgr_img.shape) == 3 else bgr_img
        resized = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
        diff = resized[:, 1:] > resized[:, :-1]
        val = 0
        for bit in diff.flatten():
            val = (val << 1) | int(bool(bit))
        return f"{val:016x}"

    @staticmethod
    def hamming_distance_hex(h1: str, h2: str) -> int:
        return bin(int(h1, 16) ^ int(h2, 16)).count("1")

    @classmethod
    def check_duplicate_against_directory(
        cls,
        bgr_img: np.ndarray,
        search_dirs: List[Path],
        raw_bytes: Optional[bytes] = None,
        exclude_names: Optional[set] = None,
        dhash_threshold: int = 4,
    ) -> Dict[str, Any]:
        """Checks SHA-256 exact match and perceptual dHash similarity against stored uploads."""
        sha256_hex = hashlib.sha256(raw_bytes).hexdigest() if raw_bytes is not None else None
        target_dhash = cls.compute_dhash(bgr_img)
        exclude = exclude_names or set()

        best_match = None
        best_dist = 64
        exact_match = False

        for d in search_dirs:
            if not d.exists():
                continue
            for p in d.iterdir():
                if not p.is_file() or p.name in exclude:
                    continue
                if p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
                    continue
                try:
                    if sha256_hex and hashlib.sha256(p.read_bytes()).hexdigest() == sha256_hex:
                        return {
                            "is_duplicate": True,
                            "match_type": "Exact Binary Duplicate (SHA-256)",
                            "matched_file": p.name,
                            "hamming_distance": 0,
                            "sha256": sha256_hex,
                            "dhash": target_dhash,
                        }
                    other = cv2.imread(str(p))
                    if other is not None:
                        ohash = cls.compute_dhash(other)
                        dist = cls.hamming_distance_hex(target_dhash, ohash)
                        if dist <= dhash_threshold and dist < best_dist:
                            best_dist = dist
                            best_match = p.name
                except Exception:
                    continue

        if best_match is not None:
            return {
                "is_duplicate": True,
                "match_type": "Near-Duplicate Visual Capture (Perceptual dHash)",
                "matched_file": best_match,
                "hamming_distance": best_dist,
                "sha256": sha256_hex,
                "dhash": target_dhash,
            }

        return {
            "is_duplicate": False,
            "match_type": None,
            "matched_file": None,
            "hamming_distance": None,
            "sha256": sha256_hex,
            "dhash": target_dhash,
        }

    def enhance_contrast(self, bgr_img: np.ndarray) -> np.ndarray:
        """
        Enhance surface contrast by applying CLAHE on the luminance (L) channel in LAB color space.
        Preserves natural color balance while amplifying crack edge visibility against concrete/asphalt.
        """
        lab = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        enhanced_l = self.clahe.apply(l_channel)
        merged_lab = cv2.merge([enhanced_l, a_channel, b_channel])
        enhanced_bgr = cv2.cvtColor(merged_lab, cv2.COLOR_LAB2BGR)
        return enhanced_bgr

    def denoise_edge_preserving(self, bgr_img: np.ndarray) -> np.ndarray:
        """
        Apply bilateral filter to reduce high-frequency sensor noise while preserving sharp crack edges.
        """
        return cv2.bilateralFilter(bgr_img, d=5, sigmaColor=35, sigmaSpace=35)

    def sharpen_edges(self, bgr_img: np.ndarray) -> np.ndarray:
        """
        Light unsharp masking to enhance hairline crack boundaries.
        """
        gaussian = cv2.GaussianBlur(bgr_img, (0, 0), 2.0)
        sharpened = cv2.addWeighted(bgr_img, 1.3, gaussian, -0.3, 0)
        return sharpened

    def preprocess_full_pipeline(
        self,
        bgr_img: np.ndarray,
        save_visual: bool = False,
        file_prefix: str = "proc",
        rotate_deg: float = 0.0,
        crop_box: Optional[Dict[str, float]] = None,
        shadow_reduction: bool = False,
        perspective_correct: bool = False,
        perspective_points: Optional[List[List[float]]] = None,
        denoise: bool = True,
        clahe: bool = True,
        sharpen: bool = True,
    ) -> Dict[str, Any]:
        """
        Full non-destructive configurable image enhancement pipeline.
        Original input array is never modified in place.
        Returns enhanced image array, operations applied, and saved path if requested.
        """
        work = bgr_img.copy()
        ops: List[str] = []

        if crop_box is not None:
            work = self.crop_roi(
                work,
                crop_box.get("x", 0.0),
                crop_box.get("y", 0.0),
                crop_box.get("width", 1.0),
                crop_box.get("height", 1.0),
                normalized=True,
            )
            ops.append("ROI Crop")

        if abs(rotate_deg % 360.0) > 1e-3:
            work = self.rotate_image(work, rotate_deg)
            ops.append(f"Rotate ({round(rotate_deg % 360.0, 1)}°)")

        if perspective_correct or perspective_points is not None:
            work = self.correct_perspective(work, perspective_points)
            ops.append("Perspective Homography Rectification")

        if shadow_reduction:
            work = self.reduce_shadows(work)
            ops.append("LAB Morphological Shadow Reduction")

        if denoise:
            work = self.denoise_edge_preserving(work)
            ops.append("Bilateral Edge-Preserving Denoising")

        if clahe:
            work = self.enhance_contrast(work)
            ops.append("CLAHE Luminance Contrast Enhancement")

        if sharpen:
            work = self.sharpen_edges(work)
            ops.append("High-Frequency Unsharp Masking")

        processed_url = None
        processed_path = None

        if save_visual:
            out_filename = f"{file_prefix}_{uuid.uuid4().hex[:12]}.jpg"
            out_path = self.processed_dir / out_filename
            cv2.imwrite(str(out_path), work, [cv2.IMWRITE_JPEG_QUALITY, 92])
            processed_url = f"/uploads/processed/{out_filename}"
            processed_path = str(out_path)

        return {
            "enhanced_bgr": work,
            "processed_url": processed_url,
            "processed_path": processed_path,
            "original_shape": bgr_img.shape,
            "enhanced_shape": work.shape,
            "operations_applied": ops,
        }

    @staticmethod
    def prepare_classifier_tensor(rgb_img: np.ndarray, target_size: Tuple[int, int] = (128, 128)) -> np.ndarray:
        resized = cv2.resize(rgb_img, target_size, interpolation=cv2.INTER_AREA)
        tensor = resized.astype(np.float32) / 255.0
        tensor = np.transpose(tensor, (2, 0, 1))
        tensor = np.expand_dims(tensor, axis=0)
        return tensor

    @staticmethod
    def prepare_unet_tensor(rgb_img: np.ndarray, target_size: Tuple[int, int] = (256, 256)) -> np.ndarray:
        resized = cv2.resize(rgb_img, target_size, interpolation=cv2.INTER_LINEAR)
        tensor = resized.astype(np.float32) / 255.0
        tensor = np.transpose(tensor, (2, 0, 1))
        tensor = np.expand_dims(tensor, axis=0)
        return tensor

    @staticmethod
    def clean_segmentation_mask(mask: np.ndarray, threshold_t: int = 128) -> np.ndarray:
        if len(mask.shape) == 3:
            mask = cv2.cvtColor(mask, cv2.COLOR_BGR2GRAY)
        return (mask >= threshold_t).astype(np.uint8) * 255
