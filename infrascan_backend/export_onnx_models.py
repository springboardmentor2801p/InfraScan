"""
InfraScan Edge Deployment & ONNX Runtime Quantization Pipeline
Exports Attention U-Net and YOLOv8n to optimized ONNX graphs and applies
INT8 dynamic quantization for low-latency CPU/Edge inference.
"""

from pathlib import Path
import time
import numpy as np
import torch

from train_advanced_segmentation import AttentionUNet

try:
    import onnx
    from onnxruntime.quantization import quantize_dynamic, QuantType
    import onnxruntime as ort
    HAS_ONNX = True
except ImportError:
    HAS_ONNX = False

UNET_PT_PATH = Path("unet_crack_segmentation.pt")
UNET_ONNX_FP32 = Path("attention_unet_fp32.onnx")
UNET_ONNX_INT8 = Path("attention_unet_int8.onnx")


def export_and_quantize_attention_unet() -> dict:
    """Exports Attention U-Net to FP32 ONNX and quantizes weights to INT8."""
    if not HAS_ONNX:
        raise RuntimeError("onnx and onnxruntime are required. Run: pip install onnx onnxruntime")

    device = torch.device("cpu")
    model = AttentionUNet(in_channels=3, out_channels=1).to(device)
    if UNET_PT_PATH.exists():
        state_dict = torch.load(str(UNET_PT_PATH), map_location=device, weights_only=True)
        model.load_state_dict(state_dict, strict=False)
    model.eval()

    dummy_input = torch.randn(1, 3, 256, 256, device=device)

    torch.onnx.export(
        model,
        dummy_input,
        str(UNET_ONNX_FP32),
        export_params=True,
        opset_version=17,
        do_constant_folding=True,
        input_names=["input_image"],
        output_names=["crack_logits"],
        dynamic_axes={"input_image": {0: "batch_size"}, "crack_logits": {0: "batch_size"}}
    )

    quantize_dynamic(
        model_input=str(UNET_ONNX_FP32),
        model_output=str(UNET_ONNX_INT8),
        weight_type=QuantType.QUInt8
    )

    # Benchmark PyTorch vs ONNX INT8 latency
    np_dummy = dummy_input.numpy()
    with torch.inference_mode():
        for _ in range(3):
            _ = model(dummy_input)
        t0 = time.perf_counter()
        for _ in range(15):
            _ = model(dummy_input)
        pt_ms = round(((time.perf_counter() - t0) / 15.0) * 1000.0, 2)

    sess_opts = ort.SessionOptions()
    sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    sess_opts.intra_op_num_threads = 4
    ort_sess = ort.InferenceSession(str(UNET_ONNX_INT8), sess_options=sess_opts, providers=["CPUExecutionProvider"])

    for _ in range(3):
        _ = ort_sess.run(None, {"input_image": np_dummy})
    t0 = time.perf_counter()
    for _ in range(15):
        _ = ort_sess.run(None, {"input_image": np_dummy})
    ort_ms = round(((time.perf_counter() - t0) / 15.0) * 1000.0, 2)

    fp32_mb = round(UNET_ONNX_FP32.stat().st_size / (1024 * 1024), 2)
    int8_mb = round(UNET_ONNX_INT8.stat().st_size / (1024 * 1024), 2)
    speedup = round(pt_ms / max(0.1, ort_ms), 2)

    return {
        "model": "Attention_UNet_Segmentation",
        "fp32_size_mb": fp32_mb,
        "int8_size_mb": int8_mb,
        "pytorch_latency_ms": pt_ms,
        "onnx_int8_latency_ms": ort_ms,
        "speedup_factor": f"{speedup}x",
        "artifact_path": str(UNET_ONNX_INT8)
    }


def export_yolo_to_onnx() -> dict:
    """Exports custom YOLOv8n weights to static 640x640 ONNX for fast inference."""
    from ultralytics import YOLO

    candidates = [
        Path("rdd2022_yolov8n.pt"),
        Path("models_store") / "rdd2022_yolov8n.pt",
        Path("runs/detect/runs_closeup/infrascan_crack500_cfd/weights/best.pt")
    ]
    pt_file = next((p for p in candidates if p.exists()), None)
    if pt_file is None:
        return {"model": "YOLOv8n_Detector", "status": "Skipped (no custom .pt weights found)"}

    yolo_model = YOLO(str(pt_file))
    exported_path = yolo_model.export(format="onnx", imgsz=640, simplify=True)
    return {
        "model": "YOLOv8n_Detector",
        "status": "Exported",
        "artifact_path": str(exported_path)
    }


if __name__ == "__main__":
    print("[1/2] Exporting & Quantizing Attention U-Net to ONNX INT8...")
    unet_report = export_and_quantize_attention_unet()
    print("  ->", unet_report)

    print("[2/2] Exporting YOLOv8n Detector to ONNX...")
    yolo_report = export_yolo_to_onnx()
    print("  ->", yolo_report)