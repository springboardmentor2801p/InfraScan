"""YOLO11n inference for the verified four-class India RDD experiment.

The Colab-selected checkpoint must be exported to ``ml/models/damage_detector_india_yolo11n.pt``.
The legacy five-class pilot checkpoint is deliberately never loaded for application inference.
"""

from pathlib import Path
from typing import Dict, Any, Union, List, Optional, Tuple
import shutil
import json
import random
from PIL import Image, ImageDraw, ImageFont
import numpy as np

try:
    from ultralytics import YOLO
    HAS_ULTRALYTICS = True
except ImportError:
    HAS_ULTRALYTICS = False

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATASETS_DIR = PROJECT_ROOT / "datasets"
RDD_DIR = DATASETS_DIR / "rdd" / "RDD_SPLIT"
SAMPLE_DIR = BASE_DIR / "data" / "detection_sample"
MODELS_DIR = BASE_DIR / "models"
OUTPUTS_DIR = BASE_DIR / "outputs"
PREDICTIONS_DIR = OUTPUTS_DIR / "detection_samples"

MODELS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_WEIGHTS_PATH = MODELS_DIR / "damage_detector_india_yolo11n.pt"
REPORT_PATH = OUTPUTS_DIR / "detection_report.json"
DATA_YAML_PATH = SAMPLE_DIR / "data.yaml"

RDD_CLASS_NAMES = {
    0: "Longitudinal Crack",
    1: "Transverse Crack",
    2: "Alligator Crack",
    3: "Pothole",
}
EXPECTED_MODEL_NAMES = {key: value for key, value in RDD_CLASS_NAMES.items()}
_DETECTOR_LOAD_ERROR = None


def prepare_detection_dataset(
    total_samples: int = 80,
    train_ratio: float = 0.75,
    random_seed: int = 42,
    test_samples: int = 20
) -> Path:
    """
    Selects a small, verified subset of images with valid bounding box annotations from RDD_SPLIT.
    Creates YOLO dataset folder structure:
      detection_sample/
        images/train, images/val, images/test
        labels/train, labels/val, labels/test
        data.yaml
    """
    if not RDD_DIR.exists():
        raise FileNotFoundError(f"RDD dataset directory not found at: {RDD_DIR}")

    train_images_src = RDD_DIR / "train" / "images"
    def valid_label(label_path: Path) -> bool:
        try:
            for line in label_path.read_text(encoding="utf-8").splitlines():
                parts = line.split()
                if len(parts) != 5:
                    return False
                class_id = int(parts[0])
                cx, cy, box_w, box_h = map(float, parts[1:])
                if class_id not in RDD_CLASS_NAMES or box_w <= 0 or box_h <= 0:
                    return False
                if not (0 <= cx <= 1 and 0 <= cy <= 1 and box_w <= 1 and box_h <= 1):
                    return False
                if cx - box_w / 2 < -1e-6 or cy - box_h / 2 < -1e-6:
                    return False
                if cx + box_w / 2 > 1 + 1e-6 or cy + box_h / 2 > 1 + 1e-6:
                    return False
            return True
        except (OSError, ValueError):
            return False

    destinations = {
        split: (SAMPLE_DIR / "images" / split, SAMPLE_DIR / "labels" / split)
        for split in ("train", "val", "test")
    }
    for image_dir, label_dir in destinations.values():
        for d in (image_dir, label_dir):
            d.mkdir(parents=True, exist_ok=True)
            # These directories are generated pilot data. Remove only stale
            # image/label files so Ultralytics cannot silently include old pairs.
            for stale in d.iterdir():
                if stale.is_file() and stale.suffix.lower() in {".jpg", ".jpeg", ".png", ".txt"}:
                    stale.unlink()

    train_images_src = RDD_DIR / "train" / "images"
    train_labels_src = RDD_DIR / "train" / "labels"
    test_images_src = RDD_DIR / "test" / "images"
    test_labels_src = RDD_DIR / "test" / "labels"

    def collect_pairs(image_dir: Path, label_dir: Path) -> List[Tuple[Path, Path]]:
        pairs = []
        for img_file in sorted(image_dir.glob("*.jpg")):
            label_file = label_dir / f"{img_file.stem}.txt"
            # Empty label files are valid background images in YOLO datasets.
            if label_file.is_file() and valid_label(label_file):
                pairs.append((img_file, label_file))
        return pairs

    train_candidates = collect_pairs(train_images_src, train_labels_src)
    test_candidates = collect_pairs(test_images_src, test_labels_src)
    rng = random.Random(random_seed)
    rng.shuffle(train_candidates)
    rng.shuffle(test_candidates)
    selected = train_candidates[:total_samples]
    selected_test = test_candidates[:test_samples]
    if len(selected) < total_samples or len(selected_test) < test_samples:
        raise ValueError(
            f"Insufficient valid RDD pairs: requested {total_samples} train/validation and "
            f"{test_samples} test; found {len(selected)} and {len(selected_test)}."
        )

    n_train = int(len(selected) * train_ratio)
    splits = {"train": selected[:n_train], "val": selected[n_train:], "test": selected_test}
    for split, pairs in splits.items():
        image_dst, label_dst = destinations[split]
        for img_path, label_path in pairs:
            shutil.copy2(img_path, image_dst / img_path.name)
            shutil.copy2(label_path, label_dst / label_path.name)

    yaml_content = (
        f"path: {SAMPLE_DIR.as_posix()}\n"
        f"train: images/train\n"
        f"val: images/val\n"
        f"test: images/test\n\n"
        f"names:\n"
        + "".join([f"  {k}: '{v}'\n" for k, v in RDD_CLASS_NAMES.items()])
    )
    DATA_YAML_PATH.write_text(yaml_content, encoding="utf-8")
    return DATA_YAML_PATH

def train_damage_detector(
    epochs: int = 2,
    batch_size: int = 4,
    imgsz: int = 512
) -> Dict[str, Any]:
    """
    Trains a lightweight YOLO model for 1-2 epochs on CPU.
    """
    raise RuntimeError(
        "Local YOLO training is disabled because the old RDD_SPLIT labels have no verified mapping. "
        "Use the verified four-class Colab notebook and export its selected checkpoint."
    )

    if not HAS_ULTRALYTICS:
        raise ImportError("ultralytics library is required for YOLO damage detection.")

    print("\nPreparing RDD detection sample dataset...")
    data_yaml = prepare_detection_dataset(total_samples=80, train_ratio=0.75, random_seed=42, test_samples=20)

    pretrained_seed = BASE_DIR.parent / "yolov8n.pt"
    if not pretrained_seed.exists():
        pretrained_seed = "yolov8n.pt"

    print(f"Loading lightweight YOLO architecture from: {pretrained_seed}")
    model = YOLO(str(pretrained_seed))

    runs_dir = BASE_DIR / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)

    print(f"Training YOLO detector for {epochs} epochs on CPU (batch={batch_size}, imgsz={imgsz})...")
    results = model.train(
        data=str(data_yaml),
        epochs=epochs,
        batch=batch_size,
        imgsz=imgsz,
        device="cpu",
        workers=0,
        project=str(runs_dir),
        name="rdd_pilot",
        exist_ok=True,
        verbose=True
    )

    # Copy best weights to models/damage_detector.pt
    best_pt = runs_dir / "rdd_pilot" / "weights" / "best.pt"
    last_pt = runs_dir / "rdd_pilot" / "weights" / "last.pt"
    saved_weights = best_pt if best_pt.exists() else last_pt

    if saved_weights.exists():
        shutil.copy2(saved_weights, MODEL_WEIGHTS_PATH)
        print(f"Detector weights saved to: {MODEL_WEIGHTS_PATH}")

    if not saved_weights.exists():
        raise RuntimeError("YOLO training did not produce best.pt or last.pt; no evaluation report was written.")

    # Evaluate the selected checkpoint on validation and the separately
    # sampled official RDD test split. Never use the test split for selection.
    evaluator = YOLO(str(saved_weights))
    print("Evaluating selected detector on validation set...")
    val_metrics = evaluator.val(data=str(data_yaml), split="val", device="cpu", imgsz=imgsz)
    print("Evaluating selected detector on held-out RDD test sample...")
    test_metrics = evaluator.val(data=str(data_yaml), split="test", device="cpu", imgsz=imgsz)

    def extract_metrics(metrics: Any) -> Dict[str, float]:
        return {
            "precision": round(float(getattr(metrics.box, "mp", 0.0)), 4),
            "recall": round(float(getattr(metrics.box, "mr", 0.0)), 4),
            "mAP50": round(float(getattr(metrics.box, "map50", 0.0)), 4),
            "mAP50_95": round(float(getattr(metrics.box, "map", 0.0)), 4)
        }

    validation_report = extract_metrics(val_metrics)
    test_report = extract_metrics(test_metrics)

    # Generate sample prediction images
    sample_preds = []
    val_images = list((SAMPLE_DIR / "images" / "val").glob("*.jpg"))[:3]
    for idx, v_img in enumerate(val_images, start=1):
        pred_res = model.predict(source=str(v_img), conf=0.20, device="cpu", save=False)
        if pred_res:
            res_box = pred_res[0]
            rendered_arr = res_box.plot()
            out_sample_path = PREDICTIONS_DIR / f"detection_sample_{idx}.jpg"
            Image.fromarray(rendered_arr[..., ::-1]).save(out_sample_path)
            sample_preds.append(str(out_sample_path.name))

    report = {
        "model_name": "YOLOv8n Road Damage Detector",
        "dataset": "RDD2022 Road Damage Subset",
        "classes": RDD_CLASS_NAMES,
        "sample_size": {
            "total": 100,
            "train": len(list((SAMPLE_DIR / "images" / "train").glob("*.jpg"))),
            "val": len(list((SAMPLE_DIR / "images" / "val").glob("*.jpg"))),
            "test": len(list((SAMPLE_DIR / "images" / "test").glob("*.jpg")))
        },
        "random_seed": 42,
        "pretrained_weights": str(pretrained_seed),
        "selected_checkpoint": str(saved_weights.name),
        "evaluation_split": "official RDD test split sample",
        "class_mapping_source": "Dataset labels in this project contain IDs 0-4, but no source class-name metadata is included; names remain unverified.",
        "split_file_ids": {
            split: sorted(path.name for path in (SAMPLE_DIR / "images" / split).glob("*.jpg"))
            for split in ("train", "val", "test")
        },
        "validation_metrics": validation_report,
        "epochs": epochs,
        "batch_size": batch_size,
        "imgsz": imgsz,
        "metrics": test_report,
        "sample_predictions": sample_preds
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=" * 60)
    print("DAMAGE DETECTION EVALUATION METRICS")
    print("=" * 60)
    print(f"Test precision : {test_report['precision']:.4f}")
    print(f"Test recall    : {test_report['recall']:.4f}")
    print(f"Test mAP50     : {test_report['mAP50']:.4f}")
    print(f"Test mAP50-95  : {test_report['mAP50_95']:.4f}")
    print(f"Sample prediction images saved to: {PREDICTIONS_DIR}")
    print(f"Report saved to: {REPORT_PATH}")
    print("=" * 60)

    return report


_CACHED_YOLO: Optional[Any] = None


def load_detector() -> Optional[Any]:
    """Load only the reviewed India YOLO11n four-class checkpoint."""
    global _CACHED_YOLO, _DETECTOR_LOAD_ERROR
    if _CACHED_YOLO is not None:
        return _CACHED_YOLO
    if not HAS_ULTRALYTICS:
        _DETECTOR_LOAD_ERROR = "Ultralytics is not installed in the backend environment."
        return None
    if not MODEL_WEIGHTS_PATH.is_file():
        _DETECTOR_LOAD_ERROR = (
            "The selected India YOLO11n checkpoint has not been exported to "
            "ml/models/damage_detector_india_yolo11n.pt."
        )
        return None
    try:
        model = YOLO(str(MODEL_WEIGHTS_PATH))
        actual_names = getattr(model, "names", {})
        normalized_names = {int(key): str(value) for key, value in actual_names.items()}
        if normalized_names != EXPECTED_MODEL_NAMES:
            _DETECTOR_LOAD_ERROR = (
                "The checkpoint class order does not match the verified D00/D10/D20/D40 mapping."
            )
            return None
        _CACHED_YOLO = model
        _DETECTOR_LOAD_ERROR = None
        return _CACHED_YOLO
    except Exception as exc:
        _DETECTOR_LOAD_ERROR = f"The selected YOLO checkpoint could not be loaded: {type(exc).__name__}."
        print(_DETECTOR_LOAD_ERROR)
        return None


def detect_damage(
    image_input: Union[str, Path, Image.Image],
    conf_threshold: float = 0.20
) -> Dict[str, Any]:
    """
    Inference endpoint for damage detection.
    Returns detected bounding boxes, class names, and confidence scores.
    """
    detector = load_detector()
    if detector is None:
        return {
            "status": "unavailable",
            "detections": [],
            "count": None,
            "error": _DETECTOR_LOAD_ERROR or "YOLO damage detector model is not available.",
        }

    if isinstance(image_input, (str, Path)):
        source = str(image_input)
        pil_img = Image.open(image_input).convert("RGB")
    elif isinstance(image_input, Image.Image):
        pil_img = image_input.convert("RGB")
        source = np.array(pil_img)
    else:
        raise ValueError(f"Unsupported image input type: {type(image_input)}")

    results = detector.predict(source=source, conf=conf_threshold, device="cpu", verbose=False)
    detections = []
    annotated_img = pil_img.copy()
    draw = ImageDraw.Draw(annotated_img)

    colors = ["#e63946", "#f4a261", "#2a9d8f", "#457b9d", "#9b5de5"]

    if results:
        res = results[0]
        boxes = res.boxes
        if boxes is not None and len(boxes) > 0:
            for box in boxes:
                xyxy = box.xyxy[0].cpu().numpy().tolist()
                conf = float(box.conf[0].cpu().numpy())
                cls_id = int(box.cls[0].cpu().numpy())
                cls_name = RDD_CLASS_NAMES.get(cls_id, f"Damage_{cls_id}")

                x1, y1, x2, y2 = [int(v) for v in xyxy]
                color = colors[cls_id % len(colors)]

                draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
                label = f"{cls_name} {conf * 100:.1f}%"
                draw.rectangle([x1, max(0, y1 - 20), x1 + len(label) * 8, y1], fill=color)
                draw.text((x1 + 3, max(0, y1 - 18)), label, fill="#ffffff")

                detections.append({
                    "class_id": cls_id,
                    "class_name": cls_name,
                    "confidence": round(conf, 4),
                    "bbox": [x1, y1, x2, y2]
                })

    return {
        "status": "available",
        "model_name": "YOLO11n India RDD four-class",
        "class_mapping": EXPECTED_MODEL_NAMES,
        "detections": detections,
        "count": len(detections),
        "annotated_image": annotated_img,
    }


def main():
    train_damage_detector(epochs=2, batch_size=4, imgsz=512)


if __name__ == "__main__":
    main()
