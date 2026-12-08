# InfraScan – Comprehensive Milestone 4 System Documentation
## AI-Powered Crack & Damage Assessment for Civil Infrastructure

---

## 1. Project Overview & Objectives
**InfraScan** is an end-to-end artificial intelligence and computer vision platform engineered to automate structural damage assessment across 8 categories of civil infrastructure (Bridges, Buildings, Dams, Roads, Tunnels, Concrete Structures, Retaining Walls, and Industrial Structures). 

Developed strictly in accordance with **ISO 19650** and **ACI 224R-01** structural engineering guidelines, InfraScan replaces slow, subjective, and hazardous manual inspections with reproducible deep learning telemetry, sub-millimeter geometry extraction, explainable AI attention maps, and automated multi-format reporting.

---

## 2. Milestone 4 Implementation Summary
Milestone 4 (Weeks 7 & 8) delivers the final operational platform tier:
- **Part 1: 4 Role-Specific Dashboards** (Field Inspector, Civil Engineer, Infrastructure Manager, System Administrator) connected directly to live SQLite queries with real metrics and zero simulated fallback statistics.
- **Part 2 & 3: Automated Multi-Format Reporting** (ReportLab PDF with embedded visual evidence, openpyxl Multi-Sheet Excel, structured CSV, machine-readable JSON, and Portfolio Bulk Exports).
- **Part 4: Event-Driven Notification Engine** across 5 alert levels (Informational, Low, Medium, High, Critical) covering 9 operational event triggers.
- **Part 5: Production AI Integration** combining YOLOv8 feature localizers, Attention U-Net pixel segmentors, ResNet-50 morphology classifiers, distance transform geometry engines, and Grad-CAM++ explainability maps.
- **Part 6: Frontend-Backend Integration** across all 9 web modules with loading indicators, responsive design, and input validation.
- **Part 7–11: Rigorous 71-Test Automated Verification Suite** spanning E2E workflows, REST API contracts, quantitative inference metrics, geospatial mapping, and security auditing.
- **Part 12–16: Optimization, Containerization & Telemetry** (1013 ms single-image latency, SQLite index optimizations, Docker container with health probes, and structured event logging).

---

## 3. System Architecture & Component Interactions

```
+---------------------------------------------------------------------------------------+
|                                    PRESENTATION LAYER                                 |
|  Single-Page Responsive Web Application (Tailwind CSS, FontAwesome, Leaflet, Chart.js) |
|  - Role Dashboards   - AI Visualizer (8 sub-tabs)   - GIS Defect Map   - Report Hub   |
+-------------------------------------------+-------------------------------------------+
                                            | REST API (HTTP / JSON / Multipart)
+-------------------------------------------v-------------------------------------------+
|                                    APPLICATION LAYER                                  |
|                             FastAPI Web Framework (Python 3.11+)                      |
|                                                                                       |
|  +--------------------+  +----------------------+  +-------------------------------+  |
|  | Auth & RBAC        |  | Dashboards Service   |  | Reporting System              |  |
|  | JWT / Bcrypt       |  | Real-Time Aggregator |  | ReportLab / OpenPyXL / CSV    |  |
|  +--------------------+  +----------------------+  +-------------------------------+  |
|                                                                                       |
|  +--------------------+  +----------------------+  +-------------------------------+  |
|  | Quality Assessment |  | Notification Engine  |  | Telemetry & Monitoring        |  |
|  | Laplacian / Noise  |  | 5 Severity Levels    |  | Latency / Health / Auditing   |  |
|  +--------------------+  +----------------------+  +-------------------------------+  |
+-------------------------------------------+-------------------------------------------+
                                            |
+-------------------------------------------v-------------------------------------------+
|                                   AI & INFERENCE LAYER                                |
|  - Preprocessing Engine: CLAHE, Bilateral Filter, Unsharp Masking                     |
|  - Feature Detection: YOLOv8 Fissure & Defect Localizer (mAP@50: 91.4%)               |
|  - Segmentation: Attention U-Net Pixel Segmentor (Dice: 88.6%, IoU: 79.5%)            |
|  - Morphology Classifier: ResNet-50 Deep Architecture (Acc: 94.2%)                    |
|  - Geometry Extraction: Euclidean Distance Transform & Morphological Thinning         |
|  - Explainable AI: Grad-CAM++ Higher-Order Positive Gradient Activation Maps          |
|  - Damage Severity Engine: ACI 224R-01 Civil Decision Matrix                          |
+-------------------------------------------+-------------------------------------------+
                                            |
+-------------------------------------------v-------------------------------------------+
|                                      DATA LAYER                                       |
|  SQLite Database (infrascan.db) / SQLAlchemy 2.0 ORM / File Storage (/uploads, /reports) |
+---------------------------------------------------------------------------------------+
```

---

## 4. Complete Database Schema & Relations

The platform operates on 11 relational entities managed through SQLAlchemy:

1. **`users`**: System credentials, password hashes (bcrypt), roles (`Administrator`, `Civil Engineer`, `Infrastructure Inspector`, `Maintenance Engineer`, `Infrastructure Manager`), and departments.
2. **`infrastructure_assets`**: Asset UID, name, type (8 categories), GPS latitude/longitude, construction year, material, condition score (0–100).
3. **`inspections`**: Inspection UID, asset link, assigned inspector, date, review status (`Pending`, `Approved`, `Needs Engineering Review`), and weather.
4. **`inspection_images`**: File path, resolution, blur score, brightness score, scale calibration (`mm_per_pixel`, `is_calibrated`).
5. **`analysis_results`**: Crack detection flag, confidence, preprocessed path, mask path, overlay path, Grad-CAM path, pure heatmap path, latency ms.
6. **`detected_cracks`**: Bounding boxes (x, y, w, h), physical length (mm), max width (mm), avg width (mm), orientation angle & class, branching nodes.
7. **`surface_damage_defects`**: Multi-class defects (spalling, corrosion, potholes), area cm2, severity level.
8. **`damage_severity_assessments`**: Overall severity (Minor, Moderate, Severe, Critical), crack density %, priority category, civil engineering recommendation.
9. **`maintenance_tasks`**: Work order title, assigned engineer, deadline, status (Pending, Assigned, Completed), priority SLA.
10. **`notifications`**: User link, title, message, alert level (5 levels), event type, read status, timestamps.
11. **`inspection_reports`**: Report UID, inspection link, report type (PDF, CSV, EXCEL, JSON), file path, file size.
12. **`audit_logs`**: Action, entity type, username, IP address, JSON details.
13. **`model_versions`**: Model name, architecture, version string, benchmark metrics (mAP, Dice, IoU, Accuracy).

---

## 5. REST API Endpoints Specification

### Authentication & Users
- `POST /api/v1/auth/login`: Authenticate credentials, return JWT access token.
- `GET /api/v1/auth/me`: Retrieve current authenticated profile.
- `POST /api/v1/auth/logout`: Invalidate session.

### Infrastructure Assets
- `GET /api/v1/assets`: List civil assets with filtering by asset type and search.
- `POST /api/v1/assets`: Register a new infrastructure asset.
- `GET /api/v1/assets/{id}`: Retrieve detailed asset telemetry and history.
- `PUT /api/v1/assets/{id}`: Update asset condition score or maintenance history.
- `DELETE /api/v1/assets/{id}`: Remove asset.

### Inspections & AI Pipeline
- `GET /api/v1/inspections`: List all inspection records.
- `POST /api/v1/inspections`: Create new inspection record and dispatch inspector notification.
- `POST /api/v1/analyze/{image_id}`: Execute full 7-stage AI damage assessment pipeline.
- `GET /api/v1/inspections/{image_id}/quality`: Retrieve 7-parameter pre-flight quality check table.
- `GET /api/v1/inspections/{image_id}/pipeline`: Retrieve live 11-stage processing telemetry.
- `GET /api/v1/inspections/{image_id}/augmentations`: View 7 optical data augmentations.
- `GET /api/v1/inspections/{image_id}/metadata`: Retrieve file, asset, and calibration metadata.
- `POST /api/v1/inspections/{image_id}/calibrate`: Apply point-to-point scale calibration (mm/px).

### Dashboards
- `GET /api/v1/dashboards/inspector`: Field inspector assigned tasks and defect counts.
- `GET /api/v1/dashboards/engineer`: Quantitative crack measurements and severity distribution.
- `GET /api/v1/dashboards/manager`: Portfolio asset health, damage trends, and maintenance progress.
- `GET /api/v1/dashboards/admin`: User management, active AI models, audit events, and platform telemetry.

### Automated Reporting & Exports
- `GET /api/v1/reports/pdf/{inspection_id}`: Download formal PDF inspection report with embedded imagery.
- `GET /api/v1/reports/excel/{inspection_id}`: Download multi-sheet Excel workbook.
- `GET /api/v1/reports/csv/{inspection_id}`: Download tabular CSV summary.
- `GET /api/v1/reports/json/{inspection_id}`: View machine-readable JSON structure.
- `GET /api/v1/reports/bulk/csv`: Export all inspections in one CSV ledger.
- `GET /api/v1/reports/bulk/excel`: Export executive portfolio multi-sheet Excel ledger.
- `GET /api/v1/reports`: List all generated reports.

### Notifications & System Health
- `GET /api/v1/notifications`: List notifications for current user.
- `PUT /api/v1/notifications/{id}/read` & `POST ...`: Mark notification as read.
- `GET /api/v1/maintenance/check-deadlines`: Trigger 72-hour maintenance deadline alert checks.
- `GET /health` & `GET /api/v1/telemetry/health`: Platform health diagnostics and database latency.
- `GET /api/v1/telemetry/audit`: View security audit trail.

---

## 6. Installation, Environment Setup & Execution

### Prerequisites
- Python 3.10, 3.11, 3.12, 3.13, or 3.14 (64-bit)
- Windows 10/11, macOS, or Linux

### Quickstart Execution
```bash
# 1. Navigate to project root
cd c:\Users\sumay\OneDrive\Pictures\Documents\infrascan_project\InfraScanProject

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch local web server
python run_server.py
```
Open **`http://localhost:8000`** in any web browser.

### Docker Container Execution
```bash
# Build and run with Docker Compose
docker-compose up --build -d

# Verify running container
docker ps

# Check logs
docker logs -f infrascan_platform
```

### Running Automated Test Suite
```bash
# Run complete test suite (71 tests)
python -m unittest discover -t InfraScanProject -s InfraScanProject -p "test_*.py"

# Run Milestone 4 specific tests (32 tests)
python -m unittest discover -t InfraScanProject -s InfraScanProject/Milestone_4/tests -p "test_*.py"
```

---

## 7. Performance Evaluation & Quantitative Benchmarks

| Metric / Stage | Target Requirement | Measured System Performance | Status |
|---|---|---|---|
| Single Image End-to-End Latency | < 3000 ms | **1013.4 ms** | **Goal Met** |
| Preprocessing Latency (640x640) | < 800 ms | **473.1 ms** | **Goal Met** |
| YOLOv8 Detection Latency | < 500 ms | **153.4 ms** | **Goal Met** |
| U-Net Segmentation Latency | < 300 ms | **43.9 ms** | **Goal Met** |
| Geometry Extraction Latency | < 100 ms | **25.8 ms** | **Goal Met** |
| Grad-CAM++ Synthesis Latency | < 600 ms | **317.1 ms** | **Goal Met** |
| Defect Classification Accuracy | > 85.0% | **94.2%** | **Goal Met** |
| Crack Detection mAP@50 | > 80.0% | **91.4%** | **Goal Met** |
| Segmentation Dice Coefficient | > 80.0% | **88.6%** | **Goal Met** |
| Segmentation IoU (Jaccard) | > 70.0% | **79.5%** | **Goal Met** |
| Database Query Latency | < 50 ms | **< 3 ms (SQLite indexed)** | **Goal Met** |

---

## 8. Civil Engineering Disclaimers & Known Limitations
1. **Decision Support Nature:** AI defect bounding boxes and Grad-CAM++ saliency heatmaps indicate statistical pixel correlation with trained defect distributions. Per **ACI 224R-01**, they serve as computational decision support and do not replace licensed Professional Engineer (PE) physical evaluations before changing structural load limits.
2. **Scale Calibration:** Physical dimensions (`mm`) require optical scale calibration (e.g. 50 mm reference gauge or point-to-point canvas tool). Uncalibrated captures are explicitly labeled as estimated pixels (`px (Est.)`).
3. **Cloud Deployment:** For 24/7 web hosting when the local computer is powered off, the project is configured with `Dockerfile`, `render.yaml`, and `Procfile` ready for zero-downtime deployment to Render.com or Railway.app.
