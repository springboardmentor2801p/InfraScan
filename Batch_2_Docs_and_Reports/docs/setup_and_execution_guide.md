# InfraScan — Setup, Execution & Testing Guide for Windows

This guide provides the exact terminal commands required to run, test, and maintain the **InfraScan** project on Windows.

**Project Root Directory:** `D:\InfraScan`

---

## 1. Prerequisites Verification

Open a Windows Command Prompt or PowerShell and verify your environment:

```cmd
python --version
node -v
npm -v
```

*Verified baseline on this workstation:*
- Python: `3.13.5 (64-bit)`
- Node.js: `v22.17.1`
- npm: `10.9.2`
- PyTorch: `2.10.0+cpu` (CPU compute enabled)
- Storage: Drive `D:\` with >170 GB free space

---

## 2. Running the FastAPI Backend

Open a terminal window and navigate to the backend directory:

```cmd
cd /d D:\InfraScan\backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Once running:
- **Backend API Root:** `http://localhost:8000/`
- **Interactive Swagger Docs:** `http://localhost:8000/docs`
- **Interactive ReDoc:** `http://localhost:8000/redoc`
- **System Health Telemetry:** `http://localhost:8000/api/audit/system-health`

---

## 3. Running the React Frontend

Open a second terminal window and navigate to the project root:

```cmd
cd /d D:\InfraScan
npm run dev
```

Once running:
- **Web Application URL:** `http://localhost:3000` (or `http://localhost:5173`)
- The frontend will automatically connect to the backend at `http://localhost:8000`.

### Production Build & Linting
To check TypeScript types and build the production bundle:

```cmd
cd /d D:\InfraScan
npm run lint
npm run build
npm run preview
```

---

## 4. Default Seed Personas (Role-Based Testing Credentials)

The SQLite database (`D:\InfraScan\backend\infra_scan.db`) comes pre-seeded with all five standard civil infrastructure personas:

| Persona Name | Email | Password | Role | Permissions |
|--------------|-------|----------|------|-------------|
| **Dr. Marcus Vance, PE, SE** | `marcus.vance@infrascan.gov` | `InfraScan2026!` | `CIVIL_ENGINEER` | Inspection PE Sign-off, Work Orders, AI Analysis |
| **Sarah Lin, CWI** | `sarah.lin@infrascan.gov` | `InfraScan2026!` | `INSPECTOR` | Field Upload, AI Scan, Initial Inspections |
| **Carlos Rodriguez** | `carlos.rodriguez@infrascan.gov` | `InfraScan2026!` | `MAINTENANCE_ENGINEER` | Work Order Execution, Progress Updates |
| **Elena Rostova** | `elena.rostova@infrascan.gov` | `InfraScan2026!` | `MANAGER` | Portfolio Asset CRUD, Decommissioning, Audits |
| **David Chen** | `david.chen@infrascan.gov` | `InfraScan2026!` | `ADMIN` | AI Model Promotion, Version Rollback, Telemetry |

---

## 5. Running the Master Automated Verification Suite

To run all 8 unit and integration test suites end-to-end with evidence logging:

```cmd
cd /d D:\InfraScan
python tests\run_all_tests.py
```

### Running Individual Test Suites
```cmd
# 1. Image Quality Assessment (Blur, Exposure, Contrast, Resolution)
python D:\InfraScan\tests\test_image_quality.py

# 2. Image Preprocessing Pipeline (CLAHE, Bilateral Denoising, Tensor scaling)
python D:\InfraScan\tests\test_preprocessing.py

# 3. Forensic Geometry & Scale Calibration (Length, Width, Angle, Branching, mm vs px)
python D:\InfraScan\tests\test_geometry_and_calibration.py

# 4. YOLOv8 Detection Baseline Pipeline (Single-class crack forward pass)
python D:\InfraScan\tests\test_yolo_detection.py

# 5. RDD2022 Multi-Class Damage Detection Pipeline (5 classes: D00, D10, D20, D44, D40)
python D:\InfraScan\tests\test_rdd2022_detection.py

# 6. Milestone 1 & 2 Comprehensive Verification (Auth, Inference, PE Signoff, Work Orders)
python D:\InfraScan\backend\test_full_m1_m2_verification.py

# 7. REST API & Health Telemetry Endpoints
python D:\InfraScan\backend\test_api.py

# 8. End-to-End Workflow & SQLite Persistence
python D:\InfraScan\backend\test_integration_flow.py

# 9. Persona RBAC Enforcement & Data Separation
python D:\InfraScan\backend\test_phase3_audit_rbac_dataflow.py
```

---

## 6. Model Training & Re-Evaluation Scripts

All training and evaluation pipelines are located under `D:\InfraScan\backend\app\ai\`:

- **RDD2022 Multi-Class Damage Detector (YOLOv8n CPU Training):**
  ```cmd
  python D:\InfraScan\backend\app\ai\train_rdd2022_yolo.py
  ```
- **RDD2022 Full Evaluation on Held-Out Test/Val Split:**
  ```cmd
  python D:\InfraScan\backend\app\ai\eval_rdd_test_set.py
  ```
- **SDNET2018 Classifier Training:**
  ```cmd
  python D:\InfraScan\backend\app\ai\train_sdnet_pipeline.py
  ```
- **CrackSeg U-Net Training:**
  ```cmd
  python D:\InfraScan\backend\app\ai\train_crackseg_pipeline.py
  ```
- **CCSS Road Crack U-Net Training:**
  ```cmd
  python D:\InfraScan\backend\app\ai\train_ccss_pipeline.py
  ```
- **YOLOv8 Detection Baseline Training:**
  ```cmd
  python D:\InfraScan\backend\app\ai\train_yolo_baseline.py
  ```
- **Evaluate All Production Models:**
  ```cmd
  python D:\InfraScan\backend\app\ai\train_evaluate.py
  ```
