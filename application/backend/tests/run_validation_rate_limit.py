"""Guarded read-only live login throttle probe against InfraScan_validation_db."""
from __future__ import annotations

import os
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[1]
CONFIG = BACKEND / ".env"
HOST = "127.0.0.1"
PORT = 8003


def main() -> int:
    config = dotenv_values(CONFIG)
    url = config.get("DATABASE_URL")
    if not url or make_url(url).database != "InfraScan_validation_db":
        print("ABORT: database configuration is not the validation database.")
        return 2
    engine = create_engine(url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            database = connection.execute(text("SELECT current_database()")).scalar_one()
    except Exception:
        print("ABORT: database identity check failed; details suppressed.")
        return 2
    finally:
        engine.dispose()
    if database != "InfraScan_validation_db":
        print("ABORT: current_database() is not InfraScan_validation_db.")
        return 2

    env = os.environ.copy()
    env["DATABASE_URL"] = url
    env.pop("INFRASCAN_VALIDATION_TEST_PASSWORD", None)
    env.pop("INFRASCAN_TEST_ACCOUNT_PREFIX", None)
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", HOST,
         "--port", str(PORT), "--log-level", "warning"],
        cwd=BACKEND, env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if server.poll() is not None:
                print("ABORT: guarded API exited before accepting requests.")
                return 3
            try:
                with urlopen(f"http://{HOST}:{PORT}/health", timeout=1):
                    break
            except (URLError, TimeoutError, OSError):
                time.sleep(0.2)
        else:
            print("ABORT: guarded API health check timed out.")
            return 3

        probe_user = f"rate-probe-{uuid4().hex}@example.invalid"
        statuses = []
        retry_after = None
        for _ in range(9):
            request = Request(
                f"http://{HOST}:{PORT}/auth/login",
                data=urlencode({"username": probe_user, "password": "invalid-probe-value"}).encode(),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            try:
                with urlopen(request, timeout=10) as response:
                    statuses.append(response.status)
            except Exception as exc:
                status_code = getattr(exc, "code", None)
                statuses.append(status_code)
                if status_code == 429:
                    retry_after = exc.headers.get("Retry-After")
        expected = [401] * 8 + [429]
        retry_seconds = int(retry_after) if retry_after and retry_after.isdigit() else None
        passed = statuses == expected and retry_seconds is not None and 1 <= retry_seconds <= 300
        evidence = {
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "database_guard": {"passed": True, "database": database},
            "probe_count": len(statuses), "http_statuses": statuses,
            "retry_after_seconds": retry_seconds,
            "result": "PASS" if passed else "FAIL",
            "read_only": True,
        }
        evidence_path = BACKEND.parent / "tmp" / "rate-limit-validation.json"
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        print(f"database_guard=PASS; probe_count={len(statuses)}; status_sequence={statuses}; retry_after_valid={passed}; result={'PASS' if passed else 'FAIL'}")
        return 0 if passed else 1
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
