"""
InfraScan Advanced Segmentation Trainer
- Architecture: 4-Stage Attention U-Net (suppresses background clutter)
- Loss: Combined BCE + Focal Tversky + Differentiable Soft-clDice (preserves hairline continuity)
- Data: Close-up crack masks (CrackForest/Crack500) + 25% Hard-Negative background samples
"""

import os
import random
from pathlib import Path
import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader

IMAGES_DIR = Path("datasets/close_up_cracks/images")
MASKS_DIR = Path("datasets/close_up_cracks/masks")
SDNET_DIR = Path("datasets/SDNET2018")
MODEL_OUT_PATH = Path("unet_crack_segmentation.pt")


# -----------------------------------------------------------------------------
# 1. ATTENTION U-NET ARCHITECTURE
# -----------------------------------------------------------------------------
class ConvBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.conv(x)


class AttentionGate(nn.Module):
    def __init__(self, F_g: int, F_l: int, F_int: int):
        super().__init__()
        self.W_g = nn.Sequential(
            nn.Conv2d(F_g, F_int, kernel_size=1, stride=1, padding=0, bias=True),
            nn.BatchNorm2d(F_int),
        )
        self.W_x = nn.Sequential(
            nn.Conv2d(F_l, F_int, kernel_size=1, stride=1, padding=0, bias=True),
            nn.BatchNorm2d(F_int),
        )
        self.psi = nn.Sequential(
            nn.Conv2d(F_int, 1, kernel_size=1, stride=1, padding=0, bias=True),
            nn.BatchNorm2d(1),
            nn.Sigmoid(),
        )
        self.relu = nn.ReLU(inplace=True)

    def forward(self, g, x):
        psi = self.relu(self.W_g(g) + self.W_x(x))
        psi = self.psi(psi)
        return x * psi


class AttentionUNet(nn.Module):
    def __init__(self, in_channels: int = 3, out_channels: int = 1):
        super().__init__()
        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)

        self.enc1 = ConvBlock(in_channels, 32)
        self.enc2 = ConvBlock(32, 64)
        self.enc3 = ConvBlock(64, 128)
        self.enc4 = ConvBlock(128, 256)
        self.bottleneck = ConvBlock(256, 512)

        self.up4 = nn.ConvTranspose2d(512, 256, kernel_size=2, stride=2)
        self.att4 = AttentionGate(F_g=256, F_l=256, F_int=128)
        self.dec4 = ConvBlock(512, 256)

        self.up3 = nn.ConvTranspose2d(256, 128, kernel_size=2, stride=2)
        self.att3 = AttentionGate(F_g=128, F_l=128, F_int=64)
        self.dec3 = ConvBlock(256, 128)

        self.up2 = nn.ConvTranspose2d(128, 64, kernel_size=2, stride=2)
        self.att2 = AttentionGate(F_g=64, F_l=64, F_int=32)
        self.dec2 = ConvBlock(128, 64)

        self.up1 = nn.ConvTranspose2d(64, 32, kernel_size=2, stride=2)
        self.att1 = AttentionGate(F_g=32, F_l=32, F_int=16)
        self.dec1 = ConvBlock(64, 32)

        self.out_conv = nn.Conv2d(32, out_channels, kernel_size=1)

    def forward(self, x):
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        e3 = self.enc3(self.pool(e2))
        e4 = self.enc4(self.pool(e3))
        b = self.bottleneck(self.pool(e4))

        d4 = self.up4(b)
        e4 = self.att4(g=d4, x=e4)
        d4 = self.dec4(torch.cat([e4, d4], dim=1))

        d3 = self.up3(d4)
        e3 = self.att3(g=d3, x=e3)
        d3 = self.dec3(torch.cat([e3, d3], dim=1))

        d2 = self.up2(d3)
        e2 = self.att2(g=d2, x=e2)
        d2 = self.dec2(torch.cat([e2, d2], dim=1))

        d1 = self.up1(d2)
        e1 = self.att1(g=d1, x=e1)
        d1 = self.dec1(torch.cat([e1, d1], dim=1))

        return self.out_conv(d1)


# -----------------------------------------------------------------------------
# 2. TOPOLOGY-AWARE LOSS: BCE + FOCAL TVERSKY + SOFT-CLDICE
# -----------------------------------------------------------------------------
def soft_erode(img: torch.Tensor) -> torch.Tensor:
    p1 = -F.max_pool2d(-img, (3, 1), (1, 1), (1, 0))
    p2 = -F.max_pool2d(-img, (1, 3), (1, 1), (0, 1))
    return torch.min(p1, p2)


def soft_dilate(img: torch.Tensor) -> torch.Tensor:
    return F.max_pool2d(img, (3, 3), (1, 1), (1, 1))


def soft_open(img: torch.Tensor) -> torch.Tensor:
    return soft_dilate(soft_erode(img))


def soft_skel(img: torch.Tensor, iter_: int = 4) -> torch.Tensor:
    img1 = soft_open(img)
    skel = F.relu(img - img1)
    for _ in range(iter_):
        img = soft_erode(img)
        img1 = soft_open(img)
        delta = F.relu(img - img1)
        skel = skel + F.relu(delta - skel * delta)
    return skel


class TopologyCrackLoss(nn.Module):
    """Combines BCE, Focal Tversky (recall boost), and clDice (skeleton continuity)."""
    def __init__(self, alpha: float = 0.3, beta: float = 0.7, gamma: float = 1.33):
        super().__init__()
        self.alpha = alpha
        self.beta = beta
        self.gamma = gamma
        self.bce = nn.BCEWithLogitsLoss()

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        bce_loss = self.bce(logits, targets)
        probs = torch.sigmoid(logits)

        tp = (probs * targets).sum(dim=(1, 2, 3))
        fp = (probs * (1.0 - targets)).sum(dim=(1, 2, 3))
        fn = ((1.0 - probs) * targets).sum(dim=(1, 2, 3))
        tversky = (tp + 1e-6) / (tp + self.alpha * fp + self.beta * fn + 1e-6)
        focal_tversky = torch.pow((1.0 - tversky), self.gamma).mean()

        if targets.sum() > 10.0:
            skel_pred = soft_skel(probs, iter_=4)
            skel_true = soft_skel(targets, iter_=4)
            tprec = ((skel_pred * targets).sum() + 1e-6) / (skel_pred.sum() + 1e-6)
            tsens = ((skel_true * probs).sum() + 1e-6) / (skel_true.sum() + 1e-6)
            cl_dice = 1.0 - 2.0 * (tprec * tsens) / (tprec + tsens + 1e-6)
        else:
            cl_dice = 0.0

        return 0.4 * bce_loss + 0.35 * focal_tversky + 0.25 * cl_dice


# -----------------------------------------------------------------------------
# 3. DATASET WITH HARD-NEGATIVE MINING
# -----------------------------------------------------------------------------
class CrackTopologyDataset(Dataset):
    def __init__(self, samples: list, img_size: int = 256, augment: bool = True):
        self.samples = samples
        self.img_size = img_size
        self.augment = augment

    def __len__(self):
        return len(self.samples)

    def _generate_synthetic_hard_negative(self) -> tuple[np.ndarray, np.ndarray]:
        img = np.random.randint(95, 165, (self.img_size, self.img_size, 3), dtype=np.uint8)
        noise = np.random.normal(0, 14, img.shape).astype(np.int16)
        img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

        mode = random.choice(["shadow", "joint", "foliage"])
        if mode == "shadow":
            pts = np.array([[0, 0], [self.img_size, 0], [self.img_size, random.randint(60, 180)], [0, random.randint(40, 150)]])
            cv2.fillPoly(img, [pts], (45, 48, 52))
            img = cv2.GaussianBlur(img, (15, 15), 0)
        elif mode == "joint":
            y_pos = random.randint(40, self.img_size - 40)
            cv2.line(img, (0, y_pos), (self.img_size, y_pos), (50, 50, 55), thickness=4)
        elif mode == "foliage":
            for _ in range(12):
                cx, cy = random.randint(0, self.img_size), random.randint(0, self.img_size)
                cv2.circle(img, (cx, cy), random.randint(12, 35), (30, random.randint(90, 160), 35), -1)

        mask = np.zeros((self.img_size, self.img_size), dtype=np.uint8)
        return img, mask

    def __getitem__(self, idx):
        item = self.samples[idx]
        if item["type"] == "synthetic_neg":
            img, mask = self._generate_synthetic_hard_negative()
        else:
            img = cv2.imread(str(item["image"]))
            img = cv2.resize(img, (self.img_size, self.img_size))
            if item["mask"] is not None:
                mask = cv2.imread(str(item["mask"]), cv2.IMREAD_GRAYSCALE)
                mask = cv2.resize(mask, (self.img_size, self.img_size), interpolation=cv2.INTER_NEAREST)
                _, mask = cv2.threshold(mask, 127, 255, cv2.THRESH_BINARY)
            else:
                mask = np.zeros((self.img_size, self.img_size), dtype=np.uint8)

        if self.augment:
            if random.random() > 0.5:
                img = cv2.flip(img, 1)
                mask = cv2.flip(mask, 1)
            if random.random() > 0.5:
                img = cv2.flip(img, 0)
                mask = cv2.flip(mask, 0)
            if random.random() > 0.5:
                k = random.choice([1, 2, 3])
                img = np.rot90(img, k).copy()
                mask = np.rot90(mask, k).copy()

        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        img_tensor = torch.from_numpy(img_rgb.transpose(2, 0, 1))
        mask_tensor = torch.from_numpy((mask > 127).astype(np.float32)).unsqueeze(0)
        return img_tensor, mask_tensor


def train():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[INFO] Training Attention U-Net on device: {device}")

    positive_samples = []
    for img_path in sorted(IMAGES_DIR.glob("*")):
        mask_path = MASKS_DIR / f"{img_path.stem}.png"
        if mask_path.exists():
            positive_samples.append({"type": "pos", "image": img_path, "mask": mask_path})

    if not positive_samples:
        raise RuntimeError(f"No image-mask pairs found in {IMAGES_DIR}. Run prepare_local_datasets.py first.")

    hard_negatives = []
    if SDNET_DIR.exists():
        for folder in ["UD", "UW", "UP"]:
            for neg_img in list(SDNET_DIR.rglob(f"*{folder}*/*.jpg"))[:40]:
                hard_negatives.append({"type": "real_neg", "image": neg_img, "mask": None})

    target_neg_count = max(15, int(len(positive_samples) * 0.25))
    while len(hard_negatives) < target_neg_count:
        hard_negatives.append({"type": "synthetic_neg", "image": None, "mask": None})

    all_samples = positive_samples + hard_negatives[:target_neg_count]
    random.seed(42)
    random.shuffle(all_samples)

    split = int(0.8 * len(all_samples))
    train_ds = CrackTopologyDataset(all_samples[:split], img_size=256, augment=True)
    val_ds = CrackTopologyDataset(all_samples[split:], img_size=256, augment=False)

    train_loader = DataLoader(train_ds, batch_size=8, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=8, shuffle=False)

    print(f"[INFO] Dataset: {len(positive_samples)} positive crack pairs + {target_neg_count} hard negatives (80/20 split).")

    model = AttentionUNet(in_channels=3, out_channels=1).to(device)
    criterion = TopologyCrackLoss(alpha=0.3, beta=0.7, gamma=1.33)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=20)

    best_val_dice = 0.0
    epochs = 20

    for epoch in range(1, epochs + 1):
        model.train()
        train_loss = 0.0
        for imgs, masks in train_loader:
            imgs, masks = imgs.to(device), masks.to(device)
            optimizer.zero_grad()
            logits = model(imgs)
            loss = criterion(logits, masks)
            loss.backward()
            optimizer.step()
            train_loss += loss.item()

        scheduler.step()

        model.eval()
        dice_scores = []
        with torch.no_grad():
            for imgs, masks in val_loader:
                imgs, masks = imgs.to(device), masks.to(device)
                probs = torch.sigmoid(model(imgs))
                preds = (probs > 0.5).float()
                if masks.sum() > 0:
                    inter = (preds * masks).sum().item()
                    dice = (2.0 * inter + 1e-6) / (preds.sum().item() + masks.sum().item() + 1e-6)
                    dice_scores.append(dice)

        val_dice = float(np.mean(dice_scores)) if dice_scores else 0.0
        print(f"Epoch [{epoch:02d}/{epochs}] | Train Loss: {train_loss/len(train_loader):.4f} | Val Crack Dice: {val_dice:.4f}")

        if val_dice >= best_val_dice:
            best_val_dice = val_dice
            torch.save(model.state_dict(), MODEL_OUT_PATH)

    print(f"\n[SUCCESS] Saved Attention U-Net weights to {MODEL_OUT_PATH} (Best Val Dice: {best_val_dice:.4f})")


if __name__ == "__main__":
    train()