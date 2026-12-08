from pathlib import Path
from ultralytics import YOLO

# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = BASE_DIR / "backend" / "models" / "yolo11n_crack_detection.pt"

# Damage category names
CLASS_NAMES = {
    0: "Longitudinal Crack",
    1: "Transverse Crack",
    2: "Alligator Crack",
    3: "Pothole"
}

# Load the trained YOLO model once
model = YOLO(str(MODEL_PATH))


def detect_cracks(image_path, confidence=0.25):
    """
    Detect road damage using the trained YOLO model.

    Returns:
        detections: List of detected damage objects
        annotated_path: Path to the annotated image
    """

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    results = model.predict(
        source=str(image_path),
        imgsz=416,
        conf=confidence,
        device="cpu",
        save=False,
        verbose=False
    )

    detections = []

    for result in results:
        for box in result.boxes:

            class_id = int(box.cls[0])
            score = float(box.conf[0])

            x1, y1, x2, y2 = map(
                int, box.xyxy[0].tolist()
            )

            detections.append({
                "class_id": class_id,
                "class_name": CLASS_NAMES.get(
                    class_id, "Unknown"
                ),
                "confidence": round(score * 100, 2),
                "bbox": {
                    "x1": x1,
                    "y1": y1,
                    "x2": x2,
                    "y2": y2
                }
            })

        annotated_path = None

        if detections:
            annotated_image = result.plot()

            output_dir = (
                BASE_DIR / "backend" / "processed_images"
            )
            output_dir.mkdir(parents=True, exist_ok=True)

            output_path = (
                output_dir /
                f"{image_path.stem}_yolo_detection.jpg"
            )

            from PIL import Image
            Image.fromarray(annotated_image[:, :, ::-1]).save(
                output_path
            )

            annotated_path = str(output_path)

    return {
        "detections": detections,
        "detection_count": len(detections),
        "annotated_path": annotated_path
    }


if __name__ == "__main__":
    print("YOLO model loaded successfully!")
    print("Model path:", MODEL_PATH)
    print("Classes:", CLASS_NAMES)
