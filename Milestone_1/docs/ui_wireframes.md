# InfraScan – UI Wireframes & Layout Specification (Milestone 1)

## 1. Global Navigation Bar & Sidebar
```
+----------------------------------------------------------------------------------------------------+
|  [Logo] InfraScan Civil AI   |  Assets  |  Inspections  |  Damage Map  |  Analytics  |  [User: Brody, PE] |
+----------------------------------------------------------------------------------------------------+
```
* **Top Header:** Organization branding, global status indicators, user profile pill with active role badge (`Civil Engineer`), alert notification bell (with unread badge counter), and quick logout.
* **Responsive Sidebar:** Collapsible navigation drawer supporting mobile field screens and desktop multi-monitor engineering consoles.

---

## 2. Infrastructure Asset Directory (`/assets`)
```
+----------------------------------------------------------------------------------------------------+
| Infrastructure Asset Registry                                        [ + Register New Asset ]       |
| Filter by Type: [ All Types ▼ ]   Search: [ Highway 101... ]        Sort: [ Condition Score ▼ ]    |
+----------------------------------------------------------------------------------------------------+
| UID          Name                           Type        Location           Condition   Action      |
+----------------------------------------------------------------------------------------------------+
| BLD-2026-001 Metropolitan Civic Tower       Buildings   450 Govt Way       82.5% [Good] [View]     |
| BRG-2026-002 Golden Valley Bridge Pier 4    Bridges     Hwy 101 Mile 14    68.0% [Fair] [View]     |
| ROA-2026-003 North Arterial Expressway      Roads       Interstate MP 42   74.0% [Fair] [View]     |
| DAM-2026-005 Pine Creek Spillway            Dams        Pine Reservoir     79.0% [Good] [View]     |
+----------------------------------------------------------------------------------------------------+
```

---

## 3. Image Capture & Inspection Ingestion Screen (`/inspections/new`)
```
+----------------------------------------------------------------------------------------------------+
| New Field Inspection Upload: Golden Valley Bridge Pier 4 (BRG-2026-002)                           |
+----------------------------------------------------------------------------------------------------+
| [ Source: Mobile Camera / Drone / Upload ]                                                         |
|                                                                                                    |
|    +----------------------------------------------------+   Quality Pre-Flight Diagnostics:        |
|    |                                                    |   - Format: JPEG Valid [OK]              |
|    |            [ DRAG & DROP INSPECTION IMAGE ]        |   - Resolution: 640x640px [OK]           |
|    |                        or                          |   - Blur Variance: 142.5 (>100.0) [PASS] |
|    |                [ Select File / Camera ]            |   - Luminance: 112.4 (>45.0) [PASS]      |
|    |                                                    |   - Duplicate Check: Clean [PASS]        |
|    +----------------------------------------------------+                                          |
|                                                                                                    |
| [ Rotate Left 90° ]   [ Rotate Right 90° ]   [ Crop Region ]   [ Run AI Defect Assessment ]         |
+----------------------------------------------------------------------------------------------------+
```

---

## 4. Multi-View AI Damage Analysis Screen (Module 18)
```
+----------------------------------------------------------------------------------------------------+
| Inspection Analysis: INSP-BRG-202-004128  | Asset: Golden Valley Bridge Pier 4 | Severity: SEVERE  |
+----------------------------------------------------------------------------------------------------+
| [ Tab: 4-Way Comparison ]   [ Tab: Interactive Mask ]   [ Tab: Grad-CAM ]   [ Tab: Work Order ]   |
+----------------------------------------------------------------------------------------------------+
|  (1) Original Field Image       (2) Preprocessed & ROI      (3) Detection & Mask   (4) Grad-CAM    |
|  +-----------------------+     +-----------------------+   +-------------------+  +---------------+|
|  |                       |     |  CLAHE + Bilateral    |   | [Crack] 94.2%     |  | Heatmap Sali- ||
|  |   Rough Concrete      |     |  Edge Sharpening      |   | Mask Overlay (Red)|  | ency Jet Color||
|  |                       |     |                       |   | Yellow Boundary   |  |               ||
|  +-----------------------+     +-----------------------+   +-------------------+  +---------------+|
|                                                                                                    |
| Quantitative Geometry & Defect Telemetry:                                                         |
| - Total Crack Length: 124.5 mm (498.0 px)            - Max Crack Width: 2.75 mm (11.0 px)         |
| - Average Crack Width: 1.42 mm (5.7 px)              - Crack Orientation: 82.4° (Vertical)        |
| - Branching Nodes: 2 Junctions                      - Surface Crack Density: 3.82%               |
| - Surface Defect: Concrete Spalling (Conf: 89.1%)    - Severity Category: CRITICAL                |
| - Recommended Priority: Urgent Engineering Review   - Maintenance Task: Dispatched to Maint Lead  |
|                                                                                                    |
| Actions:  [ Download Engineering PDF Report ]  [ Export Excel ]  [ Sign-off Review ]  [ Re-analyze ]|
+----------------------------------------------------------------------------------------------------+
```
