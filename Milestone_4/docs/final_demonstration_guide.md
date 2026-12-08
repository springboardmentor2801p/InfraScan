# InfraScan – Final Project Demonstration & Verification Workflow
## Step-by-Step Interactive Demonstration Guide

This guide outlines the complete 18-step demonstration workflow for **InfraScan – AI-Powered Crack & Damage Assessment for Civil Infrastructure** running locally at **`http://localhost:8000`**.

---

### Step 1: User Login & Role Selection
1. Open your browser and navigate to **[http://localhost:8000](http://localhost:8000)**.
2. In the top-right corner, click **Sign In**.
3. Use the one-click quick login role buttons (e.g. click **Inspector** with password `inspector123`, or **Civil Engineer** with password `engineer123`).
4. Notice the header updates with your authenticated role badge and access permissions.

---

### Step 2: Role-Tailored Infrastructure Dashboard
1. Click the **Dashboard** tab in the main navigation.
2. Observe role-specific KPI cards populated from real database queries:
   - **Inspector:** Assigned inspections, completed field scans, pending uploads, and defect counts.
   - **Civil Engineer:** Analyzed scans, defect detection rate, cracked surfaces, awaiting review, average crack length (mm), and max crack width (mm).
   - **Infrastructure Manager:** Total portfolio assets, portfolio health score %, urgent findings, active work orders, and maintenance completion progress.
   - **Administrator:** Total system users, active users, deployed AI models, audit events, and platform telemetry.
3. Observe the live **Damage Severity Distribution** chart and recent inspection feed.

---

### Step 3: Infrastructure Asset Registry & Selection
1. Click the **Assets** tab.
2. Browse through registered assets spanning 8 civil infrastructure categories (*Buildings, Bridges, Roads, Tunnels, Dams, Concrete structures, Retaining walls, Industrial structures*).
3. Search by name, UID, or filter by infrastructure type.
4. Click **View Details** on any asset to inspect construction year, material type, GPS coordinates, maintenance history, and condition score.

---

### Step 4 & 5: Field Inspection Scan & Image Ingestion
1. Click the **Inspect** tab (or **New Inspection Scan** button).
2. Select target infrastructure asset (e.g. *Golden Valley Suspension Bridge Pier 4*).
3. Upload an inspection image or select a sample from `/uploads/` (e.g. `sample_bridge_pier_crack.jpg`).
4. Enter weather conditions (e.g. *Clear / Dry*) and field notes.
5. Click **Submit & Run AI Assessment**.

---

### Step 6 to 11: AI Visualizer & Multi-Stage Telemetry
Navigate to the **AI Visualizer** tab to explore all 8 sub-views:
1. **4-Way Inspection Grid:** Compare Original Field Capture, Preprocessed Image, Attention U-Net Segmentation Mask, and YOLOv8 Defect Detection Overlay.
2. **Comparison Slider:** Drag the interactive split-screen divider with your mouse or finger to compare original surface vs. crack overlay.
3. **Explainable AI (Grad-CAM++):** Toggle between Original, Pure JET Heatmap, and Grad-CAM++ Overlay. Adjust the alpha blend slider ($0\%$ to $100\%$) to see which regions influenced the neural model.
4. **Point-to-Point Scale Calibration Tool:** Crosshair canvas tool allowing inspectors to click two points, enter a known physical distance (e.g. 50 mm), calculate the scale factor (`0.25 mm/px`), and recalculate geometry in real time.
5. **Quality Checks:** 7-parameter pre-flight evaluation table checking format, size, resolution, blur ($\sigma^2$), brightness ($\mu$), contrast, and sensor noise.
6. **11-Stage Inspection Pipeline:** Stage-by-stage execution sequence with live statuses and click-to-view telemetry modal.
7. **Data Augmentation:** 8-panel grid displaying the original image alongside 7 actual transformations (rotation, horizontal flip, vertical flip, contrast adjustment, zoom, Gaussian noise).
8. **Inspection Metadata:** Structured card breakdown of file, inspection, asset, and calibration metadata.

---

### Step 12: Geospatial Mapping & Damage Hotspots
1. Click the **Map View** tab.
2. Explore the interactive Leaflet map centered on municipal infrastructure assets.
3. Note the color-coded severity markers (Red = Critical, Orange = Severe, Yellow = Moderate, Green = Minor, Blue = Normal).
4. Click any marker to view asset condition score, latest inspection date, and defect summary.
5. Toggle hotspot density clusters.

---

### Step 13: Historical Damage Progression Tracking
1. Click the **Progression** tab.
2. Select an infrastructure asset and choose two inspection dates (Inspection A vs. Inspection B).
3. Click **Compare Progression Trajectory**.
4. View the comparative delta statistics (Length change $\Delta L$, Width change $\Delta W$, Deterioration Rate mm/month) and interactive Chart.js growth chart.

---

### Step 14: Multi-Factor Maintenance Prioritization
1. Click the **Maintenance** tab.
2. View automated maintenance work orders prioritized by ACI 224R-01 civil structural risk.
3. Review SLA resolution deadlines (Urgent: 3 days, High: 14 days, Medium: 60 days).
4. Toggle work order status between Assigned and Completed.

---

### Step 15 & 16: Automated Report Generation & Downloads
1. Click the **Reports** tab.
2. Review the catalog of completed inspection reports.
3. Test downloading for any inspection:
   - **PDF:** Opens a formal civil engineering inspection report complete with asset metadata, quantitative crack measurements, ACI 224R severity callout, embedded visual evidence (Figures 1-4), and PE sign-off block.
   - **Excel:** Downloads a multi-sheet `.xlsx` workbook (*Inspection Overview*, *Crack Geometry & Telemetry*, *Severity & Maintenance*).
   - **CSV:** Downloads a tabular comma-separated summary.
   - **JSON:** Opens raw machine-readable JSON structure in the browser.
4. In the header, click **Export Portfolio (Excel)** or **Export All Data (CSV)** to download multi-inspection bulk ledgers.

---

### Step 17: Notification & Alert Bell
1. In the top navigation bar, click the **Notification Bell** icon.
2. Notice unread alert counter badge and dropdown drawer.
3. Review alerts categorized across 5 severity levels (*Critical, High, Medium, Low, Informational*).
4. Click any notification to mark it as read.

---

### Step 18: Automated Testing & Cloud Deployment
1. **Run Full Test Suite:**
   ```bash
   python -m unittest discover -t InfraScanProject -s InfraScanProject -p "test_*.py"
   ```
   Verifies 71 passing tests across all modules.
2. **Launch via Docker:**
   ```bash
   docker-compose up --build -d
   ```
3. **Deploy to Render / Cloud:**
   Push repository to GitHub and connect to Render.com using pre-configured `render.yaml` and `Dockerfile`.
