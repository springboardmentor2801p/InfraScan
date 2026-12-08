import os
from pathlib import Path
from typing import Tuple, Optional, Dict, Any
import cv2
import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset

from app.ai.augmentations import SynchronizedPairAugmentor, to_normalized_tensor, mask_to_tensor

CRACKSEG_DEFAULT_ROOT = Path(r"C:\Users\kande\Downloads\archive (2)\crack_segmentation_dataset")
DEFAULT_MANIFEST = Path(__file__).resolve().parents[3] / "docs" / "milestone1_pipeline" / "manifests" / "crackseg_audit_and_split_manifest.csv"

class CrackSegDataset(Dataset):
    """
    PyTorch Dataset for CrackSeg Multi-Source Semantic Segmentation.
    Excludes 118 leaked training copies of test samples.
    Supports 'train', 'validation', and 'test' splits using the reproducible seed=42 split manifest.
    Applies configurable threshold T=128 for JPEG DCT artifact removal.
    """
    def __init__(
        self,
        root_dir: Path = CRACKSEG_DEFAULT_ROOT,
        manifest_path: Path = DEFAULT_MANIFEST,
        split: str = "train",
        img_size: Tuple[int, int] = (256, 256),
        threshold_t: int = 128,
        augmentor: Optional[SynchronizedPairAugmentor] = None
    ):
        self.root_dir = Path(root_dir)
        self.manifest_path = Path(manifest_path)
        self.split = split.lower().strip()
        self.img_size = img_size
        self.threshold_t = threshold_t

        if not self.manifest_path.exists():
            raise FileNotFoundError(f"CrackSeg manifest not found at {self.manifest_path}. Run generate_manifests.py first.")

        df = pd.read_csv(self.manifest_path)
        valid_splits = ["train", "validation", "test"]
        if self.split not in valid_splits:
            raise ValueError(f"Invalid split '{self.split}'. Must be one of {valid_splits}.")

        self.df = df[df["assigned_split"] == self.split].reset_index(drop=True)
        is_training = (self.split == "train")
        self.augmentor = augmentor or SynchronizedPairAugmentor(is_training=is_training)

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        row = self.df.iloc[idx]
        img_path = self.root_dir / row["img_rel_path"]
        mask_path = self.root_dir / row["mask_rel_path"]

        # 1. Load RGB Image
        img_bgr = cv2.imread(str(img_path))
        if img_bgr is None:
            img_rgb = np.zeros((self.img_size[1], self.img_size[0], 3), dtype=np.uint8)
        else:
            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            if (img_rgb.shape[1], img_rgb.shape[0]) != self.img_size:
                img_rgb = cv2.resize(img_rgb, self.img_size, interpolation=cv2.INTER_AREA)

        # 2. Load Grayscale Mask
        mask_gray = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        if mask_gray is None:
            clean_mask = np.zeros((self.img_size[1], self.img_size[0]), dtype=np.uint8)
        else:
            if (mask_gray.shape[1], mask_gray.shape[0]) != self.img_size:
                mask_gray = cv2.resize(mask_gray, self.img_size, interpolation=cv2.INTER_NEAREST)
            # Apply configurable threshold T=128 to discard JPEG compression ripples
            clean_mask = (mask_gray >= self.threshold_t).astype(np.uint8) * 255

        # 3. Synchronized Augmentation (Geometric on both, Photometric on image only)
        img_rgb, clean_mask = self.augmentor(img_rgb, clean_mask)

        # 4. Conversion to Tensors
        img_tensor = to_normalized_tensor(img_rgb)
        mask_tensor = mask_to_tensor(clean_mask)

        return img_tensor, mask_tensor

    def get_split_statistics(self) -> Dict[str, Any]:
        """Returns sample count and empty vs cracked mask proportion."""
        empty_count = int(self.df["is_empty_mask"].sum())
        total_count = len(self.df)
        return {
            "split": self.split,
            "total_samples": total_count,
            "cracked_samples": total_count - empty_count,
            "empty_mask_samples": empty_count,
            "empty_percentage": round((empty_count / total_count) * 100, 2) if total_count > 0 else 0.0
        }
