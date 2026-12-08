"""
Milestone 3: Maintenance Prioritization & Recommendation Engine
Implements automated repair task generation from PDF Section 5 Module 16:
- Priority Categories: Routine Monitoring, Low Priority, Medium Priority, High Priority, Urgent Engineering Review
- Automated work order synthesis
- Engineering deadline scheduling
- Maintenance engineer assignment
"""

from typing import Dict, Any, Optional
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from shared.database.models import (
    MaintenanceTask, InfrastructureAsset, Inspection, AnalysisResult,
    User, Notification
)

PRIORITY_DEADLINES_DAYS = {
    "Urgent Engineering Review": 3,
    "High Priority": 14,
    "Medium Priority": 60,
    "Low Priority": 180,
    "Routine Monitoring": 365
}

def calculate_maintenance_priority(
    severity: str,
    asset_type: str = "Bridges",
    condition_score: float = 80.0,
    progression_trend: Optional[str] = None,
    engineer_risk_factor: float = 1.0
) -> Dict[str, Any]:
    """
    Computes rigorous maintenance prioritization based on multi-factor engineering matrix from PDF Section 5 Module 16:
    - Damage severity: Critical (45 pts), Severe (30 pts), Moderate (18 pts), Minor (6 pts)
    - Asset Criticality: Bridges/Dams (1.30x), Tunnels/Industrial (1.20x), Buildings (1.10x), Roads (1.00x)
    - Condition Vulnerability: (100 - condition_score) * 0.25
    - Damage Progression Risk: Accelerating (+15 pts), Steady (+6 pts)
    - Engineer Risk Factor: customizable multiplier [0.8 - 1.5]
    """
    severity_base = {
        "Critical": 45.0,
        "Severe": 30.0,
        "Moderate": 18.0,
        "Minor": 6.0,
        "No Visible Damage": 0.0
    }.get(severity, 15.0)

    asset_multipliers = {
        "Bridges": 1.30,
        "Dams": 1.30,
        "Tunnels": 1.20,
        "Industrial structures": 1.20,
        "Buildings": 1.10,
        "Concrete structures": 1.05,
        "Roads": 1.00,
        "Retaining walls": 1.00
    }
    multiplier = asset_multipliers.get(asset_type, 1.0)
    vulnerability = max(0.0, (100.0 - float(condition_score)) * 0.25)

    progression_penalty = 0.0
    if progression_trend == "Accelerating Deterioration":
        progression_penalty = 15.0
    elif progression_trend == "Steady Progression":
        progression_penalty = 6.0

    raw_score = (severity_base * multiplier + vulnerability + progression_penalty) * float(engineer_risk_factor)
    final_score = round(min(100.0, max(0.0, raw_score)), 1)

    if final_score >= 75.0 or severity == "Critical":
        priority = "Urgent Engineering Review"
        sla_days = 3
    elif final_score >= 50.0 or severity == "Severe":
        priority = "High Priority"
        sla_days = 14
    elif final_score >= 28.0 or severity == "Moderate":
        priority = "Medium Priority"
        sla_days = 60
    elif final_score >= 12.0:
        priority = "Low Priority"
        sla_days = 180
    else:
        priority = "Routine Monitoring"
        sla_days = 365

    reasons = [
        f"Base severity '{severity}' contributed {severity_base} pts with {multiplier}x {asset_type} infrastructure weighting.",
        f"Asset condition vulnerability contributed {round(vulnerability, 1)} pts."
    ]
    if progression_penalty > 0:
        reasons.append(f"Historical progression rate added {progression_penalty} pts penalty ({progression_trend}).")

    return {
        "priority_category": priority,
        "priority_score": final_score,
        "sla_resolution_days": sla_days,
        "factors": {
            "severity_base_pts": severity_base,
            "asset_criticality_multiplier": multiplier,
            "condition_vulnerability_pts": round(vulnerability, 1),
            "progression_penalty_pts": progression_penalty,
            "engineer_risk_factor": engineer_risk_factor
        },
        "reasoning": " ".join(reasons)
    }

def create_maintenance_task_from_assessment(
    db: Session,
    asset_id: int,
    inspection_id: int,
    analysis_id: int,
    severity: str,
    priority: str,
    recommendation: str,
    created_by_user_id: int
) -> MaintenanceTask:
    """
    Synthesizes and records a formal maintenance work order based on AI assessment.
    Dispatches notifications to the Maintenance Engineer.
    """
    asset = db.query(InfrastructureAsset).filter(InfrastructureAsset.id == asset_id).first()
    deadline_days = PRIORITY_DEADLINES_DAYS.get(priority, 60)
    deadline = datetime.now(timezone.utc) + timedelta(days=deadline_days)

    task_title = f"[{priority.upper()}] Repair & Rehabilitation: {asset.name if asset else 'Asset'}"
    description = (
        f"Automated maintenance dispatch generated from inspection finding.\n"
        f"Assessed Severity: {severity}\n"
        f"Assigned Priority: {priority}\n"
        f"Recommended Engineering Action: {recommendation}\n"
        f"Resolution Target Deadline: {deadline.strftime('%Y-%m-%d')}"
    )

    # Find maintenance engineer
    maint_user = db.query(User).filter(User.role == "Maintenance Engineer").first()
    assigned_to_id = maint_user.id if maint_user else created_by_user_id

    task = MaintenanceTask(
        asset_id=asset_id,
        inspection_id=inspection_id,
        analysis_id=analysis_id,
        task_title=task_title,
        description=description,
        priority=priority,
        status="Assigned" if maint_user else "Pending",
        assigned_to_id=assigned_to_id,
        created_by_id=created_by_user_id,
        deadline=deadline
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # Notification
    if maint_user:
        alert_level = "Critical" if priority == "Urgent Engineering Review" else ("High" if priority == "High Priority" else "Medium")
        notif = Notification(
            user_id=maint_user.id,
            title=f"Maintenance Task Assigned: {priority}",
            message=f"Work order '{task_title}' assigned for {asset.name if asset else 'infrastructure asset'}.",
            alert_level=alert_level,
            event_type="Maintenance Task Assigned",
            related_entity_type="MaintenanceTask",
            related_entity_id=task.id
        )
        db.add(notif)
        db.commit()

    return task
