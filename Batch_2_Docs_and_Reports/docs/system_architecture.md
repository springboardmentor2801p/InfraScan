# InfraScan — System Architecture and Inspection Workflows

## 1. System Overview

InfraScan is a full-stack, AI-powered civil infrastructure inspection and damage assessment platform. It enables civil engineers, certified inspectors, maintenance teams, and infrastructure managers to capture structural surface imagery, perform multi-model computer vision inference (classification, bounding-box detection, semantic segmentation), extract forensic geometric measurements (length, width, area, orientation, branching), and generate actionable remediation work orders.

```mermaid
flowchart TD
    subgraph PresentationLayer["Presentation Layer (React 19 / TypeScript / Vite / Tailwind)"]
        UI_Dash["Role Dashboard"]
        UI_Assets["Asset Inventory"]
        UI_Insp["Inspection Workspace"]
        UI_AI["AI Forensic Visualizer"]
        UI_Map["Geospatial GIS Map"]
        UI_Maint["Maintenance Work Orders"]
        UI_Reg["AI Model Registry"]
        UI_Audit["Regulatory Audit & Telemetry"]
    end

    subgraph APIGateway["Application & Security Layer (FastAPI REST APIs)"]
        AUTH["JWT Auth & Bcrypt Hash"]
        RBAC["5-Tier Role Access Control"]
        ROUTERS["REST API Routers\n(/assets, /inspections, /ai, /maintenance, /audit)"]
    end

    subgraph AIServices["AI & Computer Vision Services Layer (PyTorch & Ultralytics)"]
        IQA["Image Quality Assessment\n(Laplacian Blur, Illumination, Contrast)"]
        PREP["Preprocessing Pipeline\n(CLAHE, Bilateral Denoise, Tensor Scale)"]
        CNN["CrackClassifierCNN\n(SDNET2018 Binary Classifier)"]
        UNET["CrackUNet Segmentation\n(CFD/Crack500 Pixel-Level Masks)"]
        YOLO["YOLOv8n Object Detector\n(Bounding Box Region Localization)"]
        GEOM["Forensic Geometry Engine\n(Skeletonization, Width, Angle, Calibration)"]
        SEV["Structural Severity Engine\n(ACI-224R Standard Rule Matrix)"]
    end

    subgraph DataLayer["Persistence & Storage Layer"]
        DB[(SQLite / PostgreSQL\ninfra_scan.db)]
        UPLOADS["Local Disk / S3 Object Storage\n(/uploads/raw, /uploads/masks, /uploads/processed)"]
    end

    PresentationLayer -->|HTTPS / REST API| APIGateway
    APIGateway -->|Internal In-Memory / Multiprocess| AIServices
    APIGateway -->|SQLAlchemy ORM| DB
    AIServices -->|Store Predictions & Masks| UPLOADS
    APIGateway -->|Serve Static Captures & Masks| PresentationLayer
```

---

## 2. End-to-End Inspection & AI Inference Workflow

The civil engineering inspection lifecycle follows a strict forensic verification sequence to ensure safety and prevent erroneous automated verdicts:

```mermaid
sequenceDiagram
    autonumber
    actor Inspector as Infrastructure Inspector
    participant WebUI as Frontend (Inspection Workspace)
    participant API as FastAPI Backend Gateway
    participant IQA as Quality Assessment Engine
    participant AI as Multi-Model AI Engine
    actor PE as Civil Engineer (PE / SE)
    actor Maint as Maintenance Engineer

    Inspector->>WebUI: Capture or Upload Structural Image
    WebUI->>API: POST /api/ai/quality (Multipart File)
    API->>IQA: Evaluate Blur, Illumination, Contrast & Resolution
    IQA-->>API: Quality Score (e.g., 94.5/100, EXCELLENT)
    API-->>WebUI: Quality Verdict (Proceed or Warn/Reject)

    Inspector->>WebUI: Submit for Deep Learning Analysis (optional scale mm/px)
    WebUI->>API: POST /api/ai/infer (Image + pixel_scale_mm)
    API->>AI: 1. CLAHE Enhancement & Bilateral Denoising
    API->>AI: 2. CrackClassifierCNN Forward Pass (Crack Presence)
    API->>AI: 3. CrackUNet Forward Pass (Binary Pixel Mask)
    API->>AI: 4. YOLOv8n Forward Pass (Crack Bounding Boxes)
    API->>AI: 5. Skeletonization & Distance Transform (Length & Width)
    API->>AI: 6. ACI-224R Structural Severity Mapping
    AI-->>API: Multi-Modal Predictions + Mask URL + Geometry
    API-->>WebUI: Render Interactive Overlay (Mask + YOLO Boxes + Forensic Metrics)

    Inspector->>WebUI: Create Inspection Record linked to Asset
    WebUI->>API: POST /api/inspections (Pending PE Review)
    API-->>WebUI: Inspection #26 Created

    PE->>WebUI: Review AI Segmentation & Forensic Measurements
    PE->>API: PUT /api/inspections/{id}/review (Status: Approved, Sign-off Notes)
    API-->>WebUI: Signed-Off by Professional Engineer

    PE->>WebUI: Generate Maintenance Work Order
    WebUI->>API: POST /api/maintenance (WO-2026-XXXX, Epoxy Injection)
    Maint->>WebUI: Update Work Order Status (In Progress -> Completed)
```

---

## 3. Five-Tier Role-Based Access Control (RBAC) Architecture

| Role | Core Responsibilities | Permitted Operations | Restricted Operations |
|------|-----------------------|----------------------|-----------------------|
| **Civil Engineer (PE / SE)** | Structural integrity analysis, formal sign-off, severity evaluation | Review inspections, approve AI findings, create work orders, analyze geometry | Cannot decommission infrastructure assets |
| **Infrastructure Inspector** | Field imagery capture, surface scanning, initial inspection creation | Upload images, run AI inference, create inspection records, evaluate quality | Cannot perform PE sign-off, delete assets, or promote AI models |
| **Maintenance Engineer** | Work order execution, remediation scheduling, repair logging | View assigned work orders, update task progress, log repair costs | Cannot approve inspections or modify AI models |
| **Infrastructure Manager** | Portfolio oversight, budget allocation, compliance monitoring | Full asset CRUD, audit ledger review, manage work orders, assign teams | Cannot modify model weights |
| **Administrator** | System operations, model versioning, regulatory telemetry | User management, AI model promotion/rollback, system health monitoring | Governed by regulatory immutable audit trail |

---

## 4. Multi-Model AI Architecture

1. **CrackClassifierCNN**:
   - 4-Stage deep convolutional network with residual connections, batch normalization, ReLU activation, and adaptive average pooling.
   - Trained on SDNET2018 (56,092 civil infrastructure images across concrete decks, pavements, and walls).
   - Serves as the first-stage gate to minimize false positive triggers.

2. **CrackUNet**:
   - U-Net encoder-decoder architecture with 4 contracting levels, bottleneck, 4 expanding levels with skip connections, and a 1x1 convolution output layer.
   - Trained on CFD (CrackForest Dataset) and CRACK500 (CrackSeg benchmark) with 11,298 image-mask pairs.
   - Generates pixel-accurate binary crack segmentation masks.

3. **YOLOv8n Detector**:
   - Lightweight anchor-free single-stage object detector (3.15M parameters).
   - Predicts bounding-box coordinates `[x1, y1, x2, y2]` and detection confidence scores for crack damage regions.

4. **Forensic Geometry & Calibration Engine**:
   - Morphological skeletonization generates single-pixel medial axes.
   - Arc-length computation along skeleton calculates crack length.
   - Euclidean distance transform sampled along medial axis determines mean and maximum crack width.
   - Scale Calibration: If optical target is calibrated (`pixel_scale_mm > 0`), reports physical millimeter dimensions; otherwise strictly reports pixel dimensions to prevent misleading measurements.
