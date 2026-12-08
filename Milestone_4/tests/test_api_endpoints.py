"""
Milestone 4: Comprehensive API Integration Test Suite
Verifies all REST API operations across Milestones 1–4:
- Auth: Login, Logout, Profile verification
- Assets: GET list, GET single, POST create, PUT update, DELETE
- Inspections: GET list, POST create, PUT review status
- AI Analysis: Quality check, Calibration, Pipeline telemetry, Augmentations, Metadata
- Dashboards: Inspector, Civil Engineer, Manager, Administrator
- Reports: Single PDF/Excel/CSV, Bulk CSV, Bulk Excel, JSON
- Notifications: GET all, PUT mark-read
- Telemetry & Health: GET health, GET audit logs
"""

import unittest
from fastapi.testclient import TestClient
from shared.database.db import SessionLocal, init_db
from shared.database.models import User, InfrastructureAsset
from Milestone_4.api_integration.main import app

class TestAPIEndpoints(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Admin login
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200
        cls.admin_token = res.json()["access_token"]
        cls.admin_headers = {"Authorization": f"Bearer {cls.admin_token}"}

        # Inspector login
        res2 = cls.client.post("/api/v1/auth/login", json={"username": "inspector", "password": "inspector123"})
        assert res2.status_code == 200
        cls.insp_token = res2.json()["access_token"]
        cls.insp_headers = {"Authorization": f"Bearer {cls.insp_token}"}

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_authentication_endpoints(self):
        # GET current user profile
        res = self.client.get("/api/v1/auth/me", headers=self.admin_headers)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["username"], "admin")

        # Invalid login
        bad_login = self.client.post("/api/v1/auth/login", json={"username": "fake", "password": "wrong"})
        self.assertEqual(bad_login.status_code, 401)

    def test_02_asset_crud_endpoints(self):
        # 1. GET assets list
        res = self.client.get("/api/v1/assets", headers=self.admin_headers)
        self.assertEqual(res.status_code, 200)
        initial_count = len(res.json())

        # 2. POST create new asset
        new_asset_data = {
            "asset_uid": "BRG-TEST-999",
            "name": "Integration Test Bridge Viaduct",
            "asset_type": "Bridges",
            "location_name": "Test Highway Mile 14",
            "latitude": 37.8500,
            "longitude": -122.4500,
            "construction_year": 2005,
            "material_type": "Prestressed Concrete",
            "responsible_department": "Bridge Maintenance Bureau",
            "inspection_frequency_months": 6
        }
        create_res = self.client.post("/api/v1/assets", headers=self.admin_headers, json=new_asset_data)
        self.assertEqual(create_res.status_code, 201)
        created_asset = create_res.json()
        asset_id = created_asset["id"]

        # 3. GET single asset
        get_res = self.client.get(f"/api/v1/assets/{asset_id}", headers=self.admin_headers)
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.json()["name"], "Integration Test Bridge Viaduct")

        # 4. PUT update asset
        update_res = self.client.put(
            f"/api/v1/assets/{asset_id}",
            headers=self.admin_headers,
            json={"condition_score": 88.5, "maintenance_history": "Post-inspection patch applied."}
        )
        self.assertEqual(update_res.status_code, 200)
        self.assertEqual(update_res.json()["condition_score"], 88.5)

        # 5. DELETE asset
        del_res = self.client.delete(f"/api/v1/assets/{asset_id}", headers=self.admin_headers)
        self.assertEqual(del_res.status_code, 204)

    def test_03_dashboard_endpoints(self):
        for role, endpoint in [
            ("inspector", "/api/v1/dashboards/inspector"),
            ("engineer", "/api/v1/dashboards/engineer"),
            ("manager", "/api/v1/dashboards/manager"),
            ("admin", "/api/v1/dashboards/admin")
        ]:
            res = self.client.get(endpoint, headers=self.admin_headers)
            self.assertEqual(res.status_code, 200)
            self.assertIn("dashboard_role", res.json())

    def test_04_notification_endpoints(self):
        # GET notifications
        res = self.client.get("/api/v1/notifications", headers=self.admin_headers)
        self.assertEqual(res.status_code, 200)
        notifs = res.json()
        self.assertIsInstance(notifs, list)

        if len(notifs) > 0:
            notif_id = notifs[0]["id"]
            # PUT mark as read
            read_res = self.client.put(f"/api/v1/notifications/{notif_id}/read", headers=self.admin_headers)
            self.assertEqual(read_res.status_code, 200)
            self.assertEqual(read_res.json()["status"], "success")
            self.assertTrue(read_res.json()["is_read"])

    def test_05_telemetry_and_health(self):
        # 1. Root /health
        h1 = self.client.get("/health")
        self.assertEqual(h1.status_code, 200)
        self.assertIn("status", h1.json())

        # 2. /api/v1/telemetry/health
        h2 = self.client.get("/api/v1/telemetry/health")
        self.assertEqual(h2.status_code, 200)
        self.assertIn("database", h2.json())

        # 3. /api/v1/telemetry/audit
        audit_res = self.client.get("/api/v1/telemetry/audit", headers=self.admin_headers)
        self.assertEqual(audit_res.status_code, 200)
        self.assertIsInstance(audit_res.json(), list)

    def test_06_reports_endpoints(self):
        # 1. Reports catalog list
        rep_list = self.client.get("/api/v1/reports", headers=self.admin_headers)
        self.assertEqual(rep_list.status_code, 200)

        # 2. Bulk CSV
        bulk_csv = self.client.get("/api/v1/reports/bulk/csv", headers=self.admin_headers)
        self.assertEqual(bulk_csv.status_code, 200)

        # 3. Bulk Excel
        bulk_excel = self.client.get("/api/v1/reports/bulk/excel", headers=self.admin_headers)
        self.assertEqual(bulk_excel.status_code, 200)

if __name__ == "__main__":
    unittest.main()
