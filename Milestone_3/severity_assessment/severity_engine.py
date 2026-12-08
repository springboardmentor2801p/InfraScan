"""
Milestone 3: Damage Severity Assessment & Prioritization Engine
Implements engineering damage evaluation from PDF Section 5 Modules 10 & 16:
- Severity Categories: No Visible Damage, Minor, Moderate, Severe, Critical
- Priority Categories: Routine Monitoring, Low Priority, Medium Priority, High Priority, Urgent Engineering Review
- Quantitative inputs: Crack density (%), Max/Avg Crack Width (mm), Defect Types, Asset Material
"""

from typing import Dict, Any, List

class DamageSeverityEngine:
    def __init__(self):
        # Engineering thresholds based on standard civil infrastructure inspection guidelines (e.g., ACI 224R-01)
        self.width_thresholds_mm = {
            "hairline": 0.30,     # < 0.3mm: Minor
            "moderate": 1.00,     # 0.3mm - 1.0mm: Moderate
            "severe": 2.50,       # 1.0mm - 2.5mm: Severe
            "critical": 2.50      # > 2.5mm: Critical structural review
        }
        self.density_thresholds = {
            "minor": 0.50,        # < 0.5% crack density
            "moderate": 2.00,     # 0.5% - 2.0%
            "severe": 5.00        # > 5.0%
        }

    def assess_damage(
        self,
        crack_detected: bool,
        geometry: Dict[str, Any],
        surface_defects: List[Dict[str, Any]],
        asset_material: str = "Reinforced Concrete",
        asset_type: str = "Bridges"
    ) -> Dict[str, Any]:
        """
        Executes multi-factor assessment:
        Calculates damage score (0-100), overall severity, priority category, and engineering rationale.
        """
        if not crack_detected and len(surface_defects) == 0:
            return {
                "overall_severity": "No Visible Damage",
                "damage_score": 0.0,
                "priority_category": "Routine Monitoring",
                "crack_density_percent": 0.0,
                "total_crack_area_px": 0.0,
                "inspected_surface_area_px": geometry.get("surface_area_px", 409600.0),
                "engineering_recommendation": "No defect detected. Continue standard cyclical inspection schedule.",
                "rationale": "Automated visual analysis detected normal surface texture with zero structural anomalies."
            }

        crack_density = geometry.get("crack_density_percent", 0.0)
        max_width_mm = geometry.get("max_width_mm", 0.0)
        avg_width_mm = geometry.get("avg_width_mm", 0.0)
        branching_points = geometry.get("branching_points", 0)

        # Baseline score calculation (0 to 100)
        # 1. Width factor (up to 40 pts)
        width_score = min(40.0, (max_width_mm / 3.0) * 40.0) if max_width_mm > 0 else 0.0
        # 2. Density factor (up to 30 pts)
        density_score = min(30.0, (crack_density / 4.0) * 30.0)
        # 3. Branching complexity (up to 15 pts)
        branch_score = min(15.0, branching_points * 3.5)
        # 4. Surface defects (up to 15 pts)
        defect_score = min(15.0, len(surface_defects) * 5.0)

        total_score = round(width_score + density_score + branch_score + defect_score, 1)
        total_score = min(100.0, max(0.0, total_score))

        # Check for Critical triggers
        has_exposed_rebar = any(d.get("defect_category") == "Exposed reinforcement" for d in surface_defects)
        has_severe_spalling = any(d.get("defect_category") == "Concrete spalling" and d.get("severity_level") == "Severe" for d in surface_defects)

        reasons = []
        if max_width_mm > self.width_thresholds_mm["critical"]:
            reasons.append(f"Maximum crack width ({max_width_mm:.2f} mm) exceeds critical 2.50 mm threshold.")
        if crack_density > self.density_thresholds["severe"]:
            reasons.append(f"Surface crack density ({crack_density:.2f}%) exceeds severe 5.0% threshold.")
        if branching_points >= 4:
            reasons.append(f"Extensive map/alligator cracking detected with {branching_points} branching junctions.")
        if has_exposed_rebar:
            reasons.append("Structural reinforcement steel is exposed to atmospheric corrosion.")
        if has_severe_spalling:
            reasons.append("Severe concrete spalling cavity compromising outer cover concrete.")

        # Determine Category & Priority
        if total_score >= 75.0 or has_exposed_rebar or max_width_mm > 3.0:
            severity = "Critical"
            priority = "Urgent Engineering Review"
            recommendation = (
                "IMMEDIATE ACTION REQUIRED: Dispatch certified structural engineer for physical nondestructive "
                "evaluation (NDE) and structural safety inspection. Implement immediate load/traffic monitoring if applicable."
            )
        elif total_score >= 50.0 or has_severe_spalling or max_width_mm >= 1.50:
            severity = "Severe"
            priority = "High Priority"
            recommendation = (
                "Schedule priority engineering review within 14 days. Prepare concrete repair and epoxy injection work order."
            )
        elif total_score >= 25.0 or max_width_mm >= 0.50 or crack_density >= 0.8:
            severity = "Moderate"
            priority = "Medium Priority"
            recommendation = (
                "Monitor defect progression on 3-month cycle. Seal surface cracks to prevent water and chloride ingress."
            )
        else:
            severity = "Minor"
            priority = "Low Priority"
            recommendation = (
                "Hairline/minor surface distress observed. Maintain routine inspection schedule and re-scan next cycle."
            )

        rationale = " ".join(reasons) if reasons else f"Surface distress scored at {total_score}/100 based on width and defect density."

        return {
            "overall_severity": severity,
            "damage_score": total_score,
            "priority_category": priority,
            "crack_density_percent": crack_density,
            "total_crack_area_px": geometry.get("total_crack_area_px", 0.0),
            "inspected_surface_area_px": geometry.get("surface_area_px", 409600.0),
            "engineering_recommendation": recommendation,
            "rationale": rationale,
            "structural_safety_disclaimer": (
                "DISCLAIMER: In strict accordance with civil engineering codes (ACI 224R-01, FHWA BIRM), "
                "visual damage analysis alone is insufficient to establish structural integrity or load-bearing capacity. "
                "Critical alerts indicate that physical on-site non-destructive evaluation (NDE) by a licensed "
                "Professional Engineer is required."
            )
        }
