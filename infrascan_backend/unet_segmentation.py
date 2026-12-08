import os
from pathlib import Path
import cv2
import numpy as np

try:
    import onnxruntime as ort
    HAS_ORT = True
except (ImportError, OSError):
    ort = None
    HAS_ORT = False

try:
    import torch
    from train_advanced_segmentation import AttentionUNet
    HAS_TORCH = True
except (ImportError, OSError):
    torch = None
    AttentionUNet = None
    HAS_TORCH = False


class CrackSegmentationEngine:
    def __init__(
        self,
        weights_path: str = "unet_crack_segmentation.pt",
        onnx_int8_path: str = "attention_unet_int8.onnx",
        onnx_fp32_path: str = "attention_unet_fp32.onnx",
        img_size: int = 256
    ):
        self.img_size = img_size
        self.backend = "Morphological_Fallback"
        self.ort_session = None
        self.model = None
        self.device = torch.device("cuda" if (HAS_TORCH and torch.cuda.is_available()) else "cpu") if HAS_TORCH else None

        selected_onnx = None
        if HAS_ORT:
            if os.path.exists(onnx_int8_path):
                selected_onnx = onnx_int8_path
                self.backend = "ONNX_Runtime_INT8"
            elif os.path.exists(onnx_fp32_path):
                selected_onnx = onnx_fp32_path
                self.backend = "ONNX_Runtime_FP32"

        if selected_onnx is not None:
            sess_opts = ort.SessionOptions()
            sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            sess_opts.intra_op_num_threads = max(1, (os.cpu_count() or 4) // 2)
            self.ort_session = ort.InferenceSession(
                selected_onnx,
                sess_options=sess_opts,
                providers=["CPUExecutionProvider"]
            )
            dummy = np.zeros((1, 3, self.img_size, self.img_size), dtype=np.float32)
            self.ort_session.run(None, {"input_image": dummy})
            print(f"[AI ENGINE] Loaded {self.backend} from {selected_onnx}")
        elif HAS_TORCH and AttentionUNet is not None:
            self.backend = "PyTorch_InferenceMode"
            self.model = AttentionUNet(in_channels=3, out_channels=1).to(self.device)
            if os.path.exists(weights_path):
                state_dict = torch.load(weights_path, map_location=self.device, weights_only=True)
                self.model.load_state_dict(state_dict, strict=False)
                print(f"[AI ENGINE] Loaded Attention U-Net PyTorch weights from {weights_path}")
            self.model.eval()
            with torch.inference_mode():
                dummy_t = torch.zeros((1, 3, self.img_size, self.img_size), device=self.device)
                _ = self.model(dummy_t)
        else:
            print("[AI ENGINE] Running OpenCV Multi-Scale Ridge Segmentation (ONNX/PyTorch DLLs unavailable).")

    def segment(self, image_path: str, output_mask_path: str) -> dict:
        orig = cv2.imread(image_path)
        if orig is None:
            raise ValueError(f"Could not read image at {image_path}")

        orig_h, orig_w = orig.shape[:2]
        resized = cv2.resize(orig, (self.img_size, self.img_size), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB).astype(np.float32) * (1.0 / 255.0)
        chw = np.ascontiguousarray(rgb.transpose(2, 0, 1)[None, ...])

        if self.ort_session is not None:
            logits = self.ort_session.run(None, {"input_image": chw})[0]
            logits_2d = np.squeeze(logits)
            probs = 1.0 / (1.0 + np.exp(-np.clip(logits_2d, -20.0, 20.0)))
        elif self.model is not None and HAS_TORCH:
            tensor = torch.from_numpy(chw).to(self.device)
            with torch.inference_mode():
                logits = self.model(tensor)
                probs = torch.sigmoid(logits).squeeze().cpu().numpy()
        else:
            gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
            bh = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15)))
            probs = cv2.normalize(bh, None, 0.0, 1.0, cv2.NORM_MINMAX, dtype=cv2.CV_32F)

        prob_full = cv2.resize(probs.astype(np.float32), (orig_w, orig_h), interpolation=cv2.INTER_LINEAR)

        prob_path = Path(output_mask_path).with_name(f"prob_{Path(output_mask_path).stem}.npy")
        np.save(str(prob_path), prob_full)

        binary_mask = (prob_full > 0.5).astype(np.uint8) * 255
        cv2.imwrite(output_mask_path, binary_mask)

        crack_pixels = int(np.count_nonzero(binary_mask))
        total_pixels = max(1, orig_h * orig_w)

        return {
            "crack_pixels": crack_pixels,
            "crack_pixel_ratio": round(crack_pixels / total_pixels, 6),
            "probability_map_path": str(prob_path),
            "inference_backend": self.backend
        }


segmentation_engine = CrackSegmentationEngine()