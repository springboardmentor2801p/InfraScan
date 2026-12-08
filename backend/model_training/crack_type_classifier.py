from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

import torch
import torch.nn as nn
from torchvision.models import resnet18


# ---------------- CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    BASE_DIR
    / "backend"
    / "models"
    / "rdd2022_crack_type_resnet18.pth"
)

CLASS_NAMES = [
    "Longitudinal Crack",
    "Transverse Crack",
    "Alligator Crack",
    "Pothole"
]

IMAGE_SIZE = 128

MEAN = torch.tensor(
    [0.485, 0.456, 0.406]
).view(3, 1, 1)

STD = torch.tensor(
    [0.229, 0.224, 0.225]
).view(3, 1, 1)

DEVICE = torch.device("cpu")

_model = None
_loaded_class_names = None


# ---------------- MODEL LOADING ----------------

def load_classifier():

    global _model, _loaded_class_names

    if _model is not None:
        return _model

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"ResNet18 checkpoint not found: {MODEL_PATH}"
        )

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=DEVICE,
        weights_only=False
    )

    class_names = checkpoint.get(
        "class_names",
        CLASS_NAMES
    )

    if len(class_names) != len(CLASS_NAMES):
        raise ValueError("Unexpected number of classifier classes.")

    model = resnet18(weights=None)

    model.fc = nn.Linear(
        model.fc.in_features,
        len(class_names)
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.to(DEVICE)
    model.eval()

    _model = model
    _loaded_class_names = class_names

    print("ResNet18 classifier loaded successfully.")
    print("Model:", MODEL_PATH)
    print("Classes:", _loaded_class_names)

    return _model


# ---------------- DAMAGE CROP PREPROCESSING ----------------

def prepare_damage_crop(image, bbox):

    image_width, image_height = image.size

    x1 = int(bbox["x1"])
    y1 = int(bbox["y1"])
    x2 = int(bbox["x2"])
    y2 = int(bbox["y2"])

    # Keep coordinates inside the original image.
    x1 = max(0, min(x1, image_width))
    y1 = max(0, min(y1, image_height))
    x2 = max(0, min(x2, image_width))
    y2 = max(0, min(y2, image_height))

    if x2 <= x1 or y2 <= y1:
        raise ValueError("Invalid or empty damage bounding box.")

    box_width = x2 - x1
    box_height = y2 - y1

    # Match the 15% context padding used during training.
    pad_x = max(box_width * 0.15, 4)
    pad_y = max(box_height * 0.15, 4)

    crop_x1 = max(
        0,
        int(x1 - pad_x)
    )

    crop_y1 = max(
        0,
        int(y1 - pad_y)
    )

    crop_x2 = min(
        image_width,
        int(x2 + pad_x)
    )

    crop_y2 = min(
        image_height,
        int(y2 + pad_y)
    )

    crop = image.crop(
        (crop_x1, crop_y1, crop_x2, crop_y2)
    )

    # Match training resize and padding.
    crop = ImageOps.pad(
        crop,
        (IMAGE_SIZE, IMAGE_SIZE),
        method=Image.Resampling.BILINEAR,
        color=(0, 0, 0)
    )

    array = np.asarray(
        crop,
        dtype=np.float32
    ) / 255.0

    tensor = torch.from_numpy(
        array
    ).permute(2, 0, 1)

    tensor = (tensor - MEAN) / STD

    return tensor.unsqueeze(0)


# ---------------- CLASSIFY DAMAGE REGIONS ----------------

def classify_damage_regions(image_path, detections):

    if not detections:
        return []

    model = load_classifier()

    results = []

    with Image.open(image_path) as source:
        image = source.convert("RGB")

    for index, detection in enumerate(detections):

        try:

            input_tensor = prepare_damage_crop(
                image,
                detection["bbox"]
            )

            input_tensor = input_tensor.to(DEVICE)

            with torch.no_grad():

                logits = model(input_tensor)

                probabilities = torch.softmax(
                    logits,
                    dim=1
                )[0]

                predicted_id = int(
                    torch.argmax(probabilities).item()
                )

                confidence = float(
                    probabilities[predicted_id].item()
                ) * 100

            predicted_name = _loaded_class_names[
                predicted_id
            ]

            results.append({
                "detection_index": index + 1,
                "status": "Success",
                "predicted_class_id": predicted_id,
                "predicted_class_name": predicted_name,
                "classification_confidence": round(
                    confidence, 2
                ),
                "yolo_class_name": detection.get(
                    "class_name", "Unknown"
                ),
                "classes_match": (
                    predicted_name == detection.get("class_name")
                ),
                "error": None
            })

        except Exception as error:

            results.append({
                "detection_index": index + 1,
                "status": "Failed",
                "predicted_class_id": None,
                "predicted_class_name": None,
                "classification_confidence": None,
                "yolo_class_name": detection.get(
                    "class_name", "Unknown"
                ),
                "classes_match": None,
                "error": str(error)
            })

    return results


if __name__ == "__main__":

    classifier = load_classifier()

    print("ResNet18 classifier is ready.")
    print("Image size:", IMAGE_SIZE)
    print("Class names:", _loaded_class_names)
