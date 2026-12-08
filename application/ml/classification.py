"""
InfraScan Milestone 2 - Task 3: Baseline Crack Classification
Classifies concrete infrastructure images as Cracked (Positive) or Uncracked (Negative).
Uses a balanced pilot subset of 200 images, MobileNetV2 transfer learning, and calculates
accuracy, precision, recall, F1-score, and confusion matrix.
"""

from pathlib import Path
from typing import Dict, Any, Union, Tuple, List, Optional
import json
import random
import subprocess
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms, models
from PIL import Image
import numpy as np
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATASETS_DIR = PROJECT_ROOT / "datasets"
SAMPLE_DIR = BASE_DIR / "data" / "classification_sample"
MODELS_DIR = BASE_DIR / "models"
OUTPUTS_DIR = BASE_DIR / "outputs"

MODELS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_WEIGHTS_PATH = MODELS_DIR / "crack_classifier.pth"
CLASSES_PATH = MODELS_DIR / "classification_classes.json"
REPORT_PATH = OUTPUTS_DIR / "classification_report.json"

CLASS_NAMES = ["Uncracked", "Cracked"]


class ConcreteCrackDataset(Dataset):
    """
    Dataset loader for concrete crack classification splits.
    """
    def __init__(self, file_list: List[Tuple[Path, int]], transform=None):
        self.file_list = file_list
        self.transform = transform

    def __len__(self):
        return len(self.file_list)

    def __getitem__(self, idx):
        img_path, label = self.file_list[idx]
        with Image.open(img_path) as img:
            img = img.convert("RGB")
            if self.transform:
                img = self.transform(img)
        return img, torch.tensor(label, dtype=torch.long)


def prepare_classification_dataset(
    sample_size_per_class: int = 100,
    random_seed: int = 42
) -> Dict[str, List[Tuple[Path, int]]]:
    """
    Extracts a balanced, deterministic pilot subset from the RAR archive
    and returns train (70%), val (15%), and test (15%) splits.
    """
    rar_path = DATASETS_DIR / "concretecrack" / "Concrete Crack Images for Classification.rar"
    if not rar_path.exists():
        raise FileNotFoundError(f"Concrete crack RAR archive not found at: {rar_path}")

    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    pos_dir = SAMPLE_DIR / "Positive"
    neg_dir = SAMPLE_DIR / "Negative"

    # Select explicit archive members so stale files in the sample cache cannot
    # silently change the dataset used by a run.
    rng = random.Random(random_seed)
    all_indices = list(range(1, 10001))
    rng.shuffle(all_indices)
    chosen_indices = sorted(all_indices[:sample_size_per_class])
    expected = {
        1: [(pos_dir / f"{i:05d}.jpg", 1) for i in chosen_indices],
        0: [(neg_dir / f"{i:05d}.jpg", 0) for i in chosen_indices],
    }
    missing = [f"{folder}/{i:05d}.jpg" for folder in ("Positive", "Negative")
               for i in chosen_indices
               if not (SAMPLE_DIR / folder / f"{i:05d}.jpg").is_file()]
    if missing:
        print(f"Extracting deterministic pilot sample ({sample_size_per_class} per class)...")
        cmd = ["tar", "-xf", str(rar_path), "-C", str(SAMPLE_DIR)] + missing
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"tar extraction failed: {res.stderr}")

    pos_samples = expected[1]
    neg_samples = expected[0]
    absent = [str(path) for path, _ in pos_samples + neg_samples if not path.is_file()]
    if absent:
        raise RuntimeError(f"Classification sample is incomplete ({len(absent)} expected files are missing).")

    # Deterministic split: 70% train, 15% val, 15% test
    # Shuffle each class independently before slicing; otherwise sorted archive
    # IDs make the held-out examples a contiguous numeric range.
    rng = random.Random(random_seed)
    rng.shuffle(pos_samples)
    rng.shuffle(neg_samples)
    n = sample_size_per_class
    n_train = int(n * 0.70)
    n_val = int(n * 0.15)

    train_files = neg_samples[:n_train] + pos_samples[:n_train]
    val_files = neg_samples[n_train:n_train + n_val] + pos_samples[n_train:n_train + n_val]
    test_files = neg_samples[n_train + n_val:] + pos_samples[n_train + n_val:]

    rng = random.Random(random_seed)
    rng.shuffle(train_files)
    rng.shuffle(val_files)
    rng.shuffle(test_files)

    print(f"Classification splits created: {len(train_files)} train, {len(val_files)} val, {len(test_files)} test.")
    return {"train": train_files, "val": val_files, "test": test_files}


def build_classifier_model(num_classes: int = 2, pretrained: bool = True) -> nn.Module:
    """
    Builds MobileNetV2 with custom 2-class classification head.
    """
    pretrained_loaded = False
    if pretrained:
        try:
            model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.DEFAULT)
            pretrained_loaded = True
            # Freeze initial feature extraction layers for stable few-epoch transfer learning
            for param in model.features[:-4].parameters():
                param.requires_grad = False
        except Exception as e:
            print(f"Pretrained weights unavailable ({e}); initializing MobileNetV2 without pretraining.")
            model = models.mobilenet_v2(weights=None)
    else:
        # Loading a complete trained state dict needs only the architecture;
        # avoid an unnecessary network fetch before restoring checkpoint data.
        model = models.mobilenet_v2(weights=None)

    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(
        nn.Dropout(p=0.2),
        nn.Linear(in_features, num_classes)
    )
    model.infrascan_pretrained_loaded = pretrained_loaded
    return model


def get_transforms():
    train_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(10),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    eval_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    return train_transform, eval_transform


def train_classifier(
    epochs: int = 2,
    batch_size: int = 16,
    lr: float = 0.001
) -> Dict[str, Any]:
    """
    Trains the baseline crack classifier for 1-2 epochs on CPU and saves model weights.
    """
    device = torch.device("cpu")
    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)
    print(f"Training crack classifier on: {device}")

    splits = prepare_classification_dataset(sample_size_per_class=100, random_seed=42)
    train_tf, eval_tf = get_transforms()

    train_ds = ConcreteCrackDataset(splits["train"], transform=train_tf)
    val_ds = ConcreteCrackDataset(splits["val"], transform=eval_tf)
    test_ds = ConcreteCrackDataset(splits["test"], transform=eval_tf)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False)

    model = build_classifier_model(num_classes=2).to(device)
    pretrained_loaded = model.infrascan_pretrained_loaded
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=lr)

    training_history = []

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * images.size(0)
            _, preds = torch.max(outputs, 1)
            correct += (preds == labels).sum().item()
            total += labels.size(0)

        epoch_loss = running_loss / max(total, 1)
        epoch_acc = correct / max(total, 1)

        # Validation
        model.eval()
        val_loss = 0.0
        val_correct = 0
        val_total = 0

        with torch.no_grad():
            for images, labels in val_loader:
                images, labels = images.to(device), labels.to(device)
                outputs = model(images)
                loss = criterion(outputs, labels)
                val_loss += loss.item() * images.size(0)
                _, preds = torch.max(outputs, 1)
                val_correct += (preds == labels).sum().item()
                val_total += labels.size(0)

        val_epoch_loss = val_loss / max(val_total, 1)
        val_epoch_acc = val_correct / max(val_total, 1)

        print(
            f"Epoch {epoch}/{epochs} | "
            f"Train Loss: {epoch_loss:.4f}, Train Acc: {epoch_acc * 100:.1f}% | "
            f"Val Loss: {val_epoch_loss:.4f}, Val Acc: {val_epoch_acc * 100:.1f}%"
        )
        training_history.append({
            "epoch": epoch,
            "train_loss": round(epoch_loss, 4),
            "train_acc": round(epoch_acc, 4),
            "val_loss": round(val_epoch_loss, 4),
            "val_acc": round(val_epoch_acc, 4)
        })

    # Save model weights and class labels
    torch.save(model.state_dict(), MODEL_WEIGHTS_PATH)
    with open(CLASSES_PATH, "w", encoding="utf-8") as f:
        json.dump({"0": "Uncracked", "1": "Cracked"}, f, indent=2)
    print(f"Model saved to: {MODEL_WEIGHTS_PATH}")

    # Evaluate on test split
    print("\nEvaluating classifier on unseen test set...")
    model.eval()
    all_preds = []
    all_targets = []

    with torch.no_grad():
        for images, labels in test_loader:
            images = images.to(device)
            outputs = model(images)
            _, preds = torch.max(outputs, 1)
            all_preds.extend(preds.cpu().numpy().tolist())
            all_targets.extend(labels.numpy().tolist())

    acc = float(accuracy_score(all_targets, all_preds))
    precision, recall, f1, _ = precision_recall_fscore_support(
        all_targets, all_preds, average="binary", zero_division=0
    )
    cm = confusion_matrix(all_targets, all_preds).tolist()

    report = {
        "model_name": "MobileNetV2 Transfer Learning",
        "dataset": "Concrete Crack Classification (Pilot)",
        "sample_size": {
            "total": len(splits["train"]) + len(splits["val"]) + len(splits["test"]),
            "train": len(splits["train"]),
            "validation": len(splits["val"]),
            "test": len(splits["test"])
        },
        "epochs": epochs,
        "batch_size": batch_size,
        "learning_rate": lr,
        "metrics": {
            "accuracy": round(acc, 4),
            "precision": round(float(precision), 4),
            "recall": round(float(recall), 4),
            "f1_score": round(float(f1), 4),
            "confusion_matrix": cm
        },
        "training_history": training_history,
        "classes": {"0": "Uncracked", "1": "Cracked"},
        "random_seed": 42,
        "pretrained_initialization_loaded": pretrained_loaded,
        "test_predictions": [
            {
                "file": p.relative_to(SAMPLE_DIR).as_posix(),
                "target": int(target),
                "prediction": int(prediction)
            }
            for (p, target), prediction in zip(splits["test"], all_preds)
        ],
        "split_file_ids": {
            name: [p.relative_to(SAMPLE_DIR).as_posix() for p, _ in entries]
            for name, entries in splits.items()
        }
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=" * 60)
    print("CLASSIFICATION EVALUATION METRICS")
    print("=" * 60)
    print(f"Accuracy  : {acc * 100:.2f}%")
    print(f"Precision : {precision:.4f}")
    print(f"Recall    : {recall:.4f}")
    print(f"F1-Score  : {f1:.4f}")
    print(f"Confusion Matrix [TN, FP; FN, TP]: {cm}")
    print(f"Report saved to: {REPORT_PATH}")
    print("=" * 60)

    return report


# Singleton inference loader
_CACHED_MODEL: Optional[nn.Module] = None


def load_classifier() -> Optional[nn.Module]:
    """Loads and caches trained classifier in memory."""
    global _CACHED_MODEL
    if _CACHED_MODEL is not None:
        return _CACHED_MODEL

    if not MODEL_WEIGHTS_PATH.exists():
        return None

    try:
        model = build_classifier_model(num_classes=2, pretrained=False)
        model.load_state_dict(torch.load(MODEL_WEIGHTS_PATH, map_location="cpu", weights_only=True))
        model.eval()
        _CACHED_MODEL = model
        return _CACHED_MODEL
    except Exception as e:
        print(f"Error loading crack classifier weights: {e}")
        return None


def predict_crack(image_input: Union[str, Path, Image.Image]) -> Dict[str, Any]:
    """
    Inference endpoint for single image crack classification.
    """
    model = load_classifier()
    if model is None:
        return {
            "task": "crack_presence",
            "task_label": "Binary crack presence classification",
            "model_name": "MobileNetV2",
            "prediction": "Unavailable",
            "class_id": -1,
            "confidence": 0.0,
            "probabilities": {"Uncracked": 0.0, "Cracked": 0.0},
            "error": "Trained classification model weights not found."
        }

    if isinstance(image_input, (str, Path)):
        with Image.open(image_input) as img:
            pil_img = img.convert("RGB")
    elif isinstance(image_input, Image.Image):
        pil_img = image_input.convert("RGB")
    else:
        raise ValueError(f"Unsupported image input type: {type(image_input)}")

    _, eval_tf = get_transforms()
    tensor = eval_tf(pil_img).unsqueeze(0)

    with torch.no_grad():
        logits = model(tensor)
        probs = torch.softmax(logits, dim=1)[0].numpy()
        pred_id = int(np.argmax(probs))
        confidence = float(probs[pred_id])

    return {
        "task": "crack_presence",
        "task_label": "Binary crack presence classification",
        "model_name": "MobileNetV2",
        "prediction": CLASS_NAMES[pred_id],
        "class_id": pred_id,
        "confidence": round(confidence, 4),
        "probabilities": {
            "Uncracked": round(float(probs[0]), 4),
            "Cracked": round(float(probs[1]), 4)
        }
    }


def main():
    train_classifier(epochs=2, batch_size=16)


if __name__ == "__main__":
    main()
