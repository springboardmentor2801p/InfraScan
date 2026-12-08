"""
Milestone 3: Infrastructure Damage Analytics Engine
===================================================
Implements PDF Section 5 Module 17 & 18 / Task 10:
Computes structured damage analytics from actual database inspection findings:
- Damage category distribution (Spalling, Corrosion, Exposed Rebar, Potholes, Crack Types)
- Severity distribution (Minor, Moderate, Severe, Critical)
- Infrastructure condition health trends across asset categories
- Inspection workflow throughput statistics
- Maintenance prioritization and work order resolution metrics
"""

from typing import Dict, Any, List
from collections import defaultdict
from sqlalchemy.orm import Session
from shared.database.models import (
    InfrastructureAsset, Inspection, InspectionImage, AnalysisResult,
    DamageSeverityAssessment, SurfaceDamageDefect, MaintenanceTask
)

def compute_comprehensive_damage_analytics(db: Session) -> Dict[str, Any]:
    """
    Computes analytical aggregations over all stored inspection records.
    All metrics are derived directly from the relational database without fabrication.
    """
    total_assets = db.query(InfrastructureAsset).count()
    total_inspections = db.query(Inspection).count()
    total_analyses = db.query(AnalysisResult).count()
    cracked_count = db.query(AnalysisResult).filter(AnalysisResult.crack_detected == True).count()

    # 1. Severity Distribution
    severity_counts = {
        "No Visible Damage": 0,
        "Minor": 0,
        "Moderate": 0,
        "Severe": 0,
        "Critical": 0
    }
    for row in db.query(DamageSeverityAssessment.overall_severity).all():
        sev = row[0]
        if sev in severity_counts:
            severity_counts[sev] += 1
        elif sev:
            severity_counts[sev] = severity_counts.get(sev, 0) + 1

    # 2. Surface Damage Category Distribution
    category_counts = defaultdict(int)
    for row in db.query(SurfaceDamageDefect.defect_category).all():
        cat = row[0]
        if cat:
            category_counts[cat] += 1

    # 3. Infrastructure Condition Health Trends by Asset Type
    type_health = defaultdict(list)
    for asset in db.query(InfrastructureAsset).all():
        type_health[asset.asset_type].append(asset.condition_score)

    avg_condition_by_type = {}
    for atype, scores in type_health.items():
        avg_condition_by_type[atype] = round(sum(scores) / len(scores), 1)

    # 4. Maintenance Prioritization Distribution
    priority_counts = {
        "Urgent Engineering Review": 0,
        "High Priority": 0,
        "Medium Priority": 0,
        "Low Priority": 0,
        "Routine Monitoring": 0
    }
    task_status_counts = {"Pending": 0, "Assigned": 0, "In Progress": 0, "Resolved": 0}

    for task in db.query(MaintenanceTask).all():
        p = task.priority
        if p in priority_counts:
            priority_counts[p] += 1
        s = task.status
        if s in task_status_counts:
            task_status_counts[s] += 1

    # 5. Review Status Workflow
    review_status_counts = {"Approved": 0, "Needs Engineering Review": 0, "Pending": 0}
    for insp in db.query(Inspection).all():
        rs = insp.review_status
        if rs in review_status_counts:
            review_status_counts[rs] += 1
        else:
            review_status_counts[rs] = 1

    defect_rate = round((cracked_count / max(1, total_analyses)) * 100.0, 1)

    return {
        "summary": {
            "total_assets": total_assets,
            "total_inspections": total_inspections,
            "total_images_analyzed": total_analyses,
            "defects_detected_count": cracked_count,
            "defect_rate_percent": defect_rate
        },
        "severity_distribution": severity_counts,
        "damage_category_distribution": dict(category_counts),
        "infrastructure_condition_by_type": avg_condition_by_type,
        "maintenance_priority_distribution": priority_counts,
        "maintenance_task_statuses": task_status_counts,
        "inspection_review_statuses": review_status_counts
    }
