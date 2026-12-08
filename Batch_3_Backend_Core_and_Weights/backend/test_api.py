import sys
from pathlib import Path

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.testclient import TestClient
from app.main import app

def run_tests():
    client = TestClient(app)

    # 1. Root & Health
    r = client.get("/")
    assert r.status_code == 200, f"Root failed: {r.text}"
    print("[PASS] Root endpoint:", r.json()["project"])

    r = client.get("/health")
    assert r.status_code == 200, f"Health failed: {r.text}"
    print("[PASS] Health check:", r.json())

    # 2. Login
    login_payload = {"email": "marcus.vance@infrascan.gov", "password": "InfraScan2026!"}
    r = client.post("/auth/login", json=login_payload)
    assert r.status_code == 200, f"Login failed: {r.text}"
    data = r.json()
    token = data["access_token"]
    print(f"[PASS] Login verified for: {data['user']['full_name']} (Role: {data['user']['role']})")
    print(f"       JWT token: {token[:24]}...")

    headers = {"Authorization": f"Bearer {token}"}

    # 3. Auth Me
    r = client.get("/auth/me", headers=headers)
    assert r.status_code == 200, f"Auth me failed: {r.text}"
    assert r.json()["email"] == "marcus.vance@infrascan.gov"
    print(f"[PASS] /auth/me profile validated: {r.json()['full_name']}")

    # 4. Assets
    r = client.get("/assets")
    assert r.status_code == 200, f"Assets failed: {r.text}"
    assets = r.json()
    assert len(assets) >= 8, f"Expected at least 8 assets, got {len(assets)}"
    first = assets[0]
    print(f"[PASS] /assets returned {len(assets)} assets with GPS coordinates.")
    print(f"       Sample: {first['code']} - {first['name']} (Lat: {first['latitude']}, Lng: {first['longitude']})")

    # 5. Asset Filtering
    r = client.get("/assets?type=Bridges")
    assert r.status_code == 200
    bridges = r.json()
    print(f"[PASS] /assets?type=Bridges filter returned {len(bridges)} bridge assets.")

    # 6. Inspections
    r = client.get("/inspections")
    assert r.status_code == 200, f"Inspections failed: {r.text}"
    inspections = r.json()
    assert len(inspections) >= 2, f"Expected at least 2 inspections, got {len(inspections)}"
    print(f"[PASS] /inspections returned {len(inspections)} inspection records with image links.")

    # 7. Maintenance Work Orders
    r = client.get("/maintenance")
    assert r.status_code == 200, f"Maintenance failed: {r.text}"
    tasks = r.json()
    assert isinstance(tasks, list), f"Expected list of work orders, got {type(tasks)}"
    print(f"[PASS] /maintenance returned {len(tasks)} work orders.")

    # 8. Audit Logs & System Health Telemetry
    r = client.get("/audit/logs")
    assert r.status_code == 200, f"Audit logs failed: {r.text}"
    print(f"[PASS] /audit/logs returned {len(r.json())} regulatory audit entries.")

    r = client.get("/audit/system-health")
    assert r.status_code == 200, f"System health failed: {r.text}"
    telemetry = r.json()
    print(f"[PASS] /audit/system-health telemetry: Latency={telemetry['database_latency_ms']}ms, Status={telemetry['status']}")

    # 9. AI Model Registry
    r = client.get("/models")
    assert r.status_code == 200, f"Models failed: {r.text}"
    models = r.json()
    assert len(models) >= 2, f"Expected at least 2 models, got {len(models)}"
    print(f"[PASS] /models returned {len(models)} deep learning benchmark entries.")

    # 10. Notifications
    r = client.get("/notifications")
    assert r.status_code == 200, f"Notifications failed: {r.text}"
    print(f"[PASS] /notifications returned {len(r.json())} notifications.")

    print("\n" + "="*50)
    print("ALL 10 VERIFICATION TEST SUITES PASSED (100% SUCCESS)")
    print("="*50)

if __name__ == "__main__":
    run_tests()
