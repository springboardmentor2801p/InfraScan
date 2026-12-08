import os
import sys
import time
import json
import random
from pathlib import Path
from collections import defaultdict
import numpy as np
import cv2
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, WeightedRandomSampler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

# Ensure backend root is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.models_arch import CrackClassifierCNN
from app.ai.sdnet_dataset import SDNetClassificationDataset

# Deterministic seed for reproducible training
SEED = 42
torch.manual_seed(SEED)
np.random.seed(SEED)
random.seed(SEED)

WEIGHTS_DIR = BACKEND_DIR / "app" / "ai" / "weights"
WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR = BACKEND_DIR / "app" / "ai" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_SAVE_PATH = WEIGHTS_DIR / "sdnet_classifier_production.pth"
REPORT_SAVE_PATH = REPORTS_DIR / "sdnet_evaluation_report.json"


def evaluate_classifier(model, loader, device):
    model.eval()
    all_preds = []
    all_targets = []
    total_loss = 0.0
    criterion = nn.CrossEntropyLoss()

    with torch.no_grad():
        for imgs, labels in loader:
            imgs, labels = imgs.to(device), labels.to(device)
            logits = model(imgs)
            loss = criterion(logits, labels)
            total_loss += loss.item()

            preds = torch.argmax(logits, dim=1)
            all_preds.extend(preds.cpu().numpy().tolist())
            all_targets.extend(labels.cpu().numpy().tolist())

    acc = round(float(accuracy_score(all_targets, all_preds)), 4)
    prec = round(float(precision_score(all_targets, all_preds, pos_label=1, zero_division=0)), 4)
    rec = round(float(recall_score(all_targets, all_preds, pos_label=1, zero_division=0)), 4)
    f1 = round(float(f1_score(all_targets, all_preds, pos_label=1, zero_division=0)), 4)
    macro_f1 = round(float(f1_score(all_targets, all_preds, average="macro", zero_division=0)), 4)
    cm = confusion_matrix(all_targets, all_preds).tolist()

    return {
        "loss": round(total_loss / max(1, len(loader)), 4),
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "macro_f1": macro_f1,
        "confusion_matrix": cm,
        "sample_count": len(all_targets)
    }


def train_sdnet_pipeline(num_epochs: int = 5, batch_size: int = 64, lr: float = 1e-3, samples_per_epoch: int = 10000):
    print("=" * 80)
    print("   INFRASCAN MILESTONE 2: SDNET2018 CONCRETE CRACK CLASSIFICATION PIPELINE")
    print("=" * 80)
    print(f"Timestamp: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")
    print(f"Target Architecture: CrackClassifierCNN (4-Stage CNN with Adaptive Pooling)")
    print(f"Epochs: {num_epochs} | Batch Size: {batch_size} | Base LR: {lr}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Compute Device: {device}")

    # 1. Dataset Loaders
    print("\n--- [1/4] Loading SDNET2018 Stratified Splits ---")
    train_ds = SDNetClassificationDataset(split="train", img_size=(128, 128))
    val_ds = SDNetClassificationDataset(split="validation", img_size=(128, 128))
    test_ds = SDNetClassificationDataset(split="test", img_size=(128, 128))

    train_counts = train_ds.get_class_counts()
    val_counts = val_ds.get_class_counts()
    test_counts = test_ds.get_class_counts()

    print(f"  Training Split: {len(train_ds)} samples (Cracked={train_counts['Cracked']}, Non-cracked={train_counts['Non-cracked']})")
    print(f"  Validation Split: {len(val_ds)} samples (Cracked={val_counts['Cracked']}, Non-cracked={val_counts['Non-cracked']})")
    print(f"  Holdout Test Split: {len(test_ds)} samples (Cracked={test_counts['Cracked']}, Non-cracked={test_counts['Non-cracked']})")

    # Balanced Sampler for Training to address severe 1:5.6 class imbalance
    labels = train_ds.df["label_id"].values
    class_sample_counts = np.bincount(labels)
    class_weights = 1.0 / class_sample_counts
    sample_weights = class_weights[labels]
    sampler = WeightedRandomSampler(
        weights=torch.DoubleTensor(sample_weights),
        num_samples=min(samples_per_epoch, len(train_ds)),
        replacement=True
    )

    train_loader = DataLoader(train_ds, batch_size=batch_size, sampler=sampler, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    # 2. Model Initialization
    model = CrackClassifierCNN(in_channels=3, num_classes=2)
    model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', factor=0.5, patience=2)

    # 3. Training Loop
    print("\n--- [2/4] Starting Formal Multi-Epoch Training with Balanced Sampling ---")
    history = []
    best_val_f1 = -1.0
    start_time = time.time()

    for epoch in range(1, num_epochs + 1):
        epoch_start = time.time()
        model.train()
        running_train_loss = 0.0

        for imgs, lbls in train_loader:
            imgs, lbls = imgs.to(device), lbls.to(device)
            optimizer.zero_grad()
            logits = model(imgs)
            loss = criterion(logits, lbls)
            loss.backward()
            optimizer.step()
            running_train_loss += loss.item()

        avg_train_loss = running_train_loss / len(train_loader)

        # Validation Pass
        val_metrics = evaluate_classifier(model, val_loader, device)
        scheduler.step(val_metrics["macro_f1"])
        current_lr = optimizer.param_groups[0]['lr']
        epoch_duration = time.time() - epoch_start

        epoch_record = {
            "epoch": epoch,
            "train_loss": round(avg_train_loss, 4),
            "val_loss": val_metrics["loss"],
            "val_accuracy": val_metrics["accuracy"],
            "val_precision": val_metrics["precision"],
            "val_recall": val_metrics["recall"],
            "val_f1": val_metrics["f1"],
            "val_macro_f1": val_metrics["macro_f1"],
            "lr": current_lr,
            "duration_seconds": round(epoch_duration, 1)
        }
        history.append(epoch_record)

        print(
            f"Epoch [{epoch:02d}/{num_epochs:02d}] "
            f"Train Loss: {avg_train_loss:.4f} | "
            f"Val Loss: {val_metrics['loss']:.4f} | "
            f"Val Acc: {val_metrics['accuracy']:.4f} | "
            f"Val F1: {val_metrics['f1']:.4f} | "
            f"Val Macro-F1: {val_metrics['macro_f1']:.4f} | "
            f"Time: {epoch_duration:.1f}s"
        )

        # Checkpoint Best Model based on Macro F1
        if val_metrics["macro_f1"] > best_val_f1:
            best_val_f1 = val_metrics["macro_f1"]
            torch.save(model.state_dict(), MODEL_SAVE_PATH)
            print(f"  -> Checkpoint Saved (Best Val Macro-F1: {best_val_f1:.4f}) to {MODEL_SAVE_PATH.name}")

    total_training_time = round(time.time() - start_time, 2)
    print(f"\nTraining completed in {total_training_time:.1f}s (~{total_training_time/60:.2f} mins).")

    # 4. Final Evaluation on Isolated Test Split
    print(f"\n--- [3/4] Final Evaluation on Isolated SDNET Test Set ({len(test_ds)} Samples) ---")
    best_model = CrackClassifierCNN(in_channels=3, num_classes=2)
    best_model.load_state_dict(torch.load(MODEL_SAVE_PATH, map_location=device))
    best_model.to(device)

    overall_test = evaluate_classifier(best_model, test_loader, device)
    print(f"  Overall Accuracy:  {overall_test['accuracy']}")
    print(f"  Overall Precision: {overall_test['precision']}")
    print(f"  Overall Recall:    {overall_test['recall']}")
    print(f"  Overall F1-Score:  {overall_test['f1']}")
    print(f"  Macro F1-Score:    {overall_test['macro_f1']}")
    print(f"  Confusion Matrix [[TN, FP], [FN, TP]]: {overall_test['confusion_matrix']}")

    # Sub-domain breakdown (Decks, Pavements, Walls)
    domain_results = {}
    print("\n  Subdomain Performance Breakdown:")
    for area in ["Decks", "Pavements", "Walls"]:
        area_ds = SDNetClassificationDataset(split="test", areas=[area], img_size=(128, 128))
        area_loader = DataLoader(area_ds, batch_size=batch_size, shuffle=False)
        area_metrics = evaluate_classifier(best_model, area_loader, device)
        domain_results[area] = area_metrics
        print(f"    {area:<10}: Acc={area_metrics['accuracy']:.4f}, Prec={area_metrics['precision']:.4f}, Rec={area_metrics['recall']:.4f}, F1={area_metrics['f1']:.4f} ({len(area_ds)} samples)")

    # 5. Save Structured Evaluation Report
    print("\n--- [4/4] Writing Formal Evaluation Report ---")
    report = {
        "dataset_name": "SDNET2018-Concrete-Crack-Classification",
        "dataset_root": str(train_ds.root_dir),
        "manifest_path": str(train_ds.manifest_path),
        "architecture": "CrackClassifierCNN (4-Stage CNN with Adaptive Pooling)",
        "parameter_count": sum(p.numel() for p in model.parameters()),
        "training_device": str(device),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hyperparameters": {
            "epochs": num_epochs,
            "batch_size": batch_size,
            "learning_rate": lr,
            "samples_per_epoch": min(samples_per_epoch, len(train_ds)),
            "sampling_strategy": "WeightedRandomSampler (Inverse Class Frequency)",
            "optimizer": "AdamW",
            "image_size": [128, 128]
        },
        "split_counts": {
            "train": len(train_ds),
            "validation": len(val_ds),
            "test": len(test_ds),
            "excluded_duplicates": 15
        },
        "training_history": history,
        "best_validation_metrics": {
            "best_val_macro_f1": best_val_f1,
            "best_checkpoint": str(MODEL_SAVE_PATH.name)
        },
        "final_test_metrics": overall_test,
        "domain_breakdown": domain_results,
        "training_time_seconds": total_training_time
    }

    with open(REPORT_SAVE_PATH, "w") as f:
        json.dump(report, f, indent=2)

    print(f"Report saved to: {REPORT_SAVE_PATH}")
    print("=" * 80)
    return report

if __name__ == "__main__":
    epochs = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    batch_size = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    samples = int(sys.argv[3]) if len(sys.argv) > 3 else 6000
    train_sdnet_pipeline(num_epochs=epochs, batch_size=batch_size, samples_per_epoch=samples)
