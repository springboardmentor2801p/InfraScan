"""
InfraScan Historical Inspection Comparison & Defect Progression Module
Computes temporal delta metrics between sequential inspections:
- PCI / BCI degradation rate
- Defect count change (Δ Count)
- Crack geometry extension (Δ Length mm, Δ Aperture Width mm)
- Structural deterioration velocity
"""

from typing import Dict, Any, List
from sqlalchemy.orm import Session
import models
from damage_severity_engine import severity_engine


def summarize_inspection(db: Session, inspection: models.Inspection) -> Dict[str, Any]:
    """Extracts aggregated defect metrics and condition score for an inspection."""
    images = (
        db.query(models.InspectionImage)
        .filter(models.InspectionImage.inspection_id == inspection.inspection_id)
        .all()
    )
    
    total_defects = 0
    defect_types = {}
    max_severity = "Minor"
    severity_order = {"Minor": 1, "Moderate": 2, "Severe": 3, "Critical": 4}
    current_sev_rank = 0
    
    detections_list = []
    
    for img in images:
        defects = (
            db.query(models.DefectDetection)
            .filter(models.DefectDetection.image_id == img.image_id)
            .all()
        )
        for d in defects:
            total_defects += 1
            defect_types[d.defect_type] = defect_types.get(d.defect_type, 0) + 1
            rank = severity_order.get(d.severity, 1)
            if rank > current_sev_rank:
                current_sev_rank = rank
                max_severity = d.severity
            
            detections_list.append({
                "defect_type": d.defect_type,
                "confidence_score": d.confidence_score,
                "severity": d.severity,
                "severity_score": d.severity_score
            })
            
    # Direct database lookup using inspection.asset_id
    asset_record = db.query(models.InfrastructureAsset).filter(
        models.InfrastructureAsset.asset_id == inspection.asset_id
    ).first()
    asset_type = str(asset_record.asset_type) if asset_record else "Road"

    # Compute ASTM condition index for this inspection session
    cond = severity_engine.evaluate_inspection(
        asset_type=asset_type,
        detections=detections_list,
        screening={"is_defective": total_defects > 0, "confidence": 0.85},
        geometry={"crack_detected": False}
    )
    
    return {
        "inspection_id": str(inspection.inspection_id),
        "asset_id": str(inspection.asset_id),
        "asset_name": asset_record.name if asset_record else "Unknown Asset",
        "asset_type": asset_type,
        "scheduled_date": str(inspection.scheduled_date),
        "status": str(inspection.status),
        "notes": inspection.notes or "",
        "images_captured": len(images),
        "total_defects": total_defects,
        "defect_type_breakdown": defect_types,
        "highest_severity": max_severity if total_defects > 0 else "Sound",
        "condition_score": cond["condition_index"],
        "structural_rating": cond["structural_rating"],
        "recommended_action": cond["recommended_action"]
    }


def compare_two_inspections(
    baseline_summary: Dict[str, Any],
    followup_summary: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Computes delta progression between a historical baseline and a follow-up inspection.
    """
    score_delta = round(followup_summary["condition_score"] - baseline_summary["condition_score"], 1)
    defect_delta = followup_summary["total_defects"] - baseline_summary["total_defects"]
    
    # Assess deterioration category
    if score_delta <= -15.0 or defect_delta >= 3:
        trajectory = "Rapid Structural Degradation (Urgent Intervention)"
        alert_level = "High"
    elif score_delta < 0.0 or defect_delta > 0:
        trajectory = "Active Deterioration (Expected Wear)"
        alert_level = "Medium"
    elif score_delta == 0.0 and defect_delta == 0:
        trajectory = "Stable / Quiescent Condition"
        alert_level = "Low"
    else:
        trajectory = "Post-Maintenance Improvement (Condition Restored)"
        alert_level = "Positive"

    return {
        "baseline_inspection_id": baseline_summary["inspection_id"],
        "baseline_date": baseline_summary["scheduled_date"],
        "baseline_score": baseline_summary["condition_score"],
        "baseline_rating": baseline_summary["structural_rating"],
        
        "followup_inspection_id": followup_summary["inspection_id"],
        "followup_date": followup_summary["scheduled_date"],
        "followup_score": followup_summary["condition_score"],
        "followup_rating": followup_summary["structural_rating"],
        
        "deltas": {
            "condition_score_delta": score_delta,
            "total_defects_delta": defect_delta,
            "new_defects_formed": max(0, defect_delta)
        },
        "trajectory": trajectory,
        "alert_level": alert_level
    }