# InfraScan – User Manual & API Guide (Milestone 4)

## 1. System Overview
InfraScan is an end-to-end AI-powered structural crack & damage assessment platform designed for civil engineers, inspectors, infrastructure managers, and municipal authorities.

## 2. Quickstart Execution Guide

### Local Execution (Zero-Configuration Python)
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Launch the integrated FastAPI platform
python run_server.py
```
Open your browser to:
* **Interactive Responsive Portal:** `http://127.0.0.1:8000`
* **Interactive Swagger Documentation:** `http://127.0.0.1:8000/docs`

### Production Docker Container Launch
```bash
docker-compose -f Milestone_4/deployment/docker-compose.yml up --build -d
```

---

## 3. User Roles & Credentials (Pre-seeded for Demonstration)

| Role | Username | Password | Purpose & Access Level |
|---|---|---|---|
| **Administrator** | `admin` | `admin123` | Global system control, user management, audit trails, and model registry. |
| **Civil Engineer** | `civil_eng` | `engineer123` | Quantitative review, crack geometry validation, severity assessment, and report sign-off. |
| **Infrastructure Inspector** | `inspector` | `inspector123` | Field image acquisition, live quality validation, and inspection creation. |
| **Maintenance Engineer** | `maint_eng` | `maint123` | Work order execution, repair scheduling, and resolution tracking. |
| **Infrastructure Manager** | `manager` | `manager123` | Portfolio health overview, regional damage hotspots, and budget allocation. |

---

## 4. Primary REST API Endpoints

### Authentication & Access Control
* `POST /api/v1/auth/login` — Authenticate and receive JWT bearer token.
* `POST /api/v1/auth/register` — Register a new engineering user.
* `GET /api/v1/auth/me` — Retrieve active authenticated user profile.
* `POST /api/v1/auth/oauth2-mock` — Enterprise OAuth2 SSO simulated authentication.

### Asset & Inspection Management
* `GET /api/v1/assets` — Filter civil assets across 8 infrastructure types.
* `POST /api/v1/assets` — Register a new civil asset.
* `GET /api/v1/inspections` — Retrieve inspection log history.
* `POST /api/v1/inspections` — Schedule/record a structural inspection.
* `PUT /api/v1/inspections/{id}/review` — Engineering review determination (`Approved` or `Needs Engineering Review`).

### Image Ingestion & Quality Validation
* `POST /api/v1/upload` — Multipart upload with EXIF correction, rotation, cropping, and validation.
* `POST /api/v1/upload/validate-only` — Pre-flight quality verification (Laplacian blur and luminance checks).

### AI Damage Assessment & Explainability
* `POST /api/v1/analyze/{image_id}` — Complete multi-stage inference:
  1. Preprocessing (CLAHE, bilateral filter, sharpening)
  2. YOLOv8 crack localization & bounding boxes
  3. Attention U-Net segmentation mask & 1-pixel skeleton
  4. Morphological geometry extraction (length, width, density %)
  5. Crack type classification (8 morphology categories)
  6. Surface defect detection (spalling, corrosion, potholes)
  7. Multi-factor severity evaluation (Minor to Critical)
  8. Grad-CAM++ visual attention heatmap synthesis

### Geospatial Mapping & Damage Progression
* `GET /api/v1/mapping/geojson` — GeoJSON FeatureCollection for Leaflet / OpenStreetMap.
* `GET /api/v1/mapping/hotspots` — Defect density coordinate clusters.
* `GET /api/v1/progression/compare` — Comparative timeline analysis of past vs current inspection.

### Maintenance Prioritization & Work Orders
* `GET /api/v1/maintenance` — List maintenance repair tasks.
* `POST /api/v1/maintenance` — Dispatch manual work order.
* `PUT /api/v1/maintenance/{id}` — Mark repair completed or reassign.

### Automated Reports Export
* `GET /api/v1/reports/pdf/{inspection_id}` — Professional engineering PDF report with PE signature block.
* `GET /api/v1/reports/excel/{inspection_id}` — Formatted OpenPyXL multi-sheet workbook.
* `GET /api/v1/reports/csv/{inspection_id}` — Comma-separated summary row.
* `GET /api/v1/reports/json/{inspection_id}` — Full structured JSON payload.

### Telemetry & Platform Diagnostics
* `GET /api/v1/telemetry/health` — Platform health check, database latency, and storage readiness.
* `GET /api/v1/telemetry/audit` — Audit logging trail.
