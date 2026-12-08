"""
InfraScan Milestone 2 - Task 5: Crack Segmentation and Mask Preparation
Prepares aligned image-mask pairs from CrackForest (CFD), verifies binary masks,
and trains a lightweight U-Net baseline to predict pixel-level crack boundaries.
Calculates IoU and Dice score metrics.
"""

from pathlib import Path
from typing import Dict, Any, Union, List, Tuple, Optional
import json
import random
import numpy as np
import scipy.io as sio
from PIL import Image, ImageOps
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from preprocessing import preprocess_for_unet

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATASETS_DIR = PROJECT_ROOT / "datasets"
CFD_DIR = DATASETS_DIR / "crackforest" / "CrackForest-dataset-master"
SAMPLE_DIR = BASE_DIR / "data" / "segmentation_sample"
MODELS_DIR = BASE_DIR / "models"
OUTPUTS_DIR = BASE_DIR / "outputs"
PREDICTIONS_DIR = OUTPUTS_DIR / "segmentation_samples"

MODELS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_WEIGHTS_PATH = MODELS_DIR / "crack_unet_colab_epoch9.pth"
REPORT_PATH = OUTPUTS_DIR / "segmentation_report.json"
SEGMENTATION_THRESHOLD = 0.35


# -------------------------------------------------------------
# 1. Dataset Preparation & Mask Extraction
# -------------------------------------------------------------

def extract_cfd_mask(mat_path: Path) -> np.ndarray:
    """
    Extracts binary crack mask from CrackForest .mat annotation.
    In CFD groundTruth, value 1 is background and values 2–4 are crack labels.
    This mapping was checked pixel-by-pixel against the corresponding .seg files:
    MAT 1/2/3/4 maps to .seg 0/1/2/3 respectively.
    Returns: binary uint8 array (0 for background, 1 for crack).
    """
    mat = sio.loadmat(str(mat_path))
    if "groundTruth" not in mat:
        raise ValueError(f"Missing groundTruth in {mat_path.name}.")
    gt = mat["groundTruth"]
    if gt.size != 1 or gt.dtype.names is None or "Segmentation" not in gt.dtype.names:
        raise ValueError(f"Unexpected groundTruth structure in {mat_path.name}.")
    segmentation = np.asarray(gt[0, 0]["Segmentation"])
    values = np.unique(segmentation)
    if segmentation.ndim != 2 or not np.isin(values, [1, 2, 3, 4]).all():
        raise ValueError(
            f"Unexpected CrackForest Segmentation values {values.tolist()} in {mat_path.name}; "
            "expected validated values 1 (background) and 2–4 (crack labels)."
        )
    return (segmentation > 1).astype(np.uint8)


def verify_cfd_seg_annotation(mat_path: Path, binary_mask: np.ndarray) -> None:
    """Cross-check a MAT-derived crack mask against the paired ASCII .seg file."""
    seg_path = mat_path.parent.parent / "seg" / f"{mat_path.stem}.seg"
    if not seg_path.is_file():
        raise FileNotFoundError(f"Missing paired CrackForest .seg annotation: {seg_path}")

    lines = seg_path.read_text(encoding="latin-1").splitlines()
    if "data" not in lines:
        raise ValueError(f"Missing data section in {seg_path.name}.")
    header = lines[:lines.index("data")]
    width = int(next(line.split()[1] for line in header if line.startswith("width ")))
    height = int(next(line.split()[1] for line in header if line.startswith("height ")))
    if binary_mask.shape != (height, width):
        raise ValueError(f"CrackForest .seg dimensions disagree for {mat_path.stem}.")

    seg_mask = np.zeros((height, width), dtype=np.uint8)
    for line_number, line in enumerate(lines[lines.index("data") + 1:], start=1):
        fields = line.split()
        if len(fields) != 4:
            raise ValueError(f"Malformed {seg_path.name} data row {line_number}.")
        class_id, y, x0, x1 = map(int, fields)
        if class_id not in (0, 1, 2, 3) or not (0 <= y < height and 0 <= x0 <= x1 < width):
            raise ValueError(f"Out-of-range {seg_path.name} data row {line_number}.")
        if class_id > 0:
            seg_mask[y, x0:x1 + 1] = 1
    if not np.array_equal(binary_mask, seg_mask):
        raise ValueError(f"MAT and .seg crack masks disagree for {mat_path.stem}.")


def prepare_segmentation_dataset(
    sample_size: int = 80,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    random_seed: int = 42
) -> Dict[str, List[Tuple[Path, Path]]]:
    """
    Finds matched image-mask pairs from CrackForest, saves binary PNG masks,
    and partitions into train, val, test splits.
    """
    if not CFD_DIR.exists():
        raise FileNotFoundError(f"CrackForest directory not found: {CFD_DIR}")

    img_src_dir = CFD_DIR / "image"
    gt_src_dir = CFD_DIR / "groundTruth"
    seg_src_dir = CFD_DIR / "seg"

    img_dst_dir = SAMPLE_DIR / "images"
    mask_dst_dir = SAMPLE_DIR / "masks"
    img_dst_dir.mkdir(parents=True, exist_ok=True)
    mask_dst_dir.mkdir(parents=True, exist_ok=True)

    # Find matched pairs
    matched_stems = []
    if not seg_src_dir.is_dir():
        raise FileNotFoundError(f"CrackForest .seg directory not found: {seg_src_dir}")

    for img_p in sorted(img_src_dir.glob("*.jpg")):
        mat_p = gt_src_dir / f"{img_p.stem}.mat"
        seg_p = seg_src_dir / f"{img_p.stem}.seg"
        if mat_p.exists() and seg_p.exists():
            matched_stems.append(img_p.stem)

    rng = random.Random(random_seed)
    rng.shuffle(matched_stems)
    selected_stems = matched_stems[:sample_size]

    pairs = []
    for stem in selected_stems:
        src_img = img_src_dir / f"{stem}.jpg"
        src_mat = gt_src_dir / f"{stem}.mat"

        dst_img = img_dst_dir / f"{stem}.jpg"
        dst_mask = mask_dst_dir / f"{stem}.png"

        # Refresh cached pairs from source so an old image or mask cannot
        # silently survive a changed sample selection.
        with Image.open(src_img) as img:
            img.convert("RGB").save(dst_img)

        # Convert .mat to binary mask PNG (0 or 255 for standard PNG visualization)
        bin_mask = extract_cfd_mask(src_mat)
        verify_cfd_seg_annotation(src_mat, bin_mask)
        with Image.open(src_img) as source_image:
            source_size = source_image.size
        if bin_mask.shape[::-1] != source_size:
            raise ValueError(f"Image/mask dimensions disagree for CrackForest sample {stem}.")
        Image.fromarray(bin_mask * 255).save(dst_mask)

        pairs.append((dst_img, dst_mask))

    n = len(pairs)
    n_train = int(n * train_ratio)
    n_val = int(n * val_ratio)

    splits = {
        "train": pairs[:n_train],
        "val": pairs[n_train:n_train + n_val],
        "test": pairs[n_train + n_val:]
    }

    print(f"Segmentation dataset ready: {len(splits['train'])} train, {len(splits['val'])} val, {len(splits['test'])} test.")
    return splits


# -------------------------------------------------------------
# 2. PyTorch Dataset Loader
# -------------------------------------------------------------

class CrackSegmentationDataset(Dataset):
    def __init__(self, pairs: List[Tuple[Path, Path]], img_size: Tuple[int, int] = (256, 256)):
        self.pairs = pairs
        self.img_size = img_size

    def __len__(self):
        return len(self.pairs)

    def __getitem__(self, idx):
        img_p, mask_p = self.pairs[idx]

        with Image.open(img_p) as img:
            img = img.convert("RGB")
            image_size = img.size
            img_tensor = preprocess_for_unet(img, self.img_size)

        with Image.open(mask_p) as mask_img:
            mask_img = mask_img.convert("L")
            if mask_img.size != image_size:
                raise ValueError(f"Image/mask dimensions disagree for sample {img_p.stem}.")
            mask_img = mask_img.resize(self.img_size, Image.Resampling.NEAREST)
            mask_arr = (np.array(mask_img, dtype=np.float32) > 127).astype(np.float32)
            mask_tensor = torch.from_numpy(mask_arr).unsqueeze(0)  # Shape: (1, H, W)

        return img_tensor, mask_tensor, img_p.stem


# -------------------------------------------------------------
# 3. Lightweight U-Net Architecture
# -------------------------------------------------------------

class ConvBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True)
        )

    def forward(self, x):
        return self.block(x)


class LightweightUNet(nn.Module):
    """
    Lightweight, efficient U-Net architecture designed for fast crack segmentation on CPU.
    """
    def __init__(self, in_channels: int = 3, out_channels: int = 1):
        super().__init__()
        # Encoder
        self.enc1 = ConvBlock(in_channels, 16)
        self.pool1 = nn.MaxPool2d(2)

        self.enc2 = ConvBlock(16, 32)
        self.pool2 = nn.MaxPool2d(2)

        self.enc3 = ConvBlock(32, 64)
        self.pool3 = nn.MaxPool2d(2)

        # Bottleneck
        self.bottleneck = ConvBlock(64, 128)

        # Decoder
        self.up3 = nn.ConvTranspose2d(128, 64, kernel_size=2, stride=2)
        self.dec3 = ConvBlock(128, 64)

        self.up2 = nn.ConvTranspose2d(64, 32, kernel_size=2, stride=2)
        self.dec2 = ConvBlock(64, 32)

        self.up1 = nn.ConvTranspose2d(32, 16, kernel_size=2, stride=2)
        self.dec1 = ConvBlock(32, 16)

        # Final 1x1 conv
        self.out_conv = nn.Conv2d(16, out_channels, kernel_size=1)

    def forward(self, x):
        e1 = self.enc1(x)
        p1 = self.pool1(e1)

        e2 = self.enc2(p1)
        p2 = self.pool2(e2)

        e3 = self.enc3(p2)
        p3 = self.pool3(e3)

        b = self.bottleneck(p3)

        d3 = self.up3(b)
        d3 = torch.cat([d3, e3], dim=1)
        d3 = self.dec3(d3)

        d2 = self.up2(d3)
        d2 = torch.cat([d2, e2], dim=1)
        d2 = self.dec2(d2)

        d1 = self.up1(d2)
        d1 = torch.cat([d1, e1], dim=1)
        d1 = self.dec1(d1)

        return self.out_conv(d1)


# -------------------------------------------------------------
# 4. Loss Function & Metrics
# -------------------------------------------------------------

class CombinedDiceBCELoss(nn.Module):
    def __init__(self, smooth: float = 1.0):
        super().__init__()
        self.smooth = smooth
        self.bce = nn.BCEWithLogitsLoss()

    def forward(self, logits, targets):
        bce_loss = self.bce(logits, targets)
        probs = torch.sigmoid(logits)
        intersection = (probs * targets).sum(dim=(-2, -1))
        union = probs.sum(dim=(-2, -1)) + targets.sum(dim=(-2, -1))
        dice = (2.0 * intersection + self.smooth) / (union + self.smooth)
        dice_loss = 1.0 - dice.mean()
        return bce_loss + dice_loss


def calculate_segmentation_metrics(
    preds_binary: np.ndarray,
    targets_binary: np.ndarray,
    eps: float = 1e-6
) -> Dict[str, float]:
    """
    Computes binary-mask metrics. Empty/empty is a perfect match (all scores 1);
    empty truth with non-empty prediction has zero overlap/precision/recall.
    """
    preds = np.asarray(preds_binary) > 0
    targets = np.asarray(targets_binary) > 0
    if preds.shape != targets.shape:
        raise ValueError("Prediction and target masks must have identical dimensions.")
    if preds.size == 0:
        raise ValueError("Segmentation masks must not be empty arrays.")
    tp = int(np.logical_and(preds, targets).sum())
    fp = int(np.logical_and(preds, ~targets).sum())
    fn = int(np.logical_and(~preds, targets).sum())
    tn = int(np.logical_and(~preds, ~targets).sum())
    union = tp + fp + fn
    denom = 2 * tp + fp + fn
    iou = tp / union if union else 1.0
    dice = (2 * tp / denom) if denom else 1.0
    precision = tp / (tp + fp) if tp + fp else (1.0 if tp + fn == 0 else 0.0)
    recall = tp / (tp + fn) if tp + fn else (1.0 if tp + fp == 0 else 0.0)
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
    pixel_acc = (tp + tn) / preds.size

    return {
        "iou": round(float(iou), 4),
        "dice": round(float(dice), 4),
        "pixel_accuracy": round(float(pixel_acc), 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "confusion_matrix": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    }


# -------------------------------------------------------------
# 5. Training Pipeline
# -------------------------------------------------------------

def train_segmentation_model(
    epochs: int = 2,
    batch_size: int = 4,
    lr: float = 0.001
) -> Dict[str, Any]:
    """
    Trains the lightweight U-Net crack segmentation model on CPU for 1-2 epochs.
    """
    device = torch.device("cpu")
    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)
    print(f"\nTraining crack segmentation U-Net on: {device}")

    splits = prepare_segmentation_dataset(sample_size=80, train_ratio=0.70, val_ratio=0.15, random_seed=42)

    train_ds = CrackSegmentationDataset(splits["train"], img_size=(256, 256))
    val_ds = CrackSegmentationDataset(splits["val"], img_size=(256, 256))
    test_ds = CrackSegmentationDataset(splits["test"], img_size=(256, 256))

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)
    test_loader = DataLoader(test_ds, batch_size=1, shuffle=False)

    model = LightweightUNet(in_channels=3, out_channels=1).to(device)
    criterion = CombinedDiceBCELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    training_history = []
    best_val_iou = -1.0
    best_epoch = 0
    best_state = None

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0

        for images, masks, _ in train_loader:
            images, masks = images.to(device), masks.to(device)
            optimizer.zero_grad()
            logits = model(images)
            loss = criterion(logits, masks)
            loss.backward()
            optimizer.step()
            running_loss += loss.item()

        epoch_loss = running_loss / max(len(train_loader), 1)

        # Validation
        model.eval()
        val_loss = 0.0
        val_ious = []
        val_dices = []

        with torch.no_grad():
            for images, masks, _ in val_loader:
                images, masks = images.to(device), masks.to(device)
                logits = model(images)
                loss = criterion(logits, masks)
                val_loss += loss.item()

                probs = torch.sigmoid(logits).cpu().numpy()
                targets = masks.cpu().numpy()
                for b in range(probs.shape[0]):
                    p_bin = (probs[b, 0] > SEGMENTATION_THRESHOLD).astype(np.uint8)
                    t_bin = (targets[b, 0] > 0.5).astype(np.uint8)
                    m = calculate_segmentation_metrics(p_bin, t_bin)
                    val_ious.append(m["iou"])
                    val_dices.append(m["dice"])

        val_epoch_loss = val_loss / max(len(val_loader), 1)
        mean_val_iou = float(np.mean(val_ious)) if val_ious else 0.0
        mean_val_dice = float(np.mean(val_dices)) if val_dices else 0.0
        if val_ious and mean_val_iou > best_val_iou:
            best_val_iou = mean_val_iou
            best_epoch = epoch
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}

        print(
            f"Epoch {epoch}/{epochs} | "
            f"Train Loss: {epoch_loss:.4f} | "
            f"Val Loss: {val_epoch_loss:.4f}, Val IoU: {mean_val_iou:.4f}, Val Dice: {mean_val_dice:.4f}"
        )
        training_history.append({
            "epoch": epoch,
            "train_loss": round(epoch_loss, 4),
            "val_loss": round(val_epoch_loss, 4),
            "val_iou": round(mean_val_iou, 4),
            "val_dice": round(mean_val_dice, 4)
        })

    if best_state is None:
        raise RuntimeError("Segmentation validation produced no samples; refusing to save unvalidated weights.")
    model.load_state_dict(best_state)
    # Save the checkpoint selected by validation IoU.
    torch.save(model.state_dict(), MODEL_WEIGHTS_PATH)
    print(f"Segmentation model weights saved to: {MODEL_WEIGHTS_PATH}")

    # Evaluate on test split and save sample predictions
    print("\nEvaluating segmentation model on unseen test split...")
    model.eval()
    test_ious = []
    test_dices = []
    test_accs = []
    sample_preds = []

    with torch.no_grad():
        for idx, (images, masks, stems) in enumerate(test_loader, start=1):
            images = images.to(device)
            logits = model(images)
            probs = torch.sigmoid(logits).cpu().numpy()[0, 0]
            targets = masks.numpy()[0, 0]

            pred_bin = (probs > SEGMENTATION_THRESHOLD).astype(np.uint8)
            target_bin = (targets > 0.5).astype(np.uint8)

            m = calculate_segmentation_metrics(pred_bin, target_bin)
            test_ious.append(m["iou"])
            test_dices.append(m["dice"])
            test_accs.append(m["pixel_accuracy"])

            # Save sample visualization for the first 3 test samples
            if idx <= 3:
                sample_name = f"segmentation_sample_{idx}.png"
                sample_out = PREDICTIONS_DIR / sample_name
                # Save predicted mask as high-contrast visualization
                mask_preview = Image.fromarray(pred_bin * 255)
                mask_preview.save(sample_out)
                sample_preds.append(sample_name)

    mean_iou = float(np.mean(test_ious)) if test_ious else 0.0
    mean_dice = float(np.mean(test_dices)) if test_dices else 0.0
    mean_acc = float(np.mean(test_accs)) if test_accs else 0.0

    report = {
        "model_name": "Lightweight U-Net (PyTorch)",
        "dataset": "CrackForest (CFD) Subset",
        "sample_size": {
            "total": len(splits["train"]) + len(splits["val"]) + len(splits["test"]),
            "train": len(splits["train"]),
            "val": len(splits["val"]),
            "test": len(splits["test"])
        },
        "epochs": epochs,
        "batch_size": batch_size,
        "learning_rate": lr,
        "random_seed": 42,
        "checkpoint_selection": "highest validation mean IoU",
        "checkpoint_epoch": best_epoch,
        "prediction_threshold": SEGMENTATION_THRESHOLD,
        "metric_aggregation": "macro average over test images",
        "test_image_ids": [img_p.stem for img_p, _ in splits["test"]],
        "metrics": {
            "mean_iou": round(mean_iou, 4),
            "dice_score": round(mean_dice, 4),
            "pixel_accuracy": round(mean_acc, 4)
        },
        "training_history": training_history,
        "sample_predictions": sample_preds
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=" * 60)
    print("CRACK SEGMENTATION EVALUATION METRICS")
    print("=" * 60)
    print(f"Mean IoU       : {mean_iou:.4f}")
    print(f"Dice Score     : {mean_dice:.4f}")
    print(f"Pixel Accuracy : {mean_acc * 100:.2f}%")
    print(f"Sample prediction masks saved to: {PREDICTIONS_DIR}")
    print(f"Report saved to: {REPORT_PATH}")
    print("=" * 60)

    return report


# -------------------------------------------------------------
# 6. Inference API
# -------------------------------------------------------------

_CACHED_UNET: Optional[LightweightUNet] = None


class SegmentationModelUnavailable(RuntimeError):
    """Raised when the configured segmentation checkpoint cannot be used."""


def load_segmentation_model() -> LightweightUNet:
    """Loads and caches the verified CPU U-Net checkpoint in memory."""
    global _CACHED_UNET
    if _CACHED_UNET is not None:
        return _CACHED_UNET

    if not MODEL_WEIGHTS_PATH.exists():
        raise SegmentationModelUnavailable(
            f"Segmentation weights are unavailable: {MODEL_WEIGHTS_PATH.name} was not found."
        )

    try:
        model = LightweightUNet(in_channels=3, out_channels=1)
        state_dict = torch.load(MODEL_WEIGHTS_PATH, map_location="cpu", weights_only=True)
        if not isinstance(state_dict, dict):
            raise TypeError("Checkpoint does not contain a state dictionary.")
        model.load_state_dict(state_dict, strict=True)
        model.eval()
        _CACHED_UNET = model
        return _CACHED_UNET
    except Exception as e:
        raise SegmentationModelUnavailable(
            f"Segmentation checkpoint {MODEL_WEIGHTS_PATH.name} is incompatible or unreadable: {e}"
        ) from e


def segment_crack(
    image_input: Union[str, Path, Image.Image],
    threshold: float = SEGMENTATION_THRESHOLD,
    target_size: Tuple[int, int] = (256, 256)
) -> Dict[str, Any]:
    """
    Inference endpoint for crack segmentation.
    Returns binary mask array, crack coverage ratio, and PIL mask preview.
    """
    if not 0.0 < threshold < 1.0:
        raise ValueError("Segmentation threshold must be between 0 and 1.")
    model = load_segmentation_model()

    if isinstance(image_input, (str, Path)):
        with Image.open(image_input) as img:
            pil_img = img.copy()
    elif isinstance(image_input, Image.Image):
        pil_img = image_input.copy()
    else:
        raise ValueError(f"Unsupported image input type: {type(image_input)}")

    pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")
    orig_w, orig_h = pil_img.size
    tensor = preprocess_for_unet(pil_img, target_size).unsqueeze(0)

    with torch.inference_mode():
        logits = model(tensor)
        probs = torch.sigmoid(logits)[0, 0].cpu().numpy()

    # Threshold to binary
    mask_binary = (probs > threshold).astype(np.uint8)
    # Scale back to original image size for accurate overlay
    mask_pil = Image.fromarray(mask_binary * 255).resize((orig_w, orig_h), Image.Resampling.NEAREST)
    full_mask_arr = (np.array(mask_pil) > 127).astype(np.uint8)

    crack_pixels = int(full_mask_arr.sum())
    total_pixels = full_mask_arr.size
    crack_coverage = (crack_pixels / max(total_pixels, 1)) * 100.0

    return {
        "mask_array": full_mask_arr,
        "mask_image": mask_pil,
        "crack_pixel_count": crack_pixels,
        "crack_coverage_percent": round(crack_coverage, 2),
        "target_size": (orig_w, orig_h),
        "status": "available",
        "threshold": float(threshold),
        "model": "LightweightUNet",
    }


def main():
    train_segmentation_model(epochs=2, batch_size=4, lr=0.001)


if __name__ == "__main__":
    main()
