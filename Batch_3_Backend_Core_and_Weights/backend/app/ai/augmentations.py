import random
from typing import Tuple, Optional
import cv2
import numpy as np
import torch

class SynchronizedPairAugmentor:
    """
    Applies synchronized geometric transformations to both Image and Mask pairs,
    while applying illumination and noise variations strictly to the Image.
    Validation and Test pipelines run purely deterministic identity transformations.
    """
    def __init__(
        self,
        is_training: bool = True,
        p_flip_h: float = 0.5,
        p_flip_v: float = 0.5,
        p_rot90: float = 0.5,
        p_jitter: float = 0.5,
        p_blur: float = 0.3,
        alpha_range: Tuple[float, float] = (0.85, 1.15),
        beta_range: Tuple[float, float] = (-15.0, 15.0)
    ):
        self.is_training = is_training
        self.p_flip_h = p_flip_h
        self.p_flip_v = p_flip_v
        self.p_rot90 = p_rot90
        self.p_jitter = p_jitter
        self.p_blur = p_blur
        self.alpha_range = alpha_range
        self.beta_range = beta_range

    def __call__(
        self,
        img: np.ndarray,
        mask: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """
        Args:
            img: RGB numpy uint8 array (H, W, 3)
            mask: Optional single-channel binary mask uint8 array (H, W) in [0, 255] or float in [0, 1]
        Returns:
            Tuple of transformed (image, mask)
        """
        if not self.is_training:
            return img, mask

        # 1. Synchronized Horizontal Flip
        if random.random() < self.p_flip_h:
            img = cv2.flip(img, 1)
            if mask is not None:
                mask = cv2.flip(mask, 1)

        # 2. Synchronized Vertical Flip
        if random.random() < self.p_flip_v:
            img = cv2.flip(img, 0)
            if mask is not None:
                mask = cv2.flip(mask, 0)

        # 3. Synchronized 90-degree Rotations
        if random.random() < self.p_rot90:
            rot_code = random.choice([
                cv2.ROTATE_90_CLOCKWISE,
                cv2.ROTATE_180,
                cv2.ROTATE_90_COUNTERCLOCKWISE
            ])
            img = cv2.rotate(img, rot_code)
            if mask is not None:
                mask = cv2.rotate(mask, rot_code)

        # 4. Image-Only Illumination / Contrast Jitter (NEVER alter the ground-truth mask)
        if random.random() < self.p_jitter:
            alpha = random.uniform(self.alpha_range[0], self.alpha_range[1])
            beta = random.uniform(self.beta_range[0], self.beta_range[1])
            img = np.clip(alpha * img.astype(np.float32) + beta, 0, 255).astype(np.uint8)

        # 5. Image-Only Defocus Blur (NEVER alter the ground-truth mask)
        if random.random() < self.p_blur:
            ksize = random.choice([3, 5])
            img = cv2.GaussianBlur(img, (ksize, ksize), 0)

        return img, mask


def to_normalized_tensor(img: np.ndarray) -> torch.Tensor:
    """Converts RGB uint8 (H, W, 3) to PyTorch float32 tensor (3, H, W) normalized to [0, 1]."""
    tensor = torch.from_numpy(img).float().permute(2, 0, 1) / 255.0
    return tensor

def mask_to_tensor(mask: np.ndarray) -> torch.Tensor:
    """Converts single-channel mask (H, W) to PyTorch float32 tensor (1, H, W) in [0, 1]."""
    if mask.dtype == np.uint8:
        mask = (mask > 0).astype(np.float32)
    else:
        mask = mask.astype(np.float32)
    return torch.from_numpy(mask).unsqueeze(0)
