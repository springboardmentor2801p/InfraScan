import shutil
from pathlib import Path
import cv2
import numpy as np
from scipy.io import loadmat

DATASETS_ROOT = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan\infrascan_backend\datasets")
CFD_DIR = DATASETS_ROOT / "CrackForest-dataset-master"
CRACK500_DIR = DATASETS_ROOT / "CRACK500 with noisy annotation masks"

OUT_DIR = DATASETS_ROOT / "close_up_cracks"
OUT_IMAGES = OUT_DIR / "images"
OUT_MASKS = OUT_DIR / "masks"

if OUT_DIR.exists():
    shutil.rmtree(OUT_DIR)
OUT_IMAGES.mkdir(parents=True, exist_ok=True)
OUT_MASKS.mkdir(parents=True, exist_ok=True)


def find_2d_mask_in_mat(obj) -> np.ndarray | None:
    """Recursively searches any loaded MATLAB struct/cell/dict for a 2D segmentation array."""
    if isinstance(obj, np.ndarray):
        if obj.dtype == object:
            for item in obj.flat:
                res = find_2d_mask_in_mat(item)
                if res is not None:
                    return res
        elif obj.ndim == 2 and obj.shape[0] > 50 and obj.shape[1] > 50:
            return obj
        elif obj.dtype.names:
            for name in ("Segmentation", "Boundaries", "seg", "mask", "gt"):
                if name in obj.dtype.names:
                    res = find_2d_mask_in_mat(obj[name])
                    if res is not None:
                        return res
            for name in obj.dtype.names:
                res = find_2d_mask_in_mat(obj[name])
                if res is not None:
                    return res
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if not str(k).startswith("__"):
                res = find_2d_mask_in_mat(v)
                if res is not None:
                    return res
    return None


def extract_cfd_mask(mat_path: Path) -> np.ndarray | None:
    mat = loadmat(str(mat_path))
    seg_map = find_2d_mask_in_mat(mat)
    if seg_map is None:
        return None

    unique_vals, counts = np.unique(seg_map, return_counts=True)
    if len(unique_vals) < 2:
        return None

    # Background is the dominant pixel class; crack pixels are the minority class
    bg_val = unique_vals[np.argmax(counts)]
    return np.where(seg_map != bg_val, 255, 0).astype(np.uint8)


def prepare_crackforest():
    print("[1/2] Scanning CrackForest-dataset-master...")
    if not CFD_DIR.exists():
        print(f"  [ERROR] Directory missing: {CFD_DIR}")
        return 0

    all_images = [
        f for f in CFD_DIR.rglob("*")
        if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg", ".png"}
    ]
    all_mats = {f.stem: f for f in CFD_DIR.rglob("*.mat")}

    print(f"  [INFO] Found {len(all_images)} images and {len(all_mats)} .mat files inside CrackForest.")

    paired = 0
    for img_path in sorted(all_images):
        mat_path = all_mats.get(img_path.stem)
        if not mat_path:
            continue

        binary_mask = extract_cfd_mask(mat_path)
        if binary_mask is None or np.count_nonzero(binary_mask) == 0:
            continue

        out_stem = f"cfd_{img_path.stem}"
        shutil.copy2(img_path, OUT_IMAGES / f"{out_stem}{img_path.suffix.lower()}")
        cv2.imwrite(str(OUT_MASKS / f"{out_stem}.png"), binary_mask)
        paired += 1

    print(f"  [OK] Paired {paired} non-empty CrackForest image-mask samples.")
    return paired


def prepare_crack500():
    print("[2/2] Scanning CRACK500 with noisy annotation masks...")
    if not CRACK500_DIR.exists():
        return 0

    preferred_mask_dir = CRACK500_DIR / "noisy mask" / "train_crop_mask_100pct"
    mask_files = list(preferred_mask_dir.glob("*.png")) if preferred_mask_dir.exists() else list(CRACK500_DIR.rglob("*.png"))

    raw_images = {
        f.stem: f for f in DATASETS_ROOT.rglob("*")
        if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg"} and "close_up_cracks" not in str(f)
    }

    paired = 0
    for mask_path in mask_files:
        if mask_path.stem not in raw_images:
            continue

        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        if mask is None:
            continue

        _, binary_mask = cv2.threshold(mask, 127, 255, cv2.THRESH_BINARY)
        if np.count_nonzero(binary_mask) == 0:
            continue

        img_path = raw_images[mask_path.stem]
        out_stem = f"crack500_{mask_path.stem}"
        shutil.copy2(img_path, OUT_IMAGES / f"{out_stem}{img_path.suffix.lower()}")
        cv2.imwrite(str(OUT_MASKS / f"{out_stem}.png"), binary_mask)
        paired += 1

    print(f"  [OK] Paired {paired} CRACK500 image-mask samples.")
    return paired


if __name__ == "__main__":
    total = prepare_crackforest() + prepare_crack500()
    print(f"\n[DONE] Total verified non-empty image-mask pairs: {total}")