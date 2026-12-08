import csv
import random
from pathlib import Path
from collections import Counter

import numpy as np
from PIL import Image, ImageOps

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision.models import resnet18


# ---------------- CONFIGURATION ----------------

ROOT = Path.cwd()
INDEX_FILE = ROOT / "backend/model_training/rdd2022_classification_index.csv"
MODEL_DIR = ROOT / "backend/models"
HISTORY_FILE = ROOT / "backend/model_training/crack_type_training_history.csv"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

CHECKPOINT = MODEL_DIR / "rdd2022_crack_type_resnet18.pth"

IMAGE_SIZE = 128
BATCH_SIZE = 32
EPOCHS = 5
LEARNING_RATE = 0.0003
NUM_WORKERS = 0
SEED = 42

CLASS_NAMES = [
    "Longitudinal Crack",
    "Transverse Crack",
    "Alligator Crack",
    "Pothole"
]

NUM_CLASSES = len(CLASS_NAMES)

torch.manual_seed(SEED)
np.random.seed(SEED)
random.seed(SEED)

torch.set_num_threads(4)

DEVICE = torch.device("cpu")

print("Device:", DEVICE)
print("Image size:", IMAGE_SIZE)
print("Batch size:", BATCH_SIZE)
print("Epochs:", EPOCHS)


# ---------------- DATASET ----------------

class CrackCropDataset(Dataset):

    def __init__(self, csv_path, split):

        self.samples = []

        with open(csv_path, "r", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            for row in reader:
                if row["split"] == split:
                    self.samples.append(row)

        self.mean = torch.tensor(
            [0.485, 0.456, 0.406]
        ).view(3, 1, 1)

        self.std = torch.tensor(
            [0.229, 0.224, 0.225]
        ).view(3, 1, 1)

        print(f"{split.upper()} samples:", len(self.samples))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):

        row = self.samples[index]

        image_path = ROOT / row["image_path"]

        with Image.open(image_path) as source:
            image = source.convert("RGB")

        image_width, image_height = image.size

        xc = float(row["x_center"])
        yc = float(row["y_center"])
        bw = float(row["width"])
        bh = float(row["height"])

        # Convert normalized YOLO coordinates to pixels.
        center_x = xc * image_width
        center_y = yc * image_height

        box_width = bw * image_width
        box_height = bh * image_height

        # Add context around the damage bounding box.
        pad_x = max(box_width * 0.15, 4)
        pad_y = max(box_height * 0.15, 4)

        x1 = max(0, int(center_x - box_width / 2 - pad_x))
        y1 = max(0, int(center_y - box_height / 2 - pad_y))

        x2 = min(image_width, int(center_x + box_width / 2 + pad_x))
        y2 = min(image_height, int(center_y + box_height / 2 + pad_y))

        # Avoid empty or extremely small crops.
        if x2 <= x1:
            x2 = min(image_width, x1 + 1)

        if y2 <= y1:
            y2 = min(image_height, y1 + 1)

        crop = image.crop((x1, y1, x2, y2))

        # Preserve aspect ratio and pad to a square.
        crop = ImageOps.pad(
            crop,
            (IMAGE_SIZE, IMAGE_SIZE),
            method=Image.Resampling.BILINEAR,
            color=(0, 0, 0)
        )

        array = np.asarray(crop, dtype=np.float32) / 255.0

        tensor = torch.from_numpy(array).permute(2, 0, 1)

        tensor = (tensor - self.mean) / self.std

        label = int(row["class_id"])

        return tensor, label


# ---------------- METRICS ----------------

def calculate_metrics(all_labels, all_predictions):

    matrix = np.zeros(
        (NUM_CLASSES, NUM_CLASSES),
        dtype=np.int64
    )

    for actual, predicted in zip(all_labels, all_predictions):
        matrix[actual, predicted] += 1

    accuracy = np.trace(matrix) / max(matrix.sum(), 1)

    precisions = []
    recalls = []
    f1_scores = []

    for class_id in range(NUM_CLASSES):

        tp = matrix[class_id, class_id]

        fp = matrix[:, class_id].sum() - tp
        fn = matrix[class_id, :].sum() - tp

        precision = tp / max(tp + fp, 1)
        recall = tp / max(tp + fn, 1)

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall > 0 else 0
        )

        precisions.append(precision)
        recalls.append(recall)
        f1_scores.append(f1)

    return {
        "accuracy": accuracy,
        "precision": float(np.mean(precisions)),
        "recall": float(np.mean(recalls)),
        "macro_f1": float(np.mean(f1_scores)),
        "matrix": matrix,
        "class_precision": precisions,
        "class_recall": recalls,
        "class_f1": f1_scores
    }


# ---------------- EVALUATION ----------------

def evaluate(model, loader, criterion):

    model.eval()

    total_loss = 0
    all_labels = []
    all_predictions = []

    with torch.no_grad():

        for images, labels in loader:

            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            outputs = model(images)

            loss = criterion(outputs, labels)

            total_loss += loss.item() * labels.size(0)

            predictions = outputs.argmax(dim=1)

            all_labels.extend(labels.cpu().tolist())
            all_predictions.extend(predictions.cpu().tolist())

    metrics = calculate_metrics(
        all_labels,
        all_predictions
    )

    metrics["loss"] = total_loss / len(loader.dataset)

    return metrics


# ---------------- MAIN TRAINING ----------------

def main():

    train_dataset = CrackCropDataset(INDEX_FILE, "train")
    val_dataset = CrackCropDataset(INDEX_FILE, "val")
    test_dataset = CrackCropDataset(INDEX_FILE, "test")

    if not train_dataset.samples or not val_dataset.samples or not test_dataset.samples:
        raise RuntimeError("One or more dataset splits are empty.")

    train_counts = Counter(
        int(row["class_id"]) for row in train_dataset.samples
    )

    class_weights = torch.tensor(
        [
            len(train_dataset) / (NUM_CLASSES * train_counts[i])
            for i in range(NUM_CLASSES)
        ],
        dtype=torch.float32
    )

    print("\nClass counts:", dict(train_counts))
    print("Class weights:", class_weights.tolist())

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=NUM_WORKERS
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=NUM_WORKERS
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=NUM_WORKERS
    )

    model = resnet18(weights=None)

    model.fc = nn.Linear(
        model.fc.in_features,
        NUM_CLASSES
    )

    model = model.to(DEVICE)

    criterion = nn.CrossEntropyLoss(
        weight=class_weights.to(DEVICE)
    )

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=0.0001
    )

    best_val_f1 = -1
    history = []

    print("\n===== STARTING TRAINING =====")

    for epoch in range(EPOCHS):

        model.train()

        total_loss = 0
        correct = 0
        total = 0

        for batch_index, (images, labels) in enumerate(train_loader):

            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            optimizer.zero_grad()

            outputs = model(images)

            loss = criterion(outputs, labels)

            loss.backward()

            optimizer.step()

            total_loss += loss.item() * labels.size(0)

            predictions = outputs.argmax(dim=1)

            correct += (predictions == labels).sum().item()
            total += labels.size(0)

            if (batch_index + 1) % 200 == 0:
                print(
                    f"Epoch {epoch + 1}/{EPOCHS} | "
                    f"Batch {batch_index + 1}/{len(train_loader)}"
                )

        train_loss = total_loss / total
        train_accuracy = correct / total

        val_metrics = evaluate(
            model,
            val_loader,
            criterion
        )

        print(f"\nEpoch {epoch + 1}/{EPOCHS}")
        print(f"Train Loss: {train_loss:.4f}")
        print(f"Train Accuracy: {train_accuracy:.4f}")
        print(f"Validation Loss: {val_metrics['loss']:.4f}")
        print(f"Validation Accuracy: {val_metrics['accuracy']:.4f}")
        print(f"Validation Precision: {val_metrics['precision']:.4f}")
        print(f"Validation Recall: {val_metrics['recall']:.4f}")
        print(f"Validation Macro F1: {val_metrics['macro_f1']:.4f}")

        history.append({
            "epoch": epoch + 1,
            "train_loss": train_loss,
            "train_accuracy": train_accuracy,
            "val_loss": val_metrics["loss"],
            "val_accuracy": val_metrics["accuracy"],
            "val_precision": val_metrics["precision"],
            "val_recall": val_metrics["recall"],
            "val_macro_f1": val_metrics["macro_f1"]
        })

        if val_metrics["macro_f1"] > best_val_f1:

            best_val_f1 = val_metrics["macro_f1"]

            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": CLASS_NAMES,
                "image_size": IMAGE_SIZE,
                "best_epoch": epoch + 1,
                "validation_macro_f1": best_val_f1
            }, CHECKPOINT)

            print("Best model checkpoint saved.")

    # Save training history.
    with open(HISTORY_FILE, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(history[0].keys())
        )

        writer.writeheader()
        writer.writerows(history)

    # Load the best validation checkpoint.
    checkpoint = torch.load(
        CHECKPOINT,
        map_location=DEVICE,
        weights_only=False
    )

    model.load_state_dict(checkpoint["model_state_dict"])

    print("\n===== FINAL TEST EVALUATION =====")

    test_metrics = evaluate(
        model,
        test_loader,
        criterion
    )

    print(f"Best Epoch: {checkpoint['best_epoch']}")
    print(f"Test Loss: {test_metrics['loss']:.4f}")
    print(f"Test Accuracy: {test_metrics['accuracy']:.4f}")
    print(f"Test Macro Precision: {test_metrics['precision']:.4f}")
    print(f"Test Macro Recall: {test_metrics['recall']:.4f}")
    print(f"Test Macro F1: {test_metrics['macro_f1']:.4f}")

    print("\nConfusion Matrix:")
    print(test_metrics["matrix"])

    print("\nPer-class results:")

    for i, name in enumerate(CLASS_NAMES):

        print(
            f"{name}: "
            f"Precision={test_metrics['class_precision'][i]:.4f}, "
            f"Recall={test_metrics['class_recall'][i]:.4f}, "
            f"F1={test_metrics['class_f1'][i]:.4f}"
        )

    print("\nModel saved:", CHECKPOINT)
    print("Training history saved:", HISTORY_FILE)


if __name__ == "__main__":
    main()
