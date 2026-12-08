"""Read-only validation-database export authorization and timing checks."""
from datetime import datetime
from io import BytesIO, StringIO
from pathlib import Path
import csv
import os
import statistics
import sys
from time import perf_counter

from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from openpyxl import load_workbook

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
from models import Asset, UploadedImage, AssetAssignment, InspectionAssignment  # noqa: E402
from user_models import User  # noqa: E402

with engine.connect() as connection:
    active_database = connection.execute(text("SELECT current_database()")).scalar_one()
if active_database != "InfraScan_validation_db":
    raise SystemExit("Active PostgreSQL database is not the designated validation DB; refusing queries.")
Session = sessionmaker(bind=engine, expire_on_commit=False)
db = Session()
asset = db.query(Asset).filter_by(name=f"VALIDATION REAL INFERENCE {run_id}").first()
image = db.query(UploadedImage).filter_by(asset_id=asset.id, original_filename="VALIDATION_REAL_eg.jpg").first() if asset else None
foreign = db.query(UploadedImage).filter_by(image_id=f"foreign-{run_id}").first()
inspector_user = db.query(User).filter_by(email=f"rbac-val-{run_id}-inspector@example.com").first()
inspector_asset_ids = set()
if inspector_user:
    inspector_asset_ids.update(row[0] for row in db.query(AssetAssignment.asset_id).filter_by(inspector_user_id=inspector_user.id).all())
    inspector_asset_ids.update(row[0] for row in db.query(UploadedImage.asset_id).join(
        InspectionAssignment, InspectionAssignment.inspection_id == UploadedImage.id
    ).filter(InspectionAssignment.inspector_user_id == inspector_user.id).all())
if not asset or not image or not image.analysis_json or not inspector_user or not foreign:
    db.close()
    raise SystemExit("Expected labeled validation export fixtures are incomplete.")

# Find an existing same-asset saved-analysis pair with real processed files;
# this is read-only and is used only for PDF generation verification.
comparison_pair = None
for candidate in db.query(Asset).order_by(Asset.id).all():
    saved = db.query(UploadedImage).filter(
        UploadedImage.asset_id == candidate.id, UploadedImage.analysis_json.is_not(None)
    ).order_by(UploadedImage.uploaded_at.asc(), UploadedImage.id.asc()).all()
    saved = [row for row in saved if isinstance(row.analysis_json, dict)
             and not row.analysis_json.get("fixture_provenance")
             and (BACKEND / row.processed_path).is_file()]
    if len(saved) >= 2:
        comparison_pair = (candidate.id, saved[0].image_id, saved[-1].image_id)
        break
db.close()

client = TestClient(main.app)


def login(slug: str, expected_role: str):
    response = client.post("/auth/login", data={
        "username": f"rbac-val-{run_id}-{slug}@example.com", "password": password,
    })
    if response.status_code != 200 or response.json().get("role") != expected_role:
        raise AssertionError(f"Validation login failed for {expected_role}.")
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


civil = login("civil", "Civil Engineer")
inspector = login("inspector", "Infrastructure Inspector")
viewer = login("viewer", "Legacy Viewer")


def parse_csv(content: bytes):
    return list(csv.DictReader(StringIO(content.decode("utf-8-sig"))))


def percentile_summary(samples):
    ordered = sorted(samples)
    p = .95 * (len(ordered) - 1)
    lo = int(p); hi = min(lo + 1, len(ordered) - 1)
    return {"n": len(samples), "median": statistics.median(samples), "mean": statistics.fmean(samples),
            "p95": ordered[lo] + (ordered[hi] - ordered[lo]) * (p - lo), "max": max(samples)}


try:
    asset_param = {"asset_id": asset.id}
    csv_civil = client.get("/exports/inspections.csv", headers=civil, params=asset_param)
    csv_inspector = client.get("/exports/inspections.csv", headers=inspector, params=asset_param)
    if csv_civil.status_code != 200 or csv_inspector.status_code != 200:
        raise AssertionError("Filtered CSV export did not return HTTP 200.")
    civil_rows, inspector_rows = parse_csv(csv_civil.content), parse_csv(csv_inspector.content)
    require_condition = lambda label, condition: (_ for _ in ()).throw(AssertionError(label)) if not condition else None
    require_condition("Civil filtered CSV contains only selected asset", bool(civil_rows) and all(int(row["asset_id"]) == asset.id for row in civil_rows))
    require_condition("Inspector filtered CSV contains only authorized selected asset", bool(inspector_rows) and all(int(row["asset_id"]) == asset.id for row in inspector_rows))

    all_inspector_csv = client.get("/exports/inspections.csv", headers=inspector)
    all_civil_csv = client.get("/exports/inspections.csv", headers=civil)
    if all_inspector_csv.status_code != 200 or all_civil_csv.status_code != 200:
        raise AssertionError("Authorized role export did not return HTTP 200.")
    inspector_image_ids = {row["image_id"] for row in parse_csv(all_inspector_csv.content)}
    civil_image_ids = {row["image_id"] for row in parse_csv(all_civil_csv.content)}
    require_condition("Inspector CSV excludes unassigned foreign inspection", foreign.image_id not in inspector_image_ids)
    require_condition("Civil Engineer can view permitted validation inspection", foreign.image_id in civil_image_ids)
    require_condition("Legacy Viewer export is forbidden", client.get("/exports/inspections.csv", headers=viewer).status_code == 403)
    require_condition("Invalid zero asset filter returns 422", client.get("/exports/inspections.csv", headers=civil, params={"asset_id": 0}).status_code == 422)
    empty_csv = client.get("/exports/inspections.csv", headers=civil, params={"asset_id": 2147483647})
    require_condition("Empty filtered CSV is successful and header-only", empty_csv.status_code == 200 and parse_csv(empty_csv.content) == [])

    xlsx = client.get("/exports/inspections.xlsx", headers=inspector, params=asset_param)
    if xlsx.status_code != 200:
        raise AssertionError("Filtered XLSX export did not return HTTP 200.")
    workbook = load_workbook(BytesIO(xlsx.content), read_only=False, data_only=True)
    expected_sheets = ["Asset Summary", "Inspection Records", "Damage Detections", "Geometry Measurements", "Maintenance Priorities", "Analytics"]
    require_condition("XLSX has all six worksheets", workbook.sheetnames == expected_sheets)
    inspection_sheet = workbook["Inspection Records"]
    sheet_rows = list(inspection_sheet.values)
    header = list(sheet_rows[0])
    asset_column = header.index("Asset ID")
    require_condition("XLSX filtered inspection sheet contains only selected asset", len(sheet_rows) > 1 and all(row[asset_column] == asset.id for row in sheet_rows[1:]))
    require_condition("XLSX filters and frozen headers exist", all(workbook[name].freeze_panes == "A2" for name in expected_sheets)
                      and all(workbook[name].auto_filter.ref for name in expected_sheets if workbook[name].max_row > 1))
    workbook.close()
    denied_xlsx = client.get("/exports/inspections.xlsx", headers=viewer)
    require_condition("Legacy Viewer XLSX export is forbidden", denied_xlsx.status_code == 403)
    empty_xlsx = client.get("/exports/inspections.xlsx", headers=civil, params={"asset_id": 2147483647})
    require_condition("Empty XLSX export is successful", empty_xlsx.status_code == 200)
    empty_book = load_workbook(BytesIO(empty_xlsx.content), read_only=True)
    require_condition("Empty XLSX retains expected worksheet set", empty_book.sheetnames == expected_sheets)
    empty_book.close()

    # Repeated read-only export timing samples, with parsing performed once above.
    timings = {}
    for label, url, headers, params in (
        ("csv", "/exports/inspections.csv", civil, {}),
        ("xlsx", "/exports/inspections.xlsx", inspector, asset_param),
        ("pdf", "/images/" + image.image_id + "/report.pdf", civil, {}),
    ):
        samples = []
        for _ in range(5):
            started = perf_counter()
            response = client.get(url, headers=headers, params=params)
            samples.append(perf_counter() - started)
            if response.status_code != 200:
                raise AssertionError(f"{label.upper()} generation returned HTTP {response.status_code}.")
            if label == "pdf" and not response.content.startswith(b"%PDF-"):
                raise AssertionError("Inspection PDF response did not contain a PDF file.")
        timings[label] = percentile_summary(samples)

    comparison_pdf_status = "not_available"
    if comparison_pair:
        comparison_asset_id, older_image_id, newer_image_id = comparison_pair
        response = client.get(f"/assets/{comparison_asset_id}/inspections/compare/report.pdf", headers=civil,
                              params={"older_image_id": older_image_id, "newer_image_id": newer_image_id})
        if response.status_code != 200 or not response.content.startswith(b"%PDF-"):
            raise AssertionError(f"Comparison PDF export did not return a PDF (HTTP {response.status_code}).")
        comparison_pdf_status = "PASS"

    print("active_database=InfraScan_validation_db")
    print("filtered_csv_civil=PASS")
    print("filtered_csv_inspector=PASS")
    print("inspector_cross_user_exclusion=PASS")
    print("legacy_viewer_export_denial=PASS")
    print("empty_and_invalid_export_filters=PASS")
    print("xlsx_six_sheets_filters_and_header_format=PASS")
    print("inspection_pdf_api=PASS")
    print(f"comparison_pdf_api={comparison_pdf_status}")
    for name, values in timings.items():
        print(f"{name}_generation_seconds=" + str(values))
finally:
    client.close()
    engine.dispose()
