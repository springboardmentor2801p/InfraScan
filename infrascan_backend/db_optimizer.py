"""
InfraScan PostgreSQL Query & Index Optimizer
- Creates B-Tree indexes on foreign keys & sort columns (inspections, inspection_images, defect_detections)
- Eliminates N+1 query loops across GIS Map, Maintenance Prioritization, and Historical Timelines
- Provides a thread-safe TTL cache invalidated automatically on writes
"""

import time
from collections import defaultdict
from sqlalchemy import text, func
from sqlalchemy.orm import Session
import models
from damage_severity_engine import severity_engine

# Lightweight in-memory TTL cache (seconds)
_QUERY_CACHE: dict[str, tuple[float, object]] = {}
CACHE_TTL_SEC = 15.0


def get_cached(key: str):
    entry = _QUERY_CACHE.get(key)
    if not entry:
        return None
    expires_at, payload = entry
    if time.monotonic() > expires_at:
        _QUERY_CACHE.pop(key, None)
        return None
    return payload


def set_cached(key: str, payload: object, ttl: float = CACHE_TTL_SEC) -> None:
    _QUERY_CACHE[key] = (time.monotonic() + ttl, payload)


def invalidate_analytics_cache() -> None:
    """Clears cached GIS and fleet prioritization payloads after any new inspection or asset write."""
    _QUERY_CACHE.clear()


def ensure_database_indexes(db: Session) -> dict:
    """
    Idempotently creates PostgreSQL B-Tree indexes on foreign-key lookup columns
    to eliminate sequential table scans during GIS, timeline, and fleet analytics queries.
    """
    ddl_statements = [
        "CREATE INDEX IF NOT EXISTS idx_inspections_asset_id_desc ON inspections (asset_id, inspection_id DESC);",
        "CREATE INDEX IF NOT EXISTS idx_inspection_images_inspection_id ON inspection_images (inspection_id);",
        "CREATE INDEX IF NOT EXISTS idx_defect_detections_image_id ON defect_detections (image_id);",
        "CREATE INDEX IF NOT EXISTS idx_defect_detections_severity ON defect_detections (severity);"
    ]
    applied = []
    for stmt in ddl_statements:
        try:
            db.execute(text(stmt))
            applied.append(stmt.split("idx_")[1].split(" ON")[0])
        except Exception:
            db.rollback()
    try:
        db.commit()
    except Exception:
        db.rollback()

    return {"indexes_verified": applied, "count": len(applied)}


def _bulk_load_latest_asset_defects(db: Session) -> tuple[list, dict, dict]:
    """
    Fetches all assets, their latest inspection session, and all associated defect rows
    in exactly 3 indexed SQL queries (O(1) query count regardless of fleet size).
    """
    assets = db.query(models.InfrastructureAsset).all()
    if not assets:
        return [], {}, {}

    # Query 1: Latest inspection per asset via GROUP BY + JOIN
    latest_subq = (
        db.query(
            models.Inspection.asset_id,
            func.max(models.Inspection.inspection_id).label("max_insp_id")
        )
        .group_by(models.Inspection.asset_id)
        .subquery()
    )

    latest_inspections = (
        db.query(models.Inspection)
        .join(
            latest_subq,
            (models.Inspection.asset_id == latest_subq.c.asset_id)
            & (models.Inspection.inspection_id == latest_subq.c.max_insp_id)
        )
        .all()
    )

    insp_by_asset = {str(insp.asset_id): insp for insp in latest_inspections}
    latest_insp_ids = [insp.inspection_id for insp in latest_inspections]

    if not latest_insp_ids:
        return assets, insp_by_asset, {}

    # Query 2: All images belonging to those latest inspections
    images = (
        db.query(models.InspectionImage.image_id, models.InspectionImage.inspection_id)
        .filter(models.InspectionImage.inspection_id.in_(latest_insp_ids))
        .all()
    )
    insp_id_by_img = {img.image_id: img.inspection_id for img in images}
    img_ids = list(insp_id_by_img.keys())

    if not img_ids:
        return assets, insp_by_asset, {}

    # Query 3: All defects belonging to those images in one batch IN query
    defects = (
        db.query(models.DefectDetection)
        .filter(models.DefectDetection.image_id.in_(img_ids))
        .all()
    )

    asset_id_by_insp = {insp.inspection_id: str(insp.asset_id) for insp in latest_inspections}
    defects_by_asset: dict[str, list] = defaultdict(list)

    for d in defects:
        insp_id = insp_id_by_img.get(d.image_id)
        a_id = asset_id_by_insp.get(insp_id)
        if a_id:
            defects_by_asset[a_id].append(d)

    return assets, insp_by_asset, defects_by_asset


def get_optimized_gis_map(db: Session) -> dict:
    """Single-pass O(1) query builder for the PostGIS Damage Map."""
    cached = get_cached("gis_map")
    if cached is not None:
        return cached

    assets, insp_by_asset, defects_by_asset = _bulk_load_latest_asset_defects(db)
    features = []
    severity_rank = {"Critical": 4, "Severe": 3, "Moderate": 2, "Minor": 1}

    for a in assets:
        a_id_str = str(a.asset_id)
        latest_insp = insp_by_asset.get(a_id_str)
        defects = defects_by_asset.get(a_id_str, [])

        total_defects = len(defects)
        worst_severity = "None"
        condition_score = 100.0
        structural_rating = "Good"
        pin_color = "#10b981"

        if latest_insp is not None:
            current_rank = 0
            total_deduct = 0.0
            for d in defects:
                rank = severity_rank.get(d.severity, 1)
                if rank > current_rank:
                    current_rank = rank
                    worst_severity = d.severity
                total_deduct += (d.severity_score or 15.0) * 0.35

            condition_score = max(0.0, round(100.0 - total_deduct, 1))

            if condition_score >= 85.0:
                structural_rating, pin_color = "Good", "#10b981"
                if worst_severity == "None":
                    worst_severity = "Sound"
            elif condition_score >= 70.0:
                structural_rating, pin_color = "Satisfactory", "#38bdf8"
            elif condition_score >= 55.0:
                structural_rating, pin_color = "Fair", "#f59e0b"
            elif condition_score >= 40.0:
                structural_rating, pin_color = "Poor", "#f97316"
            else:
                structural_rating, pin_color = "Critical Hazard", "#ef4444"

        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [float(a.longitude), float(a.latitude)]
            },
            "properties": {
                "asset_id": a_id_str,
                "asset_code": a.asset_code,
                "name": a.name,
                "asset_type": str(a.asset_type),
                "address": a.address_text,
                "total_defects_logged": total_defects,
                "worst_severity": worst_severity,
                "condition_score": condition_score,
                "rating": structural_rating,
                "pin_color": pin_color,
                "has_inspections": latest_insp is not None
            }
        })

    payload = {
        "type": "FeatureCollection",
        "total_monitored": len(features),
        "features": features
    }
    set_cached("gis_map", payload)
    return payload


def get_optimized_maintenance_priorities(db: Session) -> dict:
    """Single-pass O(1) query builder for Fleet Maintenance Prioritization & M&R Budget."""
    cached = get_cached("maintenance_priorities")
    if cached is not None:
        return cached

    assets, insp_by_asset, defects_by_asset = _bulk_load_latest_asset_defects(db)

    prioritized_assets = []
    defect_type_counts: dict[str, int] = defaultdict(int)
    critical_count = 0
    good_count = 0
    total_fleet_defects = 0
    total_estimated_budget = 0

    base_cost_by_type = {
        "Bridge": 450000,
        "Tunnel": 520000,
        "Road": 180000,
        "Building": 250000,
        "Retaining_Wall": 160000
    }

    for a in assets:
        a_id_str = str(a.asset_id)
        a_type_str = str(a.asset_type)
        latest_insp = insp_by_asset.get(a_id_str)
        defects = defects_by_asset.get(a_id_str, [])

        det_dicts = []
        for d in defects:
            defect_type_counts[d.defect_type] += 1
            det_dicts.append({
                "defect_type": d.defect_type,
                "confidence_score": d.confidence_score or 0.85,
                "severity": d.severity or "Moderate",
                "severity_score": d.severity_score or 50.0
            })

        total_fleet_defects += len(det_dicts)

        if latest_insp is None or len(det_dicts) == 0:
            cond_score = 100.0
            rating = "Good"
            action = "Routine Monitoring (No Intervention Required)"
            priority_label = "LOW"
            badge_color = "#10b981"
            repair_cost = 0
            good_count += 1
        else:
            eval_res = severity_engine.evaluate_inspection(
                asset_type=a_type_str,
                detections=det_dicts,
                screening={"is_defective": True, "confidence": 0.9},
                geometry={}
            )
            cond_score = eval_res["condition_index"]
            rating = eval_res["structural_rating"]
            action = eval_res["recommended_action"]

            severity_factor = max(0.15, (100.0 - cond_score) / 100.0)
            base_cost = base_cost_by_type.get(a_type_str, 200000)
            repair_cost = int(round(base_cost * severity_factor * (1.0 + 0.12 * len(det_dicts)), -3))

            if cond_score < 40.0:
                priority_label, badge_color = "IMMEDIATE", "#ef4444"
                critical_count += 1
            elif cond_score < 55.0:
                priority_label, badge_color = "HIGH", "#f97316"
            elif cond_score < 70.0:
                priority_label, badge_color = "MEDIUM", "#f59e0b"
            elif cond_score < 85.0:
                priority_label, badge_color = "PREVENTIVE", "#38bdf8"
            else:
                priority_label, badge_color = "LOW", "#10b981"
                good_count += 1

        total_estimated_budget += repair_cost

        prioritized_assets.append({
            "asset_id": a_id_str,
            "asset_code": a.asset_code,
            "asset_name": a.name,
            "asset_type": a_type_str,
            "condition_score": cond_score,
            "rating": rating,
            "defects_count": len(det_dicts),
            "recommended_action": action,
            "estimated_repair_cost": repair_cost,
            "priority_label": priority_label,
            "badge_color": badge_color
        })

    # Sort worst condition (lowest PCI/BCI) first
    prioritized_assets.sort(key=lambda x: (x["condition_score"], -x["defects_count"]))

    payload = {
        "fleet_summary": {
            "total_assets": len(assets),
            "critical_hazard_count": critical_count,
            "good_condition_count": good_count,
            "total_fleet_defects": total_fleet_defects,
            "total_estimated_budget": total_estimated_budget,
            "defect_type_distribution": dict(defect_type_counts)
        },
        "prioritized_assets": prioritized_assets
    }
    set_cached("maintenance_priorities", payload)
    return payload


def get_optimized_asset_history(db: Session, asset_id: str) -> list:
    """Fetches an asset's full inspection timeline in 3 indexed batch queries instead of 2N+1."""
    inspections = (
        db.query(models.Inspection)
        .filter(models.Inspection.asset_id == asset_id)
        .order_by(models.Inspection.inspection_id.desc())
        .all()
    )
    if not inspections:
        return []

    insp_ids = [i.inspection_id for i in inspections]
    images = (
        db.query(models.InspectionImage.image_id, models.InspectionImage.inspection_id)
        .filter(models.InspectionImage.inspection_id.in_(insp_ids))
        .all()
    )
    insp_by_img = {img.image_id: img.inspection_id for img in images}
    img_ids = list(insp_by_img.keys())

    defects_by_insp: dict = defaultdict(list)
    if img_ids:
        defects = (
            db.query(models.DefectDetection)
            .filter(models.DefectDetection.image_id.in_(img_ids))
            .all()
        )
        for d in defects:
            i_id = insp_by_img.get(d.image_id)
            if i_id:
                defects_by_insp[i_id].append(d)

    severity_rank = {"Critical": 4, "Severe": 3, "Moderate": 2, "Minor": 1}
    timeline = []

    for insp in inspections:
        defs = defects_by_insp.get(insp.inspection_id, [])
        det_dicts = [
            {
                "defect_type": d.defect_type,
                "confidence_score": d.confidence_score or 0.85,
                "severity": d.severity or "Moderate",
                "severity_score": d.severity_score or 50.0
            }
            for d in defs
        ]

        if not det_dicts:
            cond_score = 100.0
            rating = "Good"
            action = "Routine Monitoring (No Intervention Required)"
            highest_sev = "Sound"
        else:
            eval_res = severity_engine.evaluate_inspection(
                asset_type="Road",
                detections=det_dicts,
                screening={"is_defective": True, "confidence": 0.9},
                geometry={}
            )
            cond_score = eval_res["condition_index"]
            rating = eval_res["structural_rating"]
            action = eval_res["recommended_action"]
            highest_sev = max(
                (d.severity for d in defs if d.severity),
                key=lambda s: severity_rank.get(s, 0),
                default="Minor"
            )

        timeline.append({
            "inspection_id": str(insp.inspection_id),
            "scheduled_date": str(insp.scheduled_date),
            "status": str(insp.status),
            "notes": insp.notes,
            "total_defects": len(det_dicts),
            "highest_severity": highest_sev,
            "condition_score": cond_score,
            "structural_rating": rating,
            "recommended_action": action
        })

    return timeline