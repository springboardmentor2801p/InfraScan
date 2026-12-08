from pathlib import Path
import random
import csv

import numpy as np
from PIL import Image

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader


# ---------------- CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "datasets" / "CRACK500"
MODEL_DIR = BASE_DIR / "backend" / "models"
OUTPUT_DIR = BASE_DIR / "backend" / "model_training"

IMAGE_SIZE = 256
BATCH_SIZE = 4
EPOCHS = 10
LEARNING_RATE = 0.001
BASE_CHANNELS = 16

DEVICE = torch.device("cpu")

random.seed(42)
np.random.seed(42)
torch.manual_seed(42)
torch.set_num_threads(4)


# ---------------- DATASET ----------------

class CrackDataset(Dataset):

    def __init__(self, folder, augment=False):
        self.folder = Path(folder)
        self.images = sorted(self.folder.glob("*.jpg"))
        self.augment = augment

        if not self.images:
            raise RuntimeError(
                f"No JPG images found in {self.folder}"
            )

        self.pairs = []

        for image_path in self.images:
            mask_path = image_path.with_suffix(".png")

            if not mask_path.exists():
                raise FileNotFoundError(
                    f"Missing mask: {mask_path}"
                )

            self.pairs.append((image_path, mask_path))

    def __len__(self):
        return len(self.pairs)

    def __getitem__(self, index):

        image_path, mask_path = self.pairs[index]

        image = Image.open(image_path).convert("RGB")
        mask = Image.open(mask_path).convert("L")

        image = image.resize(
            (IMAGE_SIZE, IMAGE_SIZE),
            Image.Resampling.BILINEAR
        )

        mask = mask.resize(
            (IMAGE_SIZE, IMAGE_SIZE),
            Image.Resampling.NEAREST
        )

        image = np.asarray(image, dtype=np.float32) / 255.0
        mask = (np.asarray(mask) > 0).astype(np.float32)

        image = torch.from_numpy(
            image.transpose(2, 0, 1).copy()
        )

        mask = torch.from_numpy(mask.copy()).unsqueeze(0)

        if self.augment:
            if random.random() > 0.5:
                image = torch.flip(image, dims=[2])
                mask = torch.flip(mask, dims=[2])

            if random.random() > 0.5:
                image = torch.flip(image, dims=[1])
                mask = torch.flip(mask, dims=[1])

        return image, mask


# ---------------- U-NET MODEL ----------------

class DoubleConv(nn.Module):

    def __init__(self, in_channels, out_channels):
        super().__init__()

        self.layers = nn.Sequential(
            nn.Conv2d(
                in_channels, out_channels,
                kernel_size=3, padding=1
            ),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),

            nn.Conv2d(
                out_channels, out_channels,
                kernel_size=3, padding=1
            ),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True)
        )

    def forward(self, x):
        return self.layers(x)


class UNet(nn.Module):

    def __init__(self, base=16):
        super().__init__()

        self.pool = nn.MaxPool2d(2)

        self.enc1 = DoubleConv(3, base)
        self.enc2 = DoubleConv(base, base * 2)
        self.enc3 = DoubleConv(base * 2, base * 4)
        self.enc4 = DoubleConv(base * 4, base * 8)

        self.bottleneck = DoubleConv(
            base * 8, base * 16
        )

        self.up4 = nn.ConvTranspose2d(
            base * 16, base * 8, 2, stride=2
        )
        self.dec4 = DoubleConv(base * 16, base * 8)

        self.up3 = nn.ConvTranspose2d(
            base * 8, base * 4, 2, stride=2
        )
        self.dec3 = DoubleConv(base * 8, base * 4)

        self.up2 = nn.ConvTranspose2d(
            base * 4, base * 2, 2, stride=2
        )
        self.dec2 = DoubleConv(base * 4, base * 2)

        self.up1 = nn.ConvTranspose2d(
            base * 2, base, 2, stride=2
        )
        self.dec1 = DoubleConv(base * 2, base)

        self.output = nn.Conv2d(base, 1, 1)

    def forward(self, x):

        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        e3 = self.enc3(self.pool(e2))
        e4 = self.enc4(self.pool(e3))

        b = self.bottleneck(self.pool(e4))

        d4 = self.up4(b)
        d4 = self.dec4(torch.cat([d4, e4], dim=1))

        d3 = self.up3(d4)
        d3 = self.dec3(torch.cat([d3, e3], dim=1))

        d2 = self.up2(d3)
        d2 = self.dec2(torch.cat([d2, e2], dim=1))

        d1 = self.up1(d2)
        d1 = self.dec1(torch.cat([d1, e1], dim=1))

        return self.output(d1)


# ---------------- LOSS AND METRICS ----------------

def segmentation_loss(logits, masks):

    targets = masks.float()

    positive_weight = torch.tensor(
        [5.0], device=DEVICE
    )

    bce = F.binary_cross_entropy_with_logits(
        logits,
        targets,
        pos_weight=positive_weight
    )

    probabilities = torch.sigmoid(logits)

    intersection = (probabilities * targets).sum(
        dim=(1, 2, 3)
    )

    denominator = (
        probabilities.sum(dim=(1, 2, 3))
        + targets.sum(dim=(1, 2, 3))
    )

    dice = (
        2.0 * intersection + 1.0
    ) / (denominator + 1.0)

    dice_loss = 1.0 - dice.mean()

    return bce + dice_loss


def calculate_metrics(logits, masks):

    predictions = torch.sigmoid(logits) >= 0.5
    targets = masks >= 0.5

    predictions = predictions.bool()
    targets = targets.bool()

    intersection = (predictions & targets).sum().item()
    union = (predictions | targets).sum().item()

    dice = (
        2 * intersection /
        (predictions.sum().item() + targets.sum().item() + 1e-8)
    )

    iou = intersection / (union + 1e-8)

    return dice, iou


# ---------------- TRAINING ----------------

def run_epoch(model, loader, optimizer=None):

    training = optimizer is not None
    model.train(training)

    total_loss = 0.0
    total_dice = 0.0
    total_iou = 0.0

    for images, masks in loader:

        images = images.to(DEVICE)
        masks = masks.to(DEVICE)

        if training:
            optimizer.zero_grad()

        with torch.set_grad_enabled(training):

            logits = model(images)
            loss = segmentation_loss(logits, masks)

            if training:
                loss.backward()
                optimizer.step()

        dice, iou = calculate_metrics(logits.detach(), masks)

        total_loss += loss.item()
        total_dice += dice
        total_iou += iou

    count = len(loader)

    return (
        total_loss / count,
        total_dice / count,
        total_iou / count
    )


def main():

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    train_folder = DATA_DIR / "traincrop" / "traincrop"
    val_folder = DATA_DIR / "valcrop" / "valcrop"

    train_dataset = CrackDataset(
        train_folder, augment=True
    )

    val_dataset = CrackDataset(
        val_folder, augment=False
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    model = UNet(BASE_CHANNELS).to(DEVICE)

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE
    )

    best_dice = -1.0

    best_path = MODEL_DIR / "unet_crack_segmentation.pth"
    last_path = MODEL_DIR / "unet_crack_segmentation_last.pth"

    history_path = OUTPUT_DIR / "unet_training_history.csv"

    history = []

    print("\n===== U-NET CRACK SEGMENTATION =====")
    print("Device:", DEVICE)
    print("Training images:", len(train_dataset))
    print("Validation images:", len(val_dataset))
    print("Image size:", IMAGE_SIZE)
    print("Batch size:", BATCH_SIZE)
    print("Epochs:", EPOCHS)

    for epoch in range(1, EPOCHS + 1):

        train_loss, train_dice, train_iou = run_epoch(
            model, train_loader, optimizer
        )

        val_loss, val_dice, val_iou = run_epoch(
            model, val_loader
        )

        print(
            f"\nEpoch {epoch}/{EPOCHS}"
            f"\nTrain Loss: {train_loss:.4f}"
            f" | Dice: {train_dice:.4f}"
            f" | IoU: {train_iou:.4f}"
            f"\nVal Loss: {val_loss:.4f}"
            f" | Dice: {val_dice:.4f}"
            f" | IoU: {val_iou:.4f}"
        )

        history.append({
            "epoch": epoch,
            "train_loss": train_loss,
            "train_dice": train_dice,
            "train_iou": train_iou,
            "val_loss": val_loss,
            "val_dice": val_dice,
            "val_iou": val_iou
        })

        torch.save({
            "epoch": epoch,
            "model_state_dict": model.state_dict(),
            "optimizer_state_dict": optimizer.state_dict(),
            "val_dice": val_dice,
            "image_size": IMAGE_SIZE,
            "base_channels": BASE_CHANNELS
        }, last_path)

        if val_dice > best_dice:

            best_dice = val_dice

            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "val_dice": val_dice,
                "image_size": IMAGE_SIZE,
                "base_channels": BASE_CHANNELS
            }, best_path)

            print("Best model checkpoint saved.")

        with open(history_path, "w", newline="") as file:
            writer = csv.DictWriter(
                file, fieldnames=history[0].keys()
            )
            writer.writeheader()
            writer.writerows(history)

    print("\n===== TRAINING COMPLETED =====")
    print("Best validation Dice:", round(best_dice, 4))
    print("Best model:", best_path)
    print("Last model:", last_path)
    print("Training history:", history_path)


if __name__ == "__main__":
    main()
