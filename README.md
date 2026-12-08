# InfraScan — AI-Powered Crack & Damage Assessment for Civil Infrastructure

**InfraScan** is a full-stack web platform for civil infrastructure inspection, crack and surface-damage analysis, quantitative crack geometry estimation, role-based workflow management, geospatial mapping, maintenance prioritization, and automated engineering report generation.

> [!NOTE]
> **Implementation Transparency for Faculty Review**
> This repository contains a complete, locally runnable FastAPI + HTML/JavaScript web application covering Milestones 1–4 (authentication, strict 5-role RBAC, asset and inspection management, image validation, preprocessing, computer-vision crack/defect analysis, interactive calibration, geospatial mapping, historical progression comparison, maintenance work orders, notifications, and PDF/Excel/CSV/JSON reporting).
>
> The current inference pipeline is implemented using **deterministic computer vision and image-processing algorithms (OpenCV, NumPy, SciPy)** rather than locally trained deep-learning weight files. Public datasets (SDNET2018, Concrete Crack Images for Classification, RDD2022, CrackForest, and CRACK500) are **catalogued as metadata references** for future deep-learning training; they are **not** bundled in this repository and were **not** used to train local `.pt` weights. See [`docs/DATASET.md`](docs/DATASET.md) and [`docs/IMPLEMENTATION.md`](docs/IMPLEMENTATION.md) for full details.

---

## Documentation Index

- **[`docs/DATASET.md`](docs/DATASET.md)** — Complete audit of the 5 public datasets referenced in `dataset_catalog.py` (verified sources, URLs, authors/institutions, licenses, and actual usage status) plus local synthetic/test imagery.
- **[`docs/PROJECT_ARCHITECTURE.md`](docs/PROJECT_ARCHITECTURE.md)** — System architecture covering frontend, FastAPI backend, image-processing pipeline, SQLite/SQLAlchemy database schema, and end-to-end inspection data flow.
- **[`docs/IMPLEMENTATION.md`](docs/IMPLEMENTATION.md)** — Detailed breakdown of all modules actually implemented in code versus planned/future features.

---

## 1. Project Objectives

1. Standardize digital civil infrastructure inspections across **8 target infrastructure categories**: *Buildings, Bridges, Roads, Tunnels, Dams, Concrete structures, Retaining walls,* and *Industrial structures*.
2. Enforce **role-based access control (RBAC)** across 5 operational personas (*Infrastructure Inspector, Civil Engineer, Maintenance Engineer, Infrastructure Manager,* and *Administrator*) at both the UI and API levels.
3. Automate image pre-flight quality assessment (format, size, resolution, Laplacian blur, brightness, contrast, noise) and optical preprocessing (CLAHE, bilateral filtering, unsharp masking).
4. Detect and segment surface cracks and secondary defects, extract crack geometry (pixel and calibrated millimeter length/width, orientation, branching junctions, surface density), and generate visual attention heatmaps.
5. Support engineering review sign-off, ACI 224R-01 rule-based severity scoring, geospatial visualization, historical progression comparison, maintenance work-order tracking, notifications, and multi-format report exports (PDF, Excel, CSV, JSON).

---

## 2. Key Features Implemented

### Core Operational Platform
- **Authentication & Strict 5-Role RBAC:** JWT authentication, bcrypt password hashing, per-role dashboards, dynamically scoped sidebar navigation, frontend route guards, and FastAPI HTTP `401`/`403` enforcement.
- **Role-Specific Dashboards:** Five distinct dashboards (`Infrastructure Inspector`, `Civil Engineer`, `Maintenance Engineer`, `Infrastructure Manager`, `Administrator`) backed by live SQLite queries.
- **Infrastructure Asset Registry:** Full CRUD (role-gated) for civil assets with GPS coordinates, construction year, material type, department, and condition score.
- **Image Ingestion & Quality Assessment:** Multipart uploads (`.jpg`, `.jpeg`, `.png`, `.bmp`, `.tiff`, `.webp`), rotation/cropping, duplicate hash checks, and a 7-parameter optical quality report.

### Inspection Analysis & Visualization
- **Computer-Vision Analysis Pipeline:**
  - Preprocessing (`CLAHE`, bilateral filter, unsharp masking, 7 optical augmentation previews)
  - Crack localization with bounding boxes & Non-Maximum Suppression (NMS)
  - Binary crack segmentation mask & 1-pixel morphological skeleton extraction
  - Crack geometry estimation (length, max/avg width, orientation, branching nodes, crack density %)
  - Rule-based crack morphology classification (8 categories)
  - Multi-class surface defect detection (corrosion, spalling, potholes, exposed reinforcement, moisture streaks, surface deterioration)
  - Multi-scale gradient saliency / Grad-CAM++-inspired attention heatmap overlays
- **Interactive AI Visualizer (8 Sub-Views):** 4-Way Grid, Draggable Comparison Slider, Explainable AI Opacity Viewer, Point-to-Point Scale Calibration Canvas (`mm/px`), Quality Checks, 11-Stage Pipeline Telemetry, Data Augmentations, and Inspection Metadata.
- **Geospatial Mapping & Progression:** Interactive Leaflet / OpenStreetMap map with severity-colored markers and damage hotspots, plus multi-inspection temporal growth comparison charts.

### Governance, Reporting & Testing
- **Civil Engineer Review Workflow:** Approve or flag inspections (`Approved` / `Needs Engineering Review`) with structural notes recorded to the database and audit trail.
- **Maintenance Prioritization & Work Orders:** Auto-dispatched work orders for Severe/Critical findings, SLA deadlines, status updates (`Pending`, `Assigned`, `In Progress`, `Completed`), and repair notes.
- **Automated Reporting Center:** Single-inspection **PDF** (with embedded imagery and PE sign-off block), multi-sheet **Excel (`.xlsx`)**, **CSV**, and **JSON**, plus multi-inspection **Portfolio Bulk Excel/CSV** exports.
- **Event-Driven Notifications:** 5 alert levels (*Informational, Low, Medium, High, Critical*) triggered on inspection creation, analysis completion, damage detection, severe findings, reviews, maintenance assignment/deadlines, and report generation.
- **Administrator Governance Panel:** User account creation, role assignment, account activation/deactivation, database-backed Role Permissions Matrix, searchable Security Audit Logs, Model Registry status toggles, and System Settings.
- **Automated Test Suite:** 77 unit, API, end-to-end, geospatial, inference, and 5-role RBAC security tests (`unittest` + FastAPI `TestClient`).

---

## 3. Technologies Used

| Layer | Technologies Actually Used in This Codebase |
| :--- | :--- |
| **Backend API** | Python 3.10+, FastAPI, Uvicorn, Pydantic v2, PyJWT, bcrypt, python-multipart |
| **Database & ORM** | SQLite (default local `infrascan.db`), SQLAlchemy 2.0 ORM (`psycopg2-binary` included for optional PostgreSQL) |
| **Image Processing & Vision** | OpenCV (`opencv-python-headless`), NumPy, SciPy, Pillow, scikit-learn |
| **Reporting & Data Export** | ReportLab (PDF), OpenPyXL (`.xlsx`), Python `csv`, Pandas, Matplotlib |
| **Frontend (SPA)** | HTML5, Tailwind CSS (CDN), Vanilla JavaScript (`frontend/static/app.js`), Font Awesome, Chart.js, Leaflet.js |
| **Testing & Containers** | Python `unittest`, FastAPI `TestClient` (`httpx`), Docker (`Dockerfile`, `docker-compose.yml`), Render (`render.yaml`) |

> *Note: PyTorch, Ultralytics YOLO, and Hugging Face Transformers are **not** installed in `requirements.txt` and are planned for future deep-learning training phases.*

---

## 4. Project Structure

```text
InfraScanProject/
├── README.md                         # Project overview & setup guide (this file)
├── LICENSE                           # MIT License
├── requirements.txt                  # Python dependencies
├── run_server.py                     # Local Uvicorn entry point (port 8000)
├── Start_InfraScan.bat               # Windows one-click launch script
├── Dockerfile / docker-compose.yml   # Container configuration
├── render.yaml / Procfile            # Cloud hosting configuration
├── docs/                             # Faculty submission documentation
│   ├── DATASET.md                    # Verified public dataset catalog & local data audit
│   ├── PROJECT_ARCHITECTURE.md       # System architecture & inspection lifecycle
│   └── IMPLEMENTATION.md             # Implemented vs. planned feature breakdown
├── frontend/
│   ├── templates/index.html          # Single-page web UI (all 5 role dashboards & modules)
│   └── static/app.js                 # Frontend state, RBAC sidebar/guards, charts & API client
├── shared/
│   ├── config/settings.py            # Environment settings & thresholds
│   ├── database/db.py                # SQLAlchemy engine, session & SQLite migrations
│   ├── database/models.py            # 14 relational tables (Users, Assets, Inspections, etc.)
│   ├── schemas/schemas.py            # Pydantic request/response schemas
│   ├── sample_data/seed_data.py      # Initial 5 role accounts, 8 assets & 3 synthetic sample images
│   └── utils/image_utils.py          # Skeletonization & crack geometry helpers
├── Milestone_1/
│   ├── auth_module/                  # JWT auth, bcrypt security, RBAC & Admin endpoints
│   ├── asset_management/             # Infrastructure asset & inspection CRUD/review routes
│   ├── upload_validation/            # File upload, EXIF/crop/rotate & optical quality checks
│   ├── dataset_analysis/             # Public dataset reference catalog & synthetic EDA profile
│   └── tests/                        # Milestone 1 & auth integration tests
├── Milestone_2/
│   ├── preprocessing_engine/         # CLAHE, bilateral filter, sharpening, tiling & augmentations
│   ├── crack_detection/              # Morphological + contour + NMS crack localizer
│   ├── crack_segmentation/           # Binary fissure mask & skeleton generator
│   ├── crack_classification/         # 8-category geometric crack morphology classifier
│   ├── geometry_extraction/          # Distance transform & calibrated/uncalibrated metrics
│   ├── evaluation/                   # Dice/IoU metric functions & reference benchmark tables
│   └── tests/                        # Milestone 2 unit tests
├── Milestone_3/
│   ├── advanced_ai_engine/           # OpenCV/SciPy feature, attention-mask & multi-defect engines
│   ├── surface_damage_engine/        # Multi-class surface defect detector (corrosion, spalling, etc.)
│   ├── severity_assessment/          # ACI 224R-01 rule-based severity & priority scoring
│   ├── explainable_ai/               # Gradient saliency / Grad-CAM++-inspired heatmaps
│   ├── damage_mapping/               # GeoJSON generator & hotspot intensity calculator
│   ├── historical_progression/       # Temporal growth deltas & monthly progression rates
│   ├── maintenance_prioritization/   # Multi-factor priority matrix & auto work-order dispatch
│   ├── damage_analytics/             # Portfolio-wide SQL analytics
│   └── tests/                        # Milestone 3 unit tests
└── Milestone_4/
    ├── api_integration/main.py       # Unified FastAPI application gateway (50 routes)
    ├── dashboards/                   # 5 role-specific dashboard aggregation services
    ├── reporting_system/             # PDF, Excel, CSV, JSON & bulk portfolio exporters
    ├── notification_system/          # Event-driven notification engine (5 severity tiers)
    ├── monitoring_logging/           # Health probe, audit queries & structured JSON logger
    └── tests/                        # E2E, API, inference, geospatial, security & 5-role RBAC tests
```

---

## 5. Installation Steps

### Prerequisites
- **Python 3.10+** (tested on Python 3.11 and Python 3.14 on Windows 11)
- `pip` package manager
- Modern web browser (Chrome, Edge, Firefox)

### Step-by-Step Setup

1. **Clone the repository and enter the project directory:**
   ```bash
   git clone <your-github-repo-url>
   cd InfraScanProject
   ```

2. **Create and activate a virtual environment (recommended):**
   ```powershell
   # Windows PowerShell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   ```bash
   # macOS / Linux
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables (optional):**
   Copy `.env.example` to `.env` and adjust `SECRET_KEY` or `DATABASE_URL` if needed. By default, InfraScan uses a zero-configuration local SQLite database (`infrascan.db`).

---

## 6. How to Run the Backend and Frontend

InfraScan serves **both the FastAPI REST API backend and the web frontend** from a single integrated Uvicorn server (no separate `npm` build server is required).

### Option A: Run Directly with Python
```bash
python run_server.py
```
*(On Windows, you can also double-click `Start_InfraScan.bat`.)*

### Option B: Run with Uvicorn Directly
```bash
uvicorn Milestone_4.api_integration.main:app --host 0.0.0.0 --port 8000
```

### Option C: Run with Docker Compose
```bash
docker-compose up --build -d
```

### Access URLs
- **Web Application (Frontend):** http://localhost:8000/
- **Interactive API Docs (Swagger UI):** http://localhost:8000/docs
- **Health Check Endpoint:** http://localhost:8000/health

---

## 7. Usage Instructions & Seeded Role Accounts

On first startup, `seed_data.py` automatically creates the SQLite tables, 5 role accounts, 8 civil infrastructure assets, default RBAC role permissions, and 3 synthetic sample images in `uploads/`.

### Seeded Accounts for Testing All 5 Roles

| Role | Username | Password | Accessible Interface & Key Capabilities |
| :--- | :--- | :--- | :--- |
| **Infrastructure Inspector** | `inspector` | `inspector123` | Own assigned inspections only, assigned assets, create inspection & upload images, view own AI results. |
| **Civil Engineer** | `civil_eng` | `engineer123` | Engineering review queue, AI analysis & geometry inspection, record PE approval/comments, progression, map, engineering reports. |
| **Maintenance Engineer** | `maint_eng` | `maint123` | Assigned repair work orders, update repair status (`Pending` → `In Progress` → `Completed`), record maintenance notes, scan 72h deadlines, map. |
| **Infrastructure Manager** | `manager` | `manager123` | Portfolio health KPIs, severity & monthly trend charts, maintenance progress, geographic hotspots, asset CRUD, departmental & bulk reports. |
| **Administrator** | `admin` | `admin123` | Full access to all 10 modules including User Management, Role Permissions Matrix, System Audit Logs, Model Registry toggles, and System Settings. |

### Typical Inspection Walkthrough
1. Sign in as **`inspector`** (`inspector123`), open **New Inspection & Upload**, select an asset, upload an image (or use a sample from `uploads/`), and run analysis.
2. Inspect the outputs in **My AI Results** (4-Way Grid, Comparison Slider, Heatmap Opacity, Point-to-Point Calibration Canvas, Quality Checks, 11-Stage Pipeline).
3. Log out and sign in as **`civil_eng`** (`engineer123`) to review the pending inspection, record PE comments, and export PDF/Excel/CSV reports.
4. Sign in as **`maint_eng`** (`maint123`) to update auto-generated Severe/Critical work orders and log completed repair notes.
5. Sign in as **`manager`** (`manager123`) for portfolio analytics and bulk exports, or **`admin`** (`admin123`) for user, role-permission, and audit-log governance.

---

## 8. Running Automated Tests

Run all 77 unit, integration, end-to-end, geospatial, inference, and 5-role RBAC security tests from the parent directory or project root:

```bash
# From inside InfraScanProject/
python -m unittest discover -t . -s . -p "test_*.py"
```

To run only the 5-role RBAC security test suite:
```bash
python -m unittest Milestone_4.tests.test_rbac_all_roles
```

---

## 9. License

This project is released under the **MIT License** — see [`LICENSE`](LICENSE) for details. Third-party public datasets referenced in [`docs/DATASET.md`](docs/DATASET.md) retain their own respective licenses.
