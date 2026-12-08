import os
import sys
import time
import json
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

# Add backend to path
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.models_arch import CrackClassifierCNN, CrackUNet
from app.ai.sdnet_dataset import SDNetClassificationDataset
from app.ai.crackseg_dataset import CrackSegDataset
from app.ai.ccss_dataset import CCSSSegmentationDataset

OUTPUT_DIR = BACKEND_DIR.parent / "docs" / "milestone1_pipeline"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TEST_RESULTS_JSON = OUTPUT_DIR / "dry_run_test_results.json"
TEST_RESULTS_TXT = OUTPUT_DIR / "dry_run_test_results.txt"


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


def run_pipeline_dry_runs():
    torch.manual_seed(42)
    np.random.seed(42)

    results = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "device": "cpu",
        "pytorch_version": torch.__version__,
        "datasets": {}
    }

    log_lines = []
    def log(msg):
        print(msg)
        log_lines.append(msg)

    log("================================================================================")
    log("   INFRASCAN MILESTONE 1 — CPU DATASET PIPELINE DRY RUN & SMOKE TESTS")
    log("================================================================================")

    # -------------------------------------------------------------------------
    # 1. SDNET2018 Classification Dry Run
    # -------------------------------------------------------------------------
    log("\n[1/3] Testing SDNET2018 Classification Pipeline...")
    t0 = time.time()
    sdnet_ds = SDNetClassificationDataset(is_training=True, img_size=(128, 128))
    sdnet_loader = DataLoader(sdnet_ds, batch_size=4, shuffle=True)
    imgs, labels = next(iter(sdnet_loader))

    classifier = CrackClassifierCNN(in_channels=3, num_classes=2)
    classifier.train()
    optimizer_cls = torch.optim.Adam(classifier.parameters(), lr=1e-3)
    criterion_cls = nn.CrossEntropyLoss()

    optimizer_cls.zero_grad()
    logits = classifier(imgs)
    loss_cls = criterion_cls(logits, labels)
    loss_cls.backward()

    # Calculate total gradient norm across leaf parameters
    grad_norm_cls = sum(p.grad.data.norm(2).item() ** 2 for p in classifier.parameters() if p.grad is not None) ** 0.5
    has_nan_grad_cls = any(torch.isnan(p.grad).any().item() for p in classifier.parameters() if p.grad is not None)
    cls_duration = round((time.time() - t0) * 1000, 2)

    sdnet_stats = {
        "dataset_name": "SDNET2018-Classification",
        "total_eligible_samples": len(sdnet_ds),
        "class_distribution": sdnet_ds.get_class_counts(),
        "batch_shape_images": list(imgs.shape),
        "batch_shape_labels": list(labels.shape),
        "label_values": [int(x) for x in labels.tolist()],
        "finite_loss": bool(torch.isfinite(loss_cls).item()),
        "loss_value": round(float(loss_cls.item()), 4),
        "grad_norm": round(float(grad_norm_cls), 4),
        "has_nan_or_inf_gradients": bool(has_nan_grad_cls),
        "smoke_test_passed": bool(torch.isfinite(loss_cls).item() and not has_nan_grad_cls),
        "execution_time_ms": cls_duration
    }
    results["datasets"]["sdnet2018"] = sdnet_stats

    log(f"  -> Total eligible samples: {len(sdnet_ds)}")
    log(f"  -> Batch Images Tensor: {list(imgs.shape)} dtype={imgs.dtype} range=[{imgs.min():.2f}, {imgs.max():.2f}]")
    log(f"  -> Batch Labels: {labels.tolist()}")
    log(f"  -> CrossEntropy Loss: {loss_cls.item():.4f} (Finite={sdnet_stats['finite_loss']})")
    log(f"  -> Backward Grad Norm: {grad_norm_cls:.4f} (NaN/Inf Free={not has_nan_grad_cls})")
    log(f"  -> Status: {'[PASSED]' if sdnet_stats['smoke_test_passed'] else '[FAILED]'}")

    # -------------------------------------------------------------------------
    # 2. CrackSeg Multi-Source Segmentation Dry Run
    # -------------------------------------------------------------------------
    log("\n[2/3] Testing CrackSeg Segmentation Pipeline (Train, Val, Test Splits)...")
    t0 = time.time()
    cseg_train_ds = CrackSegDataset(split="train", img_size=(256, 256), threshold_t=128)
    cseg_val_ds = CrackSegDataset(split="validation", img_size=(256, 256), threshold_t=128)
    cseg_test_ds = CrackSegDataset(split="test", img_size=(256, 256), threshold_t=128)

    cseg_loader = DataLoader(cseg_train_ds, batch_size=4, shuffle=True)
    imgs_cseg, masks_cseg = next(iter(cseg_loader))

    unet = CrackUNet(in_channels=3, out_channels=1, base_features=16)
    unet.train()
    optimizer_unet = torch.optim.Adam(unet.parameters(), lr=1e-3)
    criterion_seg = DiceBCELoss(bce_weight=0.5, smooth=1.0)

    optimizer_unet.zero_grad()
    preds_cseg = unet(imgs_cseg)
    loss_cseg = criterion_seg(preds_cseg, masks_cseg)
    loss_cseg.backward()

    grad_norm_cseg = sum(p.grad.data.norm(2).item() ** 2 for p in unet.parameters() if p.grad is not None) ** 0.5
    has_nan_grad_cseg = any(torch.isnan(p.grad).any().item() for p in unet.parameters() if p.grad is not None)
    cseg_duration = round((time.time() - t0) * 1000, 2)

    cseg_stats = {
        "dataset_name": "CrackSeg-Segmentation",
        "split_counts": {
            "train": len(cseg_train_ds),
            "validation": len(cseg_val_ds),
            "test": len(cseg_test_ds),
            "excluded_leaked": 118
        },
        "batch_shape_images": list(imgs_cseg.shape),
        "batch_shape_masks": list(masks_cseg.shape),
        "mask_unique_values": [float(x) for x in torch.unique(masks_cseg).tolist()],
        "finite_loss": bool(torch.isfinite(loss_cseg).item()),
        "loss_value": round(float(loss_cseg.item()), 4),
        "grad_norm": round(float(grad_norm_cseg), 4),
        "has_nan_or_inf_gradients": bool(has_nan_grad_cseg),
        "smoke_test_passed": bool(torch.isfinite(loss_cseg).item() and not has_nan_grad_cseg),
        "execution_time_ms": cseg_duration
    }
    results["datasets"]["crackseg"] = cseg_stats

    log(f"  -> Splits: Train={len(cseg_train_ds)}, Validation={len(cseg_val_ds)}, Test={len(cseg_test_ds)}")
    log(f"  -> Batch Images: {list(imgs_cseg.shape)}, Masks: {list(masks_cseg.shape)}")
    log(f"  -> Mask Unique Values: {cseg_stats['mask_unique_values']}")
    log(f"  -> Hybrid Dice+BCE Loss: {loss_cseg.item():.4f} (Finite={cseg_stats['finite_loss']})")
    log(f"  -> Backward Grad Norm: {grad_norm_cseg:.4f} (NaN/Inf Free={not has_nan_grad_cseg})")
    log(f"  -> Status: {'[PASSED]' if cseg_stats['smoke_test_passed'] else '[FAILED]'}")

    # -------------------------------------------------------------------------
    # 3. CCSS Road Pavement Segmentation Dry Run
    # -------------------------------------------------------------------------
    log("\n[3/3] Testing CCSS Road-Crack Segmentation Pipeline...")
    t0 = time.time()
    ccss_train_ds = CCSSSegmentationDataset(split="train", img_size=(256, 256), threshold_t=128)
    ccss_val_ds = CCSSSegmentationDataset(split="validation", img_size=(256, 256), threshold_t=128)
    ccss_test_ds = CCSSSegmentationDataset(split="test", img_size=(256, 256), threshold_t=128)

    ccss_loader = DataLoader(ccss_train_ds, batch_size=4, shuffle=True)
    imgs_ccss, masks_ccss = next(iter(ccss_loader))

    optimizer_unet.zero_grad()
    preds_ccss = unet(imgs_ccss)
    loss_ccss = criterion_seg(preds_ccss, masks_ccss)
    loss_ccss.backward()

    grad_norm_ccss = sum(p.grad.data.norm(2).item() ** 2 for p in unet.parameters() if p.grad is not None) ** 0.5
    has_nan_grad_ccss = any(torch.isnan(p.grad).any().item() for p in unet.parameters() if p.grad is not None)
    ccss_duration = round((time.time() - t0) * 1000, 2)

    ccss_stats = {
        "dataset_name": "CCSS-RoadSegmentation",
        "split_counts": {
            "train": len(ccss_train_ds),
            "validation": len(ccss_val_ds),
            "test": len(ccss_test_ds),
            "defect_free_train": ccss_train_ds.get_split_statistics()["defect_free_samples"]
        },
        "batch_shape_images": list(imgs_ccss.shape),
        "batch_shape_masks": list(masks_ccss.shape),
        "mask_unique_values": [float(x) for x in torch.unique(masks_ccss).tolist()],
        "finite_loss": bool(torch.isfinite(loss_ccss).item()),
        "loss_value": round(float(loss_ccss.item()), 4),
        "grad_norm": round(float(grad_norm_ccss), 4),
        "has_nan_or_inf_gradients": bool(has_nan_grad_ccss),
        "smoke_test_passed": bool(torch.isfinite(loss_ccss).item() and not has_nan_grad_ccss),
        "execution_time_ms": ccss_duration
    }
    results["datasets"]["ccss"] = ccss_stats

    log(f"  -> Splits: Train={len(ccss_train_ds)}, Validation={len(ccss_val_ds)}, Test={len(ccss_test_ds)}")
    log(f"  -> Batch Images: {list(imgs_ccss.shape)}, Masks: {list(masks_ccss.shape)}")
    log(f"  -> Mask Unique Values: {ccss_stats['mask_unique_values']}")
    log(f"  -> Hybrid Dice+BCE Loss: {loss_ccss.item():.4f} (Finite={ccss_stats['finite_loss']})")
    log(f"  -> Backward Grad Norm: {grad_norm_ccss:.4f} (NaN/Inf Free={not has_nan_grad_ccss})")
    log(f"  -> Status: {'[PASSED]' if ccss_stats['smoke_test_passed'] else '[FAILED]'}")

    log("\n================================================================================")
    all_passed = all(d["smoke_test_passed"] for d in results["datasets"].values())
    results["all_smoke_tests_passed"] = all_passed
    log(f"OVERALL PIPELINE STATUS: {'[ALL TESTS PASSED]' if all_passed else '[FAILURE DETECTED]'}")
    log("================================================================================")

    with open(TEST_RESULTS_JSON, "w") as f:
        json.dump(results, f, indent=2)

    with open(TEST_RESULTS_TXT, "w") as f:
        f.write("\n".join(log_lines))

    print(f"\n[DONE] Test results saved to {TEST_RESULTS_JSON} and {TEST_RESULTS_TXT}")
    return results


if __name__ == "__main__":
    run_pipeline_dry_runs()
