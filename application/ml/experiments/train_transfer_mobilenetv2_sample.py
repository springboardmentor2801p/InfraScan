"""Isolated transfer-learning trial; never writes the production checkpoint."""
from __future__ import annotations

import csv
import hashlib
import json
import random
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from torch import nn
from torch.utils.data import DataLoader
from torchvision import models

from train_local_mobilenetv2 import CLASS_NAMES, SEED, CrackDataset, grouped_split, inventory
from torchvision import transforms


BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "classification_sample"
OUT = BASE / "outputs" / "experiments" / "mobilenetv2_transfer_sample_20261128"
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite experiment directory: {OUT}")
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    torch.set_num_threads(min(4, torch.get_num_threads()))

    records = inventory(DATA)
    splits, duplicate_groups = grouped_split(records)
    counts = {name: {"Uncracked": sum(r["label"] == 0 for r in rows),
                     "Cracked": sum(r["label"] == 1 for r in rows)}
              for name, rows in splits.items()}
    if any(not splits[n] for n in ("train", "validation", "test")):
        raise ValueError("A non-empty train/validation/test split is required")

    train_tf = transforms.Compose([
        transforms.Resize((224, 224)), transforms.RandomHorizontalFlip(),
        transforms.ToTensor(), transforms.Normalize(MEAN, STD),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((224, 224)), transforms.ToTensor(), transforms.Normalize(MEAN, STD),
    ])
    generator = torch.Generator().manual_seed(SEED)
    train = DataLoader(CrackDataset(splits["train"], train_tf), batch_size=16,
                       shuffle=True, generator=generator, num_workers=0)
    evals = {key: DataLoader(CrackDataset(splits[key], eval_tf), batch_size=16,
                             shuffle=False, num_workers=0)
             for key in ("validation", "test")}

    weights = models.MobileNet_V2_Weights.DEFAULT
    pretrained = models.mobilenet_v2(weights=weights)
    weights_file = Path(torch.hub.get_dir()) / "checkpoints" / Path(weights.url).name
    weights_file_hash = hashlib.sha256(weights_file.read_bytes()).hexdigest()
    pretrained_hash = hashlib.sha256(weights.get_state_dict(progress=False)["features.0.0.weight"].cpu().numpy().tobytes()).hexdigest()
    input_features = pretrained.classifier[1].in_features
    for parameter in pretrained.features.parameters():
        parameter.requires_grad = False
    pretrained.classifier = nn.Sequential(nn.Dropout(0.2), nn.Linear(input_features, 2))
    model = pretrained.cpu()
    optimizer = torch.optim.AdamW(model.classifier.parameters(), lr=0.001, weight_decay=0.01)
    loss_fn = nn.CrossEntropyLoss()

    def evaluate(loader):
        model.eval()
        losses, labels_all, preds_all = 0.0, [], []
        with torch.no_grad():
            for images, labels in loader:
                logits = model(images)
                losses += loss_fn(logits, labels).item() * len(labels)
                labels_all.extend(labels.tolist())
                preds_all.extend(logits.argmax(1).tolist())
        return losses / len(labels_all), accuracy_score(labels_all, preds_all), labels_all, preds_all

    history, best_loss, best_epoch, best_state = [], float("inf"), 0, None
    max_epochs = 12
    for epoch in range(1, max_epochs + 1):
        model.train()
        loss_sum, correct, total = 0.0, 0, 0
        for images, labels in train:
            optimizer.zero_grad(set_to_none=True)
            logits = model(images)
            loss = loss_fn(logits, labels)
            loss.backward()
            optimizer.step()
            loss_sum += loss.item() * len(labels)
            correct += int((logits.argmax(1) == labels).sum())
            total += len(labels)
        val_loss, val_acc, _, _ = evaluate(evals["validation"])
        row = {"epoch": epoch, "train_loss": loss_sum / total,
               "train_accuracy": correct / total, "validation_loss": val_loss,
               "validation_accuracy": val_acc}
        history.append(row)
        print(json.dumps(row))
        if val_loss < best_loss:
            best_loss, best_epoch = val_loss, epoch
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        elif epoch - best_epoch >= 4:
            break

    assert best_state is not None
    model.load_state_dict(best_state)
    test_loss, _, y_true, y_pred = evaluate(evals["test"])
    metrics = {
        "test_size": len(y_true), "test_loss": test_loss,
        "accuracy": accuracy_score(y_true, y_pred),
        "class_names": CLASS_NAMES,
        "class_wise": classification_report(y_true, y_pred, labels=[0, 1],
                                             target_names=CLASS_NAMES, output_dict=True,
                                             zero_division=0),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
    }
    OUT.mkdir(parents=True, exist_ok=False)
    checkpoint = OUT / "mobilenetv2_transfer_candidate.pth"
    torch.save(model.state_dict(), checkpoint)
    manifest = {"dataset_root_label": "ml/data/classification_sample",
                "dataset_sha256": {r["relative_path"]: r["sha256"] for r in records},
                "split_seed": SEED, "split_counts": counts,
                "duplicate_groups_kept_together": duplicate_groups,
                "splits": {key: [r["relative_path"] for r in rows] for key, rows in splits.items()}}
    config = {"architecture": "torchvision MobileNetV2", "initialization": "torchvision DEFAULT ImageNet weights",
              "initial_weights_file": weights_file.name, "initial_weights_file_sha256": weights_file_hash,
              "initial_weights_sha256_tensor_features.0.0.weight": pretrained_hash,
              "training_mode": "frozen feature extractor; train classification head only",
              "seed": SEED, "max_epochs": max_epochs, "early_stopping_patience": 4,
              "best_epoch": best_epoch, "batch_size": 16, "optimizer": "AdamW",
              "learning_rate": 0.001, "weight_decay": 0.01, "device": "cpu",
              "input_size": [224, 224], "normalization_mean": MEAN, "normalization_std": STD,
              "augmentation": ["RandomHorizontalFlip"], "classes": {"0": "Uncracked", "1": "Cracked"},
              "test_used_for_model_selection": False,
              "source_limitation": "Only 200 local labeled images; original source lineage unavailable."}
    (OUT / "training_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (OUT / "split_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (OUT / "training_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
    (OUT / "held_out_evaluation.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (OUT / "test_predictions.json").write_text(json.dumps([
        {"file": row["relative_path"], "target": int(t), "prediction": int(p)}
        for row, t, p in zip(splits["test"], y_true, y_pred)], indent=2), encoding="utf-8")
    with (OUT / "training_history.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=history[0].keys())
        writer.writeheader()
        writer.writerows(history)
    digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    (OUT / "checkpoint_metadata.json").write_text(json.dumps({
        "path": checkpoint.name, "sha256": digest, "best_epoch": best_epoch,
        "production_checkpoint_modified": False}, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(OUT), "split_counts": counts,
                      "metrics": metrics, "checkpoint_sha256": digest}, indent=2))


if __name__ == "__main__":
    main()

