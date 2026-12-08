# InfraScan — Mentor Demonstration Guide & Evaluation Script
**AI-Powered Crack & Damage Assessment for Civil Infrastructure**
*Step-by-step demonstration walkthrough for technical project review and mentor evaluation*

---

## 1. Prerequisites & Application Launch

### Local Run Commands

#### Step 1: Start the Backend API (FastAPI)
Open a terminal in `D:\InfraScan\backend` and run:
```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Verification URL:** `http://127.0.0.1:8000/health`
- **Expected Output:** `{"status": "ok", "app": "InfraScan", "version": "3.4"}`
- **Interactive API Swagger Docs:** `http://127.0.0.1:8000/docs`

#### Step 2: Start the Frontend Application (React + Vite)
Open a second terminal in `D:\InfraScan` and run:
```bash
npm run dev
```
- **Application URL:** `http://localhost:3000`

---

## 2. Test User Accounts & Credentials

The database contains pre-configured test accounts representing distinct personas in the civil engineering hierarchy:

| Persona Role | Full Name | Email | Password | Allowed Capabilities |
|---|---|---|---|---|
| **Civil Engineer (PE)** | Dr. Marcus Vance, PE, SE | `marcus.vance@infrascan.ai` | `CivilEng#2026` | Full Inspection, ACI 224R PE Sign-off, Model Registry, Reports, Work Orders |
| **Field Inspector** | Sarah Lin, CWI | `sarah.lin@infrascan.ai` | `Inspector#2026` | Image Upload, Quality Assessment, Preliminary Defect Detection |
| **Maintenance Engineer** | Carlos Rodriguez | `carlos.rodriguez@infrascan.ai` | `Maint#2026` | Work Order State Transitions (In Progress, Repaired, Verified) |
| **Asset Manager** | Elena Rostova | `elena.rostova@infrascan.ai` | `Manager#2026` | Portfolio Analytics, Health Indices, Financial Risk Summary |
| **System Administrator** | David Chen | `david.chen@infrascan.ai` | `Admin#2026` | User Administration, System Health, Audit Logs, Database Management |

---

## 3. Step-by-Step Mentor Demonstration Script

### Stage 1: System Health, Swagger Docs & Portfolio Dashboard
1. Open Chrome and navigate to `http://127.0.0.1:8000/docs`.
   - Show the mentor the automated OpenAPI documentation with grouped endpoints: `/auth`, `/assets`, `/inspections`, `/maintenance`, `/models`, `/notifications`.
2. Navigate to `http://localhost:3000`.
3. Log in as **Dr. Marcus Vance, PE, SE** (`marcus.vance@infrascan.ai` / `CivilEng#2026`).
4. View the **Executive Dashboard**:
   - Point out key metrics: Total Monitored Assets (8), High Risk Defect Count, Mean Health Index, ACI Compliance Rate.
   - Point out the **Geospatial Map** showing assets across the Bay Area with interactive condition pins (Red = Critical, Orange = Poor, Yellow = Moderate, Green = Good).

---

### Stage 2: Asset-Aware Model Routing (Bridge vs. Road)
1. Click on **Inspection Workspace** in the top navigation bar.
2. Select **Bridge Pier 14 — SF Bay Bridge** from the asset selector.
   - Observe the dynamic telemetry:
     - Target Domain: `Bridges`
     - Active Detector: `YOLOv8n (General Civil Crack Detector)`
     - Checkpoint: `experimental_crack_yolov8n_baseline.pt`
     - Active Segmentor: `CrackUNet (Structural Surface)`
     - Active Classifier: `ResNet18 Advanced Classifier (Decks Domain)`
3. Switch the asset selector to **Highway 101 Pavement Segment 4**.
   - Observe the automatic asset-aware neural dispatch:
     - Target Domain: `Roads`
     - Active Detector: `YOLOv8n (RDD2022 Multi-Class Road Detector)`
     - Checkpoint: `rdd2022_yolov8n_production.pt`
     - Active Segmentor: `CrackUNet (Road/Pavement Surface)`
     - Active Classifier: `ResNet18 Advanced Classifier (Pavements Domain)`
   - Highlight to the mentor that road distress models are **never** erroneously applied to bridges.

---

### Stage 3: Image Quality Gate & 4-Way Comparison Inspection
1. In the **Inspection Workspace**, upload a sample structural inspection image (or select a preloaded sample).
2. Point out the **Automated Quality Telemetry**:
   - Real-time Laplacian blur variance score.
   - Mean luminance and exposure check.
   - Contrast standard deviation.
3. Inspect the **4-Way Comparison View**:
   - **Panel 1: Original Imagery:** Raw input frame.
   - **Panel 2: Preprocessed (OpenCV CLAHE):** Adaptive histogram contrast enhancement and bilateral denoising.
   - **Panel 3: Object Detections (YOLO):** Bounding boxes with confidence percentages.
   - **Panel 4: Semantic Mask (U-Net):** Clean binary defect mask with morphological artifact suppression.

---

### Stage 4: Quantitative Crack Geometry & Scale Calibration
1. Navigate to the **Quantitative Crack Geometry** card on the right.
2. Demonstrate **Uncalibrated Mode**:
   - Displays measurements in pixel units: Length ($px$), Mean Width ($px$), Max Width ($px$), Area ($px^2$).
3. Toggle the **Optical Calibration Switch** and input scale (e.g., `0.50 mm/px`):
   - Watch the geometry recalculate instantly to physical metric units:
     - Crack Length: $mm$
     - Max Crack Width: $mm$
     - Dominant Angle: degrees
     - Branching Junctions: count
   - Explain that metric conversion strictly adheres to optical scale physics and does not fabricate measurements.

---

### Stage 5: Explainable AI (Grad-CAM Saliency)
1. Scroll to the **Explainable AI (Grad-CAM)** panel.
2. Point out the gradient attribution heatmap:
   - Visualizes which feature maps in the final convolutional layer contributed to the crack classification decision.
   - Emphasizes that InfraScan avoids "black-box" predictions, providing visual auditing for certifying engineers.

---

### Stage 6: ACI 224R-01 Severity Classification & PE Sign-Off
1. Look at the **Damage Severity Assessment** card:
   - Severity is evaluated against ACI 224R-01 concrete cracking thresholds.
   - Preliminary Severity: e.g., *Severe Condition* ($0.3 - 0.7\text{ mm}$).
2. Scroll to **Engineering Review & Sign-Off**:
   - Note that the fields are enabled for Dr. Marcus Vance as a licensed PE.
   - Enter professional engineering notes (e.g., *"Confirmed active shear cracking on pier face. Recommend structural epoxy injection and continuous acoustic emission monitoring."*).
   - Click **Sign Off & Submit Review**.
   - Notice the confirmation toast and real-time database update.

---

### Stage 7: Automated Report Generation & Export
1. Click on **Inspection Reports** in the top navigation bar.
2. Select the completed inspection from the dropdown.
3. Demonstrate each export capability:
   - **Print to PDF:** Click *Print to PDF* to open the browser print dialog. Point out the professional vector layout, dual imagery, metrics table, and PE signature block.
   - **Excel (.xls):** Click *Excel (.xls)* to download the formatted Microsoft Excel spreadsheet. Open it to show the structured table headers and metrics.
   - **Active CSV:** Click *Active CSV* to download the raw inspection data for GIS integration.
   - **Portfolio Excel/CSV:** Click *Portfolio Excel/CSV* to export all portfolio inspections in a single batch.
   - **JSON:** Click *JSON* to download the machine-readable forensic payload.

---

### Stage 8: Dynamic Alerts & Maintenance Work Orders
1. Look at the **Notification Bell** in the top-right navbar:
   - Point out the red badge showing new unread notifications generated by the critical inspection and PE sign-off.
   - Click the bell to open the popover tray and click a notification to demonstrate deep linking.
2. Click on **Maintenance & Work Orders**:
   - Show the Kanban / list view of remediation orders (Scheduled, In Progress, Repaired, Verified).
   - Log out and log in as **Carlos Rodriguez** (`carlos.rodriguez@infrascan.ai` / `Maint#2026`).
   - Transition a work order from *Scheduled* to *In Progress* and then *Repaired*.

---

### Stage 9: AI Model Registry & Empirical Metrics Audit
1. Navigate to **AI Model Registry**:
   - Point out **ResNet18 v3.0.1** with status **VALIDATED (Candidate)**:
     - Accuracy: **90.38%**
     - Crack F1: **70.24%**
     - Recall: **75.04%**
     - Precision: **66.02%**
   - Point out **SDNET 4-Stage CNN** with status **PRODUCTION (Active Rollback)**:
     - Accuracy: **74.69%**
     - Crack F1: **26.75%**
   - Highlight that the model promotion workflow requires dual-engineer sign-off before candidate weights can replace production baselines.

---

### Stage 10: Master Test Suite Execution
In front of the mentor, execute the master test suite in terminal:
```bash
python D:\InfraScan\tests\run_all_tests.py
```
- Observe all 13 suites pass with **100% success rate in ~69 seconds**.
