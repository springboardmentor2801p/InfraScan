import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split, Dataset
from torchvision import datasets, models, transforms
from pathlib import Path
import time
import os

# Configuration Paths
DATA_DIR = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan\Concrete Crack Images for Classification")
OUTPUT_DIR = Path("models_store")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
WEIGHTS_PATH = OUTPUT_DIR / "concrete_screening_resnet.pt"

# Device Configuration & CPU Optimizations
DEVICE = torch.device("cpu")  # Set explicitly to CPU as requested
BATCH_SIZE = 64  # Increased from 32 to maximize CPU core utilization cache reuse

# Dynamically safe thread allocation for CPU workers
# Leave 2 cores free for Windows system processes to prevent freezing
CPU_CORES = os.cpu_count() or 4
NUM_WORKERS = max(1, CPU_CORES - 2)

print("=" * 60)
print("TRAINING TIER-1 CONCRETE SCREENING CLASSIFIER (CPU OPTIMIZED)")
print(f"Compute Device      : {DEVICE}")
print(f"Dataset Source      : {DATA_DIR}")
print(f"Allocated CPU Cores : {NUM_WORKERS} workers")
print(f"Batch Size          : {BATCH_SIZE}")
print("=" * 60)

# Data Preprocessing Rules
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

# Custom Dataset Wrapper to apply separate transforms to Train & Validation splits
class OptimallyTransformedDataset(Dataset):
    def __init__(self, subset, transform):
        self.subset = subset
        self.transform = transform

    def __getitem__(self, index):
        image, label = self.subset[index]
        return self.transform(image), label

    def __len__(self):
        return len(self.subset)

# Load raw dataset without locking global transforms
raw_dataset = datasets.ImageFolder(root=str(DATA_DIR))
print(f"Total samples indexed: {len(raw_dataset)}")
print(f"Classes mapped       : {raw_dataset.class_to_idx}")

# Maintain exact 85% / 15% dataset split ratio
val_size = int(0.15 * len(raw_dataset))
train_size = len(raw_dataset) - val_size

# Set seed for deterministic split mapping consistency
generator = torch.Generator().manual_seed(42)
train_split, val_split = random_split(raw_dataset, [train_size, val_size], generator=generator)

# Wrap splits with their distinct target transformations
train_data = OptimallyTransformedDataset(train_split, train_transform)
val_data = OptimallyTransformedDataset(val_split, val_transform)

# Optimized DataLoaders for CPU: Enable multi-threading via num_workers
train_loader = DataLoader(
    train_data, 
    batch_size=BATCH_SIZE, 
    shuffle=True, 
    num_workers=NUM_WORKERS, 
    pin_memory=False  # pin_memory is turned off for pure CPU workloads to save RAM overhead
)

val_loader = DataLoader(
    val_data, 
    batch_size=BATCH_SIZE, 
    shuffle=False, 
    num_workers=NUM_WORKERS, 
    pin_memory=False
)

# Construct Architecture (Identical to your original version)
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
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)

# Training Engine
EPOCHS = 5
best_accuracy = 0.0

for epoch in range(1, EPOCHS + 1):
    start_time = time.time()
    
    # --- Training Loop ---
    model.train()
    running_loss = 0.0
    correct_train = 0
    total_train = 0

    for images, labels in train_loader:
        optimizer.zero_grad(set_to_none=True)  # Memory optimization: set_to_none=True saves memory bandwidth on CPU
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

    # --- Validation Loop ---
    model.eval()
    val_loss = 0.0
    correct_val = 0
    total_val = 0

    with torch.no_grad():
        for images, labels in val_loader:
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

    # Save model weights when validation accuracy increases
    if val_accuracy > best_accuracy:
        best_accuracy = val_accuracy
        torch.save(model.state_dict(), WEIGHTS_PATH)
        print(f"  --> Saved new best weights to {WEIGHTS_PATH} (Val Acc: {val_accuracy*100:.2f}%)")

print("\nTraining Complete.")
print(f"Best Validation Accuracy: {best_accuracy*100:.2f}%")
