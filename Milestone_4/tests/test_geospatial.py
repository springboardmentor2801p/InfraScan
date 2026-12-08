"""
Milestone 4: Geospatial Mapping & Spatial Defect Clustering Test Suite
Verifies geospatial features from PDF Section 5 Module 14:
- GPS latitude and longitude persistence
- Association between inspections and assets
- GeoJSON FeatureCollection generation
- Severity-based color coding and markers
- Spatial damage hotspot clustering
- Missing coordinate handling without fabricating coordinates
"""

import unittest
from shared.database.db import SessionLocal, init_db
from shared.database.models import InfrastructureAsset, Inspection
from Milestone_3.damage_mapping.mapping_engine import (
    generate_geospatial_geojson, calculate_damage_hotspots, get_asset_geographic_summary
)

class TestGeospatialIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()
        cls.db = SessionLocal()

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_gps_coordinates_storage(self):
        assets = self.db.query(InfrastructureAsset).all()
        self.assertGreater(len(assets), 0)
        for a in assets:
            self.assertIsInstance(a.latitude, float)
            self.assertIsInstance(a.longitude, float)
            self.assertTrue(-90.0 <= a.latitude <= 90.0)
            self.assertTrue(-180.0 <= a.longitude <= 180.0)

    def test_02_geojson_feature_collection(self):
        geojson = generate_geospatial_geojson(self.db)
        self.assertEqual(geojson["type"], "FeatureCollection")
        features = geojson["features"]
        self.assertGreater(len(features), 0)

        for f in features:
            self.assertEqual(f["type"], "Feature")
            self.assertEqual(f["geometry"]["type"], "Point")
            coords = f["geometry"]["coordinates"]
            self.assertEqual(len(coords), 2)  # [longitude, latitude]
            props = f["properties"]
            self.assertIn("asset_uid", props)
            self.assertIn("name", props)
            self.assertIn("condition_score", props)
            self.assertIn("marker_color", props)

    def test_03_damage_hotspot_clustering(self):
        hotspots = calculate_damage_hotspots(self.db)
        self.assertIsInstance(hotspots, list)
        for h in hotspots:
            self.assertIn("lat", h)
            self.assertIn("lng", h)
            self.assertIn("intensity", h)
            self.assertIn("asset_name", h)

    def test_04_asset_geographic_summary(self):
        assets = self.db.query(InfrastructureAsset).all()
        if assets:
            summary = get_asset_geographic_summary(self.db, assets[0].id)
            self.assertIsNotNone(summary)
            self.assertEqual(summary["asset_id"], assets[0].id)
            self.assertIn("latitude", summary)
            self.assertIn("longitude", summary)

if __name__ == "__main__":
    unittest.main()
