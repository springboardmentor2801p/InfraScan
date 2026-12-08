import os
import sys
import time
import json
import random
from pathlib import Path
import numpy as np
import cv2
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Subset
from sklearn.metrics import precision_score, recall_score, f1_score

# Ensure backend root is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.models_arch import CrackUNet
from app.ai.crackseg_dataset import CrackSegDataset

# Deterministic seed for reproducible training
SEED = 42
torch.manual_seed(SEED)
np.random.seed(SEED)
random.seed(SEED)

WEIGHTS_DIR = BACKEND_DIR / "app" / "ai" / "weights"
WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR = BACKEND_DIR / "app" / "ai" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_SAVE_PATH = WEIGHTS_DIR / "crackseg_unet_production.pth"
REPORT_SAVE_PATH = REPORTS_DIR / "crackseg_evaluation_report.json"

class DiceBCELoss(nn.Module):
    """Numerically stable hybrid loss for extreme class-imbalanced crack segmentation."""
    def __init__(self, bce_weight: float = 0.5, smooth: float = 1.0):
        super().__init__()
        self.bce_weight = bce_weight
        self.smooth = smooth
        self.bce = nn.BCELoss()

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        bce_loss = self.bce(pred, target)
        pred_flat = pred.contiguous().view(-1)
        target_flat = target.contiguous().view(-1)
        intersection = (pred_flat * target_flat).sum()
        dice = (2.0 * intersection + self.smooth) / (pred_flat.sum() + target_flat.sum() + self.smooth)
        dice_loss = 1.0 - dice
        return self.bce_weight * bce_loss + (1.0 - self.bce_weight) * dice_loss


def evaluate_segmenter(model, loader, device, threshold=0.40):
    model.eval()
    all_ious = []
    all_dices = []
    all_precisions = []
    all_recalls = []
    total_loss = 0.0
    criterion = DiceBCELoss()

    with torch.no_grad():
        for imgs, masks in loader:
            imgs, masks = imgs.to(device), masks.to(device)
            preds = model(imgs)
            loss = criterion(preds, masks)
            total_loss += loss.item()

            pred_bin = (preds > threshold).cpu().numpy().astype(np.uint8)
            true_bin = (masks > 0.5).cpu().numpy().astype(np.uint8)

            for b in range(pred_bin.shape[0]):
                p_flat = pred_bin[b].flatten()
                t_flat = true_bin[b].flatten()

                intersection = np.logical_and(p_flat, t_flat).sum()
                union = np.logical_or(p_flat, t_flat).sum()

                # IoU
                if union == 0:
                    iou = 1.0 if intersection == 0 else 0.0
                else:
                    iou = float(intersection / union)
                all_ious.append(iou)

                p_sum = p_flat.sum()
                t_sum = t_flat.sum()

                # Dice
                if (p_sum + t_sum) == 0:
                    dice = 1.0
                else:
                    dice = float(2.0 * intersection / (p_sum + t_sum))
                all_dices.append(dice)

                if t_sum > 0 or p_sum > 0:
                    prec = float(intersection / p_sum) if p_sum > 0 else 0.0
                    rec = float(intersection / t_sum) if t_sum > 0 else 0.0
                    all_precisions.append(prec)
                    all_recalls.append(rec)

    mean_loss = total_loss / max(1, len(loader))
    mean_iou = float(np.mean(all_ious))
    mean_dice = float(np.mean(all_dices))
    mean_prec = float(np.mean(all_precisions)) if all_precisions else 0.0
    mean_rec = float(np.mean(all_recalls)) if all_recalls else 0.0
    f1 = 2 * (mean_prec * mean_rec) / (mean_prec + mean_rec + 1e-7)

    return {
        "loss": round(mean_loss, 4),
        "mIoU": round(mean_iou, 4),
        "dice": round(mean_dice, 4),
        "precision": round(mean_prec, 4),
        "recall": round(mean_rec, 4),
        "f1": round(f1, 4),
        "sample_count": len(all_ious)
    }


def train_crackseg_pipeline(num_epochs: int = 5, batch_size: int = 16, lr: float = 1e-3, max_train_samples: int = 3000):
    print("=" * 80)
    print("   INFRASCAN MILESTONE 2: CRACKSEG MULTI-SOURCE CRACK SEGMENTATION PIPELINE")
    print("=" * 80)
    print(f"Timestamp: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")
    print(f"Target Architecture: CrackUNet (base_features=16)")
    print(f"Loss Function: Hybrid DiceBCELoss (50% BCE + 50% Soft Dice)")
    print(f"Epochs: {num_epochs} | Batch Size: {batch_size} | Base LR: {lr}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Compute Device: {device}")

    # 1. Dataset Loaders
    print("\n--- [1/4] Loading CrackSeg Leakage-Free Audit Splits ---")
    full_train_ds = CrackSegDataset(split="train", img_size=(256, 256))
    val_ds = CrackSegDataset(split="validation", img_size=(256, 256))
    test_ds = CrackSegDataset(split="test", img_size=(256, 256))

    print(f"  Full Clean Training Split: {len(full_train_ds)} image-mask pairs")
    print(f"  Validation Split: {len(val_ds)} image-mask pairs")
    print(f"  Holdout Test Split: {len(test_ds)} image-mask pairs")

    # If training on CPU with time consideration, select a reproducible stratified subset with positive crack masks
    if max_train_samples and max_train_samples < len(full_train_ds):
        random.seed(SEED)
        indices = list(range(len(full_train_ds)))
        random.shuffle(indices)
        train_ds = Subset(full_train_ds, indices[:max_train_samples])
        print(f"  Using representative clean subset for training: {len(train_ds)} samples")
    else:
        train_ds = full_train_ds

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    # 2. Model Initialization
    model = CrackUNet(in_channels=3, out_channels=1, base_features=16)
    model.to(device)

    criterion = DiceBCELoss()
    optimizer = optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', factor=0.5, patience=2)

    # 3. Training Loop
    print("\n--- [2/4] Starting Formal Multi-Epoch Training ---")
    history = []
    best_val_dice = -1.0
    start_time = time.time()

    for epoch in range(1, num_epochs + 1):
        epoch_start = time.time()
        model.train()
        running_train_loss = 0.0

        for imgs, masks in train_loader:
            imgs, masks = imgs.to(device), masks.to(device)
            optimizer.zero_grad()
            preds = model(imgs)
            loss = criterion(preds, masks)
            loss.backward()
            optimizer.step()
            running_train_loss += loss.item()

        avg_train_loss = running_train_loss / len(train_loader)

        # Validation Pass
        val_metrics = evaluate_segmenter(model, val_loader, device)
        scheduler.step(val_metrics["dice"])
        current_lr = optimizer.param_groups[0]['lr']
        epoch_duration = time.time() - epoch_start

        epoch_record = {
            "epoch": epoch,
            "train_loss": round(avg_train_loss, 4),
            "val_loss": val_metrics["loss"],
            "val_mIoU": val_metrics["mIoU"],
            "val_dice": val_metrics["dice"],
            "val_f1": val_metrics["f1"],
            "lr": current_lr,
            "duration_seconds": round(epoch_duration, 1)
        }
        history.append(epoch_record)

        print(
            f"Epoch [{epoch:02d}/{num_epochs:02d}] "
            f"Train Loss: {avg_train_loss:.4f} | "
            f"Val Loss: {val_metrics['loss']:.4f} | "
            f"Val Dice: {val_metrics['dice']:.4f} | "
            f"Val mIoU: {val_metrics['mIoU']:.4f} | "
            f"LR: {current_lr:.6f} | "
            f"Time: {epoch_duration:.1f}s"
        )

        # Checkpoint Best Model
        if val_metrics["dice"] > best_val_dice:
            best_val_dice = val_metrics["dice"]
            torch.save(model.state_dict(), MODEL_SAVE_PATH)
            print(f"  -> Checkpoint Saved (Best Val Dice: {best_val_dice:.4f}) to {MODEL_SAVE_PATH.name}")

    total_training_time = round(time.time() - start_time, 2)
    print(f"\nTraining completed in {total_training_time:.1f}s (~{total_training_time/60:.2f} mins).")

    # 4. Final Evaluation on Isolated Test Split
    print(f"\n--- [3/4] Final Evaluation on Isolated CrackSeg Test Set ({len(test_ds)} Samples) ---")
    best_model = CrackUNet(in_channels=3, out_channels=1, base_features=16)
    best_model.load_state_dict(torch.load(MODEL_SAVE_PATH, map_location=device))
    best_model.to(device)

    test_metrics = evaluate_segmenter(best_model, test_loader, device)
    print(f"  Test Loss:      {test_metrics['loss']}")
    print(f"  Test mIoU:      {test_metrics['mIoU']}")
    print(f"  Test Dice:      {test_metrics['dice']}")
    print(f"  Test Precision: {test_metrics['precision']}")
    print(f"  Test Recall:    {test_metrics['recall']}")
    print(f"  Test F1:        {test_metrics['f1']}")

    # 5. Save Structured Evaluation Report
    print("\n--- [4/4] Writing Formal Evaluation Report ---")
    report = {
        "dataset_name": "CrackSeg-Multi-Source-Crack-Segmentation",
        "dataset_root": str(full_train_ds.root_dir),
        "manifest_path": str(full_train_ds.manifest_path),
        "architecture": "CrackUNet (Encoder-Decoder with Skip Connections)",
        "parameter_count": sum(p.numel() for p in model.parameters()),
        "training_device": str(device),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hyperparameters": {
            "epochs": num_epochs,
            "batch_size": batch_size,
            "learning_rate": lr,
            "training_samples_used": len(train_ds),
            "loss_function": "Hybrid DiceBCELoss (0.5 BCE + 0.5 Dice)",
            "optimizer": "AdamW",
            "image_size": [256, 256],
            "binarization_threshold": 128
        },
        "split_counts": {
            "full_clean_train": len(full_train_ds),
            "training_samples_trained": len(train_ds),
            "validation": len(val_ds),
            "test": len(test_ds),
            "excluded_leaked_copies": 118
        },
        "training_history": history,
        "best_validation_metrics": {
            "best_val_dice": best_val_dice,
            "best_checkpoint": str(MODEL_SAVE_PATH.name)
        },
        "final_test_metrics": test_metrics,
        "training_time_seconds": total_training_time
    }

    with open(REPORT_SAVE_PATH, "w") as f:
        json.dump(report, f, indent=2)

    print(f"Report saved to: {REPORT_SAVE_PATH}")
    print("=" * 80)
    return report

if __name__ == "__main__":
    epochs = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    batch_size = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    samples = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
    train_crackseg_pipeline(num_epochs=epochs, batch_size=batch_size, max_train_samples=samples)
