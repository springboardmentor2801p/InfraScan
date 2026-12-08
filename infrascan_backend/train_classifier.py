import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, models, transforms
from pathlib import Path
import time

DATA_DIR = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan\Concrete Crack Images for Classification")
OUTPUT_DIR = Path("models_store")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
WEIGHTS_PATH = OUTPUT_DIR / "concrete_screening_resnet.pt"

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
BATCH_SIZE = 32
EPOCHS = 5
LEARNING_RATE = 1e-4

print("=" * 60)
print("TRAINING TIER-1 CONCRETE SCREENING CLASSIFIER")
print(f"Compute Device: {DEVICE}")
print(f"Dataset Source: {DATA_DIR}")
print("=" * 60)

# Data Preprocessing & Augmentations
train_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomVerticalFlip(),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

val_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

# Load Full Dataset (Expects 'Positive' and 'Negative' subdirectories)
full_dataset = datasets.ImageFolder(root=str(DATA_DIR), transform=train_transform)
print(f"Total samples indexed: {len(full_dataset)}")
print(f"Classes mapped       : {full_dataset.class_to_idx}")

# 85% Train / 15% Validation Split
val_size = int(0.15 * len(full_dataset))
train_size = len(full_dataset) - val_size
train_data, val_data = random_split(full_dataset, [train_size, val_size])

train_loader = DataLoader(train_data, batch_size=BATCH_SIZE, shuffle=True, num_workers=0)
val_loader = DataLoader(val_data, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

# Construct Transfer Learning Architecture
model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
num_features = model.classifier[3].in_features
model.classifier[3] = nn.Sequential(
    nn.Linear(num_features, 64),
    nn.ReLU(),
    nn.Dropout(0.2),
    nn.Linear(64, 2)
)
model.to(DEVICE)

criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)

# Training Loop
best_accuracy = 0.0

for epoch in range(1, EPOCHS + 1):
    start_time = time.time()
    model.train()
    running_loss = 0.0
    correct_train = 0
    total_train = 0

    for images, labels in train_loader:
        images, labels = images.to(DEVICE), labels.to(DEVICE)
        optimizer.zero_grad()
        outputs = model(images)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        running_loss += loss.item() * images.size(0)
        _, preds = torch.max(outputs, 1)
        correct_train += (preds == labels).sum().item()
        total_train += labels.size(0)

    epoch_loss = running_loss / total_train
    epoch_acc = correct_train / total_train

    # Validation Phase
    model.eval()
    val_loss = 0.0
    correct_val = 0
    total_val = 0

    with torch.no_grad():
        for images, labels in val_loader:
            images, labels = images.to(DEVICE), labels.to(DEVICE)
            outputs = model(images)
            loss = criterion(outputs, labels)
            val_loss += loss.item() * images.size(0)
            _, preds = torch.max(outputs, 1)
            correct_val += (preds == labels).sum().item()
            total_val += labels.size(0)

    val_accuracy = correct_val / total_val
    duration = time.time() - start_time

    print(f"Epoch [{epoch}/{EPOCHS}] ({duration:.1f}s) | "
          f"Train Loss: {epoch_loss:.4f} Acc: {epoch_acc*100:.2f}% | "
          f"Val Acc: {val_accuracy*100:.2f}%")

    if val_accuracy > best_accuracy:
        best_accuracy = val_accuracy
        torch.save(model.state_dict(), WEIGHTS_PATH)
        print(f"  --> Saved new best weights to {WEIGHTS_PATH} (Val Acc: {val_accuracy*100:.2f}%)")

print("\nTraining Complete.")
print(f"Best Validation Accuracy: {best_accuracy*100:.2f}%")