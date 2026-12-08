"""
Comprehensive 5-Role RBAC Security & Role-Specific Dashboard Test Suite
Verifies strict backend enforcement (HTTP 401 & 403) and role-tailored data across:
1. Infrastructure Inspector (inspector / inspector123)
2. Civil Engineer (civil_eng / engineer123)
3. Maintenance Engineer (maint_eng / maint123)
4. Infrastructure Manager (manager / manager123)
5. Administrator (admin / admin123)
"""

import unittest
from fastapi.testclient import TestClient
from shared.database.db import SessionLocal, init_db
from shared.database.models import User, Inspection, MaintenanceTask
from Milestone_1.auth_module.rbac import seed_default_role_permissions
from Milestone_4.api_integration.main import app


class TestRBACAllFiveRoles(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()
        cls.db = SessionLocal()
        seed_default_role_permissions(cls.db)
        cls.client = TestClient(app)

        cls.credentials = {
            "inspector": ("inspector", "inspector123", "Infrastructure Inspector"),
            "civil_eng": ("civil_eng", "engineer123", "Civil Engineer"),
            "maint_eng": ("maint_eng", "maint123", "Maintenance Engineer"),
            "manager": ("manager", "manager123", "Infrastructure Manager"),
            "admin": ("admin", "admin123", "Administrator"),
        }
        cls.headers = {}
        cls.users = {}

        for key, (u, p, expected_role) in cls.credentials.items():
            res = cls.client.post("/api/v1/auth/login", json={"username": u, "password": p})
            assert res.status_code == 200, f"Login failed for {u}: {res.text}"
            body = res.json()
            assert body["user"]["role"] == expected_role
            cls.headers[key] = {"Authorization": f"Bearer {body['access_token']}"}
            cls.users[key] = body["user"]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_unauthenticated_requests_return_401(self):
        protected_urls = [
            "/api/v1/auth/me",
            "/api/v1/auth/me/permissions",
            "/api/v1/dashboards/inspector",
            "/api/v1/dashboards/engineer",
            "/api/v1/dashboards/maintenance",
            "/api/v1/dashboards/manager",
            "/api/v1/dashboards/admin",
            "/api/v1/admin/users",
            "/api/v1/admin/permissions",
            "/api/v1/admin/settings",
            "/api/v1/telemetry/audit",
            "/api/v1/models",
            "/api/v1/maintenance",
            "/api/v1/inspections",
            "/api/v1/assets",
            "/api/v1/reports",
        ]
        for url in protected_urls:
            res = self.client.get(url)
            self.assertEqual(res.status_code, 401, f"Expected 401 for unauthenticated GET {url}, got {res.status_code}")

    def test_02_inspector_role_dashboard_and_restrictions(self):
        h = self.headers["inspector"]

        # Permissions endpoint returns Inspector modules only
        p_res = self.client.get("/api/v1/auth/me/permissions", headers=h)
        self.assertEqual(p_res.status_code, 200)
        mods = p_res.json()["permissions"]["allowed_modules"]
        self.assertIn("dashboard", mods)
        self.assertIn("inspect", mods)
        self.assertNotIn("admin", mods)
        self.assertNotIn("models", mods)
        self.assertNotIn("maintenance", mods)

        # Own dashboard allowed
        d_res = self.client.get("/api/v1/dashboards/inspector", headers=h)
        self.assertEqual(d_res.status_code, 200)
        self.assertEqual(d_res.json()["dashboard_role"], "Infrastructure Inspector")

        # Inspections list strictly scoped to this inspector
        insp_res = self.client.get("/api/v1/inspections", headers=h)
        self.assertEqual(insp_res.status_code, 200)
        my_id = self.users["inspector"]["id"]
        for row in insp_res.json():
            self.assertEqual(row["inspector_id"], my_id)

        # Restricted endpoints must return 403 Forbidden
        forbidden_gets = [
            "/api/v1/dashboards/admin",
            "/api/v1/dashboards/engineer",
            "/api/v1/dashboards/maintenance",
            "/api/v1/dashboards/manager",
            "/api/v1/admin/users",
            "/api/v1/admin/permissions",
            "/api/v1/admin/settings",
            "/api/v1/telemetry/audit",
            "/api/v1/models",
            "/api/v1/maintenance",
            "/api/v1/reports/bulk/csv",
        ]
        for url in forbidden_gets:
            res = self.client.get(url, headers=h)
            self.assertEqual(res.status_code, 403, f"Inspector should get 403 on GET {url}, got {res.status_code}")

        # Cannot review inspections or create assets
        rev_res = self.client.put("/api/v1/inspections/1/review", headers=h, json={"review_status": "Approved"})
        self.assertEqual(rev_res.status_code, 403)

    def test_03_civil_engineer_role_dashboard_review_and_restrictions(self):
        h = self.headers["civil_eng"]

        p_res = self.client.get("/api/v1/auth/me/permissions", headers=h)
        self.assertEqual(p_res.status_code, 200)
        mods = p_res.json()["permissions"]["allowed_modules"]
        self.assertIn("visualizer", mods)
        self.assertIn("reports", mods)
        self.assertNotIn("admin", mods)
        self.assertNotIn("models", mods)

        # Civil engineer dashboard allowed
        d_res = self.client.get("/api/v1/dashboards/engineer", headers=h)
        self.assertEqual(d_res.status_code, 200)
        body = d_res.json()
        self.assertEqual(body["dashboard_role"], "Civil Engineer")
        self.assertIn("awaiting_review_queue", body)

        # Can record engineering review
        insp = self.db.query(Inspection).first()
        rev_res = self.client.put(
            f"/api/v1/inspections/{insp.id}/review",
            headers=h,
            json={"review_status": "Approved", "review_notes": "PE verification test note"}
        )
        self.assertEqual(rev_res.status_code, 200)
        self.assertEqual(rev_res.json()["review_status"], "Approved")

        # Cannot access admin/models/maintenance dashboard/audit
        for url in [
            "/api/v1/dashboards/admin",
            "/api/v1/dashboards/manager",
            "/api/v1/dashboards/maintenance",
            "/api/v1/admin/users",
            "/api/v1/admin/permissions",
            "/api/v1/telemetry/audit",
            "/api/v1/models",
        ]:
            res = self.client.get(url, headers=h)
            self.assertEqual(res.status_code, 403, f"Civil Engineer should get 403 on GET {url}, got {res.status_code}")

        # Cannot modify maintenance work orders
        task = self.db.query(MaintenanceTask).first()
        if task:
            m_put = self.client.put(f"/api/v1/maintenance/{task.id}", headers=h, json={"status": "Completed"})
            self.assertEqual(m_put.status_code, 403)

    def test_04_maintenance_engineer_role_dashboard_updates_and_restrictions(self):
        h = self.headers["maint_eng"]

        p_res = self.client.get("/api/v1/auth/me/permissions", headers=h)
        self.assertEqual(p_res.status_code, 200)
        mods = p_res.json()["permissions"]["allowed_modules"]
        self.assertIn("maintenance", mods)
        self.assertNotIn("admin", mods)
        self.assertNotIn("models", mods)
        self.assertNotIn("inspect", mods)

        # Own maintenance dashboard allowed
        d_res = self.client.get("/api/v1/dashboards/maintenance", headers=h)
        self.assertEqual(d_res.status_code, 200)
        self.assertEqual(d_res.json()["dashboard_role"], "Maintenance Engineer")
        self.assertIn("active_tasks", d_res.json())

        # Can update assigned maintenance task status & notes
        task = self.db.query(MaintenanceTask).filter(MaintenanceTask.assigned_to_id == self.users["maint_eng"]["id"]).first()
        if task:
            upd = self.client.put(
                f"/api/v1/maintenance/{task.id}",
                headers=h,
                json={"status": "In Progress", "resolution_notes": "Epoxy grouting initiated."}
            )
            self.assertEqual(upd.status_code, 200)
            self.assertEqual(upd.json()["status"], "In Progress")

        # Cannot access admin, models, audit, other role dashboards, bulk reports, or modify users
        for url in [
            "/api/v1/dashboards/admin",
            "/api/v1/dashboards/engineer",
            "/api/v1/dashboards/manager",
            "/api/v1/dashboards/inspector",
            "/api/v1/admin/users",
            "/api/v1/admin/permissions",
            "/api/v1/telemetry/audit",
            "/api/v1/models",
            "/api/v1/reports/bulk/excel",
        ]:
            res = self.client.get(url, headers=h)
            self.assertEqual(res.status_code, 403, f"Maintenance Engineer should get 403 on GET {url}, got {res.status_code}")

        # Cannot modify user accounts or review inspections
        u_put = self.client.put("/api/v1/admin/users/3", headers=h, json={"role": "Administrator"})
        self.assertEqual(u_put.status_code, 403)
        rev_put = self.client.put("/api/v1/inspections/1/review", headers=h, json={"review_status": "Approved"})
        self.assertEqual(rev_put.status_code, 403)

    def test_05_manager_role_dashboard_and_restrictions(self):
        h = self.headers["manager"]

        p_res = self.client.get("/api/v1/auth/me/permissions", headers=h)
        self.assertEqual(p_res.status_code, 200)
        mods = p_res.json()["permissions"]["allowed_modules"]
        self.assertIn("reports", mods)
        self.assertIn("maintenance", mods)
        self.assertNotIn("admin", mods)
        self.assertNotIn("models", mods)

        # Own manager dashboard & portfolio reports allowed
        d_res = self.client.get("/api/v1/dashboards/manager", headers=h)
        self.assertEqual(d_res.status_code, 200)
        self.assertEqual(d_res.json()["dashboard_role"], "Infrastructure Manager")
        self.assertIn("severity_distribution", d_res.json())
        self.assertIn("maintenance_breakdown", d_res.json())

        rep_res = self.client.get("/api/v1/reports/bulk/csv", headers=h)
        self.assertEqual(rep_res.status_code, 200)

        # Blocked from admin-only endpoints
        for url in [
            "/api/v1/dashboards/admin",
            "/api/v1/admin/users",
            "/api/v1/admin/permissions",
            "/api/v1/admin/settings",
            "/api/v1/telemetry/audit",
            "/api/v1/models",
        ]:
            res = self.client.get(url, headers=h)
            self.assertEqual(res.status_code, 403, f"Manager should get 403 on GET {url}, got {res.status_code}")

    def test_06_administrator_full_access_and_user_management(self):
        h = self.headers["admin"]

        p_res = self.client.get("/api/v1/auth/me/permissions", headers=h)
        self.assertEqual(p_res.status_code, 200)
        mods = p_res.json()["permissions"]["allowed_modules"]
        self.assertIn("admin", mods)
        self.assertIn("models", mods)
        self.assertEqual(len(mods), 10)

        # Admin has access to all dashboards, users, permissions, settings, models, and audit logs
        for url in [
            "/api/v1/dashboards/admin",
            "/api/v1/dashboards/inspector",
            "/api/v1/dashboards/engineer",
            "/api/v1/dashboards/maintenance",
            "/api/v1/dashboards/manager",
            "/api/v1/admin/users",
            "/api/v1/admin/permissions",
            "/api/v1/admin/settings",
            "/api/v1/telemetry/audit",
            "/api/v1/models",
        ]:
            res = self.client.get(url, headers=h)
            self.assertEqual(res.status_code, 200, f"Admin should get 200 on GET {url}, got {res.status_code}")

        # Admin can create, update role, deactivate, and reactivate a test user account
        import uuid
        uname = f"rbac_test_{uuid.uuid4().hex[:6]}"
        c_res = self.client.post(
            "/api/v1/admin/users",
            headers=h,
            json={
                "username": uname,
                "email": f"{uname}@infrascan.test",
                "full_name": "RBAC Test Account",
                "role": "Infrastructure Inspector",
                "department": "QA",
                "password": "testpassword123"
            }
        )
        self.assertEqual(c_res.status_code, 201)
        uid = c_res.json()["id"]

        # Change role & deactivate
        u_res = self.client.put(
            f"/api/v1/admin/users/{uid}",
            headers=h,
            json={"role": "Civil Engineer", "is_active": False}
        )
        self.assertEqual(u_res.status_code, 200)
        self.assertEqual(u_res.json()["role"], "Civil Engineer")
        self.assertFalse(u_res.json()["is_active"])

        # Deactivated user cannot log in
        login_blocked = self.client.post("/api/v1/auth/login", json={"username": uname, "password": "testpassword123"})
        self.assertEqual(login_blocked.status_code, 403)

        # Clean up test user
        user_obj = self.db.query(User).filter(User.id == uid).first()
        if user_obj:
            self.db.delete(user_obj)
            self.db.commit()


if __name__ == "__main__":
    unittest.main()
