"""
Milestone 3: Infrastructure Damage Mapping Module
=================================================
Implements PDF Section 5 Module 14:
- Geographic coordinate association (latitude, longitude)
- GeoJSON FeatureCollection generation for Leaflet.js and OpenStreetMap
- Severity-coded spatial damage markers
- Municipal defect hotspot clustering and risk prioritization
"""

from Milestone_3.damage_mapping.mapping_engine import (
    generate_geospatial_geojson,
    calculate_damage_hotspots,
)

__all__ = [
    "generate_geospatial_geojson",
    "calculate_damage_hotspots",
]
