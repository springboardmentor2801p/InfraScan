from pathlib import Path
import cv2
import numpy as np


class ExplainableAIEngine:
    """
    Tier-4 Explainable AI (XAI) Saliency Visualizer:
    Generates spatial activation heatmaps highlighting fracture gradients and
    Attention U-Net probability density without requiring unsigned PyTorch DLLs.
    """
    def generate_heatmap(self, image_path: str, output_path: str, target_class: int = 1) -> dict:
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Unable to read image at {image_path}")

        h, w = img.shape[:2]
        img_path_obj = Path(image_path)
        stem = img_path_obj.stem

        # Check if Attention U-Net probability map exists for this frame
        prob_candidate = img_path_obj.parent / f"prob_mask_{stem}.npy"
        if prob_candidate.exists():
            prob_map = np.load(str(prob_candidate)).astype(np.float32)
            if prob_map.shape[:2] != (h, w):
                prob_map = cv2.resize(prob_map, (w, h))
            saliency = cv2.GaussianBlur(prob_map, (21, 21), 0)
            method = "Attention_UNet_Probability_Saliency"
        else:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            bh = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (17, 17)))
            saliency = cv2.GaussianBlur(bh.astype(np.float32), (25, 25), 0)
            method = "Morphological_Gradient_Saliency"

        norm_saliency = cv2.normalize(saliency, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        heatmap = cv2.applyColorMap(norm_saliency, cv2.COLORMAP_JET)
        blended = cv2.addWeighted(img, 0.55, heatmap, 0.45, 0)

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output_path), blended, [cv2.IMWRITE_JPEG_QUALITY, 92])

        peak_activation = round(float(np.max(norm_saliency)) / 255.0, 4)
        return {
            "xai_method": method,
            "target_class": target_class,
            "peak_activation": peak_activation,
            "heatmap_saved": True
        }


xai_engine = ExplainableAIEngine()