"""
Milestone 3: Infrastructure Damage Mapping Engine
Implements geospatial defect mapping from PDF Section 5 Module 14:
- Leaflet / OpenStreetMap GeoJSON feature generation
- GPS coordinate association & defect clustering
- Severity-based color markers
- Geographic damage hotspot calculation
"""

from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from shared.database.models import InfrastructureAsset, Inspection, AnalysisResult, DamageSeverityAssessment

SEVERITY_COLORS = {
    "Critical": "#dc2626",      # Vivid Red
    "Severe": "#ea580c",        # Amber Orange
    "Moderate": "#eab308",      # Gold Yellow
    "Minor": "#16a34a",         # Emerald Green
    "No Visible Damage": "#2563eb" # Royal Blue
}

def generate_geospatial_geojson(db: Session, asset_type: str = None) -> Dict[str, Any]:
    """Generates a standard GeoJSON FeatureCollection containing all infrastructure assets and defect status."""
    query = db.query(InfrastructureAsset)
    if asset_type:
        query = query.filter(InfrastructureAsset.asset_type == asset_type)

    assets = query.all()
    features = []

    for a in assets:
        # Find latest completed inspection and analysis
        latest_insp = (
            db.query(Inspection)
            .filter(Inspection.asset_id == a.id)
            .order_by(Inspection.inspection_date.desc())
            .first()
        )

        severity = "No Visible Damage"
        crack_detected = False
        damage_score = 0.0

        if latest_insp and latest_insp.images:
            for img in latest_insp.images:
                if img.analysis_result and img.analysis_result.severity_assessment:
                    severity = img.analysis_result.severity_assessment.overall_severity
                    crack_detected = img.analysis_result.crack_detected
                    damage_score = img.analysis_result.severity_assessment.damage_score
                    break

        color = SEVERITY_COLORS.get(severity, "#6b7280")

        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [a.longitude, a.latitude]  # GeoJSON is [lon, lat]
            },
            "properties": {
                "asset_id": a.id,
                "asset_uid": a.asset_uid,
                "name": a.name,
                "asset_type": a.asset_type,
                "location_name": a.location_name,
                "construction_year": a.construction_year,
                "material_type": a.material_type,
                "department": a.responsible_department,
                "condition_score": a.condition_score,
                "severity": severity,
                "damage_score": damage_score,
                "crack_detected": crack_detected,
                "marker_color": color,
                "latest_inspection_date": latest_insp.inspection_date.isoformat() if latest_insp else None
            }
        })

    return {
        "type": "FeatureCollection",
        "features": features,
        "total_assets_mapped": len(features),
        "center_coordinates": [37.7749, -122.4194],  # Default Bay Area civil infrastructure hub
        "default_zoom": 11
    }

def calculate_damage_hotspots(db: Session) -> List[Dict[str, Any]]:
    """Calculates weighted geographic damage hotspots for municipal heatmap overlays."""
    assets = db.query(InfrastructureAsset).all()
    hotspots = []
    for a in assets:
        # Intensity weighted by (100 - condition_score) / 100
        intensity = max(0.1, round((100.0 - a.condition_score) / 100.0, 2))
        hotspots.append({
            "lat": a.latitude,
            "lng": a.longitude,
            "intensity": intensity,
            "asset_name": a.name,
            "asset_type": a.asset_type
        })
    return hotspots

def get_asset_geographic_summary(db: Session, asset_id: int) -> Optional[Dict[str, Any]]:
    """Retrieves geospatial coordinates and condition summary for a specific infrastructure asset."""
    asset = db.query(InfrastructureAsset).filter(InfrastructureAsset.id == asset_id).first()
    if not asset:
        return None
    latest_insp = (
        db.query(Inspection)
        .filter(Inspection.asset_id == asset_id)
        .order_by(Inspection.inspection_date.desc())
        .first()
    )
    severity = "No Visible Damage"
    if latest_insp and latest_insp.images:
        for img in latest_insp.images:
            if img.analysis_result and img.analysis_result.severity_assessment:
                severity = img.analysis_result.severity_assessment.overall_severity
                break
    return {
        "asset_id": asset.id,
        "asset_uid": asset.asset_uid,
        "name": asset.name,
        "latitude": asset.latitude,
        "longitude": asset.longitude,
        "location_name": asset.location_name,
        "condition_score": asset.condition_score,
        "latest_severity": severity
    }

