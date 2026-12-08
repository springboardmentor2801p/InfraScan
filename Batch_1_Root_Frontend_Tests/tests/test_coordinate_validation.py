import sys
from pathlib import Path
from starlette.testclient import TestClient

backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app

client = TestClient(app)

def test_gps_coordinate_validation():
    print("Testing GPS Coordinate Bounds Validation...")
    # 1. Login as Admin
    login_res = client.post("/api/auth/login", json={"email": "david.chen@infrascan.gov", "password": "InfraScan2026!"})
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Test Invalid Latitude (> 90)
    res_bad_lat = client.post("/api/assets", json={
        "code": "TEST-GPS-BAD-LAT",
        "name": "Invalid Latitude Asset",
        "infrastructure_type": "Bridges",
        "location_name": "Test Location",
        "latitude": 91.5,
        "longitude": -120.0
    }, headers=headers)
    assert res_bad_lat.status_code == 422, f"Expected 422 for lat > 90, got {res_bad_lat.status_code}"
    print("[PASS] Rejected latitude > 90.0 with HTTP 422")

    # 3. Test Invalid Longitude (> 180)
    res_bad_lng = client.post("/api/assets", json={
        "code": "TEST-GPS-BAD-LNG",
        "name": "Invalid Longitude Asset",
        "infrastructure_type": "Bridges",
        "location_name": "Test Location",
        "latitude": 37.5,
        "longitude": 185.0
    }, headers=headers)
    assert res_bad_lng.status_code == 422, f"Expected 422 for lng > 180, got {res_bad_lng.status_code}"
    print("[PASS] Rejected longitude > 180.0 with HTTP 422")

    # 4. Test Valid Coordinates
    res_valid = client.post("/api/assets", json={
        "code": f"TEST-GPS-OK-{int(Path(__file__).stat().st_mtime)}",
        "name": "Valid Coordinate Asset",
        "infrastructure_type": "Bridges",
        "location_name": "San Francisco, CA",
        "latitude": 37.7749,
        "longitude": -122.4194
    }, headers=headers)
    assert res_valid.status_code == 201, f"Expected 201 for valid coords, got {res_valid.status_code}: {res_valid.text}"
    created_id = res_valid.json()["id"]
    print(f"[PASS] Accepted valid coordinates (37.7749, -122.4194): Created Asset ID={created_id}")

    # Clean up test asset as Admin
    del_res = client.delete(f"/api/assets/{created_id}", headers=headers)
    assert del_res.status_code == 204, f"Admin delete failed: {del_res.status_code}"
    print("[PASS] Cleaned up temporary test asset as Admin (HTTP 204)")

    print("\nALL GPS COORDINATE BOUNDS VALIDATION CHECKS PASSED (100% SUCCESS)")

if __name__ == "__main__":
    test_gps_coordinate_validation()
