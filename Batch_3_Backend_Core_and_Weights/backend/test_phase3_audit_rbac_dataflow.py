"""
Phase 3 Verification Test Suite
Covers:
1. All 5 personas authenticate via JWT.
2. Backend RBAC enforcement (HTTP 403 rejections on unauthorized actions).
3. Discrete Asset CRUD persistence & verification.
4. Image upload test with two distinct images verifying distinct results and no cross-contamination.
5. End-to-end dataflow across inspections, reviews, maintenance tasks, and audit logs.
"""

import io
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.testclient import TestClient
from app.main import app

def create_synthetic_image(color=(128, 128, 128), line_color=(20, 20, 20), text="TEST"):
    img = Image.new("RGB", (320, 240), color=color)
    draw = ImageDraw.Draw(img)
    # Draw characteristic lines/patterns so the two images have different blur/entropy/variance
    draw.line([(20, 30), (300, 200)], fill=line_color, width=4)
    draw.rectangle([(50, 50), (100, 100)], fill=(200, 50, 50))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    return buf.getvalue()

def run_phase3_verification():
    client = TestClient(app)
    print("=" * 70)
    print("PHASE 3: AUDIT, RBAC ENFORCEMENT & DATA INTEGRITY VERIFICATION")
    print("=" * 70)

    # -------------------------------------------------------------
    # Test 1: Authenticate all 5 personas via real backend /auth/login
    # -------------------------------------------------------------
    personas = [
        ("marcus.vance@infrascan.gov", "CIVIL_ENGINEER", "Dr. Marcus Vance, PE, SE"),
        ("sarah.lin@infrascan.gov", "INSPECTOR", "Sarah Lin, CWI"),
        ("carlos.rodriguez@infrascan.gov", "MAINTENANCE_ENGINEER", "Carlos Rodriguez"),
        ("elena.rostova@infrascan.gov", "MANAGER", "Elena Rostova"),
        ("david.chen@infrascan.gov", "ADMIN", "David Chen")
    ]

    tokens = {}
    for email, role, name in personas:
        resp = client.post("/auth/login", json={"email": email, "password": "InfraScan2026!"})
        assert resp.status_code == 200, f"Login failed for {email}: {resp.text}"
        data = resp.json()
        assert data["user"]["role"] == role
        tokens[role] = data["access_token"]
        print(f"[PASS] 1. Auth: {name} authenticated as {role} (JWT received)")

    inspector_hdr = {"Authorization": f"Bearer {tokens['INSPECTOR']}"}
    maint_hdr = {"Authorization": f"Bearer {tokens['MAINTENANCE_ENGINEER']}"}
    civil_hdr = {"Authorization": f"Bearer {tokens['CIVIL_ENGINEER']}"}
    manager_hdr = {"Authorization": f"Bearer {tokens['MANAGER']}"}
    admin_hdr = {"Authorization": f"Bearer {tokens['ADMIN']}"}

    # -------------------------------------------------------------
    # Test 2: Backend RBAC Enforcement (403 Forbidden Rejections)
    # -------------------------------------------------------------
    print("\n--- Testing RBAC Enforcement (Rejection of Unauthorized Operations) ---")

    # 2a: Inspector trying to delete an asset -> 403
    r = client.delete("/assets/1", headers=inspector_hdr)
    assert r.status_code == 403, f"Expected 403 for Inspector deleting asset, got {r.status_code}"
    print(f"[PASS] 2a. Inspector deleting asset rejected: HTTP 403 ({r.json()['detail']})")

    # 2b: Inspector trying to review/sign off an inspection -> 403
    r = client.put("/inspections/1/review", headers=inspector_hdr, json={"status": "Approved", "notes": "Hacked"})
    assert r.status_code == 403, f"Expected 403 for Inspector reviewing inspection, got {r.status_code}"
    print(f"[PASS] 2b. Inspector reviewing inspection rejected: HTTP 403 ({r.json()['detail']})")

    # 2c: Maintenance Engineer trying to delete an asset -> 403
    r = client.delete("/assets/1", headers=maint_hdr)
    assert r.status_code == 403, f"Expected 403 for Maintenance Engineer deleting asset, got {r.status_code}"
    print(f"[PASS] 2c. Maintenance Engineer deleting asset rejected: HTTP 403 ({r.json()['detail']})")

    # 2d: Maintenance Engineer trying to review an inspection -> 403
    r = client.put("/inspections/1/review", headers=maint_hdr, json={"status": "Approved", "notes": "Hacked"})
    assert r.status_code == 403, f"Expected 403 for Maintenance Engineer reviewing inspection, got {r.status_code}"
    print(f"[PASS] 2d. Maintenance Engineer reviewing inspection rejected: HTTP 403 ({r.json()['detail']})")

    # 2e: Civil Engineer trying to delete an asset -> 403 (Only Manager/Admin can decommission)
    r = client.delete("/assets/1", headers=civil_hdr)
    assert r.status_code == 403, f"Expected 403 for Civil Engineer deleting asset, got {r.status_code}"
    print(f"[PASS] 2e. Civil Engineer deleting asset rejected: HTTP 403 ({r.json()['detail']})")

    # 2f: Civil Engineer trying to promote an AI model in registry -> 403 (Only Admin can promote)
    r = client.put("/models/1/status", headers=civil_hdr, json={"status": "Active"})
    assert r.status_code == 403, f"Expected 403 for Civil Engineer promoting model, got {r.status_code}"
    print(f"[PASS] 2f. Civil Engineer promoting model rejected: HTTP 403 ({r.json()['detail']})")

    # 2g: Inspector trying to delete maintenance task -> 403
    r = client.delete("/maintenance/1", headers=inspector_hdr)
    assert r.status_code == 403, f"Expected 403 for Inspector deleting maintenance task, got {r.status_code}"
    print(f"[PASS] 2g. Inspector deleting work order rejected: HTTP 403 ({r.json()['detail']})")

    # -------------------------------------------------------------
    # Test 3: Asset CRUD & Persistence Lifecycle
    # -------------------------------------------------------------
    print("\n--- Testing Asset CRUD Persistence Lifecycle ---")
    asset_code = "AST-LIFECYCLE-99"
    create_asset_payload = {
        "code": asset_code,
        "name": "Oakland Estuary Retaining Structure",
        "infrastructure_type": "Retaining Walls",
        "location_name": "Inner Harbor Sector B",
        "latitude": 37.795,
        "longitude": -122.278,
        "construction_year": 2018,
        "material_type": "Reinforced Concrete",
        "responsible_department": "Port Authority Civil Division",
        "inspection_frequency_months": 12,
        "last_inspected_date": "2026-01-10",
        "next_inspection_due": "2027-01-10",
        "current_condition": "Good",
        "health_index": 88,
        "criticality_tier": "Tier 2 - Major"
    }

    # Create via Civil Engineer
    r = client.post("/assets", headers=civil_hdr, json=create_asset_payload)
    assert r.status_code == 201, f"Asset creation failed: {r.text}"
    created_asset = r.json()
    asset_id = created_asset["id"]
    print(f"[PASS] 3a. Asset Created: ID={asset_id}, Code={created_asset['code']}, Name={created_asset['name']}")

    # Edit via Manager
    update_payload = {
        "name": "Oakland Estuary Retaining Structure - Pier Segment Rev C",
        "current_condition": "Fair",
        "health_index": 76
    }
    r = client.put(f"/assets/{asset_id}", headers=manager_hdr, json=update_payload)
    assert r.status_code == 200, f"Asset update failed: {r.text}"
    updated_asset = r.json()
    assert updated_asset["health_index"] == 76
    assert updated_asset["current_condition"] == "Fair"
    print(f"[PASS] 3b. Asset Updated: Health={updated_asset['health_index']}%, Condition={updated_asset['current_condition']}")

    # Verify Persistence via fresh GET request
    r = client.get(f"/assets/{asset_id}", headers=inspector_hdr)
    assert r.status_code == 200
    fresh_asset = r.json()
    assert fresh_asset["name"] == "Oakland Estuary Retaining Structure - Pier Segment Rev C"
    print(f"[PASS] 3c. Asset Persistence Verified: Fresh read matches updated state")

    # Delete (Decommission) via Admin
    r = client.delete(f"/assets/{asset_id}", headers=admin_hdr)
    assert r.status_code == 204
    print(f"[PASS] 3d. Asset Decommissioned (Deleted): HTTP 204")

    # Confirm Asset is gone
    r = client.get(f"/assets/{asset_id}", headers=civil_hdr)
    assert r.status_code == 404
    print(f"[PASS] 3e. Asset Deletion Confirmed: HTTP 404 on subsequent lookup")

    # -------------------------------------------------------------
    # Test 4: Image Uploads with Two Distinct Images
    # -------------------------------------------------------------
    print("\n--- Testing Distinct Image Uploads (No Cross-Contamination) ---")
    img1_bytes = create_synthetic_image(color=(100, 100, 100), line_color=(10, 10, 10))
    img2_bytes = create_synthetic_image(color=(220, 220, 220), line_color=(80, 80, 200))

    # Upload Image 1
    r1 = client.post(
        "/inspections/upload",
        headers=inspector_hdr,
        files={"file": ("concrete_wall_A.jpg", img1_bytes, "image/jpeg")},
        data={"asset_id": "1", "structural_component": "Pier Cap Section A"}
    )
    assert r1.status_code == 201, f"Image 1 upload failed: {r1.text}"
    res1 = r1.json()

    # Upload Image 2
    r2 = client.post(
        "/inspections/upload",
        headers=inspector_hdr,
        files={"file": ("concrete_wall_B.jpg", img2_bytes, "image/jpeg")},
        data={"asset_id": "1", "structural_component": "Abutment Joint Section B"}
    )
    assert r2.status_code == 201, f"Image 2 upload failed: {r2.text}"
    res2 = r2.json()

    print(f"[PASS] 4a. Image 1 Uploaded: URL={res1['image_url']}, Luminance={res1['average_luminance']}, BlurVar={res1['blur_variance']}")
    print(f"[PASS] 4b. Image 2 Uploaded: URL={res2['image_url']}, Luminance={res2['average_luminance']}, BlurVar={res2['blur_variance']}")

    # Verify URLs and characteristics are completely distinct
    assert res1["image_url"] != res2["image_url"], "Image URLs must be distinct!"
    assert res1["average_luminance"] != res2["average_luminance"], "Luminance must differ between different images!"
    print(f"[PASS] 4c. Verified Image Separation: Images receive unique URLs and distinct OpenCV quality telemetry")

    # -------------------------------------------------------------
    # Test 5: Inspection Creation and PE Engineering Review
    # -------------------------------------------------------------
    print("\n--- Testing Inspection Creation, PE Review & Maintenance Workflow ---")
    insp_payload = {
        "asset_id": 1,
        "inspection_date": "2026-10-19",
        "notes": "Post-seismic field scan following moderate tremor.",
        "weather_condition": "Dry / Daylight",
        "overall_severity": "Moderate Damage",
        "maintenance_priority": "Medium Priority",
        "images": [
            {
                "title": "Field Inspection Image 1",
                "structural_component": "Pier Cap Section A",
                "original_name": res1["original_name"],
                "stored_name": res1["stored_name"],
                "image_url": res1["image_url"],
                "width": res1.get("width", 320),
                "height": res1.get("height", 240),
                "quality_status": res1["quality_status"],
                "blur_variance": res1["blur_variance"],
                "average_luminance": res1["average_luminance"]
            }
        ]
    }

    # Create inspection as Inspector
    r = client.post("/inspections", headers=inspector_hdr, json=insp_payload)
    assert r.status_code == 201, f"Inspection creation failed: {r.text}"
    insp = r.json()
    insp_id = insp["id"]
    assert insp["engineer_review_status"] == "Pending Review"
    print(f"[PASS] 5a. Inspection Created by Inspector: ID={insp_id}, Initial Status={insp['engineer_review_status']}")

    # Review & Sign Off as Civil Engineer
    review_payload = {
        "engineer_review_status": "Approved",
        "engineer_review_notes": "Verified hairline surface craze. Non-structural; siloxane sealant approved."
    }
    r = client.put(f"/inspections/{insp_id}/review", headers=civil_hdr, json=review_payload)
    assert r.status_code == 200, f"Review failed: {r.text}"
    reviewed_insp = r.json()
    assert reviewed_insp["engineer_review_status"] == "Approved"
    assert reviewed_insp["reviewed_by"] == "Dr. Marcus Vance, PE, SE"
    print(f"[PASS] 5b. PE Review Completed by Civil Engineer: ReviewedBy='{reviewed_insp['reviewed_by']}', Status={reviewed_insp['engineer_review_status']}")

    # -------------------------------------------------------------
    # Test 6: Maintenance Work Order CRUD
    # -------------------------------------------------------------
    maint_payload = {
        "code": "WO-2026-9901",
        "asset_id": 1,
        "asset_name": "Golden Gate Approach Viaduct Pier 4",
        "inspection_id": insp_id,
        "title": "Siloxane Surface Hydrophobic Treatment",
        "description": "Pressure wash surface and apply 2 coats of breathable siloxane emulsion.",
        "priority": "Medium Priority",
        "status": "Scheduled",
        "assigned_to_name": "Carlos Rodriguez",
        "assigned_to_role": "Lead Maintenance Engineer",
        "target_deadline": "2026-11-15",
        "recommended_action": "Siloxane Application",
        "estimated_cost_usd": 6500.0,
        "engineer_sign_off": True
    }
    r = client.post("/maintenance", headers=civil_hdr, json=maint_payload)
    assert r.status_code == 201
    task = r.json()
    task_id = task["id"]
    print(f"[PASS] 6a. Work Order Created: ID={task_id}, Code={task['code']}, EstCost=${task['estimated_cost_usd']}")

    # Maintenance Engineer updates status to 'In Progress'
    r = client.put(f"/maintenance/{task_id}", headers=maint_hdr, json={"status": "In Progress"})
    assert r.status_code == 200
    updated_task = r.json()
    assert updated_task["status"] == "In Progress"
    print(f"[PASS] 6b. Work Order Status Updated by Maintenance Engineer: Status={updated_task['status']}")

    # Manager deletes obsolete work order
    r = client.delete(f"/maintenance/{task_id}", headers=manager_hdr)
    assert r.status_code == 204
    print(f"[PASS] 6c. Work Order Deleted by Manager: HTTP 204")

    # -------------------------------------------------------------
    # Test 7: Audit Logs and Notifications
    # -------------------------------------------------------------
    r = client.get("/audit/logs", headers=admin_hdr)
    assert r.status_code == 200
    logs = r.json()
    assert len(logs) >= 1
    print(f"[PASS] 7a. Audit Logs Active: {len(logs)} regulatory entries verified")

    r = client.get("/notifications", headers=civil_hdr)
    assert r.status_code == 200
    notifs = r.json()
    print(f"[PASS] 7b. Notifications Active: {len(notifs)} notifications verified")

    print("\n" + "=" * 70)
    print("ALL PHASE 3 VERIFICATION TESTS PASSED SUCCESSFULLY (100% SUCCESS)")
    print("=" * 70)

if __name__ == "__main__":
    run_phase3_verification()
