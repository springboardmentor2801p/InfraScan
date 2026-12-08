"""
Milestone 3: Damage Progression & Historical Analysis Engine
Compares historical inspections from PDF Section 5 Module 15:
- Previous vs current inspection alignment
- Crack length, width, and area increase rates
- New crack fissure formation detection
- Structural progression risk trend
"""

from typing import Dict, Any, Optional
from datetime import datetime
import numpy as np
import cv2

class DamageProgressionAnalyzer:
    def __init__(self):
        pass

    def compare_inspections(
        self,
        prev_geom: Dict[str, Any],
        curr_geom: Dict[str, Any],
        prev_severity: str = "Minor",
        curr_severity: str = "Moderate",
        days_between: int = 180
    ) -> Dict[str, Any]:
        """
        Calculates damage growth metrics across time:
        - Absolute & percentage increases in length, max width, avg width, and area
        - Progression rate per month (30 days)
        - Structural degradation status
        """
        # Previous values
        p_len = max(0.1, prev_geom.get("length_mm", 0.0))
        p_max_w = max(0.05, prev_geom.get("max_width_mm", 0.0))
        p_avg_w = max(0.05, prev_geom.get("avg_width_mm", 0.0))
        p_area = max(0.01, prev_geom.get("crack_area_cm2", 0.0))
        p_density = prev_geom.get("crack_density_percent", 0.0)

        # Current values
        c_len = curr_geom.get("length_mm", 0.0)
        c_max_w = curr_geom.get("max_width_mm", 0.0)
        c_avg_w = curr_geom.get("avg_width_mm", 0.0)
        c_area = curr_geom.get("crack_area_cm2", 0.0)
        c_density = curr_geom.get("crack_density_percent", 0.0)

        # Deltas
        delta_len = round(c_len - p_len, 2)
        pct_len = round(((c_len - p_len) / p_len) * 100.0, 1)

        delta_max_w = round(c_max_w - p_max_w, 2)
        pct_max_w = round(((c_max_w - p_max_w) / p_max_w) * 100.0, 1)

        delta_area = round(c_area - p_area, 3)
        pct_area = round(((c_area - p_area) / p_area) * 100.0, 1)

        delta_density = round(c_density - p_density, 3)

        # Monthly growth rates
        months = max(1.0, days_between / 30.0)
        len_growth_rate_per_month = round(delta_len / months, 2)
        width_growth_rate_per_month = round(delta_max_w / months, 3)

        # Determine Progression Trend
        if pct_len > 25.0 or pct_max_w > 30.0 or delta_max_w > 0.8:
            trend = "Accelerating Deterioration"
            risk_level = "High Risk"
            summary = (
                f"Defect is propagating rapidly: +{pct_len}% length growth and +{pct_max_w}% width expansion "
                f"over {days_between} days ({width_growth_rate_per_month} mm/month)."
            )
        elif delta_len > 0 or delta_max_w > 0:
            trend = "Steady Progression"
            risk_level = "Moderate Risk"
            summary = (
                f"Normal fatigue progression: +{pct_len}% length growth ({len_growth_rate_per_month} mm/month)."
            )
        else:
            trend = "Stable / Quiescent"
            risk_level = "Low Risk"
            summary = "No visible defect expansion observed between inspection cycles."

        return {
            "days_between_inspections": days_between,
            "progression_trend": trend,
            "risk_level": risk_level,
            "summary": summary,
            "deltas": {
                "length_increase_mm": delta_len,
                "length_increase_percent": pct_len,
                "max_width_increase_mm": delta_max_w,
                "max_width_increase_percent": pct_max_w,
                "area_increase_cm2": delta_area,
                "area_increase_percent": pct_area,
                "crack_density_change_percent": delta_density
            },
            "growth_rates": {
                "length_mm_per_month": len_growth_rate_per_month,
                "width_mm_per_month": width_growth_rate_per_month
            },
            "severity_transition": f"{prev_severity} → {curr_severity}"
        }
