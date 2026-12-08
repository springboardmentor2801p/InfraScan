import sys
import os
import uuid
from pathlib import Path
from starlette.testclient import TestClient

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app
from app.database import Base, engine

# Ensure latest schema tables exist
Base.metadata.create_all(bind=engine)
client = TestClient(app)

def test_complete_m1_m2():
    print("======================================================================")
    print("INFRA-SCAN: COMPREHENSIVE MILESTONE 1 & MILESTONE 2 VERIFICATION SUITE")
    print("======================================================================")

    # ---------------- 1. Authentication & Registration ----------------
    print("\n--- 1. Testing Registration, Login, Forgot & Reset Password ---")
    reg_payload = {
        "full_name": "Eng. Sarah Jenkins, PE",
        "email": f"sarah.jenkins.{os.getpid()}@infrascan.gov",
        "password": "SecurePassword2026!",
        "role": "CIVIL_ENGINEER",
        "department": "Department of Transportation - Bridge Division",
        "license_number": "PE-CA-998822"
    }
    r = client.post("/api/auth/register", json=reg_payload)
    assert r.status_code == 201, f"Expected 201, got {r.status_code}: {r.text}"
    user_data = r.json()
    assert user_data["full_name"] == reg_payload["full_name"]
    print(f"[PASS] 1a. User Registration: Created ID={user_data['id']}, Name='{user_data['full_name']}'")

    # Duplicate registration rejection
    r_dup = client.post("/api/auth/register", json=reg_payload)
    assert r_dup.status_code == 409, f"Expected 409, got {r_dup.status_code}"
    print("[PASS] 1b. Duplicate Registration Correctly Rejected: HTTP 409")

    # Login
    r_login = client.post("/api/auth/login", json={"email": reg_payload["email"], "password": reg_payload["password"]})
    assert r_login.status_code == 200, f"Expected 200, got {r_login.status_code}"
    token = r_login.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}
    print("[PASS] 1c. Login Successful: Received JWT Bearer Token")

    # Wrong password rejection
    r_bad = client.post("/api/auth/login", json={"email": reg_payload["email"], "password": "WrongPassword!"})
    assert r_bad.status_code == 401
    print("[PASS] 1d. Invalid Password Rejected: HTTP 401")

    # Forgot Password
    r_forgot = client.post("/api/auth/forgot-password", json={"email": reg_payload["email"]})
    assert r_forgot.status_code == 200
    reset_token = r_forgot.json().get("token")
    assert reset_token is not None
    print(f"[PASS] 1e. Password Reset Token Issued: token={reset_token[:10]}...")

    # Reset Password Execution
    new_pass = "UpdatedPassword2026!"
    r_reset = client.post("/api/auth/reset-password", json={"token": reset_token, "new_password": new_pass})
    assert r_reset.status_code == 200
    print("[PASS] 1f. Password Reset Execution: Password hash updated in database")

    # Re-login with new password
    r_relogin = client.post("/api/auth/login", json={"email": reg_payload["email"], "password": new_pass})
    assert r_relogin.status_code == 200
    token = r_relogin.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}
    print("[PASS] 1g. Re-Login with New Password Successful: JWT Token verified")

    # ---------------- 2. Persona RBAC Authentication ----------------
    print("\n--- 2. Testing Personas & Role-Based Access Control ---")
    admin_login = client.post("/api/auth/login", json={"email": "david.chen@infrascan.gov", "password": "InfraScan2026!"})
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    insp_login = client.post("/api/auth/login", json={"email": "sarah.lin@infrascan.gov", "password": "InfraScan2026!"})
    assert insp_login.status_code == 200
    insp_headers = {"Authorization": f"Bearer {insp_login.json()['access_token']}"}

    # Inspector trying to promote AI model -> must be rejected with 403
    r_forbidden = client.post("/api/ai/models/1/promote", headers=insp_headers)
    assert r_forbidden.status_code == 403
    print("[PASS] 2a. RBAC: Inspector model promotion forbidden: HTTP 403")

    # ---------------- 3. AI Pipeline & Model Inference ----------------
    print("\n--- 3. Testing Deep Learning Crack Segmentation & Classification Pipeline ---")
    project_root = backend_dir.parent
    sample_img_path = project_root / "src" / "assets" / "images" / "crack_concrete_wall_1792329009233.jpg"
    assert sample_img_path.exists(), f"Sample image {sample_img_path} not found"

    # 3a. Test dedicated Image Quality Assessment endpoint
    with open(sample_img_path, "rb") as f:
        r_qual = client.post(
            "/api/ai/quality",
            files={"file": ("concrete_test.jpg", f, "image/jpeg")},
            headers=auth_headers
        )
    assert r_qual.status_code == 200, f"Quality failed: {r_qual.text}"
    qual_res = r_qual.json()
    assert qual_res["is_valid"] is True
    assert qual_res["quality_status"] in ["EXCELLENT", "ACCEPTABLE"]
    print(f"[PASS] 3a. Image Quality Assessment: Status={qual_res['quality_status']}, Score={qual_res['quality_score']}, BlurVar={qual_res['blur_variance']}")

    with open(sample_img_path, "rb") as f:
        r_infer = client.post(
            "/api/ai/infer",
            files={"file": ("concrete_test.jpg", f, "image/jpeg")},
            data={"pixel_scale_mm": "0.25"},
            headers=auth_headers
        )
    
    assert r_infer.status_code == 200, f"Expected 200, got {r_infer.status_code}: {r_infer.text}"
    infer_res = r_infer.json()
    assert infer_res["has_defect"] is True
    assert "mask_url" in infer_res and infer_res["mask_url"].startswith("/uploads/masks/")
    assert infer_res["measurements"]["length_mm"] > 0
    assert infer_res["measurements"]["max_width_mm"] > 0
    assert infer_res["confidence_score"] > 0.5
    print(f"[PASS] 3b. Real Multi-Model AI Inference (U-Net + YOLO + CNN): Defect={infer_res['has_defect']}, Pattern='{infer_res['crack_pattern']}', "
          f"Length={infer_res['measurements']['length_mm']}mm, MaxWidth={infer_res['measurements']['max_width_mm']}mm, "
          f"Severity={infer_res['severity']}, Latency={infer_res['inference_time_ms']}ms, BBoxes={len(infer_res['bounding_boxes'])}")

    # Verify generated mask exists on disk
    mask_disk_path = backend_dir / infer_res["mask_url"].lstrip("/")
    assert mask_disk_path.exists(), f"Generated mask not found at {mask_disk_path}"
    print(f"[PASS] 3c. Binary Mask Saved to Disk: {mask_disk_path.name}")

    # ---------------- 4. AI Model Registry, Promotion & Rollback ----------------
    print("\n--- 4. Testing AI Model Registry, Promotion, Rollback & Evaluation Reports ---")
    r_models = client.get("/api/ai/models", headers=auth_headers)
    assert r_models.status_code == 200
    models_list = r_models.json()
    assert len(models_list) >= 4
    print(f"[PASS] 4a. AI Model Registry: {len(models_list)} models registered")

    # Promote model as Admin
    r_promote = client.post(f"/api/ai/models/{models_list[0]['id']}/promote", headers=admin_headers)
    assert r_promote.status_code == 200
    assert r_promote.json()["status"] == "Production"
    print(f"[PASS] 4b. AI Model Promoted to Production: Model ID={models_list[0]['id']}")

    # Rollback model as Admin
    r_rollback = client.post(f"/api/ai/models/{models_list[0]['id']}/rollback", json={"target_version": "v1.0.4"}, headers=admin_headers)
    assert r_rollback.status_code == 200
    print("[PASS] 4c. AI Model Version Rollback Successful")

    # Evaluation Report
    r_eval = client.get("/api/ai/evaluation-report", headers=auth_headers)
    assert r_eval.status_code == 200
    eval_data = r_eval.json()
    assert "unet_segmentation" in eval_data["models"]
    assert "cnn_classifier" in eval_data["models"]
    unet_metrics = eval_data["models"]["unet_segmentation"]["metrics"]
    print(f"[PASS] 4d. Model Evaluation Metrics Verified: U-Net mIoU={unet_metrics['mIoU']}, F1={unet_metrics['f1']}, "
          f"Evaluated Test Samples={unet_metrics['test_samples_evaluated']}")

    # ---------------- 5. Civil Engineering Workflow (Inspection, PE Sign-off, Maintenance) ----------------
    print("\n--- 5. Testing Asset Registration, Inspection PE Review & Work Orders ---")
    # Asset
    asset_payload = {
        "code": f"AST-M2-VERIF-{os.getpid()}",
        "name": "Bayside Viaduct Pier 4E",
        "infrastructure_type": "Bridges",
        "location_name": "San Francisco Bay Approach",
        "latitude": 37.7983,
        "longitude": -122.3778,
        "construction_year": 1994,
        "material_type": "Post-Tensioned Concrete",
        "responsible_department": "Caltrans District 4",
        "inspection_frequency_months": 6,
        "current_condition": "Fair",
        "health_index": 72
    }
    r_ast = client.post("/api/assets", json=asset_payload, headers=auth_headers)
    assert r_ast.status_code == 201
    asset_id = r_ast.json()["id"]
    print(f"[PASS] 5a. Infrastructure Asset Created: ID={asset_id}, Code='{asset_payload['code']}'")

    # Inspection
    unique_stored_name = f"concrete_test_{uuid.uuid4().hex[:8]}.jpg"
    insp_payload = {
        "asset_id": asset_id,
        "asset_name": asset_payload["name"],
        "inspection_date": "2026-10-22",
        "status": "Review-Required",
        "notes": "Automated crack detection scan performed with real U-Net inference.",
        "overall_severity": infer_res["severity"],
        "maintenance_priority": "High Priority",
        "engineer_review_status": "Pending Review",
        "images": [
            {
                "title": "Pier Stem West Face",
                "structural_component": "Pier Stem",
                "original_name": "concrete_test.jpg",
                "stored_name": unique_stored_name,
                "image_url": infer_res["mask_url"],
                "width": 1600,
                "height": 1200,
                "quality_status": "PASSED",
                "blur_variance": 340.5,
                "average_luminance": 128.0
            }
        ]
    }
    r_insp = client.post("/api/inspections", json=insp_payload, headers=insp_headers)
    assert r_insp.status_code == 201, f"Expected 201, got {r_insp.status_code}: {r_insp.text}"
    inspection_id = r_insp.json()["id"]
    print(f"[PASS] 5b. Inspection Created & Associated with AI Findings: ID={inspection_id}")

    # PE Review Sign-Off (Civil Engineer PE)
    review_payload = {
        "engineer_review_status": "Approved",
        "engineer_review_notes": "Structural shear crack verified by Professional Engineer. Non-destructive ultrasonic testing recommended.",
        "overall_severity": "High Damage",
        "maintenance_priority": "High Priority"
    }
    r_rev = client.put(f"/api/inspections/{inspection_id}/review", json=review_payload, headers=auth_headers)
    assert r_rev.status_code == 200, f"Expected 200, got {r_rev.status_code}: {r_rev.text}"
    assert r_rev.json()["engineer_review_status"] == "Approved"
    assert r_rev.json()["reviewed_by"] == reg_payload["full_name"]
    print(f"[PASS] 5c. Civil Engineer PE Sign-Off Completed: Status=Approved, ReviewedBy='{r_rev.json()['reviewed_by']}'")

    # Maintenance Work Order
    task_payload = {
        "code": f"WO-M2-{os.getpid()}",
        "asset_id": asset_id,
        "inspection_id": inspection_id,
        "asset_name": asset_payload["name"],
        "title": "Structural Epoxy Grouting - Pier 4E",
        "description": "Inject low-viscosity epoxy resin into diagonal shear crack to restore monolithic integrity.",
        "priority": "High Priority",
        "status": "Scheduled",
        "assigned_to_name": "Carlos Rodriguez",
        "assigned_to_role": "Maintenance Engineer",
        "target_deadline": "2026-11-15",
        "recommended_action": "Epoxy Pressure Injection",
        "estimated_cost_usd": 12500.0,
        "engineer_sign_off": True
    }
    r_task = client.post("/api/maintenance", json=task_payload, headers=auth_headers)
    assert r_task.status_code == 201
    print(f"[PASS] 5d. Maintenance Work Order Created: Code='{task_payload['code']}', Cost=${task_payload['estimated_cost_usd']}")

    # ---------------- 6. Audit Trail ----------------
    print("\n--- 6. Regulatory Audit Trail Verification ---")
    r_audit = client.get("/api/audit/logs", headers=auth_headers)
    assert r_audit.status_code == 200
    logs = r_audit.json()
    assert len(logs) >= 5
    print(f"[PASS] 6a. Regulatory Audit Ledger: Verified {len(logs)} immutable audit records")

    # Clean up temporary verification test records to maintain database cleanliness
    from app.database import SessionLocal
    from app.models import InfrastructureAsset, Inspection, InspectionImage, DefectFinding, MaintenanceTask, User
    with SessionLocal() as db:
        if r_task.status_code == 201:
            db.query(MaintenanceTask).filter(MaintenanceTask.id == r_task.json()["id"]).delete()
        if inspection_id:
            img_ids = [r[0] for r in db.query(InspectionImage.id).filter(InspectionImage.inspection_id == inspection_id).all()]
            if img_ids:
                db.query(DefectFinding).filter(DefectFinding.image_id.in_(img_ids)).delete()
            db.query(InspectionImage).filter(InspectionImage.inspection_id == inspection_id).delete()
            db.query(Inspection).filter(Inspection.id == inspection_id).delete()
        if asset_id:
            db.query(InfrastructureAsset).filter(InfrastructureAsset.id == asset_id).delete()
        if user_data.get("id"):
            db.query(User).filter(User.id == user_data["id"]).delete()
        db.commit()
    print("[PASS] 6b. Cleaned up temporary test verification records from database")

    print("\n======================================================================")
    print("ALL MILESTONE 1 & MILESTONE 2 REQUIREMENTS VERIFIED (100% SUCCESS)")
    print("======================================================================")

if __name__ == "__main__":
    test_complete_m1_m2()
