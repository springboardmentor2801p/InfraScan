import os
from pathlib import Path

import numpy as np
from PIL import Image

import torch

from model_training.unet_crack_segmentation import UNet


BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = BASE_DIR / "backend" / "models" / "unet_crack_segmentation.pth"

IMAGE_SIZE = 256
BASE_CHANNELS = 16
DEVICE = torch.device("cpu")

_model = None


def load_unet_model():
    global _model

    if _model is not None:
        return _model

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"U-Net checkpoint not found: {MODEL_PATH}"
        )

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=DEVICE
    )

    base_channels = checkpoint.get(
        "base_channels",
        BASE_CHANNELS
    )

    model = UNet(base_channels).to(DEVICE)

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.eval()

    _model = model

    return _model


def segment_cracks(image_path):
    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    original = Image.open(image_path).convert("RGB")

    original_width, original_height = original.size

    resized = original.resize(
        (IMAGE_SIZE, IMAGE_SIZE),
        Image.Resampling.BILINEAR
    )

    image_array = (
        np.asarray(resized, dtype=np.float32) / 255.0
    )

    image_tensor = torch.from_numpy(
        image_array.transpose(2, 0, 1).copy()
    ).unsqueeze(0).to(DEVICE)

    model = load_unet_model()

    with torch.no_grad():
        logits = model(image_tensor)
        probabilities = torch.sigmoid(logits)
        prediction = (probabilities >= 0.5).float()

    mask_array = (
        prediction.squeeze().cpu().numpy() * 255
    ).astype(np.uint8)

    probability_array = (
        probabilities.squeeze().cpu().numpy() * 255
    ).astype(np.uint8)

    mask = Image.fromarray(mask_array, mode="L")

    probability_map = Image.fromarray(
        probability_array,
        mode="L"
    )

    mask = mask.resize(
        (original_width, original_height),
        Image.Resampling.NEAREST
    )

    probability_map = probability_map.resize(
        (original_width, original_height),
        Image.Resampling.BILINEAR
    )

    output_dir = BASE_DIR / "backend" / "processed_images"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_name = f"{image_path.stem}_unet_mask.png"
    output_path = output_dir / output_name

    mask.save(output_path)

    crack_pixels = int(
        np.count_nonzero(np.asarray(mask) > 0)
    )

    total_pixels = original_width * original_height

    crack_percentage = (
        crack_pixels / total_pixels
    ) * 100 if total_pixels else 0

    return {
        "status": "Success",
        "mask_image": output_name,
        "crack_pixels": crack_pixels,
        "total_pixels": total_pixels,
        "crack_percentage": round(crack_percentage, 2),
        "threshold": 0.5,
        "model": "U-Net",
        "error": None
    }
