from pathlib import Path

from ultralytics import YOLO


# --------------------------------------------------
# MODEL CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = (
    PROJECT_ROOT
    / "models"
    / "yolo_training"
    / "rdd2022_yolo11n_full_stage2"
    / "weights"
    / "best.pt"
)

CONFIDENCE_THRESHOLD = 0.05

_model = None


# --------------------------------------------------
# LOAD YOLO MODEL
# --------------------------------------------------

def get_model():

    global _model

    if _model is None:

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"YOLO model not found: {MODEL_PATH}"
            )

        print("Loading InfraScan YOLO model...")

        _model = YOLO(str(MODEL_PATH))

        print("YOLO model loaded successfully.")

    return _model


# --------------------------------------------------
# DAMAGE DETECTION
# --------------------------------------------------

def detect_damage(image_path: str):

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    model = get_model()

    results = model.predict(
        source=str(image_path),
        conf=CONFIDENCE_THRESHOLD,
        save=False,
        verbose=False,
    )

    result = results[0]

    detections = []

    for box in result.boxes:

        class_id = int(box.cls.item())

        class_code = model.names[class_id]

        confidence = float(box.conf.item())

        x1, y1, x2, y2 = (
            float(value)
            for value in box.xyxy[0].tolist()
        )

        detections.append({

            "class_id": class_id,

            "class_code": class_code,

            "confidence": confidence,

            "x1": x1,

            "y1": y1,

            "x2": x2,

            "y2": y2,

        })

    return detections