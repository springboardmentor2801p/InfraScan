"""Start the app against InfraScan_validation_db without editing backend/.env."""
from pathlib import Path
import os
import sys

import uvicorn
from dotenv import dotenv_values
from sqlalchemy.engine import make_url


BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
raw = dotenv_values(BACKEND / ".env").get("DATABASE_URL") or os.environ.get("DATABASE_URL")
if not raw:
    raise SystemExit("DATABASE_URL is missing; backend not started.")
url = make_url(raw)
if url.database != "InfraScan_db":
    raise SystemExit("Expected InfraScan_db as source configuration; refusing to retarget.")
os.environ["DATABASE_URL"] = url.set(database="InfraScan_validation_db").render_as_string(hide_password=False)
os.chdir(BACKEND)
sys.path.insert(0, str(BACKEND))
uvicorn.run("main:app", host="127.0.0.1", port=8000, log_level="info")
