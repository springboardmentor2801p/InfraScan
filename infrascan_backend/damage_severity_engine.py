from typing import Dict, Any, List


ROAD_DEFECT_LABELS = {
    "d00_longitudinal_crack": "D00 Longitudinal Crack",
    "longitudinal_crack": "D00 Longitudinal Crack",
    "d10_transverse_crack": "D10 Transverse Crack",
    "transverse_crack": "D10 Transverse Crack",
    "d20_alligator_crack": "D20 Alligator / Fatigue Cracking",
    "alligator_crack": "D20 Alligator / Fatigue Cracking",
    "d40_pothole": "D40 Pothole / Localized Patch",
    "pothole": "D40 Pothole / Localized Patch",
    "general_concrete_crack": "Surface Linear Distress",
}

STRUCTURAL_DEFECT_LABELS = {
    "d00_longitudinal_crack": "Structural Flexural / Shear Crack",
    "longitudinal_crack": "Structural Flexural / Shear Crack",
    "d10_transverse_crack": "Transverse Structural Crack",
    "transverse_crack": "Transverse Structural Crack",
    "d20_alligator_crack": "Map / Shrinkage Cracking Network",
    "alligator_crack": "Map / Shrinkage Cracking Network",
    "d40_pothole": "Concrete Cover Spalling / Delamination",
    "pothole": "Concrete Cover Spalling / Delamination",
    "general_concrete_crack": "Structural Concrete Surface Crack",
}


class DamageSeverityEngine:
    def map_defect_taxonomy(self, raw_defect_type: str, asset_type: str) -> str:
        key = str(raw_defect_type or "").lower().strip().replace(" ", "_")
        is_road = str(asset_type or "").lower() in ("road", "highway", "pavement")
        mapping = ROAD_DEFECT_LABELS if is_road else STRUCTURAL_DEFECT_LABELS
        return mapping.get(key, str(raw_defect_type or "Distress").replace("_", " ").title())

    def compute_defect_severity(
        self,
        defect_type: str,
        confidence_score: float,
        bbox_area_ratio: float,
        max_width_mm: float = 0.0,
        crack_density_pct: float = 0.0,
    ) -> Dict[str, Any]:
        dtype = str(defect_type or "").lower()
        type_weight = 1.0
        if "pothole" in dtype or "alligator" in dtype or "d40" in dtype or "d20" in dtype:
            type_weight = 1.15
        elif "structural" in dtype or "concrete" in dtype:
            type_weight = 1.08

        safe_width = float(max_width_mm or 0.0)
        safe_density = float(crack_density_pct or 0.0)
        safe_area = float(bbox_area_ratio or 0.0)
        safe_conf = float(confidence_score or 0.0)

        width_component = min(40.0, (safe_width / 6.0) * 35.0) if safe_width > 0 else 10.0
        area_component = min(25.0, safe_area * 120.0)
        density_component = min(15.0, safe_density * 3.0)
        conf_component = min(20.0, max(0.0, safe_conf) * 20.0)

        raw_score = (width_component + area_component + density_component + conf_component) * type_weight
        severity_score = int(round(max(12.0, min(96.0, raw_score))))

        if severity_score >= 78 or safe_width > 5.0:
            severity = "Critical"
        elif severity_score >= 58 or safe_width > 2.0:
            severity = "Severe"
        elif severity_score >= 35 or safe_width > 0.4:
            severity = "Moderate"
        else:
            severity = "Minor"

        return {
            "severity": severity,
            "severity_score": severity_score,
        }

    def evaluate_inspection(
        self,
        asset_type: str,
        detections: List[Dict[str, Any]],
        screening: Dict[str, Any],
        geometry: Dict[str, Any],
        calibration_mm_per_px: float = 0.5,
    ) -> Dict[str, Any]:
        is_road = str(asset_type or "").lower() in ("road", "highway", "pavement")
        index_name = "PCI" if is_road else "BCI"
        standard_ref = "ASTM D6433" if is_road else "Eurocode 2 / IRC:SP:35"

        geom = geometry or {}
        has_crack = bool(geom.get("crack_detected"))
        max_width_mm = float(geom.get("max_width_mm") or 0.0) if has_crack else 0.0
        length_mm = float(geom.get("length_mm") or 0.0) if has_crack else 0.0
        density_pct = float(geom.get("crack_density_pct") or 0.0)

        deduct_values: List[Dict[str, Any]] = []
        for idx, d in enumerate(detections or []):
            sev_score = float(d.get("severity_score") or 25.0)
            conf = float(d.get("confidence_score") or 0.5)
            dv = round(min(38.0, (sev_score / 100.0) * 32.0 * max(0.4, conf)), 1)
            label = d.get("display_label") or self.map_defect_taxonomy(d.get("defect_type", ""), asset_type)
            deduct_values.append({
                "defect_id": idx + 1,
                "defect_type": label,
                "severity": d.get("severity", "Moderate"),
                "deduct_value": dv,
            })

        if not deduct_values and has_crack:
            geom_dv = round(min(34.0, (max_width_mm / 5.0) * 22.0 + density_pct * 2.5), 1)
            deduct_values.append({
                "defect_id": 1,
                "defect_type": "Segmented Surface Crack",
                "severity": "Moderate" if max_width_mm <= 2.0 else "Severe",
                "deduct_value": max(6.0, geom_dv),
            })

        if not deduct_values:
            cdv = 0.0
        else:
            sorted_dvs = sorted([item["deduct_value"] for item in deduct_values], reverse=True)
            primary_dv = sorted_dvs[0]
            secondary_dv = sum(sorted_dvs[1:]) * 0.35
            aperture_penalty = 14.0 if max_width_mm > 6.0 else (7.0 if max_width_mm > 2.0 else 0.0)
            cdv = round(min(88.0, primary_dv + secondary_dv + aperture_penalty), 1)

        condition_index = int(round(max(12.0, min(100.0, 100.0 - cdv))))

        if condition_index >= 85:
            rating = "Good"
            color = "#10b981"
            action = "Routine Monitoring (No Immediate Intervention Required)"
        elif condition_index >= 70:
            rating = "Satisfactory"
            color = "#38bdf8"
            action = "Preventive Crack Sealing & Scheduled Re-Inspection"
        elif condition_index >= 55:
            rating = "Fair"
            color = "#f59e0b"
            action = "Targeted Surface Rehabilitation & Structural Engineering Review"
        elif condition_index >= 40:
            rating = "Poor"
            color = "#f97316"
            action = "Priority Structural Repair & Load-Path Verification"
        else:
            rating = "Critical Hazard"
            color = "#ef4444"
            action = "Mandatory Certified Civil Engineer Inspection & Urgent Intervention"

        return {
            "condition_index": condition_index,
            "condition_index_name": index_name,
            "assessment_standard": standard_ref,
            "initial_score": 100,
            "corrected_deduct_value": cdv,
            "deduct_values": deduct_values,
            "structural_rating": rating,
            "rating_color": color,
            "recommended_action": action,
            "requires_civil_engineer_signoff": condition_index < 40 or max_width_mm > 6.0,
            "max_aperture_mm": max_width_mm,
            "total_crack_length_mm": length_mm,
        }


severity_engine = DamageSeverityEngine()