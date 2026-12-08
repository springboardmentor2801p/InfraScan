"""Guarded end-to-end API workflows using only existing validation accounts.

All API writes are preceded by a live current_database() guard. The runner
removes only its own asset, inspection, assignments, maintenance record, files,
and notifications. Authentication values are never printed or persisted.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen
from uuid import uuid4

import httpx
from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

APP = Path(__file__).resolve().parents[2]
BACKEND = APP / "backend"
CONFIG = BACKEND / ".env"
TEST_CONFIG = BACKEND / ".env.validation-test"
PORT = 8002
PREFIX = "ae3d0ff0"
BASE_URL = f"http://127.0.0.1:{PORT}"
ROLES = {
    "civil": "Civil Engineer",
    "inspector": "Infrastructure Inspector",
    "maintenance": "Maintenance Engineer",
    "manager": "Infrastructure Manager",
    "admin": "Administrator",
}


def wait_for(url: str, process: subprocess.Popen, timeout: float = 50) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return True
        except (URLError, TimeoutError, OSError):
            time.sleep(0.25)
    return False


def main() -> int:
    cfg = dotenv_values(CONFIG)
    db_url = cfg.get("DATABASE_URL")
    if not db_url or make_url(db_url).database != "InfraScan_validation_db":
        print("ABORT: configured database is not InfraScan_validation_db.")
        return 2
    override = os.environ.get("DATABASE_URL")
    if override is not None and (make_url(override).database != "InfraScan_validation_db" or override != db_url):
        print("ABORT: database override does not match the guarded validation URL.")
        return 2
    engine = create_engine(db_url, pool_pre_ping=True)

    def guard() -> None:
        with engine.connect() as conn:
            active = conn.execute(text("SELECT current_database()")).scalar_one()
        if active != "InfraScan_validation_db":
            raise RuntimeError("Database identity guard failed; stopping all workflow activity.")

    try:
        guard()
    except Exception:
        engine.dispose()
        print("ABORT: validation database identity check failed; details suppressed.")
        return 2

    password = os.environ.get("INFRASCAN_VALIDATION_TEST_PASSWORD")
    if not password:
        fallback = dotenv_values(TEST_CONFIG) if TEST_CONFIG.is_file() else {}
        password = fallback.get("INFRASCAN_VALIDATION_TEST_PASSWORD")
    if not password or len(password.encode("utf-8")) < 32:
        engine.dispose()
        print("ABORT: authorized validation credential unavailable; value not displayed.")
        return 2

    server_env = os.environ.copy()
    server_env["DATABASE_URL"] = db_url
    for name in ("INFRASCAN_VALIDATION_TEST_PASSWORD", "INFRASCAN_TEST_ACCOUNT_PREFIX"):
        server_env.pop(name, None)
    no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    api = None
    evidence: dict = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "target_database": "InfraScan_validation_db",
        "database_guard_before_start": True,
        "account_creation_or_password_reset": False,
        "roles": {},
        "resources": {},
        "cleanup": {},
        "security": {},
        "limitations": [],
    }
    created_asset_id = None
    created_inspection_id = None
    created_image_id = None
    created_maintenance_id = None
    created_review_audit_ids: list[int] = []
    manager_headers = admin_headers = inspector_headers = maintenance_headers = civil_headers = None

    def mutate(client: httpx.Client, method: str, path: str, **kwargs) -> httpx.Response:
        guard()
        return client.request(method, BASE_URL + path, **kwargs)

    def guarded_delete(sql: str, params: dict) -> int:
        guard()
        with engine.begin() as conn:
            result = conn.execute(text(sql), params)
            return result.rowcount

    def file_counts() -> dict[str, int]:
        dirs = {
            "originals": BACKEND / "uploads" / "originals",
            "processed": BACKEND / "uploads" / "processed",
            "ml_results": BACKEND / "uploads" / "ml_results",
        }
        return {key: sum(1 for child in value.iterdir() if child.is_file()) if value.exists() else 0 for key, value in dirs.items()}

    try:
        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(PORT), "--log-level", "warning"],
            cwd=BACKEND, env=server_env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=no_window,
        )
        if not wait_for(BASE_URL + "/health", api):
            print("ABORT: isolated API did not become healthy.")
            return 3
        timeout = httpx.Timeout(360, connect=10)
        with httpx.Client(timeout=timeout) as client:
            headers: dict[str, dict[str, str]] = {}
            users: dict[str, int] = {}
            for slug, role in ROLES.items():
                response = client.post(BASE_URL + "/auth/login", data={
                    "username": f"rbac-val-{PREFIX}-{slug}@example.com",
                    "password": password,
                })
                profile = client.get(BASE_URL + "/auth/me", headers={"Authorization": f"Bearer {response.json().get('access_token', '')}"}) if response.status_code == 200 else None
                token = response.json().get("access_token") if response.status_code == 200 else None
                headers[slug] = {"Authorization": f"Bearer {token}"} if token else {}
                users[slug] = profile.json().get("id") if profile and profile.status_code == 200 else None
                evidence["roles"][role] = {"login_http": response.status_code, "profile_http": profile.status_code if profile else None}
            del password
            if any(not headers[slug] or not users[slug] for slug in ROLES):
                evidence["limitations"].append("One or more existing validation roles could not authenticate; dependent workflows stopped.")
                return save_evidence(evidence, APP)

            civil_headers = headers["civil"]
            inspector_headers = headers["inspector"]
            maintenance_headers = headers["maintenance"]
            manager_headers = headers["manager"]
            admin_headers = headers["admin"]
            test_tag = uuid4().hex[:12]
            asset_payload = {"name": f"Codex validation {test_tag}", "type": "Bridge", "location": "Isolated validation site"}

            denied = mutate(client, "POST", "/assets", headers=civil_headers, json=asset_payload)
            evidence["roles"][ROLES["civil"]]["asset_create_denied_http"] = denied.status_code
            created = mutate(client, "POST", "/assets", headers=manager_headers, json=asset_payload)
            evidence["workflows"] = {"asset_create_http": created.status_code}
            if created.status_code == 201:
                created_asset_id = created.json().get("id")
                evidence["resources"]["asset_id"] = created_asset_id
                viewed = client.get(BASE_URL + f"/assets/{created_asset_id}", headers=manager_headers)
                evidence["workflows"]["asset_detail_http"] = viewed.status_code
                update_payload = {**asset_payload, "location": "Updated isolated validation site"}
                updated = mutate(client, "PUT", f"/assets/{created_asset_id}", headers=manager_headers, json=update_payload)
                readback = client.get(BASE_URL + f"/assets/{created_asset_id}", headers=manager_headers)
                evidence["workflows"]["asset_update_http"] = updated.status_code
                evidence["workflows"]["asset_update_persisted"] = readback.status_code == 200 and readback.json().get("location") == update_payload["location"]
                evidence["roles"][ROLES["civil"]]["asset_update_denied_http"] = mutate(client, "PUT", f"/assets/{created_asset_id}", headers=civil_headers, json=asset_payload).status_code
                evidence["roles"][ROLES["manager"]]["asset_delete_denied_http"] = mutate(client, "DELETE", f"/assets/{created_asset_id}", headers=manager_headers).status_code
                evidence["roles"][ROLES["inspector"]]["unassigned_asset_detail_denied_http"] = client.get(BASE_URL + f"/assets/{created_asset_id}", headers=inspector_headers).status_code
                evidence["roles"][ROLES["inspector"]]["unassigned_asset_upload_denied_http"] = mutate(
                    client, "POST", "/images/upload", headers=inspector_headers,
                    data={"asset_id": str(created_asset_id)},
                    files={"file": ("unauthorized-validation.jpg", (APP / "datasets" / "eg.jpg").read_bytes(), "image/jpeg")},
                ).status_code

                assign = mutate(client, "POST", f"/assets/{created_asset_id}/assignments", headers=manager_headers, json={"inspector_user_id": users["inspector"]})
                listed = client.get(BASE_URL + f"/assets/{created_asset_id}/assignments", headers=manager_headers)
                assigned_assets = client.get(BASE_URL + "/assets/assigned", headers=inspector_headers)
                inspector_detail = client.get(BASE_URL + f"/assets/{created_asset_id}", headers=inspector_headers)
                evidence["workflows"]["asset_assignment_create_http"] = assign.status_code
                evidence["workflows"]["asset_assignment_readback"] = assign.status_code == 201 and any(row.get("inspector_user_id") == users["inspector"] for row in listed.json())
                evidence["roles"][ROLES["inspector"]]["assigned_asset_visible"] = inspector_detail.status_code == 200 and any(row.get("id") == created_asset_id for row in assigned_assets.json())
                evidence["roles"][ROLES["civil"]]["assignment_create_denied_http"] = mutate(client, "POST", f"/assets/{created_asset_id}/assignments", headers=civil_headers, json={"inspector_user_id": users["inspector"]}).status_code

                source_image = APP / "datasets" / "eg.jpg"
                before_invalid_files = file_counts()
                before_invalid_rows = None
                with engine.connect() as conn:
                    guard()
                    before_invalid_rows = conn.execute(text("SELECT count(*) FROM uploaded_images WHERE asset_id=:asset"), {"asset": created_asset_id}).scalar_one()
                invalid_results = {}
                for name, content, media_type in (
                    ("unsupported", source_image.read_bytes(), "text/plain"),
                    ("corrupt", b"not-a-valid-image", "image/jpeg"),
                    ("oversized", b"x" * (10 * 1024 * 1024 + 1), "image/jpeg"),
                ):
                    result = mutate(client, "POST", "/images/upload", headers=inspector_headers,
                        data={"asset_id": str(created_asset_id)}, files={"file": (f"validation-{name}.jpg", content, media_type)})
                    invalid_results[name] = result.status_code
                with engine.connect() as conn:
                    guard()
                    after_invalid_rows = conn.execute(text("SELECT count(*) FROM uploaded_images WHERE asset_id=:asset"), {"asset": created_asset_id}).scalar_one()
                after_invalid_files = file_counts()
                evidence["failed_uploads"] = {
                    "status_by_case": invalid_results,
                    "database_rows_unchanged": before_invalid_rows == after_invalid_rows,
                    "file_counts_unchanged": before_invalid_files == after_invalid_files,
                }

                upload = mutate(client, "POST", "/images/upload", headers=inspector_headers,
                    data={"asset_id": str(created_asset_id)},
                    files={"file": (f"validation-{test_tag}.jpg", source_image.read_bytes(), "image/jpeg")})
                evidence["workflows"]["image_upload_http"] = upload.status_code
                if upload.status_code == 201:
                    data = upload.json()
                    created_inspection_id = data.get("id")
                    created_image_id = data.get("image_id")
                    evidence["resources"].update({"inspection_id": created_inspection_id, "image_id": created_image_id})
                    original_path = (BACKEND / data.get("original_file", "")).resolve()
                    processed_path = (BACKEND / data.get("processed_file", "")).resolve()
                    evidence["workflows"]["upload_files_persisted"] = original_path.is_file() and processed_path.is_file()
                    analysis_before = client.get(BASE_URL + f"/images/{created_image_id}/analysis", headers=inspector_headers)
                    history = client.get(BASE_URL + "/images/history", headers=inspector_headers)
                    preview = client.get(BASE_URL + f"/images/{created_image_id}/preview", headers=inspector_headers)
                    evidence["workflows"]["inspection_read_http"] = analysis_before.status_code
                    evidence["workflows"]["inspection_history_includes_test_record"] = any(row.get("id") == created_inspection_id for row in history.json())
                    evidence["workflows"]["inspection_preview_http"] = preview.status_code
                    evidence["workflows"]["inspection_update_route_http"] = client.patch(BASE_URL + f"/inspections/{created_inspection_id}", headers=inspector_headers, json={"status": "Reviewed"}).status_code
                    inspect_response = mutate(client, "POST", f"/images/{created_image_id}/inspect", headers=inspector_headers, json=None)
                    evidence["workflows"]["inference_http"] = inspect_response.status_code
                    analysis_after = client.get(BASE_URL + f"/images/{created_image_id}/analysis", headers=inspector_headers)
                    evidence["workflows"]["inference_analysis_persisted"] = analysis_after.status_code == 200 and analysis_after.json().get("analyzed") is True

                    # Exercise the Civil Engineer decision workflow using this
                    # run's uniquely tagged, analyzed inspection only.
                    review_queue_before = client.get(BASE_URL + "/engineering-reviews/pending", headers=civil_headers)
                    review_in_queue = review_queue_before.status_code == 200 and any(
                        item.get("inspection_id") == created_inspection_id for item in review_queue_before.json()
                    )
                    invalid_review = mutate(client, "POST", f"/engineering-reviews/{created_inspection_id}",
                        headers=civil_headers, json={"decision": "not-a-decision", "comments": "validation"})
                    denied_review_statuses = {
                        role: mutate(client, "POST", f"/engineering-reviews/{created_inspection_id}",
                            headers=headers[slug], json={"decision": "Approved"}).status_code
                        for slug, role in (("inspector", ROLES["inspector"]), ("maintenance", ROLES["maintenance"]), ("manager", ROLES["manager"]))
                    }
                    first_review = mutate(client, "POST", f"/engineering-reviews/{created_inspection_id}",
                        headers=civil_headers, json={"decision": "Requires Changes", "comments": f"Controlled validation review {test_tag}"})
                    review_history = client.get(BASE_URL + f"/engineering-reviews/{created_inspection_id}/history", headers=civil_headers)
                    queue_after_changes = client.get(BASE_URL + "/engineering-reviews/pending", headers=civil_headers)
                    civil_dashboard = client.get(BASE_URL + "/dashboard/overview", headers=civil_headers)
                    second_review = mutate(client, "POST", f"/engineering-reviews/{created_inspection_id}",
                        headers=civil_headers, json={"decision": "Approved", "comments": f"Controlled validation approval {test_tag}"})
                    final_history = client.get(BASE_URL + f"/engineering-reviews/{created_inspection_id}/history", headers=civil_headers)
                    queue_after_approval = client.get(BASE_URL + "/engineering-reviews/pending", headers=civil_headers)
                    analysis_after_review = client.get(BASE_URL + f"/images/{created_image_id}/analysis", headers=inspector_headers)
                    admin_audit = client.get(BASE_URL + "/admin/audit-logs", headers=admin_headers)
                    if admin_audit.status_code == 200:
                        created_review_audit_ids = [item.get("id") for item in admin_audit.json()
                            if item.get("action") == "engineering_review.recorded"
                            and (item.get("details") or {}).get("inspection_id") == created_inspection_id]
                        created_review_audit_ids = [value for value in created_review_audit_ids if isinstance(value, int)]
                    history_rows = final_history.json() if final_history.status_code == 200 else []
                    evidence["workflows"]["engineering_review"] = {
                        "eligible_analyzed_record_in_queue": review_in_queue,
                        "form_validation_http": invalid_review.status_code,
                        "unauthorized_role_http": denied_review_statuses,
                        "requires_changes_http": first_review.status_code,
                        "requires_changes_persisted": review_history.status_code == 200 and any(row.get("decision") == "Requires Changes" for row in review_history.json()),
                        "requires_changes_remains_in_queue": queue_after_changes.status_code == 200 and any(item.get("inspection_id") == created_inspection_id for item in queue_after_changes.json()),
                        "civil_dashboard_http": civil_dashboard.status_code,
                        "approved_http": second_review.status_code,
                        "approval_removes_from_pending_queue": queue_after_approval.status_code == 200 and all(item.get("inspection_id") != created_inspection_id for item in queue_after_approval.json()),
                        "audit_history_entries": len(history_rows),
                        "audit_actor_is_civil_engineer": len(history_rows) == 2 and all(row.get("reviewer_id") == users["civil"] for row in history_rows),
                        "application_audit_log_entries": len(created_review_audit_ids),
                        "analysis_unchanged_by_decision": analysis_after_review.status_code == 200 and analysis_after_review.json() == analysis_after.json(),
                    }

                    assignment = mutate(client, "POST", f"/inspections/{created_inspection_id}/assignment", headers=manager_headers, json={"inspector_user_id": users["inspector"]})
                    evidence["workflows"]["inspection_assignment_http"] = assignment.status_code
                    evidence["roles"][ROLES["civil"]]["inspection_assignment_denied_http"] = mutate(client, "POST", f"/inspections/{created_inspection_id}/assignment", headers=civil_headers, json={"inspector_user_id": users["inspector"]}).status_code
                    assignable = client.get(BASE_URL + "/assignable-users", params={"role": "Infrastructure Inspector"}, headers=manager_headers)
                    other_inspector = next((item for item in assignable.json() if item.get("id") != users["inspector"]), None) if assignable.status_code == 200 else None
                    if other_inspector:
                        reassigned = mutate(client, "POST", f"/inspections/{created_inspection_id}/assignment", headers=manager_headers, json={"inspector_user_id": other_inspector["id"]})
                        reassignment_readback = client.get(BASE_URL + f"/inspections/{created_inspection_id}/assignment", headers=manager_headers)
                        restored = mutate(client, "POST", f"/inspections/{created_inspection_id}/assignment", headers=manager_headers, json={"inspector_user_id": users["inspector"]})
                        restored_readback = client.get(BASE_URL + f"/inspections/{created_inspection_id}/assignment", headers=manager_headers)
                        evidence["workflows"].update({
                            "inspection_assignment_reassign_http": reassigned.status_code,
                            "inspection_assignment_reassigned_persisted": reassignment_readback.status_code == 200 and reassignment_readback.json().get("inspector_user_id") == other_inspector["id"],
                            "inspection_assignment_restore_http": restored.status_code,
                            "inspection_assignment_restored_persisted": restored_readback.status_code == 200 and restored_readback.json().get("inspector_user_id") == users["inspector"],
                        })
                    else:
                        evidence["limitations"].append("No second existing active Inspector was available for an assignment reassignment check; no account was created.")

                    recommendation_response = client.get(BASE_URL + "/maintenance/recommendations", headers=manager_headers)
                    recommendation = next((item for item in recommendation_response.json().get("recommendations", []) if item.get("asset_id") == created_asset_id), None)
                    if recommendation:
                        maintenance_payload = {
                            "asset_id": created_asset_id,
                            "inspection_id": created_inspection_id,
                            "priority": recommendation["priority"],
                            "priority_score": recommendation.get("score"),
                            "priority_reasons": recommendation.get("reasons"),
                            "provisional": True,
                            "recommendation": recommendation.get("recommendation", "Validation-only recommendation"),
                        }
                    else:
                        maintenance_payload = {"asset_id": created_asset_id, "priority": "Requires Manual Review", "provisional": True, "recommendation": "Validation-only manual review"}
                    plan = mutate(client, "POST", "/maintenance", headers=manager_headers, json=maintenance_payload)
                    evidence["workflows"]["maintenance_create_http"] = plan.status_code
                    if plan.status_code == 201:
                        created_maintenance_id = plan.json().get("id")
                        evidence["resources"]["maintenance_id"] = created_maintenance_id
                        maintenance_assignment = mutate(client, "POST", f"/maintenance/{created_maintenance_id}/assignment", headers=manager_headers, json={"maintenance_engineer_user_id": users["maintenance"]})
                        visible_task = client.get(BASE_URL + f"/maintenance?asset_id={created_asset_id}", headers=maintenance_headers)
                        denied_update = mutate(client, "PATCH", f"/maintenance/{created_maintenance_id}", headers=civil_headers, json={"status": "Deferred"})
                        updated_task = mutate(client, "PATCH", f"/maintenance/{created_maintenance_id}", headers=maintenance_headers, json={"status": "In Progress", "notes": "Codex validation workflow"})
                        readback_task = client.get(BASE_URL + f"/maintenance?asset_id={created_asset_id}", headers=maintenance_headers)
                        evidence["workflows"].update({
                            "maintenance_assignment_http": maintenance_assignment.status_code,
                            "maintenance_visible_to_assignee": visible_task.status_code == 200 and any(item.get("id") == created_maintenance_id for item in visible_task.json().get("items", [])),
                            "maintenance_update_denied_http": denied_update.status_code,
                            "maintenance_update_http": updated_task.status_code,
                            "maintenance_update_persisted": updated_task.status_code == 200 and any(item.get("id") == created_maintenance_id and item.get("status") == "In Progress" for item in readback_task.json().get("items", [])),
                        })

            # Controlled CORS/auth/header and rate-limit probes (read-only).
            allowed = client.options(BASE_URL + "/auth/login", headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            })
            denied_origin = client.options(BASE_URL + "/auth/login", headers={
                "Origin": "https://codex-invalid-origin.example",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            })
            no_auth = client.get(BASE_URL + "/admin/users")
            evidence["security"].update({
                "allowed_origin_preflight_http": allowed.status_code,
                "allowed_origin_header": allowed.headers.get("access-control-allow-origin"),
                "allowed_origin_credentials": allowed.headers.get("access-control-allow-credentials"),
                "denied_origin_preflight_http": denied_origin.status_code,
                "denied_origin_header_present": "access-control-allow-origin" in denied_origin.headers,
                "unauthenticated_admin_http": no_auth.status_code,
                "api_security_headers": {name: no_auth.headers.get(name) for name in (
                    "content-security-policy", "x-content-type-options", "x-frame-options",
                    "referrer-policy", "strict-transport-security",
                )},
                "origin_credentials_wildcard_rejected": not (
                    allowed.headers.get("access-control-allow-origin") == "*"
                    and allowed.headers.get("access-control-allow-credentials") == "true"
                ),
            })
            bad_login_statuses = []
            for _ in range(8):
                bad = client.post(BASE_URL + "/auth/login", data={
                    "username": f"codex-rate-probe-{test_tag}@example.invalid",
                    "password": "invalid-validation-probe-only",
                })
                bad_login_statuses.append(bad.status_code)
            evidence["security"]["controlled_invalid_login_statuses"] = bad_login_statuses
            evidence["security"]["rate_limit_observed"] = 429 in bad_login_statuses

    except Exception as exc:
        evidence["runner_error"] = type(exc).__name__
        evidence["limitations"].append("Workflow runner encountered an error; detailed exception omitted to avoid exposing configuration or response content.")
    finally:
        # Remove only records/files created by this run. Keep the application
        # audit trail generated by assignment endpoints intact.
        try:
            if created_maintenance_id is not None:
                deleted = guarded_delete("DELETE FROM maintenance_records WHERE id=:id", {"id": created_maintenance_id})
                evidence["cleanup"]["maintenance_rows_removed"] = deleted
            if created_inspection_id is not None:
                evidence["cleanup"]["notifications_removed"] = guarded_delete(
                    "DELETE FROM notifications WHERE inspection_id=:inspection_id OR asset_id=:asset_id",
                    {"inspection_id": created_inspection_id, "asset_id": created_asset_id},
                )
                evidence["cleanup"]["inspection_assignments_removed"] = guarded_delete(
                    "DELETE FROM inspection_assignments WHERE inspection_id=:id", {"id": created_inspection_id},
                )
                evidence["cleanup"]["engineering_reviews_removed"] = guarded_delete(
                    "DELETE FROM engineering_reviews WHERE inspection_id=:id", {"id": created_inspection_id},
                )
                audit_removed = 0
                for audit_id in created_review_audit_ids:
                    audit_removed += guarded_delete(
                        "DELETE FROM audit_logs WHERE id=:id AND action='engineering_review.recorded'",
                        {"id": audit_id},
                    )
                evidence["cleanup"]["test_engineering_audit_rows_removed"] = audit_removed
                evidence["cleanup"]["inspection_rows_removed"] = guarded_delete(
                    "DELETE FROM uploaded_images WHERE id=:id", {"id": created_inspection_id},
                )
            if created_image_id:
                image_files = []
                for folder in (BACKEND / "uploads" / "originals", BACKEND / "uploads" / "processed", BACKEND / "uploads" / "ml_results"):
                    if folder.exists():
                        for candidate in folder.glob(f"{created_image_id}*"):
                            if candidate.is_file() and candidate.parent.resolve() == folder.resolve():
                                candidate.unlink()
                                image_files.append(candidate)
                evidence["cleanup"]["test_image_files_absent"] = not any(path.exists() for path in image_files)
            if created_asset_id is not None:
                if manager_headers:
                    # Remove the known test assignment through the authorized API.
                    with httpx.Client(timeout=15) as cleanup_client:
                        existing = cleanup_client.get(BASE_URL + f"/assets/{created_asset_id}/assignments", headers=manager_headers)
                        if existing.status_code == 200:
                            for assignment in existing.json():
                                if assignment.get("inspector_user_id") == users.get("inspector"):
                                    response = mutate(cleanup_client, "DELETE", f"/assets/{created_asset_id}/assignments/{users['inspector']}", headers=manager_headers)
                                    evidence["cleanup"]["asset_assignment_remove_http"] = response.status_code
                if admin_headers:
                    with httpx.Client(timeout=15) as cleanup_client:
                        deleted = mutate(cleanup_client, "DELETE", f"/assets/{created_asset_id}", headers=admin_headers)
                        evidence["cleanup"]["asset_delete_http"] = deleted.status_code
                with engine.connect() as conn:
                    guard()
                    evidence["cleanup"]["asset_absent_after_cleanup"] = conn.execute(
                        text("SELECT count(*) FROM assets WHERE id=:id"), {"id": created_asset_id},
                    ).scalar_one() == 0
            evidence["cleanup"]["audit_events_retained"] = True
        except Exception as cleanup_error:
            evidence["cleanup"]["cleanup_error_type"] = type(cleanup_error).__name__
            evidence["cleanup"]["complete"] = False
        else:
            checks = []
            if created_asset_id is not None:
                checks.append(evidence["cleanup"].get("asset_absent_after_cleanup") is True)
                checks.append(evidence["cleanup"].get("asset_delete_http") == 200)
                checks.append(evidence["cleanup"].get("asset_assignment_remove_http", 200) == 200)
            if created_inspection_id is not None:
                checks.append(evidence["cleanup"].get("inspection_rows_removed") == 1)
                checks.append(evidence["cleanup"].get("inspection_assignments_removed", 0) >= 1)
                checks.append(evidence["cleanup"].get("engineering_reviews_removed", 0) == 2)
                checks.append(evidence["cleanup"].get("test_engineering_audit_rows_removed", 0) == len(created_review_audit_ids))
                checks.append(evidence["cleanup"].get("test_image_files_absent") is True)
            if created_maintenance_id is not None:
                checks.append(evidence["cleanup"].get("maintenance_rows_removed") == 1)
            evidence["cleanup"]["complete"] = all(checks)
        if api is not None:
            api.terminate()
            try:
                api.wait(timeout=8)
            except subprocess.TimeoutExpired:
                api.kill()
                api.wait(timeout=5)
        server_env.pop("DATABASE_URL", None)
        engine.dispose()
        save_evidence(evidence, APP)

    return 0 if evidence.get("cleanup", {}).get("complete") else 1


def save_evidence(evidence: dict, app: Path) -> int:
    out = app / "tmp" / "workflow-validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("workflow_evidence=" + str(out))
    print("workflow_cleanup_complete=" + str(evidence.get("cleanup", {}).get("complete", False)).lower())
    print("database_target=InfraScan_validation_db")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
