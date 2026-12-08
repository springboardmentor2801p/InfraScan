import io
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models import InfrastructureAsset, Inspection, InspectionImage, DefectFinding, MaintenanceTask, AuditLog, NotificationItem

def create_synthetic_jpeg():
    img = Image.new("RGB", (320, 240), color=(128, 128, 128))
    # Draw a dark line to simulate edge/crack
    for x in range(50, 270):
        img.putpixel((x, 120), (20, 20, 20))
        img.putpixel((x, 121), (30, 30, 30))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    return buf.getvalue()

def run_integration_tests():
    client = TestClient(app)
    print("=" * 60)
    print("INFRASCAN END-TO-END INTEGRATION TEST SUITE")
    print("=" * 60)

    # 1. Multi-Persona Authentication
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
        print(f"[PASS] Persona Auth: {name} [{role}] verified with JWT")

    marcus_headers = {"Authorization": f"Bearer {tokens['CIVIL_ENGINEER']}"}
    admin_headers = {"Authorization": f"Bearer {tokens['ADMIN']}"}

    # 2. Asset CRUD & Persistence
    new_asset_code = "TEST-BRG-88"
    asset_payload = {
        "code": new_asset_code,
        "name": "Integration Test Viaduct Span 12",
        "infrastructure_type": "Bridges",
        "location_name": "Bay Corridor Sector 4",
        "latitude": 37.7891,
        "longitude": -122.4014,
        "construction_year": 2012,
        "material_type": "Reinforced Concrete",
        "responsible_department": "Structural Engineering Bureau",
        "inspection_frequency_months": 6,
        "current_condition": "Fair",
        "health_index": 78,
        "image_url": "/assets/bridge.jpg",
        "description": "Integration test span monitored for shear cracking.",
        "criticality_tier": "Tier 1 - High Impact"
    }

    # Delete if left from earlier run
    with SessionLocal() as db:
        old = db.query(InfrastructureAsset).filter(InfrastructureAsset.code == new_asset_code).first()
        if old:
            db.delete(old)
            db.commit()

    create_resp = client.post("/assets", json=asset_payload, headers=marcus_headers)
    assert create_resp.status_code == 201, f"Asset creation failed: {create_resp.text}"
    created_asset = create_resp.json()
    asset_id = created_asset["id"]
    print(f"[PASS] Asset Creation: Created #{asset_id} ({created_asset['code']} - {created_asset['name']})")

    # Update Asset
    update_resp = client.put(f"/assets/{asset_id}", json={"current_condition": "Poor", "health_index": 52}, headers=marcus_headers)
    assert update_resp.status_code == 200
    assert update_resp.json()["current_condition"] == "Poor"
    assert update_resp.json()["health_index"] == 52
    print(f"[PASS] Asset Update: Condition updated to Poor, healthIndex=52")

    # 3. Multipart Image Upload via OpenCV
    jpeg_bytes = create_synthetic_jpeg()
    files = {"file": ("test_crack_sample.jpg", jpeg_bytes, "image/jpeg")}
    upload_data = {"asset_id": str(asset_id), "structural_component": "Pier Cap #3 South Face"}

    upload_resp = client.post("/inspections/upload", files=files, data=upload_data, headers=marcus_headers)
    assert upload_resp.status_code == 201, f"Upload failed: {upload_resp.text}"
    img_meta = upload_resp.json()
    assert "image_url" in img_meta and img_meta["image_url"].startswith("/uploads/")
    assert "blur_variance" in img_meta
    assert "average_luminance" in img_meta
    print(f"[PASS] OpenCV Image Upload: Stored at {img_meta['image_url']}, BlurVariance={img_meta['blur_variance']}, Status={img_meta['quality_status']}")

    # 4. Inspection Creation & Persistence
    inspection_payload = {
        "asset_id": asset_id,
        "inspection_date": "2026-10-18",
        "status": "Under Review",
        "notes": "Automated integration test inspection - detected diagonal shear fissure.",
        "weather_condition": "Overcast, 18°C",
        "overall_severity": "Severe",
        "maintenance_priority": "High",
        "engineer_review_status": "Pending",
        "engineer_review_notes": "Pending PE sign-off.",
        "is_demo_seed": False,
        "images": [
            {
                "title": "Shear Crack Near Pier Bearing",
                "structural_component": "Pier Cap #3 South Face",
                "original_name": img_meta["original_name"],
                "stored_name": img_meta["stored_name"],
                "processed_name": img_meta["processed_name"],
                "image_url": img_meta["image_url"],
                "processed_url": img_meta["processed_url"],
                "width": img_meta["width"],
                "height": img_meta["height"],
                "blur_variance": img_meta["blur_variance"],
                "is_blurry": img_meta["is_blurry"],
                "average_luminance": img_meta["average_luminance"],
                "is_low_light": img_meta["is_low_light"],
                "quality_status": img_meta["quality_status"],
                "quality_summary": img_meta["quality_summary"],
                "findings": [
                    {
                        "label": "Diagonal Shear Crack",
                        "bbox_x": 100,
                        "bbox_y": 80,
                        "bbox_width": 140,
                        "bbox_height": 60,
                        "confidence": 0.94,
                        "crack_type": "Diagonal Shear",
                        "surface_damage_type": "Structural Fissure"
                    }
                ],
                "measurements": [
                    {
                        "crack_length_px": 280,
                        "crack_length_mm": 240.8,
                        "average_width_px": 5.2,
                        "average_width_mm": 4.47,
                        "max_width_px": 9.1,
                        "max_width_mm": 7.82,
                        "crack_area_px": 1456,
                        "crack_density_pct": 0.12,
                        "orientation_deg": 42.5,
                        "branching_count": 1,
                        "is_calibrated": True,
                        "calibration_scale_mm_per_px": 0.86,
                        "uncertainty_estimate_pct": 3.8
                    }
                ]
            }
        ]
    }

    insp_resp = client.post("/inspections", json=inspection_payload, headers=marcus_headers)
    assert insp_resp.status_code == 201, f"Inspection creation failed: {insp_resp.text}"
    insp_data = insp_resp.json()
    insp_id = insp_data["id"]
    assert len(insp_data["images"]) == 1
    assert len(insp_data["images"][0]["findings"]) == 1
    print(f"[PASS] Inspection Creation: Record #{insp_id} created with 1 image, 1 finding, and 1 measurement set.")

    # 5. Civil Engineer Review & Sign-Off
    review_payload = {
        "engineer_review_status": "Approved",
        "engineer_review_notes": "Reviewed and signed off. Structural shear verified; immediate epoxy injection scheduled.",
        "overall_severity": "Critical",
        "maintenance_priority": "Critical"
    }
    review_resp = client.put(f"/inspections/{insp_id}/review", json=review_payload, headers=marcus_headers)
    assert review_resp.status_code == 200, f"Review failed: {review_resp.text}"
    rev_data = review_resp.json()
    assert rev_data["engineer_review_status"] == "Approved"
    assert rev_data["status"] == "Completed"
    assert rev_data["reviewed_by"] == "Dr. Marcus Vance, PE, SE"
    print(f"[PASS] Engineering Review: Approved by {rev_data['reviewed_by']}, status changed to Completed.")

    # 6. Maintenance Work Order
    task_payload = {
        "code": f"WO-TEST-{insp_id}",
        "asset_id": asset_id,
        "inspection_id": insp_id,
        "asset_name": created_asset["name"],
        "title": "Emergency Epoxy Injection on Pier Cap 3",
        "description": "Pressure-inject high-modulus epoxy into shear crack. Install strain sensor.",
        "priority": "Critical",
        "status": "Assigned",
        "assigned_to_name": "Sarah Jenkins",
        "assigned_to_role": "MAINTENANCE_SUPERVISOR",
        "target_deadline": "2026-10-25",
        "recommended_action": "Epoxy Pressure Injection & Seal",
        "estimated_cost_usd": 18500.0,
        "engineer_sign_off": True
    }
    task_resp = client.post("/maintenance", json=task_payload, headers=marcus_headers)
    assert task_resp.status_code == 201, f"Maintenance creation failed: {task_resp.text}"
    task_data = task_resp.json()
    task_id = task_data["id"]
    print(f"[PASS] Maintenance Work Order: Created WO #{task_id} ({task_data['code']}) for ${task_data['estimated_cost_usd']}.")

    # Update Maintenance Task
    task_upd_resp = client.put(f"/maintenance/{task_id}", json={"status": "In Progress"}, headers=marcus_headers)
    assert task_upd_resp.status_code == 200
    assert task_upd_resp.json()["status"] == "In Progress"
    print(f"[PASS] Maintenance Update: Status transitioned to 'In Progress'.")

    # 7. Audit Log Telemetry & System Health
    audit_payload = {
        "user_id": "usr-1",
        "user_name": "Dr. Marcus Vance, PE, SE",
        "user_role": "CIVIL_ENGINEER",
        "action": "ENGINEER_SIGN_OFF",
        "entity_type": "INSPECTION",
        "entity_id": f"insp-{insp_id}",
        "details": f"Signed off critical inspection record for asset #{asset_id}."
    }
    audit_resp = client.post("/audit/logs", json=audit_payload, headers=marcus_headers)
    assert audit_resp.status_code == 201, f"Audit log failed: {audit_resp.text}"
    print(f"[PASS] Regulatory Audit Trail: Event recorded successfully.")

    health_resp = client.get("/audit/system-health")
    assert health_resp.status_code == 200
    health_data = health_resp.json()
    assert health_data["status"] == "healthy"
    print(f"[PASS] Live Health Telemetry: DB Latency = {health_data['database_latency_ms']}ms, SQLite connection healthy.")

    # 8. Notifications
    with SessionLocal() as db:
        test_notif = NotificationItem(
            timestamp="Just now",
            title="System Integration Verification",
            message="Automated end-to-end integration test notification event.",
            type="info",
            read=False,
            link_tab="audit"
        )
        db.add(test_notif)
        db.commit()
        db.refresh(test_notif)
        test_notif_id = test_notif.id

    notifs_resp = client.get("/notifications", headers=marcus_headers)
    assert notifs_resp.status_code == 200
    notifs = notifs_resp.json()
    assert len(notifs) > 0
    read_resp = client.put(f"/notifications/{test_notif_id}/read", headers=marcus_headers)
    assert read_resp.status_code == 200
    print(f"[PASS] Notifications: Marked notif #{test_notif_id} as read.")

    # Clean up integration test notification so DB remains clean
    with SessionLocal() as db:
        db.query(NotificationItem).filter(NotificationItem.id == test_notif_id).delete()
        db.commit()

    # 9. AI Model Registry Status Update
    models_resp = client.get("/models")
    assert models_resp.status_code == 200
    models_list = models_resp.json()
    assert len(models_list) >= 2
    first_model = models_list[0]

    model_upd_resp = client.put(f"/models/{first_model['id']}/status", json={"status": "Active"}, headers=admin_headers)
    assert model_upd_resp.status_code == 200
    assert model_upd_resp.json()["status"] == "Active"
    print(f"[PASS] Model Registry: Promoted {first_model['name']} to Active status (Admin auth verified).")

    # 10. Database Direct Persistence Verification
    with SessionLocal() as db:
        persisted_asset = db.get(InfrastructureAsset, asset_id)
        assert persisted_asset is not None
        assert persisted_asset.code == new_asset_code
        assert persisted_asset.current_condition == "Poor"

        persisted_insp = db.get(Inspection, insp_id)
        assert persisted_insp is not None
        assert persisted_insp.overall_severity == "Critical"
        assert persisted_insp.status == "Completed"
        assert len(persisted_insp.images) == 1

        persisted_task = db.get(MaintenanceTask, task_id)
        assert persisted_task is not None
        assert persisted_task.status == "In Progress"

    print(f"[PASS] Direct SQLite Persistence: Verified all records persist in infra_scan.db.")

    # Clean up integration test records so DB remains pristine
    with SessionLocal() as db:
        if task_id:
            db.query(MaintenanceTask).filter(MaintenanceTask.id == task_id).delete()
        if insp_id:
            img_ids = [r[0] for r in db.query(InspectionImage.id).filter(InspectionImage.inspection_id == insp_id).all()]
            if img_ids:
                db.query(DefectFinding).filter(DefectFinding.image_id.in_(img_ids)).delete()
            db.query(InspectionImage).filter(InspectionImage.inspection_id == insp_id).delete()
            db.query(Inspection).filter(Inspection.id == insp_id).delete()
        if asset_id:
            db.query(InfrastructureAsset).filter(InfrastructureAsset.id == asset_id).delete()
        db.commit()
    print(f"[PASS] Cleaned up temporary integration test records from database.")

    print("\n" + "=" * 60)
    print("ALL INTEGRATION AND PERSISTENCE TESTS PASSED SUCCESSFULLY (100%)")
    print("=" * 60)

if __name__ == "__main__":
    run_integration_tests()
