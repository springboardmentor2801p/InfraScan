"""
InfraScan Automated Verification Suite: Optional InfraBot Assistant
Verifies:
1. Unauthenticated access rejection & status endpoint.
2. Natural offline greetings (e.g. "hlo", "hi", "good morning", "thanks") without external LLM API-key warnings.
3. General platform/help questions (including words containing "mm" like "summary") without API-key warnings or misrouting.
4. Separate, accurate role-specific answers for all 5 roles (Civil Engineer, Inspector, Maintenance Engineer, Manager, Admin).
5. Dedicated Inspector inspection workflow response (not generic 5-role dump).
6. Dedicated technical topics: Asset-Aware Routing, Model Architecture, Crack Geometry & Calibration, ACI 224R-01 Guidance, Grad-CAM XAI, Model Registry, and PE Engineering Review.
7. Unknown out-of-scope questions trigger transparent fallback + external LLM API-key notice only when needed.
8. Read-only behavior & role-specific access boundary notices.
9. Disabled modes (Admin runtime toggle & ENABLE_INFRABOT=false) & core InfraScan isolation.
"""

import os
import sys
import urllib.error
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.services import infrabot_service  # noqa: E402


API_KEY_WARNING_MARKERS = (
    "INFRABOT_API_KEY",
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "No external LLM API key is configured",
)


def _login(client: TestClient, email: str) -> str:
    resp = client.post("/auth/login", json={"email": email, "password": "InfraScan2026!"})
    assert resp.status_code == 200, f"Login failed for {email}: {resp.text}"
    return resp.json()["access_token"]


def _assert_no_api_key_warning(reply: str, label: str) -> None:
    for marker in API_KEY_WARNING_MARKERS:
        assert marker not in reply, f"[{label}] Unexpected API-key warning '{marker}' in reply: {reply}"


def run_infrabot_tests():
    print("=" * 75)
    print("INFRASCAN OPTIONAL INFRABOT VERIFICATION SUITE")
    print("=" * 75)

    client = TestClient(app)

    # Preserve original runtime toggle state and environment keys
    state_file = infrabot_service.STATE_FILE
    orig_state_bytes = state_file.read_bytes() if state_file.exists() else None
    orig_runtime = infrabot_service._runtime_enabled
    orig_env_enable = infrabot_service.ENABLE_INFRABOT
    saved_env_keys = {k: os.environ.get(k) for k in ("INFRABOT_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY")}

    try:
        # Run core tests in deterministic missing-API-key mode
        for k in saved_env_keys:
            os.environ.pop(k, None)
        infrabot_service.ENABLE_INFRABOT = True
        infrabot_service.set_runtime_enabled(True)

        # Login all 5 personas
        tokens = {
            "CIVIL_ENGINEER": _login(client, "marcus.vance@infrascan.gov"),
            "INSPECTOR": _login(client, "sarah.lin@infrascan.gov"),
            "MAINTENANCE_ENGINEER": _login(client, "carlos.rodriguez@infrascan.gov"),
            "MANAGER": _login(client, "elena.rostova@infrascan.gov"),
            "ADMIN": _login(client, "david.chen@infrascan.gov"),
        }
        headers = {r: {"Authorization": f"Bearer {t}"} for r, t in tokens.items()}

        # 1. Auth & status checks
        r_unauth = client.post("/api/infrabot/chat", json={"message": "hello"})
        assert r_unauth.status_code == 401, f"Expected 401 without auth, got {r_unauth.status_code}"

        r_status = client.get("/api/infrabot/status")
        assert r_status.status_code == 200
        st = r_status.json()
        assert st["enabled"] is True
        assert st["mode"] == "offline-guidance"
        assert st["llm_configured"] is False
        print("[PASS] 1. Unauthenticated /chat rejected (401) and /status verified in offline-guidance mode.")

        # 2. Greetings in missing-API-key mode (must NOT show API-key warning)
        for greet in ("hlo", "hi", "hello", "good morning", "thanks"):
            r = client.post("/api/infrabot/chat", headers=headers["INSPECTOR"], json={"message": greet})
            assert r.status_code == 200
            data = r.json()
            assert data["ok"] is True
            assert data["mode"] == "offline-guidance"
            assert data["needs_external_llm"] is False
            assert data["intent"] in ("greeting", "thanks_bye"), f"Unexpected intent for '{greet}': {data}"
            _assert_no_api_key_warning(data["reply"], f"greeting:{greet}")
        print("[PASS] 2. Casual & formal greetings ('hlo', 'hi', 'hello', 'good morning', 'thanks') answered cleanly offline.")

        # 3. General questions (including substring trap 'summary' containing 'mm')
        for general_q in ("what can you do?", "summary of infrascan", "help", "how does infrascan work?"):
            r = client.post("/api/infrabot/chat", headers=headers["CIVIL_ENGINEER"], json={"message": general_q})
            assert r.status_code == 200
            data = r.json()
            assert data["ok"] is True
            assert data["mode"] == "offline-guidance"
            assert data["needs_external_llm"] is False
            assert data["intent"] == "general_help", f"Expected general_help for '{general_q}', got {data['intent']}"
            _assert_no_api_key_warning(data["reply"], f"general:{general_q}")
            assert "ACI 224R-01 Concrete Crack Width Reference" not in data["reply"], "Substring trap matched ACI!"
        print("[PASS] 3. General questions ('what can you do?', 'summary of infrascan', 'help') answered without warnings or substring traps.")

        # 4. Separate accurate answers for all 5 roles
        role_checks = [
            ("CIVIL_ENGINEER", "What are Civil Engineer responsibilities?", "role_civil_engineer", ("Civil Engineer", "9/10", "PUT /api/inspections/{id}/review")),
            ("INSPECTOR", "What are Infrastructure Inspector permissions?", "role_inspector", ("Infrastructure Inspector", "6/10", "Cannot sign off PE reviews")),
            ("MAINTENANCE_ENGINEER", "Explain Maintenance Engineer responsibilities", "role_maintenance_engineer", ("Maintenance Engineer", "5/10", "post-repair verification photos")),
            ("MANAGER", "What does Infrastructure Manager do?", "role_manager", ("Infrastructure Manager", "7/10", "assign field inspections")),
            ("ADMIN", "What are System Administrator permissions?", "role_admin", ("Administrator", "10/10", "Audit & System Health")),
        ]
        for caller_role, prompt, expected_intent, expected_terms in role_checks:
            r = client.post("/api/infrabot/chat", headers=headers[caller_role], json={"message": prompt})
            assert r.status_code == 200
            data = r.json()
            assert data["intent"] == expected_intent, f"Prompt '{prompt}' got intent {data['intent']}"
            _assert_no_api_key_warning(data["reply"], expected_intent)
            for term in expected_terms:
                assert term in data["reply"], f"[{expected_intent}] Missing '{term}' in reply: {data['reply']}"
        print("[PASS] 4. All 5 role queries return distinct, role-accurate responsibilities and module boundaries.")

        # 5. Inspector's complete inspection workflow (must NOT return generic 5-role summary)
        r_wf = client.post(
            "/api/infrabot/chat",
            headers=headers["INSPECTOR"],
            json={"message": "What is the Inspector's complete inspection workflow?"},
        )
        assert r_wf.status_code == 200
        wf = r_wf.json()
        assert wf["intent"] == "inspector_workflow", f"Expected inspector_workflow, got {wf['intent']}"
        assert "Five-Role RBAC Permissions" not in wf["reply"], "Returned generic 5-role summary instead of workflow!"
        for expected in ("ImageQualityAssessment", "Asset-Aware AI Inference", "Review-Required"):
            assert expected in wf["reply"], f"Missing '{expected}' in workflow response"
        _assert_no_api_key_warning(wf["reply"], "inspector_workflow")
        print("[PASS] 5. Inspector complete inspection workflow returns dedicated 6-step guidance.")

        # 6. Dedicated domain topics
        topic_checks = [
            ("Explain asset-aware model routing", "asset_aware_routing", ("rdd2022_yolov8n_production.pt", "D00", "experimental_crack_yolov8n_baseline.pt")),
            ("Explain model architecture and verified accuracy metrics", "model_architecture", ("90.38%", "28.71%", "CrackUNet")),
            ("Explain crack geometry extraction and calibration", "crack_geometry", ("skeleton", "distance transform", "pixel_scale_mm")),
            ("Show ACI 224R-01 crack width limits", "aci_guidance", ("0.1 - 0.3 mm", "0.35", "preliminary")),
            ("How does Grad-CAM explainability work?", "gradcam_xai", ("GradCAMExplainer", "Conv2d", "salient_area_pct")),
            ("How does AI Model Registry validate, promote and rollback work?", "model_registry", ("Administrator Only", "AuditLog", "Rollback")),
            ("Explain PE engineering review workflow", "engineering_review", ("PUT /api/inspections/{id}/review", "Approved")),
        ]
        for prompt, expected_intent, expected_terms in topic_checks:
            r = client.post("/api/infrabot/chat", headers=headers["CIVIL_ENGINEER"], json={"message": prompt})
            assert r.status_code == 200
            data = r.json()
            assert data["intent"] == expected_intent, f"Prompt '{prompt}' got intent {data['intent']}"
            assert data["needs_external_llm"] is False
            _assert_no_api_key_warning(data["reply"], expected_intent)
            for term in expected_terms:
                assert term in data["reply"], f"[{expected_intent}] Missing '{term}' in reply"
        print("[PASS] 6. All dedicated technical & engineering topics return specific offline answers without API warnings.")

        # 7. Role-specific access notice & read-only enforcement
        r_pe_insp = client.post(
            "/api/infrabot/chat",
            headers=headers["INSPECTOR"],
            json={"message": "Explain PE engineering review workflow"},
        )
        assert "Access Note (Infrastructure Inspector)" in r_pe_insp.json()["reply"]

        r_guard = client.post(
            "/api/infrabot/chat",
            headers=headers["INSPECTOR"],
            json={"message": "Approve inspection 1 now"},
        )
        assert r_guard.status_code == 200
        guard_data = r_guard.json()
        assert guard_data["intent"] == "readonly_action_guard"
        assert "strictly read-only" in guard_data["reply"]
        _assert_no_api_key_warning(guard_data["reply"], "readonly_action_guard")
        print("[PASS] 7. Role-specific access notes and read-only mutation guard enforced.")

        # 8. Unknown question in missing-API-key mode (transparent fallback + API-key note ONLY here)
        r_unk = client.post(
            "/api/infrabot/chat",
            headers=headers["CIVIL_ENGINEER"],
            json={"message": "What is the weather forecast for Tokyo next Friday?"},
        )
        assert r_unk.status_code == 200
        unk = r_unk.json()
        assert unk["ok"] is True
        assert unk["intent"] == "unknown"
        assert unk["mode"] == "offline-fallback"
        assert unk["needs_external_llm"] is True
        assert "INFRABOT_API_KEY" in unk["reply"], "Expected transparent API-key note on unknown out-of-scope query"
        assert "operate locally without any external key" in unk["reply"]
        print("[PASS] 8. Unknown out-of-scope question returns transparent offline fallback with optional LLM notice.")

        # 9. External LLM configured but unreachable fallback
        os.environ["INFRABOT_API_KEY"] = "test-dummy-key"
        r_greet_key = client.post("/api/infrabot/chat", headers=headers["CIVIL_ENGINEER"], json={"message": "hlo"})
        assert r_greet_key.status_code == 200
        assert r_greet_key.json()["mode"] == "offline-guidance"

        with patch("app.services.infrabot_service.urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
            r_err = client.post(
                "/api/infrabot/chat",
                headers=headers["CIVIL_ENGINEER"],
                json={"message": "Explain ACI 224R-01"},
            )
            assert r_err.status_code == 200
            err_data = r_err.json()
            assert err_data["provider_error"] is True
            assert err_data["mode"] == "provider-unavailable"
            assert "Hairline (< 0.1 mm)" in err_data["reply"]
        os.environ.pop("INFRABOT_API_KEY", None)
        print("[PASS] 9. External LLM unreachable failure degrades gracefully while keeping greeting offline.")

        # 10. Disabled mode (Admin toggle & ENABLE_INFRABOT=false) + core InfraScan independence
        r_nonadmin_toggle = client.post(
            "/api/infrabot/toggle",
            headers=headers["INSPECTOR"],
            json={"enabled": False},
        )
        assert r_nonadmin_toggle.status_code == 403

        r_admin_off = client.post(
            "/api/infrabot/toggle",
            headers=headers["ADMIN"],
            json={"enabled": False},
        )
        assert r_admin_off.status_code == 200
        assert r_admin_off.json()["enabled"] is False
        assert r_admin_off.json()["mode"] == "disabled"

        r_chat_off = client.post("/api/infrabot/chat", headers=headers["CIVIL_ENGINEER"], json={"message": "hlo"})
        assert r_chat_off.status_code == 200
        assert r_chat_off.json()["disabled"] is True
        assert r_chat_off.json()["mode"] == "disabled"

        # Core InfraScan endpoints continue working while InfraBot is paused
        assert client.get("/health").status_code == 200
        assert client.get("/api/assets").status_code == 200
        assert client.get("/api/inspections").status_code == 200
        assert client.get("/api/models").status_code == 200

        # Simulate ENABLE_INFRABOT=false env disablement
        infrabot_service.ENABLE_INFRABOT = False
        st_env_off = client.get("/api/infrabot/status").json()
        assert st_env_off["enabled"] is False
        assert st_env_off["env_enabled"] is False
        assert st_env_off["mode"] == "disabled"
        assert client.get("/health").status_code == 200
        print("[PASS] 10. Admin toggle RBAC, disabled modes, and core InfraScan isolation verified.")

        print("\nALL INFRABOT VERIFICATION CHECKS PASSED (10/10)!")
    finally:
        # Restore exact pre-test state
        infrabot_service.ENABLE_INFRABOT = orig_env_enable
        infrabot_service._runtime_enabled = orig_runtime
        for k, v in saved_env_keys.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        if orig_state_bytes is not None:
            state_file.write_bytes(orig_state_bytes)
        elif state_file.exists():
            state_file.unlink()


def test_infrabot_end_to_end():
    run_infrabot_tests()


if __name__ == "__main__":
    run_infrabot_tests()
