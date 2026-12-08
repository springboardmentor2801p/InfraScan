import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone
import jwt
from fastapi.testclient import TestClient

from shared.database.db import SessionLocal, init_db
from shared.database.models import User, AuditLog
from shared.config.settings import settings
from Milestone_4.api_integration.main import app


class TestAuthIntegration(unittest.TestCase):
    """
    Comprehensive test suite for InfraScan Authentication, RBAC,
    and Session Management covering the 10 required security scenarios.
    """

    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)

    # -------------------------------------------------------------
    # Scenario 1: Valid Login
    # -------------------------------------------------------------
    def test_01_valid_login_returns_token_and_user(self):
        """Verifies that valid credentials return HTTP 200, JWT token, and user profile."""
        payload = {"username": "admin", "password": "admin123"}
        response = self.client.post("/api/v1/auth/login", json=payload)
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("access_token", data)
        self.assertEqual(data.get("token_type"), "bearer")
        self.assertIn("user", data)
        self.assertEqual(data["user"]["username"], "admin")
        self.assertEqual(data["user"]["role"], "Administrator")
        self.assertTrue(len(data["access_token"]) > 20)

    # -------------------------------------------------------------
    # Scenario 2: Incorrect Credentials
    # -------------------------------------------------------------
    def test_02_invalid_credentials_returns_401(self):
        """Verifies that wrong password and nonexistent username both fail with HTTP 401."""
        # Wrong password for existing user
        res_bad_pw = self.client.post("/api/v1/auth/login", json={"username": "admin", "password": "WrongPassword!99"})
        self.assertEqual(res_bad_pw.status_code, 401)
        self.assertIn("Incorrect username or password", res_bad_pw.json().get("detail", ""))

        # Nonexistent username
        res_nonexistent = self.client.post("/api/v1/auth/login", json={"username": "ghost_user_999", "password": "anypassword"})
        self.assertEqual(res_nonexistent.status_code, 401)
        self.assertIn("Incorrect username or password", res_nonexistent.json().get("detail", ""))

    # -------------------------------------------------------------
    # Scenario 3: Empty / Missing Form Fields
    # -------------------------------------------------------------
    def test_03_empty_fields_validation_returns_422(self):
        """Verifies that missing or malformed login requests trigger validation error 422."""
        # Missing password field
        res_no_pw = self.client.post("/api/v1/auth/login", json={"username": "admin"})
        self.assertEqual(res_no_pw.status_code, 422)

        # Missing username field
        res_no_user = self.client.post("/api/v1/auth/login", json={"password": "admin123"})
        self.assertEqual(res_no_user.status_code, 422)

        # Empty JSON body
        res_empty = self.client.post("/api/v1/auth/login", json={})
        self.assertEqual(res_empty.status_code, 422)

    # -------------------------------------------------------------
    # Scenario 4: Unauthenticated Access to Current Profile
    # -------------------------------------------------------------
    def test_04_unauthenticated_auth_me_returns_401(self):
        """Verifies that GET /api/v1/auth/me rejects requests without a token."""
        response = self.client.get("/api/v1/auth/me")
        self.assertEqual(response.status_code, 401)
        self.assertIn("Could not validate credentials", response.json().get("detail", ""))

    # -------------------------------------------------------------
    # Scenario 5: Protected API Rejection Without Token
    # -------------------------------------------------------------
    def test_05_protected_apis_reject_without_token(self):
        """Verifies that role-protected APIs reject unauthenticated requests with HTTP 401."""
        # Inspector Dashboard
        res_dash = self.client.get("/api/v1/dashboards/inspector")
        self.assertEqual(res_dash.status_code, 401)

        # System Notifications
        res_notif = self.client.get("/api/v1/notifications")
        self.assertEqual(res_notif.status_code, 401)

    # -------------------------------------------------------------
    # Scenario 6: Protected API Acceptance with Valid Bearer Token
    # -------------------------------------------------------------
    def test_06_protected_apis_accept_valid_token(self):
        """Verifies that valid Bearer tokens grant access to protected APIs."""
        # Login as inspector
        login_res = self.client.post("/api/v1/auth/login", json={"username": "inspector", "password": "inspector123"})
        self.assertEqual(login_res.status_code, 200)
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Profile endpoint
        profile_res = self.client.get("/api/v1/auth/me", headers=headers)
        self.assertEqual(profile_res.status_code, 200)
        self.assertEqual(profile_res.json()["username"], "inspector")

        # Dashboard endpoint
        dash_res = self.client.get("/api/v1/dashboards/inspector", headers=headers)
        self.assertEqual(dash_res.status_code, 200)
        self.assertIn("total_assigned_inspections", dash_res.json())

    # -------------------------------------------------------------
    # Scenario 7: Explicit Logout Endpoint & Audit Logging
    # -------------------------------------------------------------
    def test_07_logout_endpoint_success_and_audit_log(self):
        """Verifies that POST /api/v1/auth/logout succeeds and writes a USER_LOGOUT audit event."""
        login_res = self.client.post("/api/v1/auth/login", json={"username": "maint_eng", "password": "maint123"})
        self.assertEqual(login_res.status_code, 200)
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Call logout
        logout_res = self.client.post("/api/v1/auth/logout", headers=headers)
        self.assertEqual(logout_res.status_code, 200)
        self.assertEqual(logout_res.json().get("status"), "success")

        # Verify audit log in database
        db = SessionLocal()
        try:
            audit = db.query(AuditLog).filter(
                AuditLog.username == "maint_eng",
                AuditLog.action == "USER_LOGOUT"
            ).order_by(AuditLog.id.desc()).first()
            self.assertIsNotNone(audit)
            self.assertEqual(audit.action, "USER_LOGOUT")
        finally:
            db.close()

    # -------------------------------------------------------------
    # Scenario 8: Access Protected API with Invalid Token
    # -------------------------------------------------------------
    def test_08_invalid_token_returns_401(self):
        """Verifies that bogus Bearer tokens are rejected with HTTP 401."""
        bad_headers = {"Authorization": "Bearer invalid_fabricated_jwt_token_12345"}
        res = self.client.get("/api/v1/auth/me", headers=bad_headers)
        self.assertEqual(res.status_code, 401)

    # -------------------------------------------------------------
    # Scenario 9: Malformed & Expired Token Handling
    # -------------------------------------------------------------
    def test_09_malformed_and_expired_token_returns_401(self):
        """Verifies that expired JWT tokens are cleanly rejected with HTTP 401."""
        # Create an already-expired token
        expired_payload = {
            "sub": "admin",
            "role": "Administrator",
            "exp": datetime.now(timezone.utc) - timedelta(hours=1)
        }
        expired_token = jwt.encode(expired_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        exp_headers = {"Authorization": f"Bearer {expired_token}"}

        res = self.client.get("/api/v1/auth/me", headers=exp_headers)
        self.assertEqual(res.status_code, 401)

    # -------------------------------------------------------------
    # Scenario 10: Registration & Duplicate User Prevention
    # -------------------------------------------------------------
    def test_10_registration_and_duplicate_prevention(self):
        """Verifies user registration, immediate login, and rejection of duplicate usernames and emails."""
        unique_suffix = uuid.uuid4().hex[:8]
        test_username = f"surveyor_{unique_suffix}"
        test_email = f"surveyor_{unique_suffix}@infrascan.gov"

        reg_payload = {
            "username": test_username,
            "email": test_email,
            "full_name": f"Surveyor {unique_suffix}",
            "role": "inspector",
            "department": "Infrastructure Survey Bureau",
            "password": "SecurePassword2026!"
        }

        # 1. Successful Registration
        reg_res = self.client.post("/api/v1/auth/register", json=reg_payload)
        self.assertIn(reg_res.status_code, [200, 201])
        reg_data = reg_res.json()
        self.assertEqual(reg_data["username"], test_username)

        # 2. Immediate Login with newly created user
        login_res = self.client.post("/api/v1/auth/login", json={
            "username": test_username,
            "password": "SecurePassword2026!"
        })
        self.assertEqual(login_res.status_code, 200)
        self.assertIn("access_token", login_res.json())

        # 3. Duplicate Username Rejection
        dup_username_payload = dict(reg_payload)
        dup_username_payload["email"] = f"other_{unique_suffix}@infrascan.gov"
        dup_res1 = self.client.post("/api/v1/auth/register", json=dup_username_payload)
        self.assertEqual(dup_res1.status_code, 400)
        self.assertIn("Username already registered", dup_res1.json().get("detail", ""))

        # 4. Duplicate Email Rejection
        dup_email_payload = dict(reg_payload)
        dup_email_payload["username"] = f"other_{unique_suffix}"
        dup_res2 = self.client.post("/api/v1/auth/register", json=dup_email_payload)
        self.assertEqual(dup_res2.status_code, 400)
        self.assertIn("Email already registered", dup_res2.json().get("detail", ""))

    # -------------------------------------------------------------
    # Scenario 11: End-to-End Image Upload and AI Assessment Workflow
    # -------------------------------------------------------------
    def test_11_full_upload_and_analyze_workflow(self):
        """Verifies full client workflow: Asset lookup, Inspection creation, Image Upload, and AI Analysis."""
        from pathlib import Path
        login_res = self.client.post("/api/v1/auth/login", json={"username": "inspector", "password": "inspector123"})
        self.assertEqual(login_res.status_code, 200)
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Fetch available assets
        assets_res = self.client.get("/api/v1/assets", headers=headers)
        self.assertEqual(assets_res.status_code, 200)
        assets = assets_res.json()
        self.assertTrue(len(assets) > 0)
        target_asset = assets[0]

        # 2. Pre-flight validation
        from shared.config.settings import settings
        real_img_path = settings.UPLOAD_DIR / "sample_bridge_pier_crack.jpg"
        if not real_img_path.exists():
            real_img_path = Path("InfraScanProject/uploads/34409fe3d43b_drone_pier_4k.jpg")
        with open(real_img_path, "rb") as f:
            val_res = self.client.post("/api/v1/upload/validate-only", files={"file": ("drone_test.jpg", f, "image/jpeg")}, headers=headers)
        self.assertEqual(val_res.status_code, 200)
        self.assertTrue(val_res.json()["is_valid"])

        # 3. Create inspection
        insp_res = self.client.post("/api/v1/inspections", json={
            "asset_id": target_asset["id"],
            "notes": "Automated pipeline integration verification",
            "weather_conditions": "Clear / Dry"
        }, headers=headers)
        self.assertEqual(insp_res.status_code, 201)
        insp_data = insp_res.json()
        self.assertIn("id", insp_data)

        # 4. Upload image using multipart/form-data
        with open(real_img_path, "rb") as f:
            upload_res = self.client.post(
                "/api/v1/upload",
                data={
                    "inspection_id": insp_data["id"],
                    "image_source": "Drone Imagery",
                    "rotation": 0
                },
                files={"file": ("drone_test.jpg", f, "image/jpeg")},
                headers=headers
            )
        self.assertEqual(upload_res.status_code, 201)
        uploaded_image = upload_res.json()
        self.assertIn("id", uploaded_image)

        # 5. Execute AI Damage Assessment
        analyze_res = self.client.post(f"/api/v1/analyze/{uploaded_image['id']}", headers=headers)
        self.assertEqual(analyze_res.status_code, 200)
        analysis = analyze_res.json()

        # 6. Verify required AI prediction, confidence, and detection attributes
        self.assertIn("crack_detected", analysis)
        self.assertIsInstance(analysis["crack_detected"], bool)
        self.assertIn("confidence_score", analysis)
        self.assertGreater(analysis["confidence_score"], 0.0)
        self.assertIn("normal_vs_damaged", analysis)
        self.assertIn("detected_cracks", analysis)
        self.assertIn("severity_assessment", analysis)
        self.assertIsNotNone(analysis["severity_assessment"])

        # 7. Check generated derivative image paths
        for key in ["original_image_path", "preprocessed_image_path", "mask_image_path", "overlay_image_path", "gradcam_image_path"]:
            self.assertIn(key, analysis)
            self.assertIsNotNone(analysis[key])
            file_exists = (settings.BASE_DIR / analysis[key]).exists()
            self.assertTrue(file_exists, f"Generated file {analysis[key]} should exist on disk")


if __name__ == "__main__":
    unittest.main()
