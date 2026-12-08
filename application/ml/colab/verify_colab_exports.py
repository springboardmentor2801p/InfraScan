"""Smoke-check Colab model exports with one public sample image, on CPU."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torchvision import models, transforms

APP_ROOT = Path(__file__).resolve().parents[2]
ML_DIR = APP_ROOT / "ml"
sys.path.insert(0, str(ML_DIR))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True, type=Path, help="Public sample image used only for inference smoke checks")
    parser.add_argument("--classification-weights", type=Path)
    parser.add_argument("--yolo-weights", type=Path)
    parser.add_argument("--unet-weights", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("colab_export_smoke_test"))
    args = parser.parse_args()
    if not args.image.is_file():
        raise FileNotFoundError(args.image)
    if not any((args.classification_weights, args.yolo_weights, args.unet_weights)):
        parser.error("Provide at least one model checkpoint.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = {"image": args.image.name, "device": "cpu"}

    if args.classification_weights:
        state = torch.load(args.classification_weights, map_location="cpu", weights_only=True)
        model = models.mobilenet_v2(weights=None)
        model.classifier = torch.nn.Sequential(torch.nn.Dropout(0.2), torch.nn.Linear(model.classifier[1].in_features, 2))
        model.load_state_dict(state)
        model.eval()
        transform = transforms.Compose([
            transforms.Resize((224, 224)), transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])
        with Image.open(args.image) as image:
            tensor = transform(image.convert("RGB")).unsqueeze(0)
        with torch.no_grad():
            probs = torch.softmax(model(tensor), dim=1)[0].tolist()
        results["classification"] = {"classes": ["Uncracked", "Cracked"], "probabilities": probs}

    if args.yolo_weights:
        from ultralytics import YOLO
        from detection import RDD_CLASS_NAMES
        model = YOLO(str(args.yolo_weights))
        model_names = model.names
        if isinstance(model_names, list):
            model_names = dict(enumerate(model_names))
        model_names = {int(key): value for key, value in model_names.items()}
        if model_names != RDD_CLASS_NAMES:
            raise ValueError(
                "YOLO checkpoint names do not match the local backend's RDD_CLASS_NAMES. "
                "Do not replace local weights until the verified mapping is reconciled."
            )
        prediction = model.predict(source=str(args.image), device="cpu", verbose=False)[0]
        annotated = prediction.plot()
        output = args.output_dir / f"{args.image.stem}_yolo.jpg"
        Image.fromarray(annotated[..., ::-1]).save(output)
        results["detection"] = {"count": len(prediction.boxes) if prediction.boxes is not None else 0, "annotated_image": str(output)}

    if args.unet_weights:
        from segmentation import LightweightUNet
        model = LightweightUNet(in_channels=3, out_channels=1)
        model.load_state_dict(torch.load(args.unet_weights, map_location="cpu", weights_only=True))
        model.eval()
        with Image.open(args.image) as image:
            original = image.convert("RGB")
            resized = original.resize((256, 256), Image.Resampling.BILINEAR)
            tensor = transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])(transforms.ToTensor()(resized)).unsqueeze(0)
        with torch.no_grad():
            probability = torch.sigmoid(model(tensor))[0, 0].numpy()
        mask = (probability > 0.35).astype(np.uint8)
        mask_img = Image.fromarray(mask * 255).resize(original.size, Image.Resampling.NEAREST)
        mask_path = args.output_dir / f"{args.image.stem}_mask.png"
        mask_img.save(mask_path)
        from geometry import extract_crack_geometry
        geometry = extract_crack_geometry(np.asarray(mask_img) > 0)
        results["segmentation"] = {"mask": str(mask_path), "geometry": geometry}

    report = args.output_dir / "smoke_test_report.json"
    report.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    print(f"Saved {report}")


if __name__ == "__main__":
    main()
