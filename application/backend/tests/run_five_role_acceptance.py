"""Guarded runner for the existing five-role Playwright acceptance suite.

The validation password is taken from the caller process environment first,
then the already-authorized ignored .env.validation-test file. It is passed to
the Node child only through its process environment and is never printed or
written to evidence. The runner starts isolated local ports and does not create
or modify validation accounts.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

APP = Path(__file__).resolve().parents[2]
BACKEND = APP / "backend"
FRONTEND = APP / "frontend"
CONFIG_PATH = BACKEND / ".env"
FALLBACK_PATH = BACKEND / ".env.validation-test"
API_PORT = 8001
VITE_PORT = 5174
PREFIX = "ae3d0ff0"


def wait_for(url: str, process: subprocess.Popen, timeout: float = 45.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with urlopen(url, timeout=2) as response:
                if 200 <= response.status < 400:
                    return True
        except (URLError, TimeoutError, OSError):
            time.sleep(0.25)
    return False


def stop(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def main() -> int:
    if not CONFIG_PATH.is_file():
        print("ABORT: backend configuration file is missing.")
        return 2
    config = dotenv_values(CONFIG_PATH)
    database_url = config.get("DATABASE_URL")
    process_database_url = os.environ.get("DATABASE_URL")
    try:
        if not database_url or make_url(database_url).database != "InfraScan_validation_db":
            print("ABORT: configured database is not InfraScan_validation_db.")
            return 2
        if process_database_url is not None:
            if make_url(process_database_url).database != "InfraScan_validation_db" or process_database_url != database_url:
                print("ABORT: process database override does not exactly match the guarded validation URL.")
                return 2
    except Exception:
        print("ABORT: database URL could not be validated; details suppressed.")
        return 2

    # Mandatory active-target guard. No server is started before this succeeds.
    guard_engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with guard_engine.connect() as connection:
            active_database = connection.execute(text("SELECT current_database()")).scalar_one()
    except Exception:
        print("ABORT: database identity query failed; details suppressed.")
        return 2
    finally:
        guard_engine.dispose()
    if active_database != "InfraScan_validation_db":
        print("ABORT: current_database() is not InfraScan_validation_db.")
        return 2
    print("database_guard=PASS")

    password = os.environ.get("INFRASCAN_VALIDATION_TEST_PASSWORD")
    credential_source = "process environment"
    if not password:
        fallback = dotenv_values(FALLBACK_PATH) if FALLBACK_PATH.is_file() else {}
        password = fallback.get("INFRASCAN_VALIDATION_TEST_PASSWORD")
        credential_source = "protected ignored validation file"
    if not password or len(password.encode("utf-8")) < 32:
        print("ABORT: authorized validation password is unavailable or too short; value not displayed.")
        return 2

    server_env = os.environ.copy()
    server_env["DATABASE_URL"] = database_url
    server_env.pop("INFRASCAN_VALIDATION_TEST_PASSWORD", None)
    server_env.pop("INFRASCAN_TEST_ACCOUNT_PREFIX", None)
    # The browser runner needs only the test password, never the DB URL or
    # signing key. Do not pass backend secrets into Node or Chromium.
    test_env = os.environ.copy()
    for secret_name in ("DATABASE_URL", "JWT_SECRET_KEY", "POSTGRES_PASSWORD", "INFRASCAN_DB_PASSWORD"):
        test_env.pop(secret_name, None)
    test_env["INFRASCAN_VALIDATION_TEST_PASSWORD"] = password
    test_env["INFRASCAN_TEST_ACCOUNT_PREFIX"] = PREFIX
    test_env["INFRASCAN_ACCEPTANCE_URL"] = f"http://127.0.0.1:{VITE_PORT}"
    server_env["INFRASCAN_API_TARGET"] = f"http://127.0.0.1:{API_PORT}"
    test_env["INFRASCAN_API_TARGET"] = server_env["INFRASCAN_API_TARGET"]
    del password

    no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    api = vite = None
    exit_code = 1
    try:
        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(API_PORT), "--log-level", "warning"],
            cwd=BACKEND,
            env=server_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=no_window,
        )
        if not wait_for(f"http://127.0.0.1:{API_PORT}/health", api):
            print("ABORT: isolated validation API did not become healthy.")
            return 3
        node_executable = shutil.which("node")
        vite_script = FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
        if not node_executable or not vite_script.is_file():
            print("ABORT: Node or the installed Vite entry point is unavailable.")
            return 3
        vite = subprocess.Popen(
            [node_executable, str(vite_script), "--host", "127.0.0.1", "--port", str(VITE_PORT)],
            cwd=FRONTEND,
            env=server_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=no_window,
        )
        if not wait_for(f"http://127.0.0.1:{VITE_PORT}/login", vite):
            print("ABORT: isolated Vite frontend did not become healthy.")
            return 3
        print(f"credential_source={credential_source}")
        print(f"account_prefix={PREFIX}")
        result = subprocess.run(
            [node_executable, "tests/acceptance.mjs"],
            cwd=FRONTEND,
            env=test_env,
            check=False,
        )
        exit_code = result.returncode
        print(f"acceptance_exit_code={exit_code}")
        return exit_code
    finally:
        # Keep the secret only in child-process memory; do not persist the env.
        test_env.pop("INFRASCAN_VALIDATION_TEST_PASSWORD", None)
        server_env.pop("DATABASE_URL", None)
        stop(vite)
        stop(api)


if __name__ == "__main__":
    raise SystemExit(main())
