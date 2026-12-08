"""Terminate only a test-started API process in the validation DB and recover."""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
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


def wait_for(url: str, process: subprocess.Popen, timeout: float = 60) -> bool:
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


def stop_owned(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def main() -> int:
    config = dotenv_values(CONFIG)
    db_url = config.get("DATABASE_URL")
    try:
        if not db_url or make_url(db_url).database != "InfraScan_validation_db":
            print("ABORT: configured database is not InfraScan_validation_db.")
            return 2
        if os.getenv("DATABASE_URL") is not None and os.getenv("DATABASE_URL") != db_url:
            print("ABORT: process database override differs from the guarded validation URL.")
            return 2
    except Exception:
        print("ABORT: database URL could not be validated; details suppressed.")
        return 2

    engine = create_engine(db_url, pool_pre_ping=True)

    def guard() -> None:
        with engine.connect() as conn:
            active = conn.execute(text("SELECT current_database()")).scalar_one()
        if active != "InfraScan_validation_db":
            raise RuntimeError("Database identity guard failed; stopping the validation runner.")

    try:
        guard()
    except Exception:
        engine.dispose()
        print("ABORT: validation database identity check failed; details suppressed.")
        return 2

    password = os.getenv("INFRASCAN_VALIDATION_TEST_PASSWORD")
    if not password:
        password = dotenv_values(TEST_CONFIG).get("INFRASCAN_VALIDATION_TEST_PASSWORD")
    if not password or len(password.encode("utf-8")) < 32:
        engine.dispose()
        print("ABORT: authorized validation credential unavailable; value not displayed.")
        return 2

    tag = uuid4().hex[:12]
    evidence = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "database": "InfraScan_validation_db",
        "database_guard_before_write": True,
        "credential_printed_or_persisted": False,
        "resources": {},
        "checks": {},
        "cleanup": {},
    }
    api = None
    api_root = None
    asset_id = inspection_id = image_id = None
    original_relative = processed_relative = None
    backend_log = APP / "tmp" / f"forced-termination-backend-{tag}.log"
    marker = APP / "tmp" / f"forced-termination-marker-{tag}.tmp"
    processes: list[subprocess.Popen] = []

    def start_api(*, crash_marker: Path | None = None, post_commit_marker: Path | None = None):
        nonlocal api, api_root
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = os.environ.copy()
        env["DATABASE_URL"] = db_url
        env["JWT_SECRET_KEY"] = config.get("JWT_SECRET_KEY", "")
        env.pop("INFRASCAN_VALIDATION_TEST_PASSWORD", None)
        env.pop("INFRASCAN_TEST_ACCOUNT_PREFIX", None)
        if crash_marker:
            env["INFRASCAN_VALIDATION_CRASH_MARKER"] = str(crash_marker)
        else:
            env.pop("INFRASCAN_VALIDATION_CRASH_MARKER", None)
        if post_commit_marker:
            env["INFRASCAN_VALIDATION_POST_COMMIT_MARKER"] = str(post_commit_marker)
        else:
            env.pop("INFRASCAN_VALIDATION_POST_COMMIT_MARKER", None)
        handle = backend_log.open("a", encoding="utf-8")
        child = subprocess.Popen(
            [sys.executable, str(BACKEND / "tests" / "forced_termination_worker.py"), str(port)],
            cwd=BACKEND, env=env, stdin=subprocess.DEVNULL, stdout=handle, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        # Keep the log handle attached to this exact process for lifecycle.
        child._infrascan_log_handle = handle
        processes.append(child)
        api = child
        api_root = f"http://127.0.0.1:{port}"
        if not wait_for(api_root + "/health", child):
            raise RuntimeError("guarded validation API failed to start")
        return child, api_root

    def api_request(client: httpx.Client, method: str, path: str, **kwargs):
        if method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
            guard()
        return client.request(method, api_root + path, **kwargs)

    try:
        child, api_root = start_api()
        with httpx.Client(timeout=httpx.Timeout(360, connect=10)) as client:
            def login(slug):
                return client.post(api_root + "/auth/login", data={
                    "username": f"rbac-val-ae3d0ff0-{slug}@example.com", "password": password,
                })
            manager_login, inspector_login, admin_login = login("manager"), login("inspector"), login("admin")
            evidence["checks"]["validation_role_login_http"] = {
                "manager": manager_login.status_code, "inspector": inspector_login.status_code,
                "admin": admin_login.status_code,
            }
            if any(response.status_code != 200 for response in (manager_login, inspector_login, admin_login)):
                raise RuntimeError("validation role login failed")
            headers = {
                "manager": {"Authorization": "Bearer " + manager_login.json()["access_token"]},
                "inspector": {"Authorization": "Bearer " + inspector_login.json()["access_token"]},
                "admin": {"Authorization": "Bearer " + admin_login.json()["access_token"]},
            }
            del password

            created_asset = api_request(client, "POST", "/assets", headers=headers["manager"], json={
                "name": f"Codex forced termination {tag}", "type": "Bridge", "location": "Isolated validation site",
            })
            evidence["checks"]["test_asset_create_http"] = created_asset.status_code
            if created_asset.status_code != 201:
                raise RuntimeError("test asset could not be created")
            asset_id = created_asset.json()["id"]
            evidence["resources"]["asset_id"] = asset_id
            # Resolve the existing authorized validation Inspector by role via
            # the manager's assignable-user API; no user records are changed.
            assignable = client.get(api_root + "/assignable-users", params={"role": "Infrastructure Inspector"}, headers=headers["manager"])
            profile = client.get(api_root + "/auth/me", headers=headers["inspector"])
            inspector_id = profile.json().get("id") if profile.status_code == 200 else None
            if not inspector_id or assignable.status_code != 200 or not any(row.get("id") == inspector_id for row in assignable.json()):
                raise RuntimeError("existing validation Inspector could not be resolved")
            assignment = api_request(client, "POST", f"/assets/{asset_id}/assignments", headers=headers["manager"], json={"inspector_user_id": inspector_id})
            evidence["checks"]["test_asset_assignment_http"] = assignment.status_code
            if assignment.status_code != 201:
                raise RuntimeError("test asset assignment failed")

            source = APP / "datasets" / "eg.jpg"
            upload = api_request(client, "POST", "/images/upload", headers=headers["inspector"],
                data={"asset_id": str(asset_id)}, files={"file": (f"forced-termination-{tag}.jpg", source.read_bytes(), "image/jpeg")})
            evidence["checks"]["test_image_upload_http"] = upload.status_code
            if upload.status_code != 201:
                raise RuntimeError("test image upload failed")
            data = upload.json()
            inspection_id, image_id = data["id"], data["image_id"]
            original_relative, processed_relative = data.get("original_file"), data.get("processed_file")
            evidence["resources"].update({"inspection_id": inspection_id, "image_id": image_id})

            baseline = api_request(client, "POST", f"/images/{image_id}/inspect", headers=headers["inspector"], json=None)
            evidence["checks"]["baseline_inference_http"] = baseline.status_code
            if baseline.status_code != 200:
                raise RuntimeError("baseline inference did not complete")
            analysis_path = BACKEND / "uploads" / "ml_results" / f"{image_id}_analysis.json"
            if not analysis_path.is_file():
                raise RuntimeError("baseline analysis cache missing")
            baseline_cache_hash = hashlib.sha256(analysis_path.read_bytes()).hexdigest()
            baseline_analysis = client.get(api_root + f"/images/{image_id}/analysis", headers=headers["inspector"])
            if baseline_analysis.status_code != 200 or not baseline_analysis.json().get("analyzed"):
                raise RuntimeError("baseline database analysis is unavailable")
            evidence["checks"]["baseline_analysis_hash"] = baseline_cache_hash

            stop_owned(child)
            child, api_root = start_api(crash_marker=marker)
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                request_future = pool.submit(client.post, api_root + f"/images/{image_id}/inspect", headers=headers["inspector"], json=None)
                deadline = time.monotonic() + 90
                while time.monotonic() < deadline and not marker.exists() and child.poll() is None:
                    time.sleep(0.1)
                evidence["checks"]["controlled_crash_point_reached"] = marker.exists()
                evidence["checks"]["process_alive_before_forced_termination"] = child.poll() is None
                if not marker.exists() or child.poll() is not None:
                    stop_owned(child)
                    request_future.cancel()
                    raise RuntimeError("controlled inference point was not reached")
                # Terminate only the child started by this runner.
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)
                evidence["checks"]["child_process_terminated"] = child.poll() is not None
                try:
                    request_future.result(timeout=5)
                    evidence["checks"]["inference_request_interrupted"] = False
                except Exception:
                    evidence["checks"]["inference_request_interrupted"] = True

            partial_path = BACKEND / "uploads" / "ml_results" / f"{image_id}_analysis.json"
            evidence["checks"]["partial_cache_present_before_recovery"] = partial_path.is_file() and partial_path.read_bytes() == b'{"partial":true}'
            stale_dirs = list((BACKEND / "uploads" / "ml_results").glob(f".{image_id}-backup-*"))
            evidence["checks"]["backup_journal_present_before_recovery"] = bool(stale_dirs)

            child, api_root = start_api()
            with httpx.Client(timeout=httpx.Timeout(360, connect=10)) as recovered_client:
                health = recovered_client.get(api_root + "/health")
                analysis = recovered_client.get(api_root + f"/images/{image_id}/analysis", headers=headers["inspector"])
                asset_list = recovered_client.get(api_root + "/assets", headers=headers["manager"])
                recovered_analysis_matches = analysis.status_code == 200 and analysis.json() == baseline_analysis.json()
                recovered_cache_matches = partial_path.is_file() and hashlib.sha256(partial_path.read_bytes()).hexdigest() == baseline_cache_hash
                post_recovery_inference = recovered_client.post(
                    api_root + f"/images/{image_id}/inspect", headers=headers["inspector"], json=None,
                )
                post_recovery_analysis = recovered_client.get(
                    api_root + f"/images/{image_id}/analysis", headers=headers["inspector"],
                )
            evidence["checks"].update({
                "restarted_health_http": health.status_code,
                "recovered_analysis_http": analysis.status_code,
                "recovered_analysis_is_completed": analysis.status_code == 200 and analysis.json().get("analyzed") is True,
                "recovered_analysis_matches_baseline": recovered_analysis_matches,
                "recovered_cache_hash_matches_baseline": recovered_cache_matches,
                "recovery_journal_removed": not list((BACKEND / "uploads" / "ml_results").glob(f".{image_id}-backup-*")),
                "new_authenticated_request_http": asset_list.status_code,
                "restarted_service_accepts_requests": asset_list.status_code == 200,
                "post_recovery_inference_http": post_recovery_inference.status_code,
                "post_recovery_inference_is_completed": post_recovery_inference.status_code == 200,
                "post_recovery_analysis_http": post_recovery_analysis.status_code,
                "post_recovery_analysis_is_completed": post_recovery_analysis.status_code == 200 and post_recovery_analysis.json().get("analyzed") is True,
            })

            # Crash the owned child after the DB commit returns but before the
            # inference route can write its compatibility cache or finalize its journal.
            stop_owned(child)
            post_commit_marker = APP / "tmp" / f"forced-termination-post-commit-marker-{tag}.tmp"
            child, api_root = start_api(post_commit_marker=post_commit_marker)
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                request_future = pool.submit(
                    client.post, api_root + f"/images/{image_id}/inspect",
                    headers=headers["inspector"], json=None,
                )
                deadline = time.monotonic() + 180
                while time.monotonic() < deadline and not post_commit_marker.exists() and child.poll() is None:
                    time.sleep(0.1)
                evidence["checks"]["post_commit_crash_point_reached"] = post_commit_marker.exists()
                evidence["checks"]["post_commit_process_alive_before_termination"] = child.poll() is None
                if not post_commit_marker.exists() or child.poll() is not None:
                    stop_owned(child)
                    request_future.cancel()
                    raise RuntimeError("post-commit controlled interruption point was not reached")
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)
                evidence["checks"]["post_commit_child_process_terminated"] = child.poll() is not None
                try:
                    request_future.result(timeout=5)
                    evidence["checks"]["post_commit_request_interrupted"] = False
                except Exception:
                    evidence["checks"]["post_commit_request_interrupted"] = True

            post_commit_journals = list((BACKEND / "uploads" / "ml_results").glob(f".{image_id}-backup-*"))
            evidence["checks"]["post_commit_journal_present_before_recovery"] = bool(post_commit_journals)
            child, api_root = start_api()
            with httpx.Client(timeout=60) as recovered_client:
                post_commit_health = recovered_client.get(api_root + "/health")
                post_commit_analysis = recovered_client.get(api_root + f"/images/{image_id}/analysis", headers=headers["inspector"])
            analysis_cache = BACKEND / "uploads" / "ml_results" / f"{image_id}_analysis.json"
            try:
                cache_data = json.loads(analysis_cache.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                cache_data = None
            evidence["checks"].update({
                "post_commit_recovery_health_http": post_commit_health.status_code,
                "post_commit_analysis_http": post_commit_analysis.status_code,
                "post_commit_analysis_completed": post_commit_analysis.status_code == 200 and post_commit_analysis.json().get("analyzed") is True,
                "post_commit_cache_matches_database": (
                    cache_data == {key: value for key, value in post_commit_analysis.json().items() if key != "analyzed"}
                    if post_commit_analysis.status_code == 200 else False
                ),
                "post_commit_recovery_journal_removed": not list((BACKEND / "uploads" / "ml_results").glob(f".{image_id}-backup-*")),
            })
    except Exception as exc:
        evidence["runner_error_type"] = type(exc).__name__
    finally:
        for process in processes:
            stop_owned(process)
            handle = getattr(process, "_infrascan_log_handle", None)
            if handle:
                handle.close()
        try:
            if asset_id is not None:
                guard()
                with engine.begin() as conn:
                    if inspection_id is not None:
                        conn.execute(text("DELETE FROM notifications WHERE inspection_id=:inspection OR asset_id=:asset"), {"inspection": inspection_id, "asset": asset_id})
                        conn.execute(text("DELETE FROM inspection_assignments WHERE inspection_id=:inspection"), {"inspection": inspection_id})
                        conn.execute(text("DELETE FROM uploaded_images WHERE id=:inspection"), {"inspection": inspection_id})
                    conn.execute(text("DELETE FROM asset_assignments WHERE asset_id=:asset"), {"asset": asset_id})
                    conn.execute(text("DELETE FROM assets WHERE id=:asset"), {"asset": asset_id})
                evidence["cleanup"]["test_rows_removed"] = True
            else:
                evidence["cleanup"]["test_rows_removed"] = True
        except Exception as exc:
            evidence["cleanup"]["complete"] = False
            evidence["cleanup"]["error_type"] = type(exc).__name__
        # Remove only this run's uploaded paths and UUID-prefixed outputs.
        try:
            for relative, folder in ((original_relative, BACKEND / "uploads" / "originals"),
                                     (processed_relative, BACKEND / "uploads" / "processed")):
                if relative:
                    path = (BACKEND / relative).resolve()
                    if path.parent == folder.resolve() and path.is_file():
                        path.unlink()
            if image_id:
                folder = BACKEND / "uploads" / "ml_results"
                for path in folder.glob(f"{image_id}_*"):
                    if path.is_file() and path.parent.resolve() == folder.resolve():
                        path.unlink(missing_ok=True)
                for directory in folder.glob(f".{image_id}-backup-*"):
                    if directory.is_dir() and directory.parent.resolve() == folder.resolve():
                        import shutil
                        shutil.rmtree(directory, ignore_errors=True)
            evidence["cleanup"]["test_files_removed"] = True
            evidence["cleanup"]["complete"] = evidence["cleanup"].get("test_rows_removed") is True
        except Exception as exc:
            evidence["cleanup"]["complete"] = False
            evidence["cleanup"]["file_cleanup_error_type"] = type(exc).__name__
        marker.unlink(missing_ok=True)
        if "post_commit_marker" in locals():
            post_commit_marker.unlink(missing_ok=True)
        evidence["backend_log_path"] = str(backend_log)
        out = APP / "tmp" / "forced-termination-validation.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        engine.dispose()
        print("forced_termination_evidence=" + str(out))
        print("database_target=InfraScan_validation_db")
        print("cleanup_complete=" + str(evidence.get("cleanup", {}).get("complete", False)).lower())

    checks = evidence.get("checks", {})
    required = (
        "baseline_inference_http", "controlled_crash_point_reached", "child_process_terminated",
        "partial_cache_present_before_recovery", "backup_journal_present_before_recovery",
        "restarted_health_http", "recovered_analysis_is_completed", "recovered_analysis_matches_baseline",
        "recovered_cache_hash_matches_baseline", "recovery_journal_removed", "restarted_service_accepts_requests",
        "post_recovery_inference_http", "post_recovery_analysis_http",
        "post_recovery_inference_is_completed", "post_recovery_analysis_is_completed",
        "post_commit_crash_point_reached", "post_commit_child_process_terminated",
        "post_commit_request_interrupted", "post_commit_journal_present_before_recovery",
        "post_commit_recovery_health_http", "post_commit_analysis_http",
        "post_commit_analysis_completed", "post_commit_cache_matches_database",
        "post_commit_recovery_journal_removed",
    )
    ok = evidence.get("cleanup", {}).get("complete") is True and all(
        (checks.get(key) == 200 if key.endswith("_http") else checks.get(key) is True) for key in required
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
