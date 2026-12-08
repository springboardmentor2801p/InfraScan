# InfraScan – AI-Powered Crack \& Damage Assessment for Civil Infrastructure

**InfraScan** is a full-stack, role-governed structural inspection and defect analysis platform built for civil infrastructure assets—including **Bridges**, **Roads**, **Buildings**, **Tunnels**, **Dams**, **Concrete Structures**, **Retaining Walls**, and **Industrial Structures**. It integrates automated image quality gating, non-destructive computer vision preprocessing, asset-aware PyTorch/YOLOv8 inference, morphological crack geometry extraction, Gradient-weighted Class Activation Mapping (Grad-CAM), ACI 224R-01 severity criteria, five-role Role-Based Access Control (RBAC), maintenance work-order tracking, multi-format engineering reporting, Docker Compose containerization, and an isolated optional assistant (**InfraBot**).

\---

## Table of Contents

1. [Project Title and Overview](#1-project-title-and-overview)
2. [Problem Statement](#2-problem-statement)
3. [Project Objectives](#3-project-objectives)
4. [Key Features](#4-key-features)
5. [Technologies and Tools Used](#5-technologies-and-tools-used)
6. [System Architecture](#6-system-architecture)
7. [Project Directory Structure](#7-project-directory-structure)
8. [Datasets Used](#8-datasets-used)
9. [Data Preprocessing](#9-data-preprocessing)
10. [AI/ML Models and Their Responsibilities](#10-aiml-models-and-their-responsibilities)
11. [Asset-Aware AI Model Routing](#11-asset-aware-ai-model-routing)
12. [Five User Roles and Their Responsibilities](#12-five-user-roles-and-their-responsibilities)
13. [Frontend Architecture](#13-frontend-architecture)
14. [Backend Architecture](#14-backend-architecture)
15. [Database Design](#15-database-design)
16. [Inspection and Damage Assessment Workflow](#16-inspection-and-damage-assessment-workflow)
17. [Crack Detection, Segmentation, and Measurement](#17-crack-detection-segmentation-and-measurement)
18. [InfraBot – Optional AI Assistant](#18-infrabot--optional-ai-assistant)
19. [Installation and Setup Instructions](#19-installation-and-setup-instructions)
20. [How to Run the Application](#20-how-to-run-the-application)
21. [Testing and Evaluation Results](#21-testing-and-evaluation-results)
22. [Model Performance Metrics](#22-model-performance-metrics)
23. [Screenshots](#23-screenshots)
24. [Limitations](#24-limitations)
25. [Future Enhancements](#25-future-enhancements)
26. [Conclusion](#26-conclusion)
27. [Developer Information](#27-developer-information)

\---

## 1\. Project Title and Overview

InfraScan transitions civil infrastructure visual auditing from subjective manual field logs to an auditable computer-vision-assisted decision-support workflow. Automated neural predictions (bounding boxes, segmentation pixel masks, and binary crack classifications) and quantitative measurements are strictly scoped as **preliminary engineering triage aids** that require licensed **Civil Engineer (PE)** verification before final sign-off.

\---

## 2\. Problem Statement

Conventional infrastructure inspection programs face five recurring technical and operational challenges:

1. **Subjective Visual Logging:** Manual crack estimation varies across inspectors and exposes personnel to roadside, tunnel, and bridge-pier hazards.
2. **Lack of Scale Traceability:** Treating raw pixel widths as physical millimeters without optical scale calibration creates unreliable severity grades.
3. **Asphalt vs. Concrete Domain Gap:** Road pavement distress (longitudinal cracks, transverse cracks, alligator cracking, potholes) differs visually from reinforced concrete bridge or tunnel cracks, degrading single-model generalization.
4. **Opaque Model Decisions \& Data Integrity Risks:** Black-box classifiers without spatial attribution reduce engineering trust, while blurry, poorly lit, EXIF-rotated, or duplicate images degrade inference reliability.
5. **Fragmented Role Accountability:** Field capture, engineering PE review, repair crew execution, asset management, and AI model governance require strict access boundaries and immutable audit trails.

\---

## 3\. Project Objectives

1. **Automated Crack Classification, Detection \& Segmentation:** Combine dedicated binary classification, bounding-box localization, and pixel-level segmentation models rather than conflating their outputs.
2. **Image Quality Gating \& Non-Destructive Preprocessing:** Validate resolution, sharpness (Laplacian variance), luminance, contrast, EXIF orientation, and perceptual duplicates before running AI inference.
3. **Asset-Aware Model Routing:** Automatically dispatch road distress models (`RDD2022`) for road/pavement assets and concrete crack models for bridges, tunnels, walls, buildings, dams, and industrial structures.
4. **Forensic Crack Geometry \& Calibration Safety:** Extract length, mean/max width, density, orientation, and branching counts in pixel units (`px`) by default, converting to metric millimeters (`mm`) only when a positive physical scale (`mm/px`) is supplied.
5. **Explainability \& Engineering Review Governance:** Provide Grad-CAM attribution overlays, ACI 224R-01 severity bands, five-role RBAC enforcement, work-order repair verification, historical scan comparison, and four-format report exports.

\---

## 4\. Key Features

### Implemented Features

* **Five-Role JWT Authentication \& RBAC:** bcrypt password hashing, 8-hour HS256 JWT tokens, Agency Authorization Key guard on privileged registration, password reset flow, and dual-layer UI/API permission enforcement across `CIVIL\\\_ENGINEER`, `INSPECTOR`, `MAINTENANCE\\\_ENGINEER`, `MANAGER`, and `ADMIN`.
* **Asset Inventory \& Geospatial Damage Map:** Full asset CRUD (`POST`/`PUT`/`DELETE` scoped by role), coordinate range validation (`lat` in `\\\[-90, 90]`, `lon` in `\\\[-180, 180]`), and interactive Leaflet GIS pins colored by asset condition.
* **Image Quality Gate \& Non-Destructive Preprocessing:** Pillow EXIF orientation transpose, SHA-256 \& 64-bit dHash duplicate checking, Laplacian blur rejection/warnings, luminance/contrast scoring, ROI crop, rotation, 4-point perspective correction, LAB shadow reduction, CLAHE preview, and 512x512 sliding-window tiling.
* **Asset-Aware Multi-Model AI Pipeline:** Automatic road vs. concrete routing across PyTorch classifiers (`ResNet18`, `4-Stage CNN`), segmentation (`CrackUNet`), and `YOLOv8n` detectors (`RDD2022` \& `General Civil`).
* **Explainable AI (Grad-CAM):** PyTorch forward/backward hooks on ResNet18 `Conv2d` layers producing JET heatmap overlays, focus sector labels, peak `(x, y)` coordinates, and salient area percentages.
* **Crack Geometry \& Severity Engine:** Morphological centerline skeletonization, Euclidean distance transforms, `cv2.fitEllipse` orientation pattern tagging, 8-neighbor branching counts, strict `mm` vs. `px` separation, and ACI 224R-01 / surface-density preliminary severity grades.
* **Inspection Review, Historical Progression \& Work Orders:** Single-record PE review sign-off (`PUT /api/inspections/{id}/review`), same-asset historical comparison (`GET /api/inspections/compare`) with scale/resolution mismatch warnings, and maintenance task lifecycle tracking with materials, equipment, actual USD costs, and post-repair photo uploads (`POST /api/maintenance/{task\\\_id}/repair-photo`).
* **AI Model Registry \& Audit Telemetry:** Empirical benchmark matrix, Admin-gated model `validate`, `promote`, and `rollback` endpoints, `AuditLog` tracking, notifications tray, and live SQLite latency telemetry (`/api/audit/system-health`).
* **Multi-Format Compliance Reporting:** Printable PDF inspection reports, formatted Excel (`.xls`), CSV, and JSON exports, plus composite YOLO + U-Net PNG overlay export.
* **Optional Isolated InfraBot Assistant:** Decoupled `/api/infrabot/\\\*` service with offline intent classification, Admin runtime toggle, and zero dependencies on core database tables or AI checkpoints.

### Partially Implemented Features

* **Cloud Hosting \& Managed Infrastructure:** Containerized Dockerfiles (`Dockerfile`, `backend/Dockerfile`), `.env.example`, `deploy/cloudrun-backend.yaml`, and `deploy/CLOUD\\\_DEPLOYMENT\\\_GUIDE.md` are prepared in the repository, while live cloud provisioning and managed PostgreSQL/object storage remain undeployed externally.
* **Automated Regression Re-Verification After Latest InfraBot Edits:** Earlier full-stack verification (`13/13` master test suites, Vite build, and live Docker Chromium walkthroughs) passed on December 4, 2026; `tests/test\\\_infrabot.py` (authored December 7, 2026) is added and registered in `tests/run\\\_all\\\_tests.py` and awaits final execution.

### Planned Features

* GPU-cluster retraining of `YOLOv8n` (RDD2022 and concrete crack) and segmentation models across extended epochs.
* Automated fiducial marker detection (`AprilTag` / `ArUco`) for hands-free optical `mm/px` scale calibration.
* Supervised segmentation/detection models for non-crack concrete defects (spalling, corrosion, exposed rebar, seepage).
* Managed cloud production deployment (`PostgreSQL + PostGIS`, cloud object storage) and edge quantization (`ONNX` / `TensorRT`).

\---

## 5\. Technologies and Tools Used

|Layer|Technologies \& Verified Versions|Purpose in InfraScan|
|-|-|-|
|**Frontend Core**|React `19.0.1`, TypeScript `7.0.2`, Vite `8.3.0`|Component-driven SPA, strict interface contracts, production bundling|
|**Styling \& Mapping**|Tailwind CSS `4.3.3`, Leaflet `1.9.4`, Lucide React `0.546.0`|Responsive dark engineering UI, interactive geospatial asset map, icons|
|**Backend API**|Python `3.13`, FastAPI `>=0.115.0`, Uvicorn `>=0.30.0`, Pydantic `>=2.8.0`|Modular REST APIs, OpenAPI Swagger (`/docs`), multipart uploads|
|**Authentication**|`python-jose\\\[cryptography] >=3.3.0`, `bcrypt >=4.0.0`|HS256 JWT bearer tokens (8-hour expiry) and salted password hashes|
|**Database \& ORM**|SQLite (WAL mode), SQLAlchemy `>=2.0.0`|12 normalized relational tables with startup non-destructive migrations|
|**Deep Learning**|PyTorch `2.10.0+cpu`, TorchVision `0.25.0+cpu`, Ultralytics YOLOv8 `8.4.184`|ResNet18, 4-Stage CNN, CrackUNet, YOLOv8n inference and Grad-CAM|
|**Computer Vision**|OpenCV (`opencv-python-headless >=4.10.0`), Pillow (`>=10.4.0`), NumPy|EXIF transpose, blur/luminance checks, CLAHE, skeletonization, distance transform|
|**Containerization**|Docker Compose, Node `20-alpine`, Nginx `1.31-alpine`, Python `3.11-slim`|Multi-stage frontend build, 20 MB upload reverse proxy, backend health checks|

\---

## 6\. System Architecture

```mermaid
flowchart LR
    subgraph Client \\\["Presentation Tier (Port 3000 - Nginx + React 19)"]
        UI\\\["React 19 + TypeScript SPA\\\\nRole Dashboards · Inspection Workspace\\\\nLeaflet Map · Progression · Reports · Registry"]
        Guards\\\["ROLE\\\_ALLOWED\\\_TABS\\\\nClient Navigation Guards"]
        BotUI\\\["InfraBotWidget\\\\nErrorBoundary + Optional Overlay"]
    end

    subgraph Gateway \\\["API \\\& Security Tier (Port 8000 - FastAPI)"]
        Proxy\\\["Nginx Reverse Proxy\\\\n/api/ \\\& /uploads/ (20M limit)"]
        Auth\\\["HS256 JWT Auth + bcrypt\\\\nroles\\\_allowed() -> HTTP 403"]
        Routers\\\["9 Modular Routers\\\\n/auth · /assets · /inspections · /ai\\\\n/maintenance · /models · /audit · /notifications"]
    end

    subgraph AI \\\["AI Inference Core (InfraScanInferenceEngine)"]
        QA\\\["ImageQualityAssessment \\\&\\\\nImagePreprocessingPipeline"]
        Router\\\["Asset-Aware Domain Router"]
        Models\\\["YOLOv8n (RDD2022 / Civil)\\\\nCrackUNet · ResNet18 + Grad-CAM"]
        Geom\\\["Skeleton Geometry \\\& Calibration\\\\nACI 224R-01 Preliminary Grading"]
    end

    subgraph Store \\\["Persistence \\\& Media Storage"]
        DB\\\[("SQLite WAL\\\\nbackend/infra\\\_scan.db\\\\n12 SQLAlchemy Tables")]
        FS\\\["uploads/ \\\& weights/\\\\nRaw · Processed · Masks · Heatmaps · Repairs"]
    end

    subgraph OptionalBot \\\["Optional Isolated Module"]
        BotAPI\\\["/api/infrabot/\\\*\\\\ninfrabot\\\_service.py\\\\nZero DB / AI Coupling"]
    end

    UI --> Guards
    UI --> Proxy
    BotUI -. "POST /api/infrabot/chat" .-> Proxy
    Proxy --> Routers
    Routers <--> Auth
    Routers --> QA --> Router --> Models --> Geom
    Routers <--> DB
    Routers <--> FS
    Models --> FS
    Proxy -. "Isolated route" .-> BotAPI
```

\---

## 7\. Project Directory Structure

```text
D:\\\\InfraScan\\\\
├── .env.example                        # Environment configuration template (JWT, DB, CORS, InfraBot flags)
├── Dockerfile                          # Multi-stage Node 20 -> Nginx Alpine frontend build (:3000)
├── docker-compose.yml                  # Orchestrates infrascan-backend (:8000) and infrascan-frontend (:3000)
├── nginx.conf                          # Nginx SPA routing + /api/ and /uploads/ proxy (20M body limit)
├── package.json                        # React 19, Vite 8.3, Tailwind 4.3, Leaflet 1.9, TypeScript 7.0
├── vite.config.ts                      # Dev server (:3000) and proxy (/api, /uploads, /assets -> :8000)
├── deploy\\\\
│   ├── CLOUD\\\_DEPLOYMENT\\\_GUIDE.md       # Cloud Run deployment instructions
│   └── cloudrun-backend.yaml           # Cloud Run service specification template
├── backend\\\\
│   ├── Dockerfile                      # Python 3.11-slim + PyTorch CPU + OpenCV + Ultralytics container
│   ├── infra\\\_scan.db                   # Persistent SQLite database (12 relational tables)
│   ├── requirements.txt                # Backend Python dependencies
│   ├── test\\\_api.py                     # API \\\& health check tests
│   ├── test\\\_full\\\_m1\\\_m2\\\_verification.py # Milestone 1 \\\& 2 end-to-end tests
│   ├── test\\\_integration\\\_flow.py        # Workflow persistence tests
│   ├── test\\\_phase3\\\_audit\\\_rbac\\\_dataflow.py # 5-role RBAC \\\& HTTP 403 enforcement audit
│   └── app\\\\
│       ├── auth.py                     # bcrypt hashing, HS256 JWT generation, role dependencies
│       ├── config.py                   # DB URL, CORS origins, upload dirs, ENABLE\\\_INFRABOT flags
│       ├── database.py                 # SQLAlchemy engine \\\& SessionLocal dependency
│       ├── infrabot\\\_state.json         # Runtime Admin toggle state for InfraBot
│       ├── main.py                     # FastAPI app, lifespan SQLite migrations, static mounts, routers
│       ├── models.py                   # 12 SQLAlchemy ORM database models
│       ├── schemas.py                  # Pydantic request/response contracts
│       ├── seed.py                     # Demo personas, assets, inspections, and work orders
│       ├── routers\\\\                    # auth, assets, inspections, maintenance, models, ai, audit, notifications, infrabot
│       ├── services\\\\
│       │   └── infrabot\\\_service.py     # Isolated InfraBot intent classifier, offline KB \\\& LLM fallback
│       └── ai\\\\
│           ├── evaluation\\\_results.json # Holdout test benchmarks across trained models
│           ├── explainability.py       # PyTorch GradCAMExplainer (Conv2d hooks)
│           ├── geometry.py             # Morphological skeletonization, distance transform, ACI criteria
│           ├── inference\\\_pipeline.py   # Asset-aware InfraScanInferenceEngine singleton
│           ├── models\\\_arch.py          # CrackClassifierCNN, CrackUNet, ResNetCrackClassifier
│           ├── preprocessing.py        # EXIF transpose, ROI, rotate, perspective, shadow, CLAHE, dHash, tiling
│           ├── quality\\\_assessment.py   # Resolution, Laplacian blur, luminance, contrast gating
│           ├── datasets\\\\               # YOLO YAML manifests \\\& yolo\\\_crack subset
│           ├── reports\\\\                # JSON evaluation reports per model
│           └── weights\\\\                # Saved .pth and .pt model checkpoints
├── src\\\\
│   ├── App.tsx                         # Main application controller \\\& role tab guard routing
│   ├── types\\\\index.ts                  # TypeScript models \\\& ROLE\\\_ALLOWED\\\_TABS definitions
│   ├── services\\\\
│   │   ├── apiClient.ts                # Typed Fetch client with Bearer token handling
│   │   └── imageProcessing.ts          # Client-side image preview helpers
│   └── components\\\\
│       ├── analytics\\\\                  # DamageAnalytics.tsx
│       ├── assets\\\\                     # AssetManagement.tsx
│       ├── audit\\\\                      # AuditSystemHealth.tsx
│       ├── auth\\\\                       # LoginPage, RegisterPage, ForgotPasswordModal
│       ├── chatbot\\\\                    # InfraBotWidget.tsx
│       ├── dashboard\\\\                  # RoleDashboard.tsx (5 role views)
│       ├── inspection\\\\                 # InspectionWorkspace.tsx
│       ├── layout\\\\                     # Navbar.tsx, Sidebar.tsx
│       ├── maintenance\\\\                # MaintenancePrioritization.tsx
│       ├── map\\\\                        # GeospatialMap.tsx (Leaflet)
│       ├── models\\\\                     # ModelRegistry.tsx
│       ├── progression\\\\                # DamageProgression.tsx
│       └── reports\\\\                    # InspectionReports.tsx
├── docs\\\\
│   ├── InfraScan\\\_Milestone3\\\_Completed\\\_Documentation.docx # Master consolidated Word documentation
│   ├── InfraScan\\\_Final\\\_Presentation\\\_Redesigned.pptx      # Final 20-slide presentation
│   ├── InfraScan\\\_Role\\\_Wise\\\_Demo\\\_Script.docx              # Screen-by-screen mentor demo script
│   └── diagnostics\\\\                    # Verification charts, JSON reports, and U-Net sample overlays
└── tests\\\\
    ├── run\\\_all\\\_tests.py                # Master test runner (13 verified suites + test\\\_infrabot.py)
    ├── test\\\_infrabot.py                # Automated InfraBot suite (pending execution)
    └── test\\\_\\\*.py                       # Quality, preprocessing, geometry, coordinates, YOLO, RDD2022, routing, diversity, M3
```

\---

## 8\. Datasets Used

All datasets were audited with SHA-256 content hashes in `docs/milestone1\\\_pipeline/manifests/` to prevent duplicate patches from leaking between training, validation, and held-out test splits.

|Dataset Source|Task|Total / Split Distribution|Annotation Format \& Infrastructure Scope|
|-|-|-|-|
|**SDNET2018**|Binary crack classification|`56,092` raw → `56,077` clean patches (`39,252` train / `8,408` val / `8,417` test)|Folder-labeled `128x128` RGB patches (Cracked vs. Non-Cracked) across Bridge Decks, Pavements, and Walls|
|**CrackSeg** (CFD, Crack500, DeepCrack)|Pixel crack segmentation|`11,298` image-mask pairs (`8,063` train / `1,422` val / `1,695` test; `118` leaked excluded)|Aligned RGB captures + binary PNG masks (`256x256` normalized)|
|**CCSS-DATA-V4**|Road crack segmentation|`1,128` image-mask pairs (`721` train / `181` val / `226` test)|Road surface crack images + binary PNG pixel masks (`256x256`)|
|**YOLO Crack Export** (from CrackSeg)|Concrete crack bounding boxes|`11,180` images (`2,000` train / `1,372` val / `1,695` test)|Single crack class YOLO bounding boxes exported from segmentation contours|
|**RDD2022**|Multi-class road damage detection|`38,385` images across 6 countries (`2,500` train subset / `500` val / `5,758` held-out test with `9,675` boxes)|5 YOLO road damage classes: `D00` Longitudinal, `D10` Transverse, `D20` Alligator, `D40` Pothole, `D44` Other Corruption|

> \\\*\\\*Scope Note:\\\*\\\* Non-crack civil surface defects (spalling, corrosion staining, exposed rebar, delamination, water seepage) do not have pixel-annotated multi-class datasets in this pipeline and are recorded as manual inspector forensic tags.

\---

## 9\. Data Preprocessing

Image validation and preprocessing are implemented non-destructively in `backend/app/ai/quality\\\_assessment.py` and `backend/app/ai/preprocessing.py`:

1. **File \& Dimension Verification:** Accepts JPEG, PNG, and WebP images (`<= 15 MB`), requiring minimum resolution `200x200 px` and maximum `8192 px`.
2. **EXIF Orientation \& Duplicate Detection:** Applies `Pillow ImageOps.exif\\\_transpose` so mobile/drone photos orient upright, and checks SHA-256 exact matches plus 64-bit perceptual difference hashing (`dHash`).
3. **Image Quality Gate (`ImageQualityAssessment`):**

   * **Blur / Sharpness (Laplacian variance):** `< 40.0` critical blur rejection; `< 85.0` moderate blur warning.
   * **Illumination (Mean Luminance):** `< 30.0` underexposed critical, `< 55.0` low-light warning, `> 215.0` glare warning, `> 240.0` overexposed critical.
   * **RMS Contrast:** `< 12.0` critical, `< 22.0` low-contrast warning.
4. **Geometric \& Illumination Transforms (`ImagePreprocessingPipeline`):** Optional ROI cropping, arbitrary-angle rotation, 4-point perspective rectification, LAB morphological shadow reduction, edge-preserving bilateral denoising, and CLAHE (`clipLimit=2.0`, `tileGridSize=(8, 8)`).
5. **Tiling \& Clean Tensor Separation:** Supports overlapping `512x512` tiles (`64 px` overlap) on high-resolution imagery (`> 1024 px`). Visual CLAHE previews are saved to `uploads/processed/` for inspection while `ResNet18` (`128x128`) and `CrackUNet` (`256x256`) receive clean natural RGB `\\\[0, 1]` tensors matching their training distributions.

\---

## 10\. AI/ML Models and Their Responsibilities

All trained checkpoints reside in `backend/app/ai/weights/` and maintain strict output separation:

|Checkpoint File|Architecture|Responsibility \& Scope|
|-|-|-|
|`resnet18\\\_sdnet\\\_production.pth`|ResNet18 (`11.18M` params, ImageNet transfer learning)|Primary binary crack presence classification (`128x128` RGB, `Non-cracked` vs. `Cracked`) and source of `GradCAMExplainer` gradient hooks|
|`sdnet\\\_classifier\\\_production.pth`|4-Stage CNN (`504K` params, AdaptiveAvgPool)|Baseline binary concrete crack classifier preserved as `Production` rollback option|
|`crackseg\\\_unet\\\_production.pth`|`CrackUNet` (`482,737` params, 4-stage skip-connection Encoder-Decoder)|Primary pixel-level crack segmentation mask generator (`256x256` RGB, sigmoid threshold `0.50`) feeding geometry extraction|
|`ccss\\\_crack\\\_unet\\\_production.pth`|`CrackUNet` (`482,737` params)|Road-crack segmentation benchmark trained on `CCSS-DATA-V4`|
|`experimental\\\_crack\\\_yolov8n\\\_baseline.pt`|`YOLOv8n` (`3.15M` params, `448x448`, scratch init)|Single-class crack bounding-box detector dispatched for structural concrete assets|
|`rdd2022\\\_yolov8n\\\_production.pt`|`YOLOv8n` (`3.15M` params, 5 road classes, scratch init)|Active `Production` road damage detector (`D00`, `D10`, `D20`, `D40`, `D44`)|
|`rdd2022\\\_yolov8n\\\_v2\\\_finetuned.pt`|`YOLOv8n` (`3.15M` params, COCO-pretrained transfer learning)|Fine-tuned RDD2022 `Candidate` checkpoint achieving a `20.7x` mAP@50 gain over scratch training|

*(Additional intermediate/base checkpoints in `weights/`: `crack\\\_classifier.pth`, `crack\\\_unet.pth`, `resnet18\\\_sdnet\\\_improved.pth`, and `yolov8n\\\_coco\\\_pretrained.pt`.)*

\---

## 11\. Asset-Aware AI Model Routing

Inside `InfraScanInferenceEngine.infer()` (`backend/app/ai/inference\\\_pipeline.py`), the backend evaluates `asset.infrastructure\\\_type` before running object detection:

* **Roads / Pavements / Asphalt / Highways / Streets:** Dispatches `rdd2022\\\_yolov8n\\\_production.pt` (5 road distress classes `D00`, `D10`, `D20`, `D40`, `D44`) alongside `crackseg\\\_unet\\\_production.pth` and `resnet18\\\_sdnet\\\_production.pth` (Pavements domain).
* **Bridges / Tunnels / Concrete Walls / Retaining Walls / Buildings / Dams / Industrial Structures:** Dispatches `experimental\\\_crack\\\_yolov8n\\\_baseline.pt` (general civil crack boxes) alongside `crackseg\\\_unet\\\_production.pth` and `resnet18\\\_sdnet\\\_production.pth` (Decks/Walls domain).
* **Forensic Capabilities Boundary:** The `/api/ai/infer` response includes a `damage\\\_capabilities` object stating explicitly that spalling, corrosion, exposed rebar, delamination, and moisture seepage are human inspector forensic observations rather than autonomous AI classes.

\---

## 12\. Five User Roles and Their Responsibilities

Permissions are enforced on the frontend via `ROLE\\\_ALLOWED\\\_TABS` (`src/types/index.ts`) and on the backend via FastAPI `roles\\\_allowed()` / `require\\\_role()` JWT dependencies.

|Role Key|Visible Modules|Core Capabilities|Enforced Restrictions (`HTTP 403` / Hidden)|Pre-Seeded Demo Email|
|-|-|-|-|-|
|`CIVIL\\\_ENGINEER`|9 / 10|Run AI inspection, calibrate `mm/px`, Grad-CAM verification, PE sign-off (`PUT /api/inspections/{id}/review`), assign inspections, create/edit assets, verify repairs, read-only Model Registry, export reports|Cannot delete assets, promote/rollback models, or access `Audit \\\& System Health`|`marcus.vance@infrascan.gov`|
|`INSPECTOR`|6 / 10|Register new assets (`POST /api/assets`), view assigned queue, upload imagery with GPS \& quality check, run AI triage, submit scans (`Review-Required`), view map, progression \& reports|Cannot sign off PE reviews (`403`), edit/delete assets (`403`), or access Analytics, Maintenance, Models \& Audit|`sarah.lin@infrascan.gov`|
|`MAINTENANCE\\\_ENGINEER`|5 / 10|View assets/map/reports (read-only), create/update work orders, log materials, equipment \& `actual\\\_cost\\\_usd`, upload post-repair photos (`POST /api/maintenance/{id}/repair-photo`)|Cannot run AI Workspace, perform PE sign-off (`403`), or delete work orders/assets (`403`)|`carlos.rodriguez@infrascan.gov`|
|`MANAGER`|7 / 10|Monitor portfolio KPIs, full asset CRUD (`POST`/`PUT`/`DELETE`), dispatch inspections (`POST /api/inspections/assign`), analyze progression/analytics, approve/delete work orders, export reports|Cannot sign off PE reviews (`403`), run AI Workspace, or access Model Registry governance \& Admin Audit|`elena.rostova@infrascan.gov`|
|`ADMIN`|10 / 10|Full system access plus exclusive User \& Role Governance, AI Model `validate`/`promote`/`rollback`, notification delete, InfraBot runtime toggle, and `Audit \\\& System Health`|Blocked from validating candidate models without non-zero empirical metrics; governance actions write to `AuditLog`|`david.chen@infrascan.gov`|

Default password configured in `backend/app/seed.py` (configurable via `DEFAULT\\\_DEMO\\\_PASSWORD`): `InfraScan2026!`.

\---

## 13\. Frontend Architecture

Built with React 19, TypeScript, Vite, and Tailwind CSS under `src/`:

* **Session \& Routing (`src/App.tsx`, `src/services/apiClient.ts`):** Manages JWT authentication (`localStorage` key `infrascan\\\_jwt\\\_token`), active module switching constrained by `canAccessTab()`, notification polling, and typed API requests proxied through `/api` (`vite.config.ts` in dev, `nginx.conf` in Docker).
* **Operational Components (`src/components/`):**

  * `auth/`: `LoginPage.tsx` (with 5 persona quick-select buttons), `RegisterPage.tsx` (Agency Authorization Key check for privileged roles), `ForgotPasswordModal.tsx`.
  * `dashboard/RoleDashboard.tsx`: Persona-tailored KPI cards, PE review queues, Inspector queues, Maintenance workload, Manager portfolio risk, and Admin user/role governance + live platform health.
  * `inspection/InspectionWorkspace.tsx`: File/camera upload, quality badges, ROI/rotation/perspective/shadow controls, 4-way visual canvas (YOLO boxes vs. U-Net mask vs. Grad-CAM), calibration toggle, composite PNG overlay exporter, human damage tags, and PE review panel.
  * `assets/AssetManagement.tsx`, `map/GeospatialMap.tsx`, `progression/DamageProgression.tsx`, `analytics/DamageAnalytics.tsx`, `maintenance/MaintenancePrioritization.tsx`, `models/ModelRegistry.tsx`, `reports/InspectionReports.tsx`, `audit/AuditSystemHealth.tsx`, and `chatbot/InfraBotWidget.tsx`.

\---

## 14\. Backend Architecture

Built with FastAPI and SQLAlchemy 2.x under `backend/app/`:

* **Application Entry (`app/main.py`):** Initializes database tables and executes non-destructive `ALTER TABLE` startup checks in SQLite, mounts static `/uploads` and `/assets/{filename}` routes, registers all core routers under both `/api/\\\*` and root paths, and wraps optional `infrabot` router registration in a safe `try/except` block.
* **Modular Routers (`app/routers/`):**

  * `auth.py`: `/auth/login`, `/auth/register`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/me`, and Admin user CRUD.
  * `assets.py`: Asset listing/filtering by type \& condition plus RBAC-guarded CRUD.
  * `inspections.py`: Inspection creation with nested images/findings/measurements, `/assign`, `/compare` (with calibration \& resolution warnings), `/review` (PE sign-off + notification trigger), and image upload validation.
  * `ai.py`: `/ai/quality`, `/ai/preprocess`, `/ai/infer`, `/ai/gradcam`, `/ai/health`, `/ai/models`, `/ai/evaluation-report`, `/ai/training-history`, and Admin model `/validate`, `/promote`, `/rollback`.
  * `maintenance.py`: Work-order CRUD, status transitions, materials/equipment/actual cost updates, and `/repair-photo` multipart upload.
  * `models.py`, `notifications.py`, `audit.py`, and `infrabot.py`.

\---

## 15\. Database Design

Relational persistence uses SQLite (`backend/infra\\\_scan.db`) in WAL mode managed via SQLAlchemy 2.x ORM (`backend/app/models.py`) across **12 normalized tables**:

|Table|Keys \& Relationships|Stored Domain Data|Live Verified Rows|
|-|-|-|-|
|`users`|`id` (PK), `email` (Unique)|Credentials (`bcrypt`), role, department, license number|`8`|
|`infrastructure\\\_assets`|`id` (PK), `code` (Unique), `created\\\_by` (FK → `users.id`)|Asset type, location, GPS lat/lon, material, condition, health index, tier|`8`|
|`inspections`|`id` (PK), `asset\\\_id` (FK), `inspector\\\_id` (FK)|Date, status, notes, weather, severity, priority, PE review fields, due date|`43`|
|`inspection\\\_images`|`id` (PK), `inspection\\\_id` (FK), `asset\\\_id` (FK)|Raw \& processed URLs, width/height, blur variance, luminance, quality status|`43`|
|`defect\\\_findings`|`id` (PK), `image\\\_id` (FK → `inspection\\\_images.id`)|Label, defect/crack/surface types, confidence, bounding box (`x,y,w,h`)|`0`|
|`defect\\\_measurements`|`id` (PK), `image\\\_id` (FK), `finding\\\_id` (FK)|`px` \& nullable `mm` length/width, density %, angle, branching, `is\\\_calibrated`|`19`|
|`maintenance\\\_tasks`|`id` (PK), `code` (Unique), `asset\\\_id` (FK), `inspection\\\_id` (FK)|Work order priority/status, costs, materials, equipment, `repair\\\_photo\\\_url`|`2`|
|`audit\\\_logs`|`id` (PK)|Timestamp, user identity/role, action, entity type/id, details|`437`|
|`notifications`|`id` (PK)|Critical alerts, PE sign-offs, task updates, read flag, `link\\\_tab`|`42`|
|`ai\\\_models`|`id` (PK), `model\\\_key` (Unique)|Architecture, version, dataset, `m\\\_ap50`, `dice\\\_score`, `f1\\\_score`, latency, status|`7`|
|`password\\\_reset\\\_tokens`|`id` (PK), `user\\\_id` (FK → `users.id`), `token` (Unique)|Reset token, expiry timestamp, `used` flag|`49`|
|`model\\\_training\\\_logs`|`id` (PK)|`model\\\_key`, epoch, `train\\\_loss`, `val\\\_loss`, `metric\\\_score`|`4`|

\---

## 16\. Inspection and Damage Assessment Workflow

```mermaid
flowchart TD
    A\\\["1. Asset Selection or Manager/PE Assignment\\\\nPOST /api/inspections/assign or POST /api/assets"] --> B\\\["2. Field Image Upload \\\& Quality Gate\\\\nEXIF Transpose · dHash Dedup · Laplacian Blur >= 40"]
    B -->|"Quality Failed"| B\\\_Fail\\\["Reject or Flag Advisory\\\\nCapture Retake Required"]
    B -->|"Quality Passed"| C\\\["3. Optional Non-Destructive Preprocessing\\\\nROI · Rotate · Perspective · Shadow · CLAHE Preview"]
    C --> D\\\["4. Asset-Aware AI Inference (/api/ai/infer)"]
    D -->|"Roads / Pavements"| E1\\\["RDD2022 YOLOv8n (D00–D44)\\\\n+ CrackUNet + ResNet18 + Grad-CAM"]
    D -->|"Bridges / Tunnels / Concrete"| E2\\\["General Civil YOLOv8n\\\\n+ CrackUNet + ResNet18 + Grad-CAM"]
    E1 --> F\\\["5. Morphological Geometry \\\& Severity\\\\nSkeleton Length · Distance Transform Width"]
    E2 --> F
    F --> G{"Positive mm/px\\\\nCalibration Provided?"}
    G -->|"Yes"| H1\\\["Calibrated Metric Mode (mm, mm^2)\\\\nPreliminary ACI / width severity"]
    G -->|"No"| H2\\\["Uncalibrated Pixel Mode (px only)\\\\nScale-independent density % severity"]
    H1 --> I\\\["6. Inspector Submits Scan ('Review-Required')\\\\nManual Forensic Tags + Notes"]
    H2 --> I
    I --> J\\\["7. Civil Engineer PE Review (PUT /api/inspections/{id}/review)\\\\nInspector / Maintenance Blocked (HTTP 403)"]
    J --> K\\\["8. Approved ('Completed') -> Notifications,\\\\nPDF/XLS/CSV/JSON Reports \\\& Maintenance Work Orders"]
```

\---

## 17\. Crack Detection, Segmentation, and Measurement

* **Strict Layer Separation:** `yolo\\\_detections` (bounding boxes from `YOLOv8n`) and `unet\\\_contours` (connected regions extracted from the `CrackUNet` probability mask thresholded at `0.50`) remain strictly separate in backend JSON payloads and toggleable frontend canvas overlays. A mask sanity filter flags extreme coverage (`< 0.02%` or `> 45%`) as `is\\\_mask\\\_reliable = false`.
* **Morphological Geometry (`backend/app/ai/geometry.py`):**

  * Iterative morphological thinning extracts a 1-pixel centerline skeleton to measure `length\\\_px`.
  * Euclidean `cv2.distanceTransform(DIST\\\_L2)` sampled along the skeleton yields `mean\\\_width\\\_px` and 98th-percentile `max\\\_width\\\_px`.
  * `cv2.fitEllipse` estimates `dominant\\\_angle` to classify `Vertical Crack`, `Horizontal / Longitudinal Crack`, `Diagonal / Shear Crack`, or `Alligator (Map) Cracking` (`> 4` contours and `aspect\\\_ratio < 2.5`), while an 8-neighbor filter counts `branching\\\_count` junctions.
* **Severity Assessment Criteria:**

  * **ACI 224R-01 Reference Bands (calibrated concrete guidance):** Hairline `< 0.1 mm` (Normal), Narrow `0.1 – 0.3 mm` (Minor), Medium `0.3 – 0.7 mm` (Moderate/Severe), Wide `>= 1.0 mm` (Critical review).
  * **Automated Pipeline Grading (`geometry.py`):** In calibrated mode (`pixel\\\_scale\\\_mm > 0`), `Low` (`< 0.35 mm`), `Medium` (`< 1.0 mm`), `High` (`< 2.5 mm`), `Critical` (`>= 2.5 mm`; Workspace highlights `> 3.0 mm`). In uncalibrated mode, metric `mm` fields remain `None` and severity falls back to `crack\\\_density\\\_pct` (`Low < 1.0%`, `Medium < 5.0%`, `High < 15.0%`, `Critical >= 15.0%`; Workspace notes `> 16.0 px`).

\---

## 18\. InfraBot – Optional AI Assistant

`InfraBot` is implemented as an isolated, read-only guidance add-on across `backend/app/routers/infrabot.py`, `backend/app/services/infrabot\\\_service.py`, and `src/components/chatbot/InfraBotWidget.tsx`:

* **Complete Isolation \& Disablement:** Never imports database ORM models or AI model weights. Can be disabled cleanly via build flag `VITE\\\_ENABLE\\\_INFRABOT=false`, backend environment variable `ENABLE\\\_INFRABOT=false`, or runtime Administrator toggle (`POST /api/infrabot/toggle`, persisted in `backend/app/infrabot\\\_state.json`; `HTTP 403` for non-Admin roles). Disabling InfraBot has zero impact on core InfraScan workflows.
* **Offline Intent Classification \& Knowledge Base:** Uses normalized word-boundary and weighted phrase matching across 18+ InfraScan topics—handling natural greetings (`"hlo"`, `"good morning"`), general help, separate role guides for all 5 roles, the Inspector 6-step inspection workflow, asset-aware routing, model metrics, Grad-CAM, crack geometry, ACI 224R-01 criteria, Model Registry governance, and PE engineering review without requiring an external LLM API key.
* **Read-Only Guard \& Conditional LLM Fallback:** Uses the authenticated JWT `user.role` (never trusting client overrides), rejects imperative mutation requests cleanly with role navigation instructions, and displays an optional external API-key notice (`INFRABOT\\\_API\\\_KEY`, `GEMINI\\\_API\\\_KEY`, or `OPENAI\\\_API\\\_KEY`) only when an out-of-scope open-ended query genuinely requires an external LLM and no key is configured or the provider is unreachable.

\---

## 19\. Installation and Setup Instructions

### Prerequisites (Windows Verified Baseline)

* **Python:** `3.11+` (verified on Python `3.13.5`)
* **Node.js \& npm:** Node `20+` (verified on Node `v22.17.1`, `npm 10.9.2`)
* **Docker Desktop** *(optional, for containerized execution)*

### 1\. Environment Configuration (Optional Customization)

From `D:\\\\InfraScan`, copy `.env.example` to `.env` if overriding secrets, CORS origins, or optional InfraBot settings:

```powershell
cd D:\\\\InfraScan
Copy-Item .env.example .env
```

### 2\. Backend Dependencies

```powershell
cd D:\\\\InfraScan\\\\backend
pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision
pip install -r requirements.txt
pip install ultralytics python-docx
```

*(Note: `python-docx` is only needed if regenerating documentation utilities; core backend dependencies are in `backend/requirements.txt` plus `torch`, `torchvision`, and `ultralytics`.)*

### 3\. Frontend Dependencies

```powershell
cd D:\\\\InfraScan
npm install
```

\---

## 20\. How to Run the Application

### Option A: Local Native Execution (Windows)

**Terminal 1 — FastAPI Backend (`http://127.0.0.1:8000`):**

```powershell
cd D:\\\\InfraScan\\\\backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

* Health check: `http://127.0.0.1:8000/health`
* Interactive Swagger API Docs: `http://127.0.0.1:8000/docs`

**Terminal 2 — React + Vite Frontend (`http://localhost:3000`):**

```powershell
cd D:\\\\InfraScan
npm run dev
```

* Open the application at: `http://localhost:3000`

### Option B: Docker Compose Containerized Stack

```powershell
cd D:\\\\InfraScan
docker compose up --build -d
```

* **Frontend (Nginx 1.31):** `http://localhost:3000`
* **Backend (FastAPI + PyTorch CPU):** `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/docs`
* To stop containers: `docker compose down`

### Production Typecheck \& Build Check

```powershell
cd D:\\\\InfraScan
npx tsc --noEmit
npm run build
```

\---

## 21\. Testing and Evaluation Results

### Master Test Runner (`tests/run\\\_all\\\_tests.py`)

```powershell
cd D:\\\\InfraScan
python tests\\\\run\\\_all\\\_tests.py
```

|Test Script|Coverage|Latest Recorded Status|
|-|-|-|
|`tests/test\\\_image\\\_quality.py`|Blur variance, luminance, contrast, corrupt/resolution rejections|Passed (13/13 master run, Dec 4, 2026)|
|`tests/test\\\_preprocessing.py`|Bilateral denoise, CLAHE, EXIF, scaling \& tensor shapes|Passed (13/13 master run, Dec 4, 2026)|
|`tests/test\\\_geometry\\\_and\\\_calibration.py`|Skeleton length, width transform, calibrated `mm` vs. `px`|Passed (13/13 master run, Dec 4, 2026)|
|`tests/test\\\_coordinate\\\_validation.py`|Latitude/longitude validation \& `HTTP 422` rejections|Passed (13/13 master run, Dec 4, 2026)|
|`tests/test\\\_yolo\\\_detection.py`|General civil crack `YOLOv8n` forward pass|Passed (13/13 master run, Dec 4, 2026)|
|`tests/test\\\_rdd2022\\\_detection.py`|Multi-class RDD2022 inference (`D00`–`D44`) \& metrics|Passed (13/13 master run, Dec 4, 2026)|
|`tests/test\\\_asset\\\_aware\\\_inference.py`|Routing across Roads, Bridges, Walls, Tunnels, Buildings, Dams|Passed (13/13 master run, Dec 4, 2026)|
|`tests/test\\\_real\\\_inference\\\_diversity.py`|Distinct prediction outputs across diverse surface captures|Passed (13/13 master run, Dec 4, 2026)|
|`backend/test\\\_full\\\_m1\\\_m2\\\_verification.py`|Auth, registration, duplicates, reset, CRUD \& end-to-end M1/M2|Passed (13/13 master run, Dec 4, 2026)|
|`backend/test\\\_api.py`|Root, health, `/auth/me`, assets, inspections, models, audit|Passed (13/13 master run, Dec 4, 2026)|
|`backend/test\\\_integration\\\_flow.py`|End-to-end inspection creation, upload, measurements \& DB persistence|Passed (13/13 master run, Dec 4, 2026)|
|`backend/test\\\_phase3\\\_audit\\\_rbac\\\_dataflow.py`|5-role authentication \& `HTTP 403` RBAC enforcement audit|Passed (13/13 master run, Dec 4, 2026)|
|`tests/test\\\_milestone3\\\_suite.py`|ResNet18 checkpoint, Grad-CAM, ACI criteria, comparison \& work orders|Passed (13/13 master run, Dec 4, 2026)|
|`tests/test\\\_infrabot.py`|Greetings, general queries, 5 roles, Inspector workflow, KB topics, fallback \& disabled mode|**Pending execution** *(authored Dec 7, 2026; execution stopped early prior to final verification)*|

> \\\*\\\*Frontend Build \\\& Docker Live Verification (Dec 4, 2026):\\\*\\\* `npx tsc --noEmit`, Vite production build (`1,681` modules), and live Chromium browser verification against Docker Compose (`http://localhost:3000` and `http://127.0.0.1:8000`) passed on December 4, 2026. A fresh post-Dec-7 re-run of `tests/test\\\_infrabot.py`, `tests/run\\\_all\\\_tests.py`, and `npm run build` is still pending after the latest InfraBot refinements.

\---

## 22\. Model Performance Metrics

All metrics below come directly from untouched holdout test evaluations recorded in `backend/app/ai/evaluation\\\_results.json` and `backend/app/ai/reports/\\\*.json` (executed on CPU: Intel Core i5-12450H, PyTorch `2.10.0+cpu`):

|Model (Registry Key)|Holdout Split|Verified Primary Metrics|Registry Status|
|-|-|-|-|
|**ResNet18 Classifier v3.0** (`resnet18-classifier`)|`8,417` SDNET2018 patches|**Accuracy: `90.38%`**, Precision: `66.02%`, Recall: `75.04%`, **Crack F1: `70.24%`**, Macro F1: `82.25%`, **ROC-AUC: `91.97%`**|`Validated`|
|**4-Stage CNN Baseline** (`cnn-sdnet2018`)|`8,417` SDNET2018 patches|**Accuracy: `74.69%`**, Precision: `23.81%`, Recall: `30.53%`, Crack F1: `26.75%`, Macro F1: `55.73%`|`Production` *(Rollback)*|
|**CrackUNet v1.0** (`unet-crackseg`)|`1,695` CrackSeg pairs|**Global mIoU: `28.71%`**, **Dice: `39.07%`**, Precision: `35.12%`, Recall: `50.94%`, Pixel F1: `41.58%`|`Production`|
|**CCSS Road-Crack U-Net** (`unet-ccss-road`)|`226` CCSS test pairs|**Global mIoU: `18.74%`**, **Dice: `28.38%`**, Precision: `21.14%`, Recall: `61.51%`, Pixel F1: `31.46%`|`Validated`|
|**General Civil Crack YOLOv8n** (`yolo-crack-general`)|`1,695` images|**mAP@50: `3.99%`**, mAP@50-95: `1.10%`, Box Precision: `7.10%`, Recall: `22.70%` (`38.4 ms`)|`Production` *(Civil)*|
|**RDD2022 YOLOv8n Production** (`rdd2022-yolov8n`)|`5,758` images (`9,675` boxes)|**mAP@50: `0.81%`**, mAP@50-95: `0.23%`, Precision: `64.13%`, Recall: `1.70%` (`57.57 ms`)|`Production` *(Roads)*|
|**RDD2022 YOLOv8n Finetuned v2.1** (`rdd2022-yolov8n-v2`)|`5,758` images (`9,675` boxes)|**mAP@50: `16.75%`** (`20.7x`), mAP@50-95: `7.04%` (`30.6x`), Precision: `23.37%`, Recall: `25.88%` (`15.2x`, `39.9 ms`)|`Candidate`|

\---

## 23\. Screenshots

Existing verified visual artifacts stored inside the repository (`docs/diagnostics/`):

### End-to-End Inspection \& AI Pipeline Overview

!\[InfraScan End-to-End Inspection Pipeline](docs/diagnostics/inspection\_pipeline\_chart.png)

### RDD2022 Scratch vs. Transfer-Learned Performance Comparison

!\[RDD2022 Model Comparison Chart](docs/diagnostics/model\_comparison\_chart.png)

### CrackSeg U-Net Segmentation Holdout Visual Diagnostics

!\[U-Net Holdout Sample 1 (Dice=0.85)](docs/diagnostics/unet\_visual\_samples/unet\_diagnostic\_sample\_1.png)

!\[U-Net Holdout Sample 2 (Dice=0.55)](docs/diagnostics/unet\_visual\_samples/unet\_diagnostic\_sample\_2.png)

*(Full web interface screenshots across all five role dashboards, Inspection Workspace overlays, Maintenance Work Orders, AI Model Registry comparison matrix, and the optional InfraBot widget are embedded inside* [*docs/InfraScan\_Milestone3\_Completed\_Documentation.docx*](docs/InfraScan_Milestone3_Completed_Documentation.docx) *and* [*docs/InfraScan\_Final\_Presentation\_Redesigned.pptx*](docs/InfraScan_Final_Presentation_Redesigned.pptx)*.)*

\---

## 24\. Limitations

1. **Detection and Segmentation Accuracy Ceilings:** Due to CPU-bound 3-epoch training, `General Civil YOLOv8n` (`3.99%` mAP@50), `RDD2022 YOLOv8n v1` (`0.81%` mAP@50 vs. `16.75%` on candidate `v2.1`), and `CrackUNet` (`28.71%` global mIoU) act strictly as computer-vision triage aids requiring human Civil Engineer review.
2. **Model Registry Promotion State:** `ResNet18 v3.0.1` (`90.38%` accuracy) is actively loaded in `inference\\\_pipeline.py` while remaining in `Validated` registry status awaiting formal Administrator promotion over the `4-Stage CNN` rollback baseline, and `RDD2022 v2.1` remains in `Candidate` status.
3. **Human-Only Non-Crack Forensic Tags:** Concrete spalling, rebar exposure, corrosion staining, delamination, and water seepage are logged manually by inspectors rather than detected autonomously by AI.
4. **Manual Scale Calibration:** Physical millimeter measurements (`mm`, `mm^2`) require manual input of a verified `pixel\\\_scale\\\_mm` (`mm/px`) factor; without calibration, measurements remain strictly in pixel (`px`) units.
5. **Single-Node Storage \& External Infrastructure:** SQLite WAL fits single-node local/academic execution rather than distributed multi-replica writes; cloud deployment manifests exist without active external cloud provisioning; and InfraBot requires an optional external LLM key for out-of-scope open-ended queries.
6. **Pending Latest Test Execution:** `tests/test\\\_infrabot.py` and a fresh post-Dec-7 build/regression run remain to be executed following the latest InfraBot refinements.

\---

## 25\. Future Enhancements

* **Extended GPU Training \[Planned]:** Retrain RDD2022, General Civil YOLOv8, and segmentation backbones for 50–100+ epochs on CUDA GPUs to improve recall and mAP@50.
* **Automated Optical Calibration \[Planned]:** Add fiducial marker detection (`AprilTag` / `ArUco`) or stereo depth estimation for automatic `mm/px` conversion.
* **Supervised Multi-Class Concrete Defects \[Planned]:** Train dedicated segmentation/detection models for spalling, exposed rebar, and reinforcement corrosion.
* **Managed Cloud Deployment \[Planned]:** Deploy `backend/Dockerfile` to Google Cloud Run backed by Cloud SQL (`PostgreSQL + PostGIS`) and managed object storage.
* **3D Photogrammetry \& Edge Inference \[Planned]:** Integrate Structure-from-Motion (SfM) drone reconstruction and quantized `ONNX`/`TensorRT` execution for ruggedized field tablets.

\---

## 26\. Conclusion

InfraScan delivers an integrated, end-to-end civil infrastructure crack and damage assessment platform spanning dataset leakage auditing, quality-gated preprocessing, asset-aware deep learning, Grad-CAM explainability, calibrated-vs-uncalibrated crack geometry, five-role RBAC enforcement, maintenance work-order verification, multi-format reporting, Docker Compose deployment, and isolated assistant guidance. All model metrics, API contracts, database tables, and limitations are documented transparently to support reproducible evaluation and licensed engineering oversight.

\---

## 27\. Developer Information

**Developed by: Kandepu Harshitha**

