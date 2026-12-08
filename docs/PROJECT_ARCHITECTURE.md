# InfraScan — System Architecture (`PROJECT_ARCHITECTURE.md`)

This document describes the actual implemented architecture of **InfraScan**, covering the frontend application, FastAPI backend, computer-vision image-processing pipeline, relational database schema, and the end-to-end lifecycle of a civil infrastructure inspection.

---

## 1. High-Level System Architecture

InfraScan uses a **monolithic, modular client-server architecture** where a single FastAPI service (`Milestone_4/api_integration/main.py`) serves both the REST API (`/api/v1/*`) and the single-page web application (`/` and `/static/app.js`).

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (Browser)"]
        UI["HTML5 + Tailwind CSS + Vanilla JS\n(frontend/templates/index.html & static/app.js)"]
        Charts["Chart.js Dashboards & Progression Charts"]
        GIS["Leaflet.js + OpenStreetMap GIS Map"]
        Canvas["HTML5 Scale Calibration Canvas & Comparison Slider"]
    end

    subgraph Backend["FastAPI Backend (Milestone_4/api_integration/main.py)"]
        Auth["Auth & Strict RBAC\n(JWT + Bcrypt + require_roles)"]
        Routes["REST Routers\n(/auth, /admin, /assets, /inspections, /upload,\n/analyze, /dashboards, /maintenance, /reports,\n/mapping, /progression, /notifications, /models)"]
        Dash["5 Role Dashboard Services"]
        Rep["Report Engine\n(ReportLab PDF, OpenPyXL, CSV, JSON)"]
        Alert["Event Notification Engine"]
    end

    subgraph Vision["Image Processing & Vision Pipeline (OpenCV / NumPy / SciPy)"]
        Val["1. Optical Validation & Quality Checks\n(validator.py)"]
        Prep["2. Preprocessing Pipeline\n(CLAHE, Bilateral Filter, Unsharp Mask)"]
        Det["3. Crack Localization & NMS\n(yolo_detector.py)"]
        Seg["4. Crack Segmentation & Skeleton\n(unet_segmentor.py)"]
        Geom["5. Geometry & Morphology\n(geometry_engine.py & classifier.py)"]
        Surf["6. Multi-Class Surface Defects\n(defect_detector.py)"]
        Sev["7. ACI 224R-01 Severity & Priority\n(severity_engine.py)"]
        XAI["8. Gradient Saliency / Heatmap Overlays\n(gradcam_engine.py)"]
    end

    subgraph Storage["Persistence Layer"]
        DB[("SQLite Database\n(infrascan.db via SQLAlchemy ORM)\n14 Relational Tables")]
        FS[("Local File Storage\n/uploads & /reports")]
    end

    Client <-->|"HTTP / JSON / JWT Bearer / Multipart"| Backend
    Routes --> Auth
    Routes --> Dash
    Routes --> Rep
    Routes --> Alert
    Routes --> Val
    Val --> Prep --> Det --> Seg --> Geom --> Surf --> Sev --> XAI
    Backend <--> DB
    Backend <--> FS
```

---

## 2. Frontend Architecture

- **Location:** [`frontend/templates/index.html`](../frontend/templates/index.html) and [`frontend/static/app.js`](../frontend/static/app.js)
- **Styling & Libraries:** Tailwind CSS (CDN), Font Awesome icons, Chart.js (doughnut and bar charts), and Leaflet.js (interactive OpenStreetMap rendering).
- **Session & Role Initialization:**
  1. Unauthenticated visitors see only the Sign In / Create Account portal (`#auth-section`).
  2. Upon login (`POST /api/v1/auth/login`), the JWT token is stored in `localStorage` and attached as `Authorization: Bearer <token>` via `apiFetch()`.
  3. On login and on every page reload (`DOMContentLoaded`), the frontend verifies the token via `GET /api/v1/auth/me` and fetches the user's authoritative role and module permissions from `GET /api/v1/auth/me/permissions`.
  4. `fetchAndApplyRolePermissions()` dynamically builds the **role-themed left sidebar** containing **only permitted modules**, hides restricted buttons (e.g., *Register New Asset*, *Engineer Sign-Off*, *Bulk Exports*, *Admin Controls*), and activates the user's dedicated dashboard view (`#dash-view-inspector`, `#dash-view-engineer`, `#dash-view-maintenance`, `#dash-view-manager`, or `#dash-view-admin`).
  5. **Route Guard:** `switchTab()` and a `hashchange` listener intercept direct URL hash navigation (e.g., `#admin` or `#models`); unauthorized attempts are blocked with an HTTP 403 restriction banner and redirected back to `#dashboard`.
- **Authenticated Downloads:** All report exports (`PDF`, `Excel`, `CSV`, `JSON`, and bulk portfolio ledgers) are fetched via `downloadReportWithAuth()` using the JWT header and saved via browser Blob URLs.

---

## 3. Backend Architecture (FastAPI)

- **Unified Entry Point:** [`Milestone_4/api_integration/main.py`](../Milestone_4/api_integration/main.py) (launched via [`run_server.py`](../run_server.py) on port `8000`).
- **Modular Router Layout:**
  - `Milestone_1/auth_module/auth_routes.py` — `auth_router` (`/api/v1/auth/*`) and `admin_router` (`/api/v1/admin/*`)
  - `Milestone_1/asset_management/asset_routes.py` — `/api/v1/assets/*`
  - `Milestone_1/asset_management/inspection_routes.py` — `/api/v1/inspections/*`
  - `Milestone_1/upload_validation/upload_routes.py` — `/api/v1/upload/*`
  - `Milestone_4/api_integration/main.py` — AI analysis (`/analyze/{image_id}`), quality/calibration/pipeline/augmentations/metadata, mapping, progression, analytics, maintenance, 5 role dashboards, reports, notifications, model registry, health (`/health`, `/api/v1/telemetry/health`), and audit logs (`/api/v1/telemetry/audit`).
- **Security & RBAC Enforcement:**
  - `get_current_user` validates the JWT signature and checks `user.is_active` in SQLite (returning HTTP `401` on missing/expired/invalid tokens).
  - `require_roles([...])` enforces role permissions per route (returning HTTP `403` for unauthorized roles; `Administrator` has global access).
  - **Row-Level Scoping:** `Infrastructure Inspector` queries to `/api/v1/inspections`, `/upload`, `/analyze`, and single-inspection report exports are restricted to records where `Inspection.inspector_id == current_user.id`. `Maintenance Engineer` queries to `/api/v1/maintenance` are scoped to tasks assigned to them or unassigned pending tasks.

---

## 4. Image-Processing & Damage Analysis Pipeline

When `POST /api/v1/analyze/{image_id}` is called, the backend executes a deterministic, multi-stage computer-vision pipeline using singleton engine instances initialized once at startup:

1. **Image Validation & Pre-Flight Quality (`Milestone_1/upload_validation/validator.py`)**
   - Checks allowed formats (`.jpg`, `.jpeg`, `.png`, `.bmp`, `.tiff`, `.webp`), max file size (`25 MB`), and minimum resolution (`224×224`).
   - Computes Laplacian variance blur score (`threshold: 100.0`), mean luminance (`threshold: 45.0`), RMS contrast, and MAD-based noise estimate.
2. **Optical Preprocessing (`Milestone_2/preprocessing_engine/preprocessing_pipeline.py`)**
   - Standardizes working resolution to `640×640` (`INTER_AREA`), applies edge-preserving bilateral filtering (`d=9`), LAB-space CLAHE (`clipLimit=2.5`, `8×8` tiles), unsharp mask sharpening, and `[0, 1]` normalization.
3. **Crack Localization (`Milestone_2/crack_detection/yolo_detector.py`)**
   - Converts to grayscale, applies Gaussian blur + `15×15` morphological black-hat transform, adaptive Gaussian thresholding, median denoising, contour filtering by area & circularity, and `cv2.dnn.NMSBoxes` Non-Maximum Suppression to emit bounding boxes and contrast-derived confidence scores.
4. **Crack Segmentation & Skeletonization (`Milestone_2/crack_segmentation/unet_segmentor.py`)**
   - Fuses `11×11` black-hat response (`0.7`) with negative Laplacian boundary response (`0.3`), thresholds into a binary mask, filters connected components `< 30 px`, and extracts a 1-pixel morphological skeleton (`extract_skeleton_morphology`).
5. **Crack Geometry & Calibration (`Milestone_2/geometry_extraction/geometry_engine.py`)**
   - Uses Euclidean distance transform (`cv2.distanceTransform`) on the binary mask along the skeleton to compute pixel length, max/average width, PCA/contour orientation angle, branching junction nodes, and `Crack Density = (Crack Area / Inspected Surface Area) × 100`.
   - Converts pixel dimensions to millimeters (`mm`) and area (`cm²`) when calibrated (`mm_per_pixel` provided via query or point-to-point calibration canvas); otherwise explicitly marks measurements as uncalibrated pixel estimates.
6. **Crack Morphology Classification (`Milestone_2/crack_classification/classifier.py`)**
   - Classifies detected fissures into 8 civil categories (*Longitudinal, Transverse, Diagonal, Vertical, Horizontal, Alligator/map, Hairline, Random/irregular*) using orientation angle, branching node count, and crack width rules.
7. **Multi-Class Surface Defect Detection (`Milestone_3/surface_damage_engine/defect_detector.py`)**
   - Analyzes HSV rust hue ranges (*Surface corrosion*), dark cavity contours + circularity + Hough-line rebar detection (*Concrete spalling, Potholes, Exposed reinforcement*), vertical Sobel streaks (*Water leakage/staining*), and localized Laplacian texture roughness (*Surface deterioration, Material erosion*).
8. **Damage Severity & Maintenance Prioritization (`Milestone_3/severity_assessment/severity_engine.py` & `workflow_engine.py`)**
   - Scores damage (`0–100`) using ACI 224R-01 width thresholds (`< 0.30 mm`, `0.30–1.00 mm`, `1.00–2.50 mm`, `> 2.50 mm`), crack density, branching junctions, and secondary defects.
   - Maps to severity (`No Visible Damage`, `Minor`, `Moderate`, `Severe`, `Critical`) and priority (`Routine Monitoring` to `Urgent Engineering Review`), updating the asset's `condition_score` and auto-creating a `MaintenanceTask` for Severe/Critical cases.
9. **Visual Saliency & Artifact Generation (`Milestone_3/explainable_ai/gradcam_engine.py`)**
   - Computes higher-order spatial derivative saliency (1st, 2nd, and 3rd-order Sobel/Laplacian weighting modulated by the segmentation mask and bounding boxes), aligns coordinates back to the original image dimensions (including 4K inputs), and saves 5 derivative files to `uploads/`: `prep_*`, `mask_*`, `overlay_*`, `gradcam_*`, and `heatmap_*`.

---

## 5. Database Architecture

Defined in [`shared/database/models.py`](../shared/database/models.py) and managed by [`shared/database/db.py`](../shared/database/db.py) (SQLite `infrascan.db` by default, with automatic safe `ALTER TABLE` migrations on startup):

| # | Table Name | Purpose | Key Relationships |
| :-: | :--- | :--- | :--- |
| 1 | `users` | User accounts, bcrypt hashes, role, department, `is_active` | 1:N `inspections`, `maintenance_tasks`, `notifications`, `audit_logs` |
| 2 | `role_permissions` | Persisted per-role allowed UI modules & boolean capabilities | Keyed by unique `role_name` (5 roles) |
| 3 | `infrastructure_assets` | Civil structures across 8 types, GPS (`lat`/`lon`), `condition_score` | 1:N `inspections`, `maintenance_tasks` |
| 4 | `inspections` | Inspection events, date, weather, `status`, `review_status`, `notes` | N:1 `infrastructure_assets`, `users` (inspector & reviewer); 1:N `inspection_images`, `inspection_reports` |
| 5 | `inspection_images` | Uploaded file metadata, blur/brightness scores, scale calibration (`is_calibrated`, `mm_per_pixel`) | N:1 `inspections`; 1:1 `analysis_results` |
| 6 | `analysis_results` | Crack flag, confidence, paths to derivative images, `execution_time_ms` | 1:1 `inspection_images`; 1:N `detected_cracks`, `surface_damage_defects`; 1:1 `damage_severity_assessments` |
| 7 | `detected_cracks` | Bounding boxes, crack type, px & mm length/width, orientation, branching nodes | N:1 `analysis_results` |
| 8 | `surface_damage_defects` | Non-crack defects (spalling, corrosion, potholes, rebar), bbox, `area_cm2` | N:1 `analysis_results` |
| 9 | `damage_severity_assessments` | Overall severity, crack density %, damage score, priority, engineering rationale | 1:1 `analysis_results` |
| 10 | `maintenance_tasks` | Repair work orders, SLA `deadline`, `status`, `resolution_notes`, `resolved_at` | N:1 `infrastructure_assets`, `inspections`, `users` |
| 11 | `notifications` | User-scoped alerts with 5 alert levels, event type, `is_read` | N:1 `users` |
| 12 | `inspection_reports` | Catalog of generated PDF/Excel/CSV reports, file paths, sizes | N:1 `inspections`, `users` |
| 13 | `audit_logs` | Security and operational events (logins, asset/user/permission/review/maintenance updates) | N:1 `users` |
| 14 | `model_versions` | Model registry catalog (names, versions, benchmark metadata, `is_active`) | Referenced by `analysis_results` |

---

## 6. How an Inspection Moves Through the Application

```mermaid
sequenceDiagram
    actor Inspector
    actor Engineer as Civil Engineer
    actor Maint as Maintenance Engineer
    participant API as FastAPI Backend
    participant CV as Vision Pipeline
    participant DB as SQLite & /uploads

    Inspector->>API: 1. POST /api/v1/inspections (select asset)
    API->>DB: Create Inspection (review_status='Pending') + Notification
    Inspector->>API: 2. POST /api/v1/upload (image file)
    API->>CV: Validate format, size, resolution, blur, brightness
    API->>DB: Save image to /uploads & record InspectionImage
    Inspector->>API: 3. POST /api/v1/analyze/{image_id}
    API->>CV: Preprocess → Detect → Segment → Geometry → Surface Defects → Severity → Saliency
    CV-->>API: Masks, BBoxes, Geometry, Severity, Overlays
    API->>DB: Persist AnalysisResult, DetectedCrack, Severity, update Asset condition_score
    opt Severity is Severe or Critical
        API->>DB: Auto-create MaintenanceTask (assigned to Maintenance Engineer) + Critical Alerts
    end
    Inspector->>API: 4. Optional POST /api/v1/inspections/{image_id}/calibrate
    API->>DB: Recalculate length_mm / width_mm using reference mm/px
    Engineer->>API: 5. GET /api/v1/dashboards/engineer & inspect AI Visualizer
    Engineer->>API: 6. PUT /api/v1/inspections/{id}/review (Approved / Notes)
    API->>DB: Update review_status, log AuditLog, notify Inspector
    Maint->>API: 7. PUT /api/v1/maintenance/{task_id} (In Progress / Completed + Repair Notes)
    API->>DB: Update work order & record resolved_at
    Engineer->>API: 8. GET /api/v1/reports/pdf|excel|csv/{id}
    API->>DB: Generate report with embedded images, log InspectionReport, stream file
```
