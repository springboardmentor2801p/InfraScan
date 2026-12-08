
import csv
import random
from pathlib import Path

import numpy as np
from PIL import Image

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_DIR = Path(__file__).resolve().parent

CSV_FILE = MODEL_DIR / "splits.csv"
MODEL_FILE = MODEL_DIR / "best_crack_model.pth"

IMAGE_SIZE = 128
BATCH_SIZE = 32
EPOCHS = 10
LEARNING_RATE = 0.001
RANDOM_STATE = 42

DEVICE = torch.device("cpu")

random.seed(RANDOM_STATE)
np.random.seed(RANDOM_STATE)
torch.manual_seed(RANDOM_STATE)


# --------------------------------------------------
# 2. DATASET CLASS
# --------------------------------------------------

class CrackDataset(Dataset):

    def __init__(self, csv_file, split):

        self.records = []

        with open(csv_file, "r", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                if row["split"] == split:
                    self.records.append(row)

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):

        record = self.records[index]

        image_path = BASE_DIR / record["image_path"]

        with Image.open(image_path) as image:
            image = image.convert("RGB")
            image = image.resize(
                (IMAGE_SIZE, IMAGE_SIZE),
                Image.Resampling.BILINEAR
            )

            image_array = np.asarray(
                image,
                dtype=np.float32
            ) / 255.0

        # Convert HWC to CHW
        image_tensor = torch.from_numpy(
            image_array.transpose(2, 0, 1).copy()
        )

        label = torch.tensor(
            int(record["label"]),
            dtype=torch.long
        )

        return image_tensor, label


# --------------------------------------------------
# 3. CNN MODEL
# --------------------------------------------------


class CrackCNN(nn.Module):

    def __init__(self):

        super().__init__()

        self.features = nn.Sequential(

            # Convolution Block 1
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),

            # Convolution Block 2
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2),

            # Convolution Block 3
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(2),

            # Convolution Block 4
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(),

            nn.AdaptiveAvgPool2d((1, 1))
        )

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.4),
            nn.Linear(256, 2)
        )

    def forward(self, x):

        x = self.features(x)
        x = self.classifier(x)

        return x

# --------------------------------------------------
# 4. EVALUATION FUNCTION
# --------------------------------------------------

def evaluate(model, loader, criterion):

    model.eval()

    total_loss = 0
    actual_labels = []
    predicted_labels = []

    with torch.no_grad():

        for images, labels in loader:

            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            outputs = model(images)

            loss = criterion(outputs, labels)

            total_loss += loss.item() * labels.size(0)

            predictions = torch.argmax(
                outputs,
                dim=1
            )

            actual_labels.extend(labels.cpu().numpy())
            predicted_labels.extend(predictions.cpu().numpy())

    average_loss = total_loss / len(loader.dataset)

    accuracy = accuracy_score(
        actual_labels,
        predicted_labels
    )

    precision = precision_score(
        actual_labels,
        predicted_labels,
        zero_division=0
    )

    recall = recall_score(
        actual_labels,
        predicted_labels,
        zero_division=0
    )

    f1 = f1_score(
        actual_labels,
        predicted_labels,
        zero_division=0
    )

    matrix = confusion_matrix(
        actual_labels,
        predicted_labels,
        labels=[0, 1]
    )

    return average_loss, accuracy, precision, recall, f1, matrix


# --------------------------------------------------
# 5. MAIN TRAINING FUNCTION
# --------------------------------------------------

def main():

    print("===== BASELINE CRACK CLASSIFICATION =====")
    print("Device:", DEVICE)

    train_dataset = CrackDataset(CSV_FILE, "train")
    val_dataset = CrackDataset(CSV_FILE, "validation")
    test_dataset = CrackDataset(CSV_FILE, "test")

    print("\nDataset sizes:")
    print("Training:", len(train_dataset))
    print("Validation:", len(val_dataset))
    print("Testing:", len(test_dataset))
    # Calculate the number of samples in each class
    train_labels = [
        int(record["label"])
        for record in train_dataset.records
    ]

    class_counts = np.bincount(train_labels, minlength=2)

    print("\nOriginal class distribution:")
    print("Non-Crack:", class_counts[0])
    print("Crack:", class_counts[1])

# Calculate weight for each class
    class_weights = 1.0 / class_counts

# Assign a sampling weight to every image
    sample_weights = [
        class_weights[label]
        for label in train_labels
    ]

    sampler = WeightedRandomSampler(
        weights=torch.DoubleTensor(sample_weights),
        num_samples=len(sample_weights),
        replacement=True
    )

# Balanced training DataLoader
    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        sampler=sampler,
        num_workers=0
    )
    

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    # Calculate class weights from training data
    # Standard loss because balanced sampling is being used
    criterion = nn.CrossEntropyLoss()

    model = CrackCNN().to(DEVICE)

   
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LEARNING_RATE
    )

    best_val_f1 = -1.0

    # Training loop
    for epoch in range(EPOCHS):

        model.train()

        running_loss = 0.0

        for images, labels in train_loader:

            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            optimizer.zero_grad()

            outputs = model(images)

            loss = criterion(outputs, labels)

            loss.backward()

            optimizer.step()

            running_loss += loss.item() * labels.size(0)

        train_loss = (
            running_loss / len(train_dataset)
        )

        (
            val_loss,
            val_accuracy,
            val_precision,
            val_recall,
            val_f1,
            _
        ) = evaluate(
            model,
            val_loader,
            criterion
        )

        print(
            f"\nEpoch [{epoch + 1}/{EPOCHS}]"
        )

        print(f"Training Loss   : {train_loss:.4f}")
        print(f"Validation Loss : {val_loss:.4f}")
        print(f"Validation Acc  : {val_accuracy:.4f}")
        print(f"Validation Prec : {val_precision:.4f}")
        print(f"Validation Rec  : {val_recall:.4f}")
        print(f"Validation F1   : {val_f1:.4f}")

        # Save the best model using validation F1
        if val_f1 > best_val_f1:

            best_val_f1 = val_f1

            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "image_size": IMAGE_SIZE,
                    "class_names": ["Non-Crack", "Crack"],
                    "best_validation_f1": best_val_f1,
                },
                MODEL_FILE
            )

            print("Best model checkpoint saved!")

    # --------------------------------------------------
    # 6. FINAL TEST EVALUATION
    # --------------------------------------------------

    print("\n===== FINAL TEST EVALUATION =====")

    checkpoint = torch.load(
        MODEL_FILE,
        map_location=DEVICE
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    (
        test_loss,
        test_accuracy,
        test_precision,
        test_recall,
        test_f1,
        matrix
    ) = evaluate(
        model,
        test_loader,
        criterion
    )

    print(f"Test Loss      : {test_loss:.4f}")
    print(f"Test Accuracy  : {test_accuracy:.4f}")
    print(f"Test Precision : {test_precision:.4f}")
    print(f"Test Recall    : {test_recall:.4f}")
    print(f"Test F1 Score  : {test_f1:.4f}")

    print("\nConfusion Matrix:")
    print(matrix)

    print("\nBest model saved at:")
    print(MODEL_FILE)


if __name__ == "__main__":
    main()
