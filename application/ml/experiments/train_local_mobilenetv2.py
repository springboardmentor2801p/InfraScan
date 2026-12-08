"""Reproducible, small-sample MobileNetV2 experiment.

This experiment never reads or overwrites the application's production
checkpoint. It trains from random initialization on the locally available
Negative/Positive labeled sample and writes into a new, versioned output dir.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms


SEED = 20261128
CLASS_DIRS = (("Negative", 0), ("Positive", 1))
CLASS_NAMES = ["Uncracked", "Cracked"]
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def dhash(path: Path) -> int:
    with Image.open(path) as image:
        pixels = np.asarray(image.convert("L").resize((9, 8), Image.Resampling.LANCZOS))
    return sum(1 << index for index, bit in enumerate((pixels[:, 1:] > pixels[:, :-1]).reshape(-1)) if bit)


def inventory(dataset_root: Path) -> list[dict]:
    records = []
    for folder, label in CLASS_DIRS:
        files = sorted(p for p in (dataset_root / folder).iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)
        for path in files:
            with Image.open(path) as image:
                image.verify()
            records.append({
                "path": path.resolve(), "relative_path": path.relative_to(dataset_root).as_posix(),
                "label": label, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "dhash": dhash(path),
            })
    if not records or {r["label"] for r in records} != {0, 1}:
        raise ValueError("Dataset must contain decodable images in Negative/ and Positive/ folders.")
    return records


def grouped_split(records: list[dict]) -> tuple[dict[str, list[dict]], list[list[str]]]:
    """Group exact and <=4-bit dHash neighbors before a deterministic split."""
    parent = list(range(len(records)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i, left in enumerate(records):
        for j in range(i + 1, len(records)):
            right = records[j]
            if left["sha256"] == right["sha256"] or (left["dhash"] ^ right["dhash"]).bit_count() <= 4:
                union(i, j)

    groups: dict[int, list[dict]] = defaultdict(list)
    for i, record in enumerate(records):
        groups[find(i)].append(record)
    grouped = list(groups.values())
    for group in grouped:
        if len({row["label"] for row in group}) != 1:
            raise ValueError("Exact/near-duplicate group crosses labels; resolve labels before training.")

    splits = {"train": [], "validation": [], "test": []}
    target_fraction = {"train": 0.70, "validation": 0.15, "test": 0.15}
    split_order = ("train", "validation", "test")
    for label in (0, 1):
        label_groups = [g for g in grouped if g[0]["label"] == label]
        rng = random.Random(SEED + label)
        rng.shuffle(label_groups)
        total = sum(map(len, label_groups))
        targets = {name: total * fraction for name, fraction in target_fraction.items()}
        counts = {name: 0 for name in splits}
        for group in label_groups:
            # Fill the largest remaining target first; never split a duplicate group.
            chosen = max(split_order, key=lambda name: (targets[name] - counts[name], -split_order.index(name)))
            splits[chosen].extend(group)
            counts[chosen] += len(group)
    for name in splits:
        splits[name].sort(key=lambda r: r["relative_path"])
    return splits, [[r["relative_path"] for r in group] for group in grouped if len(group) > 1]


class CrackDataset(Dataset):
    def __init__(self, rows: list[dict], transform):
        self.rows, self.transform = rows, transform

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        with Image.open(row["path"]) as image:
            tensor = self.transform(image.convert("RGB"))
        return tensor, row["label"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=Path(__file__).resolve().parents[1] / "data" / "classification_sample")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "outputs" / "experiments" / "mobilenetv2_local_sample_20261128")
    parser.add_argument("--epochs", type=int, default=3)
    args = parser.parse_args()
    dataset_root, output = args.dataset.resolve(), args.output.resolve()
    random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    torch.set_num_threads(min(4, torch.get_num_threads()))
    records = inventory(dataset_root)
    splits, duplicate_groups = grouped_split(records)
    counts = {name: {"Uncracked": sum(r["label"] == 0 for r in rows), "Cracked": sum(r["label"] == 1 for r in rows)} for name, rows in splits.items()}
    if any(not splits[name] for name in splits):
        raise ValueError("Each split must contain samples; provide more labeled images.")
    output.mkdir(parents=True, exist_ok=False)  # Refuse to overwrite any prior experiment.

    train_transform = transforms.Compose([
        transforms.Resize((224, 224)), transforms.RandomHorizontalFlip(), transforms.RandomRotation(10),
        transforms.ToTensor(), transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_transform = transforms.Compose([
        transforms.Resize((224, 224)), transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    generator = torch.Generator().manual_seed(SEED)
    train_loader = DataLoader(CrackDataset(splits["train"], train_transform), batch_size=16, shuffle=True, generator=generator, num_workers=0)
    eval_loaders = {name: DataLoader(CrackDataset(splits[name], eval_transform), batch_size=16, shuffle=False, num_workers=0) for name in ("validation", "test")}

    model = models.mobilenet_v2(weights=None)
    features = model.classifier[1].in_features
    model.classifier = nn.Sequential(nn.Dropout(0.2), nn.Linear(features, 2))
    device = torch.device("cpu")
    model.to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=0.01)
    loss_fn = nn.CrossEntropyLoss()
    history = []

    def evaluate(loader):
        model.eval(); total_loss = 0.0; truths = []; predictions = []
        with torch.no_grad():
            for images, labels in loader:
                logits = model(images.to(device)); labels = labels.to(device)
                total_loss += loss_fn(logits, labels).item() * len(labels)
                predictions.extend(logits.argmax(1).cpu().tolist()); truths.extend(labels.cpu().tolist())
        return total_loss / len(truths), accuracy_score(truths, predictions), truths, predictions

    for epoch in range(1, args.epochs + 1):
        model.train(); loss_total = 0.0; correct = 0; total = 0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad(set_to_none=True); logits = model(images); loss = loss_fn(logits, labels)
            loss.backward(); optimizer.step()
            loss_total += loss.item() * len(labels); correct += int((logits.argmax(1) == labels).sum()); total += len(labels)
        val_loss, val_accuracy, _, _ = evaluate(eval_loaders["validation"])
        history.append({"epoch": epoch, "train_loss": loss_total / total, "train_accuracy": correct / total,
                        "validation_loss": val_loss, "validation_accuracy": val_accuracy})
        print(f"epoch={epoch} train_loss={history[-1]['train_loss']:.5f} train_acc={history[-1]['train_accuracy']:.4f} val_loss={val_loss:.5f} val_acc={val_accuracy:.4f}")

    test_loss, _, y_true, y_pred = evaluate(eval_loaders["test"])
    precision, recall, f1, _ = precision_recall_fscore_support(y_true, y_pred, average=None, labels=[0, 1], zero_division=0)
    metrics = {"test_size": len(y_true), "test_loss": test_loss, "accuracy": accuracy_score(y_true, y_pred),
               "precision_macro": float(np.mean(precision)), "recall_macro": float(np.mean(recall)), "f1_macro": float(np.mean(f1)),
               "class_names": CLASS_NAMES,
               "class_wise": classification_report(y_true, y_pred, labels=[0, 1], target_names=CLASS_NAMES, output_dict=True, zero_division=0),
               "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist()}
    checkpoint = output / "mobilenetv2_local_sample.pth"
    torch.save(model.cpu().state_dict(), checkpoint)
    manifest = {"dataset_root_label": "ml/data/classification_sample", "dataset_sha256": {r["relative_path"]: r["sha256"] for r in records},
                "split_seed": SEED, "split_counts": counts, "duplicate_groups_kept_together": duplicate_groups,
                "splits": {name: [r["relative_path"] for r in rows] for name, rows in splits.items()}}
    config = {"architecture": "MobileNetV2", "initialization": "random (torchvision weights=None)", "training_mode": "from scratch",
              "seed": SEED, "epochs": args.epochs, "batch_size": 16, "optimizer": "AdamW", "learning_rate": 0.001,
              "weight_decay": 0.01, "device": "cpu", "input_size": [224, 224],
              "normalization_mean": [0.485, 0.456, 0.406], "normalization_std": [0.229, 0.224, 0.225],
              "augmentation": ["RandomHorizontalFlip", "RandomRotation(10 degrees)"], "classes": {"0": "Uncracked", "1": "Cracked"},
              "source_limitations": "Local class-folder sample; original dataset lineage was not independently documented."}
    (output / "training_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (output / "split_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (output / "training_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
    (output / "held_out_evaluation.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (output / "test_predictions.json").write_text(json.dumps([{"file": r["relative_path"], "target": t, "prediction": p} for r, t, p in zip(splits["test"], y_true, y_pred)], indent=2), encoding="utf-8")
    with (output / "training_history.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=history[0].keys()); writer.writeheader(); writer.writerows(history)
    checkpoint_sha = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    (output / "checkpoint_metadata.json").write_text(json.dumps({"path": checkpoint.name, "sha256": checkpoint_sha,
        "state_dict_saved_after_epoch": args.epochs, "production_checkpoint_modified": False}, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(output), "split_counts": counts, "metrics": {k: metrics[k] for k in ("test_size", "accuracy", "precision_macro", "recall_macro", "f1_macro", "confusion_matrix")}, "checkpoint_sha256": checkpoint_sha}))


if __name__ == "__main__":
    main()
