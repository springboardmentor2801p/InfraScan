"""
InfraScan Milestone 2 - Task 2: Image Preprocessing Pipeline
Handles EXIF orientation correction, color conversion, model-specific resizing/normalization,
and synchronized image-mask preprocessing while strictly preserving original files.
"""

from pathlib import Path
from typing import Tuple, Optional, Union, Dict, Any, List
import numpy as np
from PIL import Image, ImageOps

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def correct_orientation(pil_img: Image.Image) -> Image.Image:
    """
    Corrects image orientation based on EXIF metadata if present.
    """
    try:
        return ImageOps.exif_transpose(pil_img) or pil_img
    except Exception:
        return pil_img


def ensure_rgb(pil_img: Image.Image) -> Image.Image:
    """
    Ensures image has 3 color channels in RGB mode.
    Converts RGBA, grayscale, or palette images safely to RGB.
    """
    if pil_img.mode == "RGB":
        return pil_img
    if pil_img.mode in ("RGBA", "LA") or (pil_img.mode == "P" and "transparency" in pil_img.info):
        # Blend alpha channel against white background
        bg = Image.new("RGB", pil_img.size, (255, 255, 255))
        bg.paste(pil_img, mask=pil_img.split()[-1])
        return bg
    return pil_img.convert("RGB")


def preprocess_for_classification(
    pil_img: Image.Image,
    target_size: Tuple[int, int] = (224, 224)
) -> Image.Image:
    """
    Preprocesses an image for classification:
    Orientation fix -> RGB conversion -> Bilinear resize to target dimension.
    """
    img = correct_orientation(pil_img)
    img = ensure_rgb(img)
    return img.resize(target_size, Image.Resampling.BILINEAR)


def preprocess_for_unet(
    pil_img: Image.Image,
    target_size: Tuple[int, int] = (256, 256),
):
    """Return the ImageNet-normalized CHW float tensor used by the U-Net."""
    import torch

    img = correct_orientation(ensure_rgb(pil_img))
    img = img.resize(target_size, Image.Resampling.BILINEAR)
    array = np.asarray(img, dtype=np.float32) / 255.0
    array = (array - np.asarray(IMAGENET_MEAN, dtype=np.float32)) / np.asarray(IMAGENET_STD, dtype=np.float32)
    return torch.from_numpy(array.transpose(2, 0, 1).copy())


def preprocess_for_yolo(
    pil_img: Image.Image,
    target_size: Tuple[int, int] = (640, 640),
) -> Tuple[Image.Image, float, Tuple[int, int]]:
    """Letterbox RGB input for YOLO; Ultralytics applies its own [0,1] scaling."""
    return letterbox_image(pil_img, target_size=target_size)


def letterbox_image(
    pil_img: Image.Image,
    target_size: Tuple[int, int] = (640, 640),
    fill_color: Tuple[int, int, int] = (114, 114, 114)
) -> Tuple[Image.Image, float, Tuple[int, int]]:
    """
    Resizes image maintaining aspect ratio and pads to target_size (standard YOLO letterboxing).
    Returns: (padded_image, scale_ratio, (pad_left, pad_top))
    """
    img = correct_orientation(pil_img)
    img = ensure_rgb(img)
    
    src_w, src_h = img.size
    dst_w, dst_h = target_size
    
    scale = min(dst_w / src_w, dst_h / src_h)
    new_w = int(round(src_w * scale))
    new_h = int(round(src_h * scale))
    
    resized = img.resize((new_w, new_h), Image.Resampling.BILINEAR)
    
    canvas = Image.new("RGB", target_size, fill_color)
    pad_left = (dst_w - new_w) // 2
    pad_top = (dst_h - new_h) // 2
    canvas.paste(resized, (pad_left, pad_top))
    
    return canvas, scale, (pad_left, pad_top)


def preprocess_image_and_mask(
    pil_img: Image.Image,
    mask: Union[Image.Image, np.ndarray],
    target_size: Tuple[int, int] = (256, 256)
) -> Tuple[Image.Image, np.ndarray]:
    """
    Preprocesses an image and its corresponding segmentation mask synchronously.
    Preserves exact spatial alignment and ensures mask is strictly binary uint8 {0, 1}.
    """
    img = correct_orientation(pil_img)
    img = ensure_rgb(img)
    
    if isinstance(mask, np.ndarray):
        mask_pil = Image.fromarray(mask.astype(np.uint8))
    else:
        mask_pil = mask

    # Resize image with bilinear and mask with nearest neighbor to avoid interpolation artifacts
    img_resized = img.resize(target_size, Image.Resampling.BILINEAR)
    mask_resized = mask_pil.resize(target_size, Image.Resampling.NEAREST)
    
    mask_arr = np.array(mask_resized, dtype=np.uint8)
    # Threshold to binary {0, 1}
    mask_binary = (mask_arr > 0).astype(np.uint8)
    
    return img_resized, mask_binary


def run_batch_preprocessing(
    source_dir: Path,
    output_dir: Path,
    task: str = "classification",
    target_size: Tuple[int, int] = (224, 224),
    max_images: int = 100,
    overwrite: bool = False
) -> Dict[str, int]:
    """
    Runs batch preprocessing on a folder of images, saving to output_dir without modifying sources.
    Respects overwrite flag.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    image_exts = {".jpg", ".jpeg", ".png", ".bmp"}
    all_images = [p for p in source_dir.glob("*") if p.is_file() and p.suffix.lower() in image_exts]
    selected = all_images[:max_images]
    
    processed_count = 0
    skipped_count = 0
    error_count = 0
    
    for img_path in selected:
        out_path = output_dir / f"{img_path.stem}.jpg"
        if out_path.exists() and not overwrite:
            skipped_count += 1
            continue
            
        try:
            with Image.open(img_path) as img:
                if task == "classification":
                    processed = preprocess_for_classification(img, target_size=target_size)
                elif task == "detection":
                    processed, _, _ = letterbox_image(img, target_size=target_size)
                else:
                    processed = ensure_rgb(correct_orientation(img))
                    
                processed.save(out_path, format="JPEG", quality=92)
                processed_count += 1
        except Exception as err:
            error_count += 1

    print("\n" + "=" * 60)
    print(f"IMAGE PREPROCESSING SUMMARY (Task: {task})")
    print("=" * 60)
    print(f"Total images evaluated   : {len(selected)}")
    print(f"Successfully processed   : {processed_count}")
    print(f"Skipped (already exists) : {skipped_count}")
    print(f"Errors                   : {error_count}")
    print(f"Output directory         : {output_dir}")
    print("=" * 60)
    
    return {
        "total": len(selected),
        "processed": processed_count,
        "skipped": skipped_count,
        "errors": error_count
    }


def main():
    base_dir = Path(__file__).resolve().parent
    datasets_dir = base_dir.parent / "datasets"
    outputs_dir = base_dir / "outputs" / "processed"
    outputs_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. Pilot batch preprocessing on CrackForest images
    cf_img_dir = datasets_dir / "crackforest" / "CrackForest-dataset-master" / "image"
    if cf_img_dir.exists():
        run_batch_preprocessing(
            source_dir=cf_img_dir,
            output_dir=outputs_dir / "classification_sample",
            task="classification",
            target_size=(224, 224),
            max_images=50,
            overwrite=True
        )
        
        # 2. Pilot letterbox preprocessing for detection
        run_batch_preprocessing(
            source_dir=cf_img_dir,
            output_dir=outputs_dir / "detection_sample",
            task="detection",
            target_size=(640, 640),
            max_images=20,
            overwrite=True
        )


if __name__ == "__main__":
    main()
