from ultralytics import YOLO
from pathlib import Path
import shutil
import torch

YAML_CONFIG = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan\rdd_yolo_dataset\rdd_india.yaml")
MODELS_STORE = Path("models_store")
MODELS_STORE.mkdir(parents=True, exist_ok=True)
FINAL_WEIGHTS = MODELS_STORE / "rdd2022_yolov8n.pt"

print("=" * 60)
print("INFRASCAN: TRAINING YOLOV8 ON RDD2022 (CPU MEMORY OPTIMIZED)")
print(f"Dataset Config : {YAML_CONFIG}")
print(f"Target Output  : {FINAL_WEIGHTS}")
print("=" * 60)

# Check if CUDA (NVIDIA GPU) is available
device = 0 if torch.cuda.is_available() else "cpu"
print(f"Training Device: {device}")

# Load nano baseline model
model = YOLO("yolov8n.pt")

# Training hyperparameters tailored to avoid CPU RAM allocation limits
results = model.train(
    data=str(YAML_CONFIG),
    epochs=15,             # 15 epochs provides solid convergence for transfer learning
    imgsz=512,             # 512x512 keeps feature maps within standard RAM limits
    batch=4,               # Small batch size to eliminate 'not enough memory' crashes
    workers=0,             # Single thread loader to prevent duplicate memory usage
    cache=False,           # Stream directly from disk rather than caching to RAM
    device=device,
    project="runs_rdd",
    name="train_job",
    exist_ok=True,
    verbose=True
)

# Export the trained best weights
best_weights_path = Path("runs_rdd") / "train_job" / "weights" / "best.pt"
if best_weights_path.exists():
    shutil.copy(best_weights_path, FINAL_WEIGHTS)
    print("\n" + "=" * 60)
    print("TRAINING SUCCESSFUL!")
    print(f"Trained model exported to: {FINAL_WEIGHTS}")
    print("=" * 60)
else:
    print(f"\nTraining finished. Check runs_rdd/train_job/weights for artifacts.")