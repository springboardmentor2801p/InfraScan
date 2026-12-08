"""
InfraScan Maintenance Prioritization & Damage Analytics Engine
Implements multi-criteria decision ranking for civil asset intervention
and aggregates fleet-wide structural health metrics.
"""

from typing import Dict, Any, List
from sqlalchemy.orm import Session
import models
from damage_severity_engine import severity_engine
from historical_comparison import summarize_inspection


# Base unit repair costs (in INR / USD standard rates per unit)
REPAIR_COST_ESTIMATES = {
    "D00_Longitudinal_Crack": 450.0,    # per linear meter crack seal
    "D10_Transverse_Crack":   550.0,    # per linear meter route & seal
    "D20_Alligator_Crack":    2800.0,   # per sq meter full-depth patch
    "D40_Pothole":            3500.0,   # per crater rapid pothole fill
    "Geometric_Aperture_Exceedance": 4200.0 # epoxy structural injection
}


def compute_fleet_maintenance_prioritization(db: Session) -> Dict[str, Any]:
    """
    Ranks all infrastructure assets by urgency, computes estimated budget requirements,
    and returns fleet-wide defect analytics.
    """
    assets = db.query(models.InfrastructureAsset).all()
    prioritized_list = []
    
    fleet_metrics = {
        "total_assets": len(assets),
        "good_condition_count": 0,
        "satisfactory_count": 0,
        "fair_count": 0,
        "poor_count": 0,
        "critical_hazard_count": 0,
        "total_fleet_defects": 0,
        "defect_type_distribution": {
            "D00_Longitudinal_Crack": 0,
            "D10_Transverse_Crack": 0,
            "D20_Alligator_Crack": 0,
            "D40_Pothole": 0,
            "Concrete_Crack": 0
        },
        "total_estimated_budget": 0.0
    }

    for a in assets:
        # Find latest inspection
        latest_insp = (
            db.query(models.Inspection)
            .filter(models.Inspection.asset_id == a.asset_id)
            .order_by(models.Inspection.inspection_id.desc())
            .first()
        )

        if not latest_insp:
            # Asset registered without inspection data
            prioritized_list.append({
                "asset_id": str(a.asset_id),
                "asset_code": a.asset_code,
                "asset_name": a.name,
                "asset_type": str(a.asset_type),
                "condition_score": 100.0,
                "rating": "Uninspected",
                "priority_rank": 99,
                "priority_label": "Scheduled",
                "badge_color": "#94a3b8",
                "defects_count": 0,
                "estimated_repair_cost": 0.0,
                "recommended_action": "Initial Baseline Inspection Required"
            })
            continue

        summary = summarize_inspection(db, latest_insp)
        score = summary["condition_score"]
        total_defects = summary["total_defects"]

        # Track fleet totals
        fleet_metrics["total_fleet_defects"] += total_defects
        for d_type, count in summary["defect_type_breakdown"].items():
            clean_key = d_type if d_type in fleet_metrics["defect_type_distribution"] else "Concrete_Crack"
            fleet_metrics["defect_type_distribution"][clean_key] = (
                fleet_metrics["defect_type_distribution"].get(clean_key, 0) + count
            )

        # Cost estimation
        asset_cost = 0.0
        for d_type, count in summary["defect_type_breakdown"].items():
            unit_cost = REPAIR_COST_ESTIMATES.get(d_type, 1200.0)
            asset_cost += unit_cost * count

        fleet_metrics["total_estimated_budget"] += asset_cost

        # Categorize condition
        if score >= 85.0:
            fleet_metrics["good_condition_count"] += 1
            priority_rank = 5
            priority_label = "Routine"
            badge_color = "#10b981"
        elif score >= 70.0:
            fleet_metrics["satisfactory_count"] += 1
            priority_rank = 4
            priority_label = "Preventive"
            badge_color = "#3b82f6"
        elif score >= 55.0:
            fleet_metrics["fair_count"] += 1
            priority_rank = 3
            priority_label = "Moderate"
            badge_color = "#f59e0b"
        elif score >= 40.0:
            fleet_metrics["poor_count"] += 1
            priority_rank = 2
            priority_label = "Urgent"
            badge_color = "#f97316"
        else:
            fleet_metrics["critical_hazard_count"] += 1
            priority_rank = 1
            priority_label = "Critical Hazard"
            badge_color = "#ef4444"

        prioritized_list.append({
            "asset_id": str(a.asset_id),
            "asset_code": a.asset_code,
            "asset_name": a.name,
            "asset_type": str(a.asset_type),
            "condition_score": score,
            "rating": summary["structural_rating"],
            "priority_rank": priority_rank,
            "priority_label": priority_label,
            "badge_color": badge_color,
            "defects_count": total_defects,
            "worst_severity": summary["highest_severity"],
            "estimated_repair_cost": round(asset_cost, 2),
            "recommended_action": summary["recommended_action"],
            "latest_inspection_date": summary["scheduled_date"]
        })

    # Sort: Rank 1 (Critical) at the top, followed by lowest condition score
    prioritized_list.sort(key=lambda x: (x["priority_rank"], x["condition_score"]))

    fleet_metrics["total_estimated_budget"] = round(fleet_metrics["total_estimated_budget"], 2)

    return {
        "fleet_summary": fleet_metrics,
        "prioritized_assets": prioritized_list
    }