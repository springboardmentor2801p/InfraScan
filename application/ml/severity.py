"""Preliminary, image-based damage scoring (not an engineering safety rating)."""

from typing import Any, Dict, Optional
import math


# These are provisional visual screening normalizers, not engineering limits.
# They are centralized so an owner can tune them after domain validation.
SCORING_CONFIG = {
    "version": "provisional-visual-v1",
    "weights": {"area": 0.35, "mean_width": 0.20, "max_width": 0.15, "relative_length": 0.30},
    "normalizers": {
        "area_percentage_full_score": 5.0,
        "mean_width_fraction_full_score": 0.02,
        "max_width_fraction_full_score": 0.02,
        "length_fraction_full_score": 0.50,
    },
    "levels": {"low_max": 24.99, "medium_max": 49.99, "high_max": 74.99, "critical_min": 75.0},
    "disclaimer": "Preliminary image-based screening only; not a structural safety or failure-risk assessment.",
}

# Reuse the existing area-score saturation point to identify a meaningful
# classifier/segmentation disagreement. This does not change score points or
# category thresholds; it only determines when the models must be reviewed.
DISAGREEMENT_REVIEW_COVERAGE_PERCENT = SCORING_CONFIG["normalizers"]["area_percentage_full_score"]


def _finite_nonnegative(value: Any) -> Optional[float]:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) and result >= 0 else None


def _empty_result(status: str, explanation: str, missing: list[str], calibration_status: str,
                  limitations: Optional[list[str]] = None) -> Dict[str, Any]:
    return {
        "status": status,
        "status_label": "Insufficient Data" if status == "insufficient_data" else status,
        "category": None,
        "score": None,
        "scoring_version": SCORING_CONFIG["version"],
        "score_breakdown": [],
        "contributing_factors": [],
        "explanation": explanation,
        "missing_information": missing,
        "calibration_status": calibration_status,
        "assessment_confidence": "unavailable",
        "limitations": list(dict.fromkeys([SCORING_CONFIG["disclaimer"], *(limitations or [])])),
    }


def assess_damage_severity(
    classification: Optional[Dict[str, Any]],
    geometry: Optional[Dict[str, Any]],
    quality: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """Return a transparent severity score or an insufficient-data status.

    Classifier confidence is deliberately never used as severity or severity
    confidence. It is shown separately as a model output only.
    """
    calibration = (geometry or {}).get("calibration") or {"status": "uncalibrated"}
    calibration_status = calibration.get("status", "uncalibrated")
    missing = []
    limitations = [SCORING_CONFIG["disclaimer"]]

    if not isinstance(classification, dict) or classification.get("status") != "available":
        missing.append("A valid crack classification is unavailable.")
    if not isinstance(geometry, dict) or geometry.get("status") != "available":
        missing.append("Segmentation-based crack measurements are unavailable.")
    if not isinstance(quality, dict) or not quality.get("is_valid", False):
        missing.append("A valid image quality assessment is unavailable.")
    if missing:
        return _empty_result(
            "insufficient_data",
            "Visual severity was not assigned because required inspection evidence is missing. It is not a structural safety assessment.",
            missing, calibration_status, limitations[1:],
        )

    area_pct = _finite_nonnegative(geometry.get("area_percentage"))
    length_px = _finite_nonnegative(geometry.get("skeleton_length_px"))
    mean_width_px = _finite_nonnegative(geometry.get("mean_width_px"))
    max_width_px = _finite_nonnegative(geometry.get("max_width_px"))
    dims = geometry.get("dimensions") or {}
    width_px = _finite_nonnegative(dims.get("width_px"))
    height_px = _finite_nonnegative(dims.get("height_px"))
    if None in (area_pct, length_px, mean_width_px, max_width_px, width_px, height_px) or width_px <= 0 or height_px <= 0:
        return _empty_result(
            "insufficient_data",
            "Visual severity was not assigned because one or more geometry measurements are invalid. It is not a structural safety assessment.",
            ["Valid area, length, width, and image dimensions are required."], calibration_status,
        )

    diagonal = math.hypot(width_px, height_px)
    short_side = min(width_px, height_px)
    relative_length = min(length_px / diagonal, 1.0)
    relative_mean_width = min(mean_width_px / short_side, 1.0)
    relative_width = min(max_width_px / short_side, 1.0)
    weights = SCORING_CONFIG["weights"]
    normalizers = SCORING_CONFIG["normalizers"]
    area_score = weights["area"] * 100 * min(area_pct / normalizers["area_percentage_full_score"], 1.0)
    mean_width_score = weights["mean_width"] * 100 * min(relative_mean_width / normalizers["mean_width_fraction_full_score"], 1.0)
    max_width_score = weights["max_width"] * 100 * min(relative_width / normalizers["max_width_fraction_full_score"], 1.0)
    length_score = weights["relative_length"] * 100 * min(relative_length / normalizers["length_fraction_full_score"], 1.0)
    score = round(min(100.0, area_score + mean_width_score + max_width_score + length_score), 1)

    levels = SCORING_CONFIG["levels"]
    if score >= levels["critical_min"]:
        category = "Critical"
    elif score > levels["medium_max"]:
        category = "High"
    elif score > levels["low_max"]:
        category = "Medium"
    else:
        category = "Low"

    class_name = str(classification.get("prediction", "")).strip().lower()
    if class_name not in {"cracked", "uncracked"}:
        return _empty_result(
            "insufficient_data",
            "Visual severity was not assigned because the classifier returned no recognized class. It is not a structural safety assessment.",
            ["A valid Cracked or Uncracked classification is required."], calibration_status,
        )
    crack_area = _finite_nonnegative(geometry.get("crack_pixel_area")) or 0.0
    if class_name == "cracked" and crack_area == 0:
        return _empty_result(
            "insufficient_data",
            "Severity was not assigned because classification and segmentation disagree: the classifier predicts Cracked, but the segmentation mask contains no crack pixels. This is not a structural safety assessment.",
            ["Classification indicates cracking, but segmentation found no crack pixels."], calibration_status,
            ["Conflicting model evidence requires image review."],
        )

    area_review_required = (
        class_name == "uncracked"
        and area_pct >= DISAGREEMENT_REVIEW_COVERAGE_PERCENT
    )
    critical_conflict_review_required = class_name == "uncracked" and category == "Critical"
    disagreement = area_review_required or critical_conflict_review_required
    if area_review_required:
        missing_information = [
            f"Classification predicts Uncracked while mask coverage is {area_pct:.3f}%, at or above the {DISAGREEMENT_REVIEW_COVERAGE_PERCENT:g}% review trigger.",
            "Review the original image and both model outputs before assigning severity.",
        ]
    elif critical_conflict_review_required:
        missing_information = [
            f"Classification predicts Uncracked while the geometry score reaches Critical ({score}/100), despite mask coverage being below the {DISAGREEMENT_REVIEW_COVERAGE_PERCENT:g}% area review trigger.",
            "Review the original image and both model outputs before assigning severity.",
        ]
    else:
        missing_information = []

    score_breakdown = [
        {"key": "area", "name": "Crack area", "value": area_pct, "unit": "%", "score_contribution": round(area_score, 1), "maximum_contribution": 35.0},
        {"key": "mean_width", "name": "Mean crack width", "value": round(mean_width_px, 2), "unit": "px", "score_contribution": round(mean_width_score, 1), "maximum_contribution": 20.0},
        {"key": "max_width", "name": "Maximum crack width", "value": round(max_width_px, 2), "unit": "px", "score_contribution": round(max_width_score, 1), "maximum_contribution": 15.0},
        {"key": "length", "name": "Estimated crack length", "value": round(length_px, 1), "unit": "px", "score_contribution": round(length_score, 1), "maximum_contribution": 30.0},
    ]
    if disagreement:
        limitations.extend([
            "The classifier predicts Uncracked while segmentation identifies substantial mask coverage.",
            "The provisional geometry score is shown for review only; it is not an assigned severity category.",
        ])
        if calibration_status != "calibrated":
            limitations.append("Physical crack dimensions are unavailable because the image has no valid scale calibration.")
        if quality.get("status") != "PASSED":
            limitations.append("The source image quality warning may reduce measurement reliability.")
        return {
            "status": "review_required",
            "status_label": "Review Required – Model Disagreement",
            "category": None,
            "score": score,
            "scoring_version": SCORING_CONFIG["version"],
            "score_breakdown": score_breakdown,
            "contributing_factors": [
                {"name": item["name"], "value": item["value"], "unit": item["unit"], "score_contribution": item["score_contribution"], "maximum_contribution": item["maximum_contribution"]}
                for item in score_breakdown
            ] + [
                {"name": "Classifier result", "value": classification.get("prediction"), "score_contribution": 0.0, "maximum_contribution": 0.0},
                {"name": "Classifier confidence (not used in severity)", "value": classification.get("confidence"), "score_contribution": 0.0, "maximum_contribution": 0.0},
            ],
            "explanation": f"Review Required – Model Disagreement. A provisional visual geometry score of {score}/100 is provided for review, but no severity category is assigned because the classifier predicts Uncracked while the mask covers {area_pct:.3f}% of the image. This is not a structural safety assessment.",
            "missing_information": missing_information,
            "calibration_status": calibration_status,
            "assessment_confidence": "limited",
            "limitations": list(dict.fromkeys(limitations)),
            "classifier_prediction": classification.get("prediction"),
            "classifier_confidence": classification.get("confidence"),
            "mask_coverage_percent": area_pct,
            "review_trigger_coverage_percent": DISAGREEMENT_REVIEW_COVERAGE_PERCENT,
            "review_reason": (
                "critical_geometry_score_with_uncracked_prediction"
                if critical_conflict_review_required
                else "uncracked_prediction_with_substantial_mask"
            ),
            "classifier_confidence_separate": True,
        }
    factors = [
        {"name": item["name"], "value": item["value"], "unit": item["unit"], "score_contribution": item["score_contribution"], "maximum_contribution": item["maximum_contribution"]}
        for item in score_breakdown
    ] + [
        {"name": "Classifier result", "value": classification.get("prediction"), "score_contribution": 0.0, "maximum_contribution": 0.0},
        {"name": "Classifier confidence (not used in severity)", "value": classification.get("confidence"), "score_contribution": 0.0, "maximum_contribution": 0.0},
        {"name": "Image quality status", "value": quality.get("status"), "score_contribution": 0.0, "maximum_contribution": 0.0},
    ]
    if calibration_status == "calibrated":
        factors.append({"name": "Image scale calibration", "value": calibration.get("mm_per_pixel"), "unit": "mm/px", "score_contribution": 0.0})
        if _finite_nonnegative(geometry.get("mean_width_mm")) is not None:
            factors.append({"name": "Calibrated average width", "value": geometry.get("mean_width_mm"), "unit": "mm", "score_contribution": 0.0})
        if _finite_nonnegative(geometry.get("max_width_mm")) is not None:
            factors.append({"name": "Calibrated maximum width", "value": geometry.get("max_width_mm"), "unit": "mm", "score_contribution": 0.0})
    if calibration_status != "calibrated":
        missing_information.append("Physical dimensions are unavailable because the image has no valid scale calibration.")
        limitations.append("This score uses image-relative measurements; physical crack size is unknown.")
    if quality.get("status") != "PASSED":
        missing_information.append("Image quality warnings may reduce measurement reliability.")
        limitations.append("The source image did not pass every quality check.")
    if class_name == "uncracked" and crack_area > 0:
        missing_information.append("Classification and segmentation disagree; review the mask and image.")
        limitations.append("The classifier and segmentation model returned conflicting evidence.")
    elif class_name == "cracked" and crack_area == 0:
        missing_information.append("Classification indicates cracking, but segmentation found no crack pixels.")
        limitations.append("The classifier and segmentation model returned conflicting evidence.")

    reliable = not missing_information
    category_range = {
        "Low": "0–24.9",
        "Medium": "25–49.9",
        "High": "50–74.9",
        "Critical": "75–100",
    }[category]
    explanation = (
        f"{category} preliminary visual category (score {score}/100; {category_range} band). "
        f"Area contributes {round(area_score, 1)}/35, mean width {round(mean_width_score, 1)}/20, "
        f"maximum width {round(max_width_score, 1)}/15, and length {round(length_score, 1)}/30. "
        "This image-based estimate is not a structural safety assessment."
    )
    return {
        "status": "preliminary",
        "status_label": "Preliminary Visual Severity",
        "category": category,
        "score": score,
        "scoring_version": SCORING_CONFIG["version"],
        "score_breakdown": score_breakdown,
        "contributing_factors": factors,
        "explanation": explanation,
        "missing_information": missing_information,
        "calibration_status": calibration_status,
        "assessment_confidence": "limited" if not reliable else "moderate",
        "limitations": list(dict.fromkeys(limitations)),
        "classifier_prediction": classification.get("prediction"),
        "classifier_confidence": classification.get("confidence"),
        "classifier_confidence_separate": True,
    }
