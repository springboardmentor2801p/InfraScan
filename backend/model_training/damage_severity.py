
"""
InfraScan - Damage Severity Assessment

Prototype rule-based assessment using segmentation coverage.
This is not a structural safety assessment.
"""


def assess_damage_severity(
    detection_result,
    segmentation_result,
    geometry_result
):
    """
    Estimate image-level damage severity.

    Coverage thresholds:
        Below 1%       : Low
        1% to 5%       : Moderate
        Above 5%       : High

    Measurements are image-pixel based and are not
    calibrated real-world structural measurements.
    """

    result = {
        "status": "Insufficient Data",
        "severity": "Not Assessed",
        "coverage_percent": None,
        "detection_count": 0,
        "basis": None,
        "explanation": None,
        "limitations": (
            "Prototype rule-based estimate. "
            "Not a structural safety assessment."
        )
    }

    # Get YOLO detection count when available.
    if detection_result.get("status") == "Success":
        result["detection_count"] = (
            detection_result.get("detection_count", 0)
        )

    coverage = None

    # Prefer the geometry module's calculated coverage.
    if geometry_result.get("status") == "Success":
        coverage = geometry_result.get("coverage_percent")
        result["basis"] = "Geometry segmentation coverage"

    # Otherwise calculate coverage from segmentation pixels.
    elif segmentation_result.get("status") == "Success":

        crack_pixels = segmentation_result.get("crack_pixels", 0)
        total_pixels = segmentation_result.get("total_pixels", 0)

        if total_pixels and total_pixels > 0:
            coverage = (crack_pixels / total_pixels) * 100
            result["basis"] = "U-Net segmentation coverage"

    # No reliable coverage measurement available.
    if coverage is None:
        result["explanation"] = (
            "Severity could not be estimated because "
            "valid segmentation coverage is unavailable."
        )
        return result

    coverage = max(0.0, float(coverage))

    result["coverage_percent"] = round(coverage, 4)

    # Rule-based severity classification.
    if coverage == 0:
        if result["detection_count"] > 0:
            result["status"] = "Review Required"
            result["severity"] = "Not Assessed"
            result["explanation"] = (
                "YOLO detected possible damage, but U-Net "
                "segmentation produced zero damage coverage. "
                "Manual review is recommended."
            )
        else:
            result["status"] = "Success"
            result["severity"] = "No Damage Detected"
            result["explanation"] = (
                "The current models did not identify "
                "measurable damage in this image."
            )

    elif coverage < 1.0:
        result["status"] = "Success"
        result["severity"] = "Low"
        result["explanation"] = (
            "Detected segmentation coverage is below 1% "
            "of the image area."
        )

    elif coverage <= 5.0:
        result["status"] = "Success"
        result["severity"] = "Moderate"
        result["explanation"] = (
            "Detected segmentation coverage is between "
            "1% and 5% of the image area."
        )

    else:
        result["status"] = "Success"
        result["severity"] = "High"
        result["explanation"] = (
            "Detected segmentation coverage exceeds "
            "5% of the image area."
        )

    return result
