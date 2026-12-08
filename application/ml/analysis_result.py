"""Versioned, JSON-safe contract for persisted InfraScan ML inspections.

Model stages are independent and may be unavailable. Null measurements remain
null; absence of a model result is never converted into a negative prediction.
The dictionary keys intentionally retain the API's established names.
"""

from typing import Any, Dict, Optional


ANALYSIS_SCHEMA_VERSION = "1.0"


def build_analysis_result(
    *,
    image_id: str,
    asset_id: int,
    filename: str,
    quality_assessment: Dict[str, Any],
    classification: Dict[str, Any],
    detection: Dict[str, Any],
    segmentation: Dict[str, Any],
    geometry: Dict[str, Any],
    severity_assessment: Dict[str, Any],
    explainability: Dict[str, Any],
    model_availability: Dict[str, str],
    inspection_status: str,
    annotated_url: Optional[str],
    inspected_at: Optional[str],
) -> Dict[str, Any]:
    """Build one stable analysis snapshot while preserving legacy field names."""
    classification_result = dict(classification)
    classification_result.setdefault("task", "crack_presence")
    classification_result.setdefault("task_label", "Binary crack presence classification")
    classification_result.setdefault("model_name", "MobileNetV2")

    detection_result = dict(detection)
    detection_result.setdefault("task", "surface_damage_detection")
    detection_result.setdefault("model_name", "YOLO")

    segmentation_result = dict(segmentation)
    segmentation_result.setdefault("task", "crack_segmentation")
    segmentation_result.setdefault("model_name", "Lightweight U-Net")

    return {
        "schema_version": ANALYSIS_SCHEMA_VERSION,
        "image_id": image_id,
        "asset_id": asset_id,
        "filename": filename,
        "quality_assessment": dict(quality_assessment),
        "classification": classification_result,
        "model_availability": dict(model_availability),
        "inspection_status": inspection_status,
        "detection": detection_result,
        "segmentation": segmentation_result,
        "geometry": dict(geometry),
        "severity_assessment": dict(severity_assessment),
        "explainability": dict(explainability),
        "annotated_url": annotated_url,
        "inspected_at": inspected_at,
    }
