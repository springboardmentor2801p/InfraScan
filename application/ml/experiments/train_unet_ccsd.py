"""Source-aware CPU U-Net experiment on the CCSD 458 image-mask pairs.

Writes only to a new experiment directory under ml/outputs/experiments. It
never reads or overwrites an application model checkpoint.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps
from torch.utils.data import DataLoader, Dataset

ML_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ML_DIR.parent
sys.path.insert(0, str(ML_DIR))

from preprocessing import preprocess_for_unet  # noqa: E402
from segmentation import (  # noqa: E402
    CombinedDiceBCELoss,
    LightweightUNet,
    SEGMENTATION_THRESHOLD,
    calculate_segmentation_metrics,
)

DATA_ROOT = ML_DIR / "data" / "external" / "ccsd_ozgenel_v1" / "extracted"
OUT = ML_DIR / "outputs" / "experiments" / "unet_ccsd_20261129_v2"
SEED = 20261129
IMAGE_SIZE = (256, 256)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inventory_and_validate() -> tuple[list[dict], dict, dict[str, tuple[torch.Tensor, torch.Tensor]]]:
    image_dir, mask_dir = DATA_ROOT / "rgb", DATA_ROOT / "BW"
    images = {p.stem.lower(): p for p in image_dir.iterdir() if p.is_file()}
    masks = {p.stem.lower(): p for p in mask_dir.iterdir() if p.is_file()}
    if not images or set(images) != set(masks):
        raise RuntimeError("CCSD image and mask stems are missing or mismatched.")

    rows = []
    cache: dict[str, tuple[torch.Tensor, torch.Tensor]] = {}
    orientation_counts: dict[str, int] = {}
    for photo_id in sorted(images):
        with Image.open(images[photo_id]) as source:
            image_orientation = int(source.getexif().get(274, 1))
            image = ImageOps.exif_transpose(source).convert("RGB")
            oriented_image_size = image.size
            raw_image_size = source.size
            image = image.resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
        with Image.open(masks[photo_id]) as source_mask:
            mask_orientation = int(source_mask.getexif().get(274, 1))
            mask = ImageOps.exif_transpose(source_mask).convert("L")
            oriented_mask_size = mask.size
            if oriented_mask_size != oriented_image_size:
                raise RuntimeError(
                    f"Image/mask dimensions still differ after EXIF normalization: {photo_id}"
                )
            reduced = mask.resize(IMAGE_SIZE, Image.Resampling.NEAREST)
            values = np.asarray(reduced, dtype=np.uint8)
            positive_fraction = float(np.mean(values > 127))
            if positive_fraction <= 0.0 or positive_fraction >= 1.0:
                raise RuntimeError(f"Degenerate segmentation mask in pair {photo_id}.")
        cache[photo_id] = (
            preprocess_for_unet(image, IMAGE_SIZE),
            torch.from_numpy((values > 127).astype(np.float32)).unsqueeze(0),
        )
        key = f"image_exif_{image_orientation}_mask_exif_{mask_orientation}"
        orientation_counts[key] = orientation_counts.get(key, 0) + 1
        rows.append({
            "photo_id": photo_id,
            "image": images[photo_id].relative_to(DATA_ROOT).as_posix(),
            "mask": masks[photo_id].relative_to(DATA_ROOT).as_posix(),
            "source_group": photo_id,
            "raw_image_size": list(raw_image_size),
            "oriented_size": list(oriented_image_size),
            "image_exif_orientation": image_orientation,
            "mask_exif_orientation": mask_orientation,
            "mask_positive_fraction_at_256": round(positive_fraction, 6),
        })
        if len(rows) % 50 == 0 or len(rows) == len(images):
            print(f"Validated and cached {len(rows)}/{len(images)} CCSD source pairs", flush=True)
    summary = {
        "pair_count": len(rows),
        "unique_source_groups": len({r["source_group"] for r in rows}),
        "orientation_patterns": orientation_counts,
        "mask_foreground_semantics": "white pixels (>127) are crack foreground; black is background",
        "foreground_fraction_min": min(r["mask_positive_fraction_at_256"] for r in rows),
        "foreground_fraction_max": max(r["mask_positive_fraction_at_256"] for r in rows),
        "degenerate_masks": 0,
    }
    return rows, summary, cache


def make_split(rows: list[dict]) -> dict[str, list[dict]]:
    ids = [r["photo_id"] for r in rows]
    rng = random.Random(SEED)
    rng.shuffle(ids)
    n_train = int(len(ids) * 0.70)
    n_val = int(len(ids) * 0.15)
    groups = {
        "train": set(ids[:n_train]),
        "validation": set(ids[n_train:n_train + n_val]),
        "test": set(ids[n_train + n_val:]),
    }
    result = {name: [r for r in rows if r["photo_id"] in group] for name, group in groups.items()}
    if any(not values for values in result.values()):
        raise RuntimeError("Source-aware split produced an empty partition.")
    if groups["train"] & groups["validation"] or groups["train"] & groups["test"] or groups["validation"] & groups["test"]:
        raise RuntimeError("Source group leakage detected across splits.")
    return result


class CCSDDataset(Dataset):
    def __init__(self, rows: list[dict], cache: dict[str, tuple[torch.Tensor, torch.Tensor]], training: bool):
        self.rows = rows
        self.cache = cache
        self.training = training

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index: int):
        row = self.rows[index]
        x, y = self.cache[row["photo_id"]]
        if self.training:
            if random.random() < 0.5:
                x, y = torch.flip(x, dims=[2]), torch.flip(y, dims=[2])
            if random.random() < 0.5:
                x, y = torch.flip(x, dims=[1]), torch.flip(y, dims=[1])
            turns = random.randrange(4)
            if turns:
                x, y = torch.rot90(x, turns, dims=[1, 2]), torch.rot90(y, turns, dims=[1, 2])
        return x, y, row["photo_id"]


def evaluate(model, loader, device) -> tuple[dict, list[dict]]:
    model.eval()
    per_image = []
    totals = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    with torch.no_grad():
        for x, y, photo_ids in loader:
            logits = model(x.to(device))
            predictions = (torch.sigmoid(logits).cpu().numpy()[:, 0] > SEGMENTATION_THRESHOLD).astype(np.uint8)
            targets = (y.numpy()[:, 0] > 0.5).astype(np.uint8)
            for pred, target, photo_id in zip(predictions, targets, photo_ids):
                metrics = calculate_segmentation_metrics(pred, target)
                confusion = metrics.pop("confusion_matrix")
                for key in totals:
                    totals[key] += confusion[key]
                per_image.append({"photo_id": photo_id, **metrics, **{f"pixels_{k}": v for k, v in confusion.items()}})
    macro = {
        key: round(float(np.mean([row[key] for row in per_image])), 6)
        for key in ("iou", "dice", "pixel_accuracy", "precision", "recall", "f1")
    }
    tp, fp, fn, tn = totals["tp"], totals["fp"], totals["fn"], totals["tn"]
    union = tp + fp + fn
    denom = 2 * tp + fp + fn
    micro = {
        "iou": round(tp / union if union else 1.0, 6),
        "dice": round(2 * tp / denom if denom else 1.0, 6),
        "pixel_accuracy": round((tp + tn) / max(sum(totals.values()), 1), 6),
        "precision": round(tp / (tp + fp) if tp + fp else 0.0, 6),
        "recall": round(tp / (tp + fn) if tp + fn else 0.0, 6),
    }
    return {"macro_per_image": macro, "micro_pixels": micro, "confusion_pixels": totals}, per_image


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--patience", type=int, default=4)
    args = parser.parse_args()
    if OUT.exists():
        raise FileExistsError(f"Experiment directory already exists; refusing to overwrite: {OUT}")
    torch.set_num_threads(min(4, torch.get_num_threads()))
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True, warn_only=True)

    rows, dataset_audit, cache = inventory_and_validate()
    splits = make_split(rows)
    OUT.mkdir(parents=True)
    split_manifest = {
        "experiment_id": OUT.name,
        "seed": SEED,
        "device": "cpu",
        "architecture": "LightweightUNet from ml/segmentation.py, initialized randomly",
        "dataset_source": "CCSD (Mendeley Data v1), source photos and paired BW masks",
        "source_grouping": "one unique source photo ID per pair; group assignment precedes patch preprocessing",
        "split": {name: [row["photo_id"] for row in part] for name, part in splits.items()},
        "counts": {name: len(part) for name, part in splits.items()},
        "input_size": list(IMAGE_SIZE),
        "image_preprocessing": "EXIF transpose, RGB, bilinear resize, ImageNet normalization",
        "mask_preprocessing": "EXIF transpose, grayscale, nearest resize, crack foreground >127",
        "augmentation": ["random horizontal flip", "random vertical flip", "random 90-degree rotation"],
        "threshold": SEGMENTATION_THRESHOLD,
        "checkpoint_selection": "highest validation macro per-image IoU; test used once after selection",
        "dataset_audit": dataset_audit,
        "source_manifest": rows,
    }
    (OUT / "split_manifest.json").write_text(json.dumps(split_manifest, indent=2), encoding="utf-8")
    (OUT / "dataset_audit.json").write_text(json.dumps(dataset_audit, indent=2), encoding="utf-8")

    train_loader = DataLoader(CCSDDataset(splits["train"], cache, True), batch_size=args.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(CCSDDataset(splits["validation"], cache, False), batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(CCSDDataset(splits["test"], cache, False), batch_size=1, shuffle=False, num_workers=0)
    device = torch.device("cpu")
    model = LightweightUNet().to(device)
    criterion = CombinedDiceBCELoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="min", factor=0.5, patience=2)
    history = []
    best_iou = -1.0
    best_epoch = 0
    wait = 0
    started = time.perf_counter()
    best_path = OUT / "unet_ccsd_candidate.pth"

    for epoch in range(1, args.epochs + 1):
        model.train()
        losses = []
        for x, y, _ in train_loader:
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(x.to(device)), y.to(device))
            loss.backward()
            optimizer.step()
            losses.append(float(loss.item()))
        model.eval()
        val_losses = []
        with torch.no_grad():
            for x, y, _ in val_loader:
                val_losses.append(float(criterion(model(x.to(device)), y.to(device)).item()))
        _, val_rows = evaluate(model, val_loader, device)
        val_iou = float(np.mean([row["iou"] for row in val_rows]))
        val_loss = float(np.mean(val_losses))
        scheduler.step(val_loss)
        record = {
            "epoch": epoch,
            "train_loss": round(float(np.mean(losses)), 6),
            "validation_loss": round(val_loss, 6),
            "validation_macro_iou": round(val_iou, 6),
            "validation_macro_dice": round(float(np.mean([row["dice"] for row in val_rows])), 6),
            "learning_rate": optimizer.param_groups[0]["lr"],
        }
        history.append(record)
        print(json.dumps(record), flush=True)
        if val_iou > best_iou:
            best_iou, best_epoch, wait = val_iou, epoch, 0
            torch.save(model.state_dict(), best_path)
        else:
            wait += 1
            if wait >= args.patience:
                break

    model.load_state_dict(torch.load(best_path, map_location=device, weights_only=True))
    test_metrics, per_image = evaluate(model, test_loader, device)
    elapsed = time.perf_counter() - started
    with (OUT / "training_history.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(history[0]))
        writer.writeheader()
        writer.writerows(history)
    with (OUT / "test_per_image.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(per_image[0]))
        writer.writeheader()
        writer.writerows(per_image)
    report = {
        "experiment_id": OUT.name,
        "model": "LightweightUNet",
        "dataset": "CCSD v1",
        "dataset_audit": dataset_audit,
        "split_counts": split_manifest["counts"],
        "epochs_configured": args.epochs,
        "epochs_completed": len(history),
        "best_epoch": best_epoch,
        "early_stopping_patience": args.patience,
        "batch_size": args.batch_size,
        "optimizer": "AdamW",
        "initial_learning_rate": 0.001,
        "loss": "BCEWithLogitsLoss + soft Dice",
        "random_seed": SEED,
        "device": "cpu",
        "input_size": list(IMAGE_SIZE),
        "threshold": SEGMENTATION_THRESHOLD,
        "test_metrics": test_metrics,
        "wall_seconds": round(elapsed, 3),
        "checkpoint": best_path.name,
        "checkpoint_sha256": sha256(best_path),
        "production_checkpoint_modified": False,
        "training_history": history,
        "limitations": [
            "Evaluation is on 70 held-out source images from one dataset and does not establish cross-domain performance.",
            "Masks are JPEG annotations thresholded at 127, so compression and annotator variability may affect boundaries.",
            "Results are pixel segmentation metrics and do not establish physical crack-width accuracy.",
            "Candidate checkpoint is experimental and was not integrated or promoted.",
        ],
    }
    (OUT / "evaluation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"output_dir": str(OUT), "report": report}, indent=2), flush=True)


if __name__ == "__main__":
    main()
