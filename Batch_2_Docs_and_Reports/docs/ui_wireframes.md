# InfraScan — UI Wireframes and Screen Layouts

## 1. Application Navigation & Global Layout

The user interface follows a modern civil engineering operations center design with responsive sidebar navigation, real-time backend health telemetry, active persona indicator, and dedicated role-filtered modules:

```
+----------------------------------------------------------------------------------------------------+
|  [Logo] InfraScan Civil OS      [Backend: Online (0.4ms)]  [Notifications (2)]  [Dr. Marcus Vance, PE (Civil Engineer)] |
+-----------------+----------------------------------------------------------------------------------+
| Navigation      | Main Viewport                                                                    |
|                 |                                                                                  |
| > Dashboard     |  [Active Tab Content]                                                            |
| > Assets        |                                                                                  |
| > Inspection    |                                                                                  |
| > Map View      |                                                                                  |
| > Work Orders   |                                                                                  |
| > Progression   |                                                                                  |
| > Reports       |                                                                                  |
| > Model Hub     |                                                                                  |
| > Audit & Logs  |                                                                                  |
+-----------------+----------------------------------------------------------------------------------+
```

---

## 2. Screen 1: Infrastructure Asset Inventory (`AssetManagement.tsx`)

Manages physical assets across all target categories (Bridges, Roads, Buildings, Tunnels, Dams, Retaining Walls):

```
+----------------------------------------------------------------------------------------------------+
| Infrastructure Asset Registry                                     [+ Register New Asset]            |
| Search: [ Pier / Viaduct... ]   Type: [ All Types v ]   Condition: [ All v ]   Sort: [ Health v ]  |
+----------------------------------------------------------------------------------------------------+
| Code         | Name                        | Type     | Location          | Health | Condition | Actions    |
|--------------+-----------------------------+----------+-------------------+--------+-----------+------------|
| BRG-CA-402   | Golden Gate Pier 4          | Bridges  | San Francisco, CA | 74%    | Fair      | [View][Edit]|
| TUN-NY-108   | Lincoln Tunnel North Tube   | Tunnels  | New York, NY      | 88%    | Good      | [View][Edit]|
| RD-TX-501    | Interstate 35 Viaduct Deck  | Roads    | Austin, TX        | 58%    | Poor      | [View][Edit]|
| BLD-IL-204   | Municipal Civic Tower Core  | Buildings| Chicago, IL       | 92%    | Good      | [View][Edit]|
+----------------------------------------------------------------------------------------------------+
```

---

## 3. Screen 2: Inspection Workspace & AI Analysis (`InspectionWorkspace.tsx`)

Interactive deep learning analysis workspace supporting live upload, image quality checking, multi-model execution, mask overlay with opacity control, and forensic dimension inspection:

```
+----------------------------------------------------------------------------------------------------+
| Inspection Capture & AI Analysis Workspace                                                        |
+--------------------------------------------------+-------------------------------------------------+
| Upload & Raw Capture                             | AI Multi-Model Inference Results                |
|                                                  |                                                 |
| [ Drag & Drop Surface Imagery or Browse ]        | [ Mask Overlay: [====|====] 65% ]  [v] Show Box |
| Image Quality Telemetry:                         |                                                 |
| - Resolution: 1200 x 896 px (Valid)              | +---------------------------------------------+ |
| - Sharpness / Blur: 2271.8 (EXCELLENT)           | | [ Rendered Image with Magenta Crack Mask   ] | |
| - Mean Luminance: 142.1 / 255 (Optimal)          | | [ YOLOv8 Bounding Boxes: 'crack' (conf: 0.9)| | |
| - Quality Status: [ EXCELLENT - Ready for AI ]   | +---------------------------------------------+ |
|                                                  | Defect Type: Concrete Structural Crack          |
| Physical Scale Calibration:                      | Crack Pattern: Alligator (Map) Cracking         |
| [X] Optical Target Calibrated: [ 0.25 ] mm/pixel | Damage Severity: [ CRITICAL DAMAGE ]            |
|                                                  | Overall AI Confidence: 94.8%                    |
|                                                  |                                                 |
| [ Run Full AI Multi-Model Analysis ]             | Forensic Geometry Metrics:                      |
|                                                  | - Arc-Length: 1,943.0 mm (7,772 px)             |
|                                                  | - Mean Width: 4.85 mm (19.4 px)                 |
|                                                  | - Max Width: 37.86 mm (151.4 px)                |
|                                                  | - Surface Area: 14,820 mm²                      |
|                                                  | - Crack Density: 8.42% of surface               |
|                                                  | - Dominant Angle: 84.2° (Shear orientation)     |
|                                                  | - Branching Nodes: 12 bifurcation junctions     |
+--------------------------------------------------+-------------------------------------------------+
| Inspection Metadata: Asset: [ Golden Gate Pier 4 v ] Inspector: Sarah Lin, CWI                    |
| [ Save Inspection Record ]                                      [ Request PE Engineering Review ]  |
+----------------------------------------------------------------------------------------------------+
```

---

## 4. Screen 3: Geospatial GIS Infrastructure Damage Map (`GeospatialMap.tsx`)

Interactive Leaflet.js mapping with color-coded severity markers, asset clusters, and damage heatmaps:

```
+----------------------------------------------------------------------------------------------------+
| Geospatial Infrastructure Damage Map                                                               |
| Filter by Severity: [x] Critical (Red)  [x] High (Orange)  [x] Medium (Yellow)  [x] Low (Green)    |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|            [Map Canvas - Leaflet.js / OpenStreetMap Tiles]                                         |
|                                                                                                    |
|                  ( ! ) Pier 4E (Critical - 37.8199, -122.4783)                                     |
|                        |-- Max Width: 37.8mm                                                       |
|                        |-- Work Order: WO-2026-19764 (Epoxy Injection)                             |
|                        +-- [Open Full Inspection]                                                  |
|                                                                                                    |
|             ( * ) Tunnel Tube 2 (Normal)           ( ! ) I-35 Deck (High Severity)                 |
|                                                                                                    |
+----------------------------------------------------------------------------------------------------+
```

---

## 5. Screen 4: Maintenance Work Orders (`MaintenancePrioritization.tsx`)

Prioritized maintenance work orders with ACI-224R severity classification, target deadlines, cost estimations, and PE sign-off tracking:

```
+----------------------------------------------------------------------------------------------------+
| Maintenance Prioritization & Work Orders                          [+ Create Custom Work Order]     |
| Queue Status: [ 4 Scheduled ]  [ 2 In Progress ]  [ 5 Completed ]         Total Cost: $118,500 USD  |
+----------------------------------------------------------------------------------------------------+
| Code        | Asset Name           | Remediation Action       | Priority | Deadline   | Cost     | PE Sign |
|-------------+----------------------+--------------------------+----------+------------+----------+---------|
| WO-2026-001 | Golden Gate Pier 4   | High-Pressure Epoxy Inj. | Critical | 2026-11-15 | $18,500  | [Signed]|
| WO-2026-002 | I-35 Viaduct Deck    | Asphalt Polymer Overlay  | High     | 2026-11-30 | $34,000  | [Signed]|
| WO-2026-003 | Lincoln Tunnel Tube  | Grout Sealing & Joint Fix| Medium   | 2026-12-10 | $12,000  | [Pending|
+----------------------------------------------------------------------------------------------------+
```

---

## 6. Screen 5: AI Model Registry & Evaluation Hub (`ModelRegistry.tsx`)

Tracks deployed deep learning model checkpoints, empirical benchmarks, production promotion, and rollback capabilities:

```
+----------------------------------------------------------------------------------------------------+
| AI Model Registry & Benchmarking Center                                                            |
+----------------------------------------------------------------------------------------------------+
| Model Key                   | Architecture | Task                 | Checkpoint                 | Status     | Actions    |
|-----------------------------+--------------+----------------------+----------------------------+------------+------------|
| InfraScan-CrackSeg-UNet     | CrackUNet    | Crack Segmentation   | crackseg_unet_prod.pth     | PRODUCTION | [Rollback] |
| InfraScan-YOLOv8n-Detector  | YOLOv8n      | Bounding-Box Localiz.| experimental_yolo_base.pt  | ACTIVE     | [Promote]  |
| InfraScan-SDNet-Classifier  | 4-Stage CNN  | Crack Classification | sdnet_classifier_prod.pth  | PRODUCTION | [Rollback] |
| InfraScan-CCSS-UNet         | CrackUNet    | Road Crack Seg.      | ccss_crack_unet_prod.pth   | BENCHMARK  | [Compare]  |
+----------------------------------------------------------------------------------------------------+
| Active Production Benchmark:                                                                       |
| - U-Net Multi-Source Segmentation: mIoU = 0.2871 | Dice = 0.3907 | Precision = 0.3512 | Recall = 0.5094 |
| - SDNET2018 Binary Classifier: Accuracy = 74.69% | Macro F1 = 55.73% | Samples Evaluated = 8,417   |
| - YOLOv8n Bounding Box Detector: mAP@50 = 0.0399 | Precision = 0.071 | Inference Speed = 38.4ms/img|
+----------------------------------------------------------------------------------------------------+
```
