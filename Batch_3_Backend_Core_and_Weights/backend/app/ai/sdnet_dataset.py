import os
from pathlib import Path
from typing import Tuple, Optional, List, Dict, Any
import cv2
import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset

from app.ai.augmentations import SynchronizedPairAugmentor, to_normalized_tensor

SDNET_DEFAULT_ROOT = Path(r"C:\Users\kande\Downloads\archive (3)")
DEFAULT_MANIFEST = Path(__file__).resolve().parents[3] / "docs" / "milestone1_pipeline" / "manifests" / "sdnet_audit_manifest.csv"

class SDNetClassificationDataset(Dataset):
    """
    PyTorch Dataset for SDNET2018 Concrete Surface Crack Classification.
    Excludes contradictory duplicate-label pairs and redundant duplicate copies based on the audit manifest.
    Provides image-level binary classification (0 = Non-cracked, 1 = Cracked).
    """
    def __init__(
        self,
        root_dir: Path = SDNET_DEFAULT_ROOT,
        manifest_path: Path = DEFAULT_MANIFEST,
        split: Optional[str] = "train",
        is_training: Optional[bool] = None,
        areas: Optional[List[str]] = None,
        img_size: Tuple[int, int] = (128, 128),
        augmentor: Optional[SynchronizedPairAugmentor] = None
    ):
        self.root_dir = Path(root_dir)
        self.manifest_path = Path(manifest_path)
        self.img_size = img_size

        if not self.manifest_path.exists():
            raise FileNotFoundError(f"SDNET audit manifest not found at {self.manifest_path}. Run generate_manifests.py first.")

        df = pd.read_csv(self.manifest_path)

        if split:
            self.split = split.lower().strip()
            valid_splits = ["train", "validation", "test"]
            if self.split in valid_splits:
                df = df[df["assigned_split"] == self.split]
            self.is_training = (self.split == "train")
        else:
            self.is_training = True if is_training is None else is_training
            if self.is_training:
                df = df[df["training_eligible"] == True]
            self.split = "train" if self.is_training else "all"

        if areas:
            df = df[df["area"].isin(areas)]

        self.df = df.reset_index(drop=True)
        self.augmentor = augmentor or SynchronizedPairAugmentor(is_training=self.is_training)

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        row = self.df.iloc[idx]
        img_full_path = self.root_dir / row["rel_path"]

        # Read RGB image
        img_bgr = cv2.imread(str(img_full_path))
        if img_bgr is None:
            # Fallback black canvas if unreadable (handled gracefully)
            img_rgb = np.zeros((self.img_size[0], self.img_size[1], 3), dtype=np.uint8)
        else:
            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            if (img_rgb.shape[1], img_rgb.shape[0]) != self.img_size:
                img_rgb = cv2.resize(img_rgb, self.img_size, interpolation=cv2.INTER_AREA)

        # Apply augmentation (image-only mode)
        img_rgb, _ = self.augmentor(img_rgb, None)

        img_tensor = to_normalized_tensor(img_rgb)
        label_tensor = torch.tensor(int(row["label_id"]), dtype=torch.long)

        return img_tensor, label_tensor

    def get_class_counts(self) -> Dict[str, int]:
        """Returns total counts of Cracked (1) and Non-cracked (0) in the loaded partition."""
        counts = self.df["label"].value_counts().to_dict()
        return {
            "Cracked": int(counts.get("Cracked", 0)),
            "Non-cracked": int(counts.get("Non-cracked", 0)),
            "Total": len(self.df)
        }

    def get_domain_counts(self) -> Dict[str, int]:
        """Returns breakdown across Decks, Pavements, and Walls."""
        return {k: int(v) for k, v in self.df["area"].value_counts().to_dict().items()}
