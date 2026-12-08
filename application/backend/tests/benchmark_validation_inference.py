"""Repeatable cold/warm inference benchmark on one genuine validation image.

No records are created or deleted. The uniquely labelled validation inference
is rerun in place; notification event-key count must remain stable.
"""
from collections import defaultdict
from pathlib import Path
import os
import platform
import statistics
import sys
from time import perf_counter

import torch
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from PIL import Image

BACKEND = Path(__file__).resolve().parents[1]
APP = BACKEND.parent
CONFIG = dotenv_values(BACKEND / ".env")
url_text = CONFIG.get("DATABASE_URL")
if not url_text or make_url(url_text).database != "InfraScan_validation_db":
    raise SystemExit("backend/.env must explicitly target InfraScan_validation_db; refusing database access.")
override = os.environ.get("DATABASE_URL")
if override is not None and make_url(override) != make_url(url_text):
    raise SystemExit("DATABASE_URL override differs from the configured validation target; refusing database access.")
test_config = dotenv_values(BACKEND / ".env.validation-test")
password = os.environ.get("INFRASCAN_VALIDATION_TEST_PASSWORD") or test_config.get("INFRASCAN_VALIDATION_TEST_PASSWORD")
run_id = os.environ.get("INFRASCAN_VALIDATION_RBAC_RUN_ID", "")
if not password or len(password.encode("utf-8")) < 32 or len(run_id) != 8:
    raise SystemExit("Local validation account settings are missing or invalid.")
os.environ["DATABASE_URL"] = url_text
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

import main  # noqa: E402
from database import engine  # noqa: E402
from models import Asset, UploadedImage  # noqa: E402
from user_models import Notification  # noqa: E402

with engine.connect() as connection:
    active = connection.execute(text("SELECT current_database()")).scalar_one()
if active != "InfraScan_validation_db":
    raise SystemExit("Active PostgreSQL database is not the designated validation DB; refusing queries.")
Session = sessionmaker(bind=engine, expire_on_commit=False)
db = Session()
asset = db.query(Asset).filter_by(name=f"VALIDATION REAL INFERENCE {run_id}").first()
record = db.query(UploadedImage).filter_by(asset_id=asset.id, original_filename="VALIDATION_REAL_eg.jpg").first() if asset else None
if not record or not record.analysis_json:
    db.close()
    raise SystemExit("The expected saved genuine validation inference is not available.")
image_id, saved_id = record.image_id, record.id
event_key = f"inspection:{saved_id}:processed"
notifications_before = db.query(Notification).filter_by(event_key=event_key).count()
if notifications_before != 1:
    db.close()
    raise SystemExit("Expected exactly one existing processing notification before benchmark.")
db.close()

source = BACKEND / record.processed_path
if not source.is_file():
    raise SystemExit("Processed validation image is missing; refusing benchmark.")
with Image.open(source) as image:
    dimensions = image.size

headers_response = main.app
client = TestClient(headers_response)
login = client.post("/auth/login", data={
    "username": f"rbac-val-{run_id}-inspector@example.com", "password": password,
})
if login.status_code != 200 or login.json().get("role") != "Infrastructure Inspector":
    client.close()
    raise SystemExit("Dedicated Inspector validation login failed.")
headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

stage_timings: dict[str, list[float]] = defaultdict(list)
stage_names = (
    "assess_image_quality", "predict_crack", "detect_damage", "segment_crack",
    "extract_crack_geometry", "generate_gradcam", "generate_gradcam_pp",
    "generate_saliency", "visualize_geometry",
)
originals = {name: getattr(main, name) for name in stage_names}


def timed(name, function):
    def wrapped(*args, **kwargs):
        started = perf_counter()
        try:
            return function(*args, **kwargs)
        finally:
            stage_timings[name].append(perf_counter() - started)
    return wrapped


for name, function in originals.items():
    setattr(main, name, timed(name, function))
api_seconds: list[float] = []
statuses: list[str] = []
try:
    # The first pass is cold with respect to lazy model initialization in this process.
    for run_index in range(6):
        started = perf_counter()
        response = client.post(f"/images/{image_id}/inspect", headers=headers)
        api_seconds.append(perf_counter() - started)
        if response.status_code != 200:
            raise RuntimeError(f"Inference repetition {run_index + 1} returned HTTP {response.status_code}.")
        payload = response.json()
        if payload.get("inspection_status") not in {"complete", "partial"}:
            raise RuntimeError("Inference returned a missing/invalid status.")
        statuses.append(payload["inspection_status"])
finally:
    for name, function in originals.items():
        setattr(main, name, function)
    client.close()

db = Session()
after = db.query(UploadedImage).filter_by(id=saved_id).first()
notification_count_after = db.query(Notification).filter_by(event_key=event_key).count()
total_image_rows = db.query(UploadedImage).filter_by(asset_id=asset.id).count()
db.close()
engine.dispose()
if not after or not after.analysis_json or notification_count_after != notifications_before:
    raise RuntimeError("Repeated inference changed persistence or duplicated the notification event.")


def summary(samples: list[float]) -> dict[str, float]:
    ordered = sorted(samples)
    p95_position = 0.95 * (len(ordered) - 1)
    lower = int(p95_position)
    upper = min(lower + 1, len(ordered) - 1)
    p95 = ordered[lower] + (ordered[upper] - ordered[lower]) * (p95_position - lower)
    return {
        "n": len(samples), "median": statistics.median(samples),
        "mean": statistics.fmean(samples), "p95": p95, "max": max(samples),
    }


print("active_database=InfraScan_validation_db")
print(f"python_version={platform.python_version()}")
print(f"torch_version={torch.__version__}")
print(f"cuda_available={torch.cuda.is_available()}")
print(f"processor={platform.processor() or 'unreported'}")
print(f"validation_image_dimensions={dimensions[0]}x{dimensions[1]}")
print("conditions=local FastAPI TestClient; one initial lazy-load/cold pass then five warm reruns; CPU/GPU availability reported above")
print(f"same_asset_inspection_rows={total_image_rows}; processing_notification_count={notification_count_after}")
print("inference_api_cold=" + str(summary(api_seconds[:1])))
print("inference_api_warm=" + str(summary(api_seconds[1:])))
for name, samples in stage_timings.items():
    if samples:
        print(f"stage_{name}=" + str(summary(samples)))
print("inference_statuses=" + ",".join(statuses))
print("existing_inspection_and_notification_reused=PASS")
