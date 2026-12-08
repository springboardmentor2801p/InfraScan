from pathlib import Path
from typing import Dict, Any
import cv2
import numpy as np

try:
    import torch
    import torch.nn as nn
    from torchvision import models, transforms
    from PIL import Image
    HAS_TORCH = True
except (ImportError, OSError):
    torch = None
    nn = None
    models = None
    transforms = None
    Image = None
    HAS_TORCH = False


class ConcreteScreeningClassifier:
    """
    Tier-1 Rapid Binary Concrete Screener trained in train_classifier_f.py:
    MobileNetV3-Small (98.8% validation accuracy) saved at models_store/concrete_screening_resnet.pt.
    ImageFolder class mapping: 0 = Negative (Sound), 1 = Positive (Cracked).
    """

    def __init__(self):
        self.model = None
        self.is_trained = False
        self.backend = "OpenCV_Fallback"
        self.transform = None

        weight_candidates = [
            Path("models_store") / "concrete_screening_resnet.pt",
            Path("concrete_screening_resnet.pt"),
        ]
        selected = next((p for p in weight_candidates if p.exists()), None)

        if HAS_TORCH and selected is not None:
            try:
                net = models.mobilenet_v3_small(weights=None)
                num_features = net.classifier[3].in_features
                net.classifier[3] = nn.Sequential(
                    nn.Linear(num_features, 64),
                    nn.ReLU(),
                    nn.Dropout(0.2),
                    nn.Linear(64, 2),
                )
                state = torch.load(str(selected), map_location="cpu")
                net.load_state_dict(state)
                net.eval()
                self.model = net
                self.is_trained = True
                self.backend = f"MobileNetV3-Small ({selected.name})"
                self.transform = transforms.Compose([
                    transforms.Resize((224, 224)),
                    transforms.ToTensor(),
                    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
                ])
                print(f"[AI ENGINE] Loaded trained Tier-1 Screener: {selected}")
            except Exception as e:
                print(f"[AI ENGINE] Tier-1 Screener load warning ({e}); using fallback.")
                self.model = None

    def predict(self, image_path: str) -> Dict[str, Any]:
        if self.is_trained and self.model is not None and self.transform is not None:
            try:
                pil_img = Image.open(image_path).convert("RGB")
                tensor = self.transform(pil_img).unsqueeze(0)
                with torch.no_grad():
                    logits = self.model(tensor)
                    probs = torch.softmax(logits, dim=1)[0]
                    neg_prob = float(probs[0].item())
                    pos_prob = float(probs[1].item())
                is_cracked = pos_prob >= 0.50
                return {
                    "prediction": "Positive_Crack" if is_cracked else "Negative_Sound",
                    "is_defective": is_cracked,
                    "confidence": round(pos_prob if is_cracked else neg_prob, 4),
                    "crack_probability": round(pos_prob, 4),
                    "backend": self.backend,
                }
            except Exception as e:
                print(f"[AI ENGINE] Tier-1 predict warning: {e}")

        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            return {"prediction": "Negative_Sound", "is_defective": False, "confidence": 0.5, "crack_probability": 0.0}
        bh = cv2.morphologyEx(img, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11)))
        ratio = float(np.count_nonzero(bh > 25)) / float(max(1, img.size))
        is_cracked = ratio > 0.008
        return {
            "prediction": "Positive_Crack" if is_cracked else "Negative_Sound",
            "is_defective": is_cracked,
            "confidence": round(min(0.95, 0.55 + ratio * 15.0), 4),
            "crack_probability": round(min(0.95, ratio * 25.0), 4),
            "backend": self.backend,
        }


screening_engine = ConcreteScreeningClassifier()