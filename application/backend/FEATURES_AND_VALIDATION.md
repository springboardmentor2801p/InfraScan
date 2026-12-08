# InfraScan application features and validation

## Existing persisted workflows

The dashboard (`GET /dashboard/overview`) and analytics (`GET /analytics/damage`) aggregate saved `uploaded_images.analysis_json` and PostgreSQL asset/maintenance rows. Inspector results are limited to assigned assets/inspections. The full inspection route (`POST /images/{image_id}/inspect`) runs image quality, classification, YOLO detection, segmentation, geometry, severity, and explainability independently where model checkpoints are available; unavailable models remain explicitly unavailable.

## Reports, exports, and notifications added

- `GET /images/{image_id}/report.pdf`: generates a report from that inspection's persisted result and authorized asset; includes model summaries, detections, available original/annotated images, limitations, and page numbering. It describes AI results as preliminary.
- `GET /exports/inspections.csv` and `GET /exports/inspections.xlsx`: export persisted inspection rows visible to the caller. CSV is UTF-8 with BOM; Excel uses a formatted/filterable inspection worksheet with frozen headers.
- `GET /notifications`, `PATCH /notifications/{id}/read`, and `POST /notifications/read-all`: user-scoped in-app notification APIs.
- Processing emits deduplicated completion and high-severity alerts; unhandled processing failures emit a deduplicated failure notification. No email delivery is claimed or configured.
- Sidebar notifications poll once per minute and link to the associated saved inspection.

## Database change

Apply `backend/migrations/20261121_add_notifications.sql` to the intended validation/development PostgreSQL database before using notifications. It is additive and preserves existing data. This workspace change did not connect to or modify any database. Confirm the target database and take the normal backup before applying it.

## Setup

Install `backend/requirements-ml.txt` for optional reportlab PDF and openpyxl XLSX support. Start the API using the project's existing ASGI configuration and the frontend using `cd frontend; npm run dev`.

## Validation and limitations

- Python syntax compilation passed for `backend/main.py`, `backend/models.py`, `backend/user_models.py`, and `backend/rbac.py`.
- `npm run build` passed. Vite reports a bundle-size warning (the main JS chunk is about 641 kB).
- The Python test suite could not run because pytest is not installed in the active interpreter (`No module named pytest`). No browser acceptance or authenticated end-to-end run was performed.
- No database migration was applied and no live endpoint/download was exercised, so generated document validity and notification persistence still require validation against the confirmed isolated validation database.
- XLSX/PDF features return 503 if their documented dependencies are missing. Reports only contain saved results; they do not rerun models.


## Current acceptance evidence update — 2026-11-27/28

The historical limitations above predate the subsequent Playwright acceptance run. See `ml/outputs/browser_acceptance_20261127.md` for five-role rendered-page, route/API, logout/expiry, cross-user isolation, export, error-state and timing evidence. Current code regression status is recorded in `ml/outputs/deployment_readiness_checklist.md` and `ml/outputs/final_project_completion_status.md`. Do not treat the prior historical statement that pytest was unavailable as current: latest backend suite passed 34 tests and ML suite passed 36 tests plus 10 subtests under approved temp-file access. The live PostgreSQL report describes earlier validation-database operations and is not evidence of a database connection during the latest docs refresh.
