"""Read-only inventory and content-addressed versions of active ML checkpoints."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]

MODEL_SPECS = (
    {
        "key": "classification",
        "name": "MobileNetV2 Transfer Learning",
        "task": "Binary image-level crack presence classification",
        "checkpoint": "ml/models/crack_classifier.pth",
        "labels": ["Uncracked", "Cracked"],
    },
    {
        "key": "detection",
        "name": "YOLO11n India RDD four-class",
        "task": "Road damage object detection",
        "checkpoint": "ml/models/damage_detector_india_yolo11n.pt",
        "labels": ["Longitudinal Crack", "Transverse Crack", "Alligator Crack", "Pothole"],
    },
    {
        "key": "segmentation",
        "name": "Lightweight U-Net (PyTorch)",
        "task": "Pixel-level crack segmentation",
        "checkpoint": "ml/models/crack_unet_colab_epoch9.pth",
        "labels": None,
    },
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as checkpoint:
        for chunk in iter(lambda: checkpoint.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def get_model_registry() -> dict[str, Any]:
    """Return active checkpoint identities without exposing absolute paths or file contents."""
    models = []
    for spec in MODEL_SPECS:
        path = PROJECT_ROOT / spec["checkpoint"]
        available = path.is_file()
        sha = _sha256(path) if available else None
        models.append({
            **spec,
            "version": f"sha256:{sha}" if sha else None,
            "sha256": sha,
            "available": available,
            "size_bytes": path.stat().st_size if available else None,
            "runtime_device": "cpu",
            "lifecycle": "active" if available else "missing",
        })
    return {"registry_version": 1, "models": models}
