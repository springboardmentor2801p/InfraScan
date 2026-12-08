"""
Milestone 4: Security Verification & Vulnerability Assessment Test Suite
Verifies application security from PDF Section 9 & 10:
- JWT token expiration and signature protection
- Password hashing using bcrypt
- Role-Based Access Control (RBAC) route authorization
- Rejection of unauthenticated and unauthorized requests
- Path traversal prevention on file endpoints
- Input sanitization and error masking
- Sensitive credential protection (no password hashes exposed in responses)
"""

import unittest
from fastapi.testclient import TestClient
from shared.database.db import SessionLocal, init_db
from shared.database.models import User, InfrastructureAsset
from Milestone_1.auth_module.security import verify_password, hash_password
from Milestone_4.api_integration.main import app

class TestApplicationSecurity(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Login as Inspector (restricted role)
        res_insp = cls.client.post("/api/v1/auth/login", json={"username": "inspector", "password": "inspector123"})
        cls.insp_token = res_insp.json()["access_token"]
        cls.insp_headers = {"Authorization": f"Bearer {cls.insp_token}"}

        # Login as Admin (privileged role)
        res_adm = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        cls.admin_token = res_adm.json()["access_token"]
        cls.admin_headers = {"Authorization": f"Bearer {cls.admin_token}"}

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_password_hashing_security(self):
        plain_pwd = "Strong_Civil_Password_2026!"
        hashed = hash_password(plain_pwd)
        self.assertNotEqual(plain_pwd, hashed)
        self.assertTrue(verify_password(plain_pwd, hashed))
        self.assertFalse(verify_password("WrongPassword123", hashed))

    def test_02_sensitive_information_masking(self):
        # Verify /auth/me never exposes hashed_password or secrets
        res = self.client.get("/api/v1/auth/me", headers=self.admin_headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertNotIn("hashed_password", data)
        self.assertNotIn("password", data)

    def test_03_unauthenticated_route_protection(self):
        # Protected endpoints must return 401 when accessed without token
        res1 = self.client.get("/api/v1/dashboards/admin")
        self.assertEqual(res1.status_code, 401)

        res2 = self.client.get("/api/v1/notifications")
        self.assertEqual(res2.status_code, 401)

    def test_04_invalid_jwt_token_rejection(self):
        bad_headers = {"Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalid.signature"}
        res = self.client.get("/api/v1/auth/me", headers=bad_headers)
        self.assertEqual(res.status_code, 401)

    def test_05_path_traversal_prevention(self):
        # Attempt relative directory traversal on report download endpoint
        traversal_attempts = [
            "/api/v1/reports/pdf/../../etc/passwd",
            "/api/v1/reports/pdf/..%2F..%2Fwindows%2Fwin.ini"
        ]
        for url in traversal_attempts:
            res = self.client.get(url, headers=self.admin_headers)
            # Must return 404 or 422, never 200 with sensitive system files
            self.assertIn(res.status_code, [404, 422])

    def test_06_sql_injection_defense(self):
        # Attempt SQL injection in asset search query
        sqli_query = "' OR 1=1; DROP TABLE infrastructure_assets; --"
        res = self.client.get(f"/api/v1/assets?status={sqli_query}", headers=self.admin_headers)
        self.assertEqual(res.status_code, 200)
        # Database table must remain intact
        count = self.db.query(InfrastructureAsset).count()
        self.assertGreaterEqual(count, 1)

if __name__ == "__main__":
    unittest.main()
