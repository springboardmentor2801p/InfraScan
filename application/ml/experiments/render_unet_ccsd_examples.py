"""Render evaluation curves and aligned CCSD held-out segmentation examples."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageOps

ML_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_DIR))
from preprocessing import preprocess_for_unet  # noqa: E402
from segmentation import LightweightUNet, SEGMENTATION_THRESHOLD  # noqa: E402

EXPERIMENT = ML_DIR / "outputs" / "experiments" / "unet_ccsd_20261129_v2"
DATA_ROOT = ML_DIR / "data" / "external" / "ccsd_ozgenel_v1" / "extracted"
DEVICE = torch.device("cpu")


def main() -> None:
    report_path = EXPERIMENT / "evaluation_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    manifest = json.loads((EXPERIMENT / "split_manifest.json").read_text(encoding="utf-8"))
    report["limitations"][0] = "Evaluation is on 70 held-out source images from one dataset and does not establish cross-domain performance."
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    with (EXPERIMENT / "training_history.csv").open(encoding="utf-8", newline="") as stream:
        history = list(csv.DictReader(stream))
    epochs = [int(row["epoch"]) for row in history]
    train_loss = [float(row["train_loss"]) for row in history]
    val_loss = [float(row["validation_loss"]) for row in history]
    val_iou = [float(row["validation_macro_iou"]) for row in history]
    val_dice = [float(row["validation_macro_dice"]) for row in history]
    plt.figure(figsize=(7.5, 4.2), dpi=160)
    plt.plot(epochs, train_loss, marker="o", label="Training loss", color="#245B9E")
    plt.plot(epochs, val_loss, marker="o", label="Validation loss", color="#00A994")
    plt.xlabel("Epoch")
    plt.ylabel("BCE + soft Dice loss")
    plt.title("CCSD U-Net training and validation loss")
    plt.grid(alpha=0.2)
    plt.legend(frameon=False)
    plt.tight_layout()
    plt.savefig(EXPERIMENT / "loss_curves.png")
    plt.close()

    plt.figure(figsize=(7.5, 4.2), dpi=160)
    plt.plot(epochs, val_iou, marker="o", label="Validation macro IoU", color="#245B9E")
    plt.plot(epochs, val_dice, marker="o", label="Validation macro Dice", color="#C58320")
    plt.axvline(report["best_epoch"], color="#7D8995", linestyle="--", linewidth=1, label="Selected epoch")
    plt.xlabel("Epoch")
    plt.ylabel("Per-image score")
    plt.title("CCSD validation segmentation metrics")
    plt.grid(alpha=0.2)
    plt.legend(frameon=False)
    plt.tight_layout()
    plt.savefig(EXPERIMENT / "validation_curves.png")
    plt.close()

    model = LightweightUNet().to(DEVICE)
    state = torch.load(EXPERIMENT / report["checkpoint"], map_location=DEVICE, weights_only=True)
    model.load_state_dict(state)
    model.eval()
    image_dir, mask_dir = DATA_ROOT / "rgb", DATA_ROOT / "BW"
    rows_by_id = {row["photo_id"]: row for row in manifest["source_manifest"]}
    examples = EXPERIMENT / "segmentation_examples"
    examples.mkdir(exist_ok=True)
    for photo_id in manifest["split"]["test"][:5]:
        row = rows_by_id[photo_id]
        with Image.open(DATA_ROOT / row["image"]) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            network_input = preprocess_for_unet(image).unsqueeze(0).to(DEVICE)
            preview = image.resize((512, 512), Image.Resampling.BILINEAR)
        with Image.open(DATA_ROOT / row["mask"]) as source_mask:
            mask = ImageOps.exif_transpose(source_mask).convert("L").resize((512, 512), Image.Resampling.NEAREST)
        with torch.no_grad():
            logits = model(network_input)
            prediction = (torch.sigmoid(logits)[0, 0].cpu().numpy() > SEGMENTATION_THRESHOLD).astype(np.uint8)
        prediction_image = Image.fromarray(prediction * 255).resize((512, 512), Image.Resampling.NEAREST)
        overlay = np.asarray(preview).copy()
        predicted = np.asarray(prediction_image) > 0
        overlay[predicted] = (
            overlay[predicted].astype(np.float32) * 0.48 + np.array([242, 75, 70]) * 0.52
        ).astype(np.uint8)
        target_overlay = np.asarray(preview).copy()
        target = np.asarray(mask) > 127
        target_overlay[target] = (
            target_overlay[target].astype(np.float32) * 0.48 + np.array([42, 158, 112]) * 0.52
        ).astype(np.uint8)
        canvas = Image.new("RGB", (1536, 548), "white")
        draw = ImageDraw.Draw(canvas)
        labels = ["Original image", "Ground-truth mask overlay", "Model prediction overlay"]
        panels = [preview, Image.fromarray(target_overlay), Image.fromarray(overlay)]
        for index, (label, panel) in enumerate(zip(labels, panels)):
            x = index * 512
            draw.text((x + 14, 10), label, fill="#152B40")
            canvas.paste(panel, (x, 36))
        canvas.save(examples / f"test_{photo_id}.png")
    print(f"Saved curves and five held-out overlays under {EXPERIMENT}")


if __name__ == "__main__":
    main()
