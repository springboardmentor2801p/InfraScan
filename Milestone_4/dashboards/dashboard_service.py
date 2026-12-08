"""
Milestone 4: Infrastructure Inspection Dashboard Engine
Aggregates real database metrics for all 5 role-specific dashboards:
1. Infrastructure Inspector Dashboard: assigned tasks, assigned assets, pending uploads, own history
2. Civil Engineer Dashboard: inspections awaiting review, measurements, severity distribution, AI findings
3. Maintenance Engineer Dashboard: assigned work orders, defects requiring repair, deadlines & repair history
4. Infrastructure Manager Dashboard: portfolio assets, high-priority findings, severity, trends, maintenance progress, hotspots
5. Administrator Dashboard: users, role breakdown, models, audit logs, platform health
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from shared.database.models import (
    InfrastructureAsset, Inspection, InspectionImage, AnalysisResult, DetectedCrack,
    SurfaceDamageDefect, DamageSeverityAssessment, MaintenanceTask, User, AuditLog,
    ModelVersion, InspectionReport
)
from Milestone_3.damage_mapping.mapping_engine import calculate_damage_hotspots
from Milestone_4.monitoring_logging.telemetry import check_system_health


def _extract_inspection_summary(insp: Inspection) -> Dict[str, Any]:
    """Helper to extract real AI telemetry summary from an Inspection record."""
    severity = "Not Analyzed"
    confidence = None
    crack_detected = False
    crack_type = "N/A"
    length_mm = 0.0
    max_width_mm = 0.0
    crack_density = 0.0
    image_id = None
    defects_count = 0

    for img in insp.images:
        if image_id is None:
            image_id = img.id
        if img.analysis_result:
            ar = img.analysis_result
            image_id = img.id
            crack_detected = bool(ar.crack_detected)
            confidence = round((ar.confidence_score or 0.0) * 100.0, 1)
            defects_count = len(ar.detected_cracks) + len(ar.surface_defects)
            if ar.detected_cracks:
                c = ar.detected_cracks[0]
                crack_type = c.crack_type or "Crack"
                length_mm = round(c.length_mm or 0.0, 2)
                max_width_mm = round(c.max_width_mm or 0.0, 2)
            if ar.severity_assessment:
                severity = ar.severity_assessment.overall_severity
                crack_density = round(ar.severity_assessment.crack_density_percent or 0.0, 2)
            break

    return {
        "id": insp.id,
        "uid": insp.inspection_uid,
        "asset_id": insp.asset_id,
        "asset_name": insp.asset.name if insp.asset else "N/A",
        "asset_uid": insp.asset.asset_uid if insp.asset else "N/A",
        "asset_type": insp.asset.asset_type if insp.asset else "N/A",
        "inspector_name": insp.inspector.full_name if insp.inspector else "N/A",
        "date": insp.inspection_date.strftime("%Y-%m-%d") if insp.inspection_date else "N/A",
        "status": insp.status,
        "review_status": insp.review_status,
        "notes": insp.notes or "",
        "images_count": len(insp.images),
        "image_id": image_id,
        "crack_detected": crack_detected,
        "crack_type": crack_type,
        "severity": severity,
        "confidence_percent": confidence,
        "length_mm": length_mm,
        "max_width_mm": max_width_mm,
        "crack_density_percent": crack_density,
        "defects_count": defects_count,
    }


def get_inspector_dashboard(db: Session, inspector_id: int) -> Dict[str, Any]:
    """Generates real metrics scoped strictly to the logged-in Infrastructure Inspector."""
    my_inspections_q = db.query(Inspection).filter(Inspection.inspector_id == inspector_id)
    total_assigned = my_inspections_q.count()
    completed = my_inspections_q.filter(Inspection.status == "Completed").count()
    pending = max(0, total_assigned - completed)
    pending_review = my_inspections_q.filter(Inspection.review_status != "Approved").count()

    uploaded_images = (
        db.query(InspectionImage)
        .join(Inspection, InspectionImage.inspection_id == Inspection.id)
        .filter(Inspection.inspector_id == inspector_id)
        .count()
    )

    cracks_count = (
        db.query(DetectedCrack)
        .join(AnalysisResult, DetectedCrack.analysis_id == AnalysisResult.id)
        .join(InspectionImage, AnalysisResult.image_id == InspectionImage.id)
        .join(Inspection, InspectionImage.inspection_id == Inspection.id)
        .filter(Inspection.inspector_id == inspector_id)
        .count()
    )
    surface_defects_count = (
        db.query(SurfaceDamageDefect)
        .join(AnalysisResult, SurfaceDamageDefect.analysis_id == AnalysisResult.id)
        .join(InspectionImage, AnalysisResult.image_id == InspectionImage.id)
        .join(Inspection, InspectionImage.inspection_id == Inspection.id)
        .filter(Inspection.inspector_id == inspector_id)
        .count()
    )
    total_defects = cracks_count + surface_defects_count

    recent_inspections = (
        my_inspections_q
        .order_by(Inspection.inspection_date.desc())
        .limit(12)
        .all()
    )

    # Assigned assets: assets this inspector has inspections on (plus top priority assets if none yet)
    assigned_asset_ids = [
        row[0] for row in db.query(Inspection.asset_id)
        .filter(Inspection.inspector_id == inspector_id)
        .distinct()
        .all()
    ]
    if assigned_asset_ids:
        assigned_assets = db.query(InfrastructureAsset).filter(
            InfrastructureAsset.id.in_(assigned_asset_ids)
        ).all()
    else:
        assigned_assets = db.query(InfrastructureAsset).order_by(InfrastructureAsset.condition_score.asc()).limit(4).all()

    return {
        "dashboard_role": "Infrastructure Inspector",
        "total_assigned_inspections": total_assigned,
        "completed_inspections": completed,
        "pending_inspections": pending,
        "pending_review_inspections": pending_review,
        "total_uploaded_images": uploaded_images,
        "detected_defects": total_defects,
        "assigned_assets": [
            {
                "id": a.id,
                "asset_uid": a.asset_uid,
                "name": a.name,
                "asset_type": a.asset_type,
                "location_name": a.location_name,
                "condition_score": a.condition_score,
            } for a in assigned_assets
        ],
        "recent_inspections": [_extract_inspection_summary(i) for i in recent_inspections]
    }


def get_civil_engineer_dashboard(db: Session) -> Dict[str, Any]:
    """Generates real metrics & engineering review queue for the Civil Engineer dashboard."""
    total_analyses = db.query(AnalysisResult).count()
    cracks_found = db.query(AnalysisResult).filter(AnalysisResult.crack_detected == True).count()

    awaiting_q = db.query(Inspection).filter(
        Inspection.review_status.in_(["Pending", "Needs Engineering Review"])
    )
    needs_review = awaiting_q.count()
    approved_count = db.query(Inspection).filter(Inspection.review_status == "Approved").count()

    awaiting_inspections = awaiting_q.order_by(Inspection.inspection_date.desc()).limit(15).all()

    severities = {"No Visible Damage": 0, "Minor": 0, "Moderate": 0, "Severe": 0, "Critical": 0}
    for row in db.query(DamageSeverityAssessment.overall_severity).all():
        sev = row[0]
        if sev in severities:
            severities[sev] += 1

    meas = db.query(
        func.avg(DetectedCrack.length_mm),
        func.max(DetectedCrack.max_width_mm),
        func.avg(DetectedCrack.avg_width_mm),
        func.count(DetectedCrack.id)
    ).first()

    avg_len = round(meas[0], 2) if meas and meas[0] is not None else 0.0
    max_w = round(meas[1], 2) if meas and meas[1] is not None else 0.0
    avg_w = round(meas[2], 2) if meas and meas[2] is not None else 0.0
    total_crack_records = meas[3] if meas else 0

    damage_types = {}
    for row in db.query(DetectedCrack.crack_type, func.count(DetectedCrack.id)).group_by(DetectedCrack.crack_type).all():
        if row[0]:
            damage_types[row[0]] = row[1]

    assets = db.query(InfrastructureAsset).all()
    avg_score = round(sum(a.condition_score for a in assets) / len(assets), 1) if assets else 100.0
    at_risk_assets = sum(1 for a in assets if a.condition_score < 60.0)

    avg_conf = db.query(func.avg(AnalysisResult.confidence_score)).scalar()
    avg_conf_pct = round(avg_conf * 100.0, 1) if avg_conf is not None else 0.0

    recent_reports = db.query(InspectionReport).order_by(InspectionReport.generated_at.desc()).limit(6).all()

    return {
        "dashboard_role": "Civil Engineer",
        "total_images_analyzed": total_analyses,
        "cracked_surfaces_detected": cracks_found,
        "normal_surfaces_detected": max(0, total_analyses - cracks_found),
        "defect_rate_percent": round((cracks_found / max(1, total_analyses)) * 100.0, 1),
        "inspections_awaiting_review": needs_review,
        "approved_inspections": approved_count,
        "severity_distribution": severities,
        "average_confidence_percent": avg_conf_pct,
        "crack_measurements": {
            "total_crack_features": total_crack_records,
            "average_length_mm": avg_len,
            "max_width_mm": max_w,
            "average_width_mm": avg_w
        },
        "damage_types_distribution": damage_types,
        "condition_history": {
            "portfolio_average_health": avg_score,
            "total_assets": len(assets),
            "at_risk_assets_count": at_risk_assets
        },
        "awaiting_review_queue": [_extract_inspection_summary(i) for i in awaiting_inspections],
        "recent_reports": [
            {
                "id": r.id,
                "report_uid": r.report_uid,
                "inspection_id": r.inspection_id,
                "report_type": r.report_type,
                "overall_severity": r.overall_severity,
                "generated_at": r.generated_at.strftime("%Y-%m-%d") if r.generated_at else "N/A"
            } for r in recent_reports
        ]
    }


def get_maintenance_engineer_dashboard(db: Session, user_id: int) -> Dict[str, Any]:
    """Generates real work-order metrics, defects requiring repair, deadlines & history for Maintenance Engineer."""
    tasks_q = db.query(MaintenanceTask).filter(
        or_(MaintenanceTask.assigned_to_id == user_id, MaintenanceTask.assigned_to_id == None)
    )
    all_my_tasks = tasks_q.order_by(MaintenanceTask.created_at.desc()).all()

    active_tasks = [t for t in all_my_tasks if t.status in ["Pending", "Assigned", "In Progress"]]
    in_progress = [t for t in all_my_tasks if t.status == "In Progress"]
    completed_tasks = [t for t in all_my_tasks if t.status == "Completed"]
    urgent_repairs = [t for t in active_tasks if t.priority in ["Urgent Engineering Review", "High Priority"]]

    now = datetime.now(timezone.utc)
    week_ahead = now + timedelta(days=7)
    upcoming_deadlines = []
    for t in active_tasks:
        if t.deadline:
            dl = t.deadline if t.deadline.tzinfo else t.deadline.replace(tzinfo=timezone.utc)
            if dl <= week_ahead:
                upcoming_deadlines.append(t)

    def serialize_task(t: MaintenanceTask) -> Dict[str, Any]:
        return {
            "id": t.id,
            "task_title": t.task_title,
            "description": t.description,
            "asset_id": t.asset_id,
            "asset_name": t.asset.name if t.asset else f"Asset #{t.asset_id}",
            "asset_type": t.asset.asset_type if t.asset else "Infrastructure",
            "location_name": t.asset.location_name if t.asset else "N/A",
            "inspection_id": t.inspection_id,
            "priority": t.priority,
            "status": t.status,
            "deadline": t.deadline.strftime("%Y-%m-%d") if t.deadline else "Open",
            "resolution_notes": t.resolution_notes or "",
            "created_at": t.created_at.strftime("%Y-%m-%d") if t.created_at else "N/A",
            "resolved_at": t.resolved_at.strftime("%Y-%m-%d") if t.resolved_at else None,
        }

    total_count = len(all_my_tasks)
    completion_rate = round((len(completed_tasks) / max(1, total_count)) * 100.0, 1)

    return {
        "dashboard_role": "Maintenance Engineer",
        "assigned_work_orders": len(active_tasks),
        "in_progress_orders": len(in_progress),
        "completed_work_orders": len(completed_tasks),
        "urgent_repairs": len(urgent_repairs),
        "upcoming_deadlines_count": len(upcoming_deadlines),
        "completion_rate_percent": completion_rate,
        "status_distribution": {
            "Pending": sum(1 for t in all_my_tasks if t.status == "Pending"),
            "Assigned": sum(1 for t in all_my_tasks if t.status == "Assigned"),
            "In Progress": len(in_progress),
            "Completed": len(completed_tasks),
        },
        "active_tasks": [serialize_task(t) for t in active_tasks[:15]],
        "completed_history": [serialize_task(t) for t in completed_tasks[:10]],
        "upcoming_deadlines": [serialize_task(t) for t in upcoming_deadlines[:8]],
    }


def get_infrastructure_manager_dashboard(db: Session) -> Dict[str, Any]:
    """Generates real portfolio metrics, severity distribution, trends & maintenance progress for Infrastructure Manager."""
    total_assets = db.query(InfrastructureAsset).count()
    total_inspections = db.query(Inspection).count()
    pending_inspections_q = db.query(Inspection).filter(
        or_(Inspection.status != "Completed", Inspection.review_status != "Approved")
    )
    pending_inspections_count = pending_inspections_q.count()

    active_tasks = db.query(MaintenanceTask).filter(MaintenanceTask.status.in_(["Pending", "Assigned", "In Progress"])).count()
    completed_tasks = db.query(MaintenanceTask).filter(MaintenanceTask.status == "Completed").count()
    total_tasks = active_tasks + completed_tasks
    maintenance_rate = round((completed_tasks / max(1, total_tasks)) * 100.0, 1)

    maintenance_breakdown = {
        "Pending": db.query(MaintenanceTask).filter(MaintenanceTask.status == "Pending").count(),
        "Assigned": db.query(MaintenanceTask).filter(MaintenanceTask.status == "Assigned").count(),
        "In Progress": db.query(MaintenanceTask).filter(MaintenanceTask.status == "In Progress").count(),
        "Completed": completed_tasks,
    }

    urgent_findings = db.query(DamageSeverityAssessment).filter(
        DamageSeverityAssessment.overall_severity.in_(["Severe", "Critical"])
    ).count()

    severities = {"No Visible Damage": 0, "Minor": 0, "Moderate": 0, "Severe": 0, "Critical": 0}
    for row in db.query(DamageSeverityAssessment.overall_severity).all():
        if row[0] in severities:
            severities[row[0]] += 1

    assets = db.query(InfrastructureAsset).all()
    avg_score = round(sum(a.condition_score for a in assets) / len(assets), 1) if assets else 100.0
    damaged_assets = sum(1 for a in assets if a.condition_score < 70.0)

    monthly_records = (
        db.query(
            func.strftime("%Y-%m", Inspection.inspection_date).label("month"),
            func.count(Inspection.id)
        )
        .group_by("month")
        .order_by("month")
        .limit(6)
        .all()
    )
    damage_trends = [{"period": r[0] or "Unknown", "inspections": r[1]} for r in monthly_records]

    hotspots = calculate_damage_hotspots(db)
    pending_list = pending_inspections_q.order_by(Inspection.inspection_date.desc()).limit(8).all()
    total_reports = db.query(InspectionReport).count()

    return {
        "dashboard_role": "Infrastructure Manager",
        "total_infrastructure_assets": total_assets,
        "portfolio_average_health": avg_score,
        "total_inspections_logged": total_inspections,
        "pending_inspections_count": pending_inspections_count,
        "urgent_structural_findings": urgent_findings,
        "damaged_assets_count": damaged_assets,
        "active_maintenance_work_orders": active_tasks,
        "completed_maintenance_work_orders": completed_tasks,
        "maintenance_completion_rate": maintenance_rate,
        "maintenance_breakdown": maintenance_breakdown,
        "severity_distribution": severities,
        "damage_trends": damage_trends,
        "total_reports_generated": total_reports,
        "geographic_hotspots": sorted(hotspots, key=lambda h: h.get("intensity", 0), reverse=True)[:6] if hotspots else [],
        "pending_inspections": [_extract_inspection_summary(i) for i in pending_list],
        "assets_overview": [
            {
                "id": a.id,
                "asset_uid": a.asset_uid,
                "name": a.name,
                "asset_type": a.asset_type,
                "department": a.responsible_department,
                "condition_score": a.condition_score,
            } for a in sorted(assets, key=lambda x: x.condition_score)[:8]
        ]
    }


def get_administrator_dashboard(db: Session) -> Dict[str, Any]:
    """Generates full system administration & governance metrics for Administrator dashboard."""
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()
    inactive_users = total_users - active_users

    roles_breakdown = {}
    for row in db.query(User.role, func.count(User.id)).group_by(User.role).all():
        roles_breakdown[row[0]] = row[1]

    assets_by_type = {}
    for row in db.query(InfrastructureAsset.asset_type, func.count(InfrastructureAsset.id)).group_by(InfrastructureAsset.asset_type).all():
        assets_by_type[row[0]] = row[1]

    total_assets = db.query(InfrastructureAsset).count()
    active_models = db.query(ModelVersion).filter(ModelVersion.is_active == True).count()
    model_list = [
        {
            "id": m.id,
            "name": m.model_name,
            "task": m.model_task,
            "version": m.version_string,
            "framework": m.framework,
            "is_active": m.is_active,
        }
        for m in db.query(ModelVersion).all()
    ]

    avg_latency = db.query(func.avg(AnalysisResult.execution_time_ms)).scalar()
    avg_conf = db.query(func.avg(AnalysisResult.confidence_score)).scalar()

    audit_count = db.query(AuditLog).count()
    recent_logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(15).all()
    health = check_system_health(db)

    return {
        "dashboard_role": "Administrator",
        "total_system_users": total_users,
        "active_system_users": active_users,
        "inactive_system_users": inactive_users,
        "users_by_role": roles_breakdown,
        "total_infrastructure_assets": total_assets,
        "infrastructure_records": {
            "total_assets": total_assets,
            "by_type": assets_by_type
        },
        "deployed_ai_models": active_models,
        "models_registry": model_list,
        "model_performance": {
            "average_inference_time_ms": round(avg_latency, 1) if avg_latency is not None else 0.0,
            "average_confidence_percent": round(avg_conf * 100.0, 1) if avg_conf is not None else 0.0
        },
        "total_audit_events": audit_count,
        "system_status": health["status"],
        "system_health": health,
        "recent_activity_logs": [
            {
                "id": l.id,
                "username": l.username,
                "action": l.action,
                "entity": l.entity_type,
                "entity_id": l.entity_id,
                "details": l.details_json,
                "timestamp": l.timestamp.strftime("%Y-%m-%d %H:%M:%S") if l.timestamp else "N/A"
            } for l in recent_logs
        ]
    }
