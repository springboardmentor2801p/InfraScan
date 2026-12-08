"""Generate a same-image YOLO/U-Net qualitative comparison without training."""

from pathlib import Path
import json
import time

from PIL import Image, ImageDraw

from detection import detect_damage
from geometry import extract_crack_geometry, visualize_geometry
from segmentation import segment_crack


ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"
SAMPLE = OUTPUTS / "processed" / "detection_sample" / "008.jpg"
COMPARISON_IMAGE = OUTPUTS / "milestone2_model_comparison_sample.png"
COMPARISON_REPORT = OUTPUTS / "milestone2_model_comparison.md"


def _panel(image: Image.Image, title: str, size=(640, 420)) -> Image.Image:
    image = image.convert("RGB").copy()
    image.thumbnail((size[0], size[1] - 34))
    canvas = Image.new("RGB", size, "white")
    canvas.paste(image, ((size[0] - image.width) // 2, 34))
    ImageDraw.Draw(canvas).text((10, 10), title, fill="black")
    return canvas


def generate_comparison(sample: Path = SAMPLE):
    if not sample.is_file():
        raise FileNotFoundError(f"Comparison sample not found: {sample}")
    with Image.open(sample) as opened:
        original = opened.convert("RGB")

    start = time.perf_counter()
    detection = detect_damage(sample)
    detection_seconds = time.perf_counter() - start
    start = time.perf_counter()
    segmentation = segment_crack(sample)
    segmentation_seconds = time.perf_counter() - start

    if segmentation.get("error"):
        raise RuntimeError(segmentation["error"])
    mask = segmentation["mask_array"]
    geometry = extract_crack_geometry(mask)
    seg_overlay = visualize_geometry(original, mask, geometry)
    det_overlay = detection.get("annotated_image") or original
    combined = visualize_geometry(det_overlay, mask, geometry)

    panels = [
        _panel(original, "Original image"),
        _panel(det_overlay, f"YOLO detections ({detection.get('count', 'unavailable')})"),
        _panel(segmentation["mask_image"], "U-Net binary crack mask"),
        _panel(combined, "Combined YOLO + U-Net overlay"),
    ]
    board = Image.new("RGB", (1280, 840), "#e8edf2")
    for index, panel in enumerate(panels):
        board.paste(panel, ((index % 2) * 640, (index // 2) * 420))
    board.save(COMPARISON_IMAGE)

    detector = json.loads((OUTPUTS / "detection_report.json").read_text(encoding="utf-8"))
    unet = json.loads((OUTPUTS / "incoming" / "unet_export" / "segmentation_report.json").read_text(encoding="utf-8"))
    dm = detector.get("validation_metrics", {})
    sm = unet.get("test_metrics", {})
    COMPARISON_REPORT.write_text(f"""# YOLO and U-Net comparison

## Quantitative results (separate datasets and protocols)

| Model | Task / data | Split | Metrics |
|---|---|---|---|
| YOLO11n | Four-class object localization; RDD2022 India | Validation, 665 images | Precision {dm.get('precision')}; recall {dm.get('recall')}; mAP@0.5 {dm.get('mAP50')}; mAP@0.5:0.95 {dm.get('mAP50_95')} |
| Lightweight U-Net | Binary crack-pixel segmentation; CrackForest CFD | Held-out test, 18 images | Dice {sm.get('dice')}; IoU {sm.get('iou')}; precision {sm.get('precision')}; recall {sm.get('recall')}; pixel accuracy {sm.get('pixel_accuracy')} |

The metrics cannot be ranked directly: detection predicts boxes on RDD; segmentation predicts pixels on CrackForest. No common image set with both box and pixel ground truth is available.

## Same-image visual and latency smoke check

- Sample: `{sample.relative_to(ROOT.parent).as_posix()}` (one processed image; qualitative wiring check only).
- CPU inference wall time: YOLO {detection_seconds:.3f}s; U-Net {segmentation_seconds:.3f}s. Single-run measurements include load/warm-up effects and are not benchmark claims.
- YOLO detections returned: {detection.get('count')} (status: {detection.get('status')}).
- U-Net mask: {mask.shape[1]} × {mask.shape[0]}, threshold {segmentation.get('threshold')}; crack coverage {segmentation.get('crack_coverage_percent')}%.
- Visualization: `milestone2_model_comparison_sample.png` shows original, YOLO boxes, U-Net binary mask, and combined overlay.

YOLO localizes damage objects with bounding boxes and class labels; U-Net delineates crack pixels. YOLO requires box labels and its detector checkpoint; U-Net requires paired masks and has higher pixel-level output detail. Both are CPU-capable here; runtime depends on hardware, input size and model load state.

## Limitations

- Validation and held-out metrics come from different datasets and splits.
- The transverse-crack validation support is only three objects.
- This image is a one-sample visualization and latency check, not an accuracy estimate.
- Predicted masks are model outputs, not ground-truth annotations. Geometry remains pixel estimates unless calibrated.
""", encoding="utf-8")
    return {"detection": detection, "segmentation": segmentation, "image": COMPARISON_IMAGE, "report": COMPARISON_REPORT}


if __name__ == "__main__":
    result = generate_comparison()
    print(f"Comparison image: {result['image']}")
    print(f"Comparison report: {result['report']}")
