<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,50:0f766e,100:2dd4bf&height=240&section=header&text=InfraScan&fontSize=76&fontColor=ffffff&animation=fadeIn&fontAlignY=36&desc=See%20Beyond%20the%20Surface.%20Understand%20the%20Health%20of%20Infrastructure.&descSize=18&descAlignY=58" width="100%" alt="InfraScan banner"/>

<a href="https://infrascan.pages.dev">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=21&pause=1100&color=2DD4BF&center=true&vCenter=true&width=800&height=48&lines=Screen.+Detect.+Segment.+Explain.;Quantized+INT8+ONNX+%2B+Dual-Domain+YOLOv8.;From+raw+inspection+pixels+to+engineering+decisions." alt="Typing animation"/>
</a>

<br/>

<a href="https://infrascan.pages.dev"><img src="https://img.shields.io/badge/LIVE_APP-infrascan.pages.dev-2dd4bf?style=for-the-badge&labelColor=0f172a" alt="Live app"/></a>
<a href="https://shubhadeep357-infrascan-api.hf.space/health"><img src="https://img.shields.io/badge/API_ENGINE-Hugging_Face_Spaces-22c55e?style=for-the-badge&labelColor=0f172a" alt="API health"/></a>
<img src="https://img.shields.io/badge/DATABASE-Neon_PostGIS-3b82f6?style=for-the-badge&labelColor=0f172a" alt="Neon PostGIS"/>
<img src="https://img.shields.io/badge/LICENSE-MIT-a855f7?style=for-the-badge&labelColor=0f172a" alt="MIT License"/>

<br/>

<img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"/>
<img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI"/>
<img src="https://img.shields.io/badge/React-19.3-20232A?style=flat-square&logo=react&logoColor=61DAFB" alt="React"/>
<img src="https://img.shields.io/badge/Vite-8.3-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite"/>
<img src="https://img.shields.io/badge/PyTorch-2.2+-EE4C2C?style=flat-square&logo=pytorch&logoColor=white" alt="PyTorch"/>
<img src="https://img.shields.io/badge/YOLOv8-Ultralytics-00FFFF?style=flat-square" alt="YOLOv8"/>
<img src="https://img.shields.io/badge/ONNX_Runtime-INT8-005CED?style=flat-square&logo=onnx&logoColor=white" alt="ONNX Runtime"/>
<img src="https://img.shields.io/badge/PostgreSQL_+_PostGIS-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostGIS"/>
<img src="https://img.shields.io/badge/Leaflet-1.9.4-199900?style=flat-square&logo=leaflet&logoColor=white" alt="Leaflet"/>

<br/><br/>

### An end-to-end civil infrastructure intelligence workstation
*Computer vision, calibrated crack metrology, explainable AI and PostGIS spatial analytics, unified in one auditable inspection workflow for bridges, roads and tunnels.*

<br/>

[**Live Workstation**](https://infrascan.pages.dev) &nbsp;·&nbsp; [**Product Tour**](#product-tour) &nbsp;·&nbsp; [**Architecture**](#system-architecture) &nbsp;·&nbsp; [**AI Cascade**](#4-stage-neural-inference-cascade) &nbsp;·&nbsp; [**Benchmarks**](#model-benchmarks) &nbsp;·&nbsp; [**API**](#api-reference-23-routes) &nbsp;·&nbsp; [**Local Setup**](#local-development-setup)

</div>

---

## Table of Contents

1. [The Problem](#the-problem)
2. [The Solution](#the-solution)
3. [Product Tour](#product-tour)
4. [System Architecture](#system-architecture)
5. [4-Stage Neural Inference Cascade](#4-stage-neural-inference-cascade)
6. [Model Benchmarks](#model-benchmarks)
7. [Datasets](#datasets)
8. [Explainable AI](#explainable-ai-grad-cam)
9. [Crack Metrology and Standards](#crack-metrology-and-standards)
10. [Severity and Maintenance Workflow](#severity-and-maintenance-workflow)
11. [Production Engineering Challenges](#production-engineering-challenges-solved)
12. [API Reference](#api-reference-23-routes)
13. [Repository Structure](#repository-structure)
14. [Local Development Setup](#local-development-setup)
15. [Limitations and Responsible Use](#limitations-and-responsible-use)
16. [Roadmap](#roadmap)
17. [License and Acknowledgements](#license-and-acknowledgements)

---

## The Problem

Public bridges, roadways and tunnels age continuously under heavy service loads, yet critical condition evidence stays trapped in disconnected workflows.

<div align="center">

| 01 · Fragmentation | 02 · Subjectivity | 03 · Prioritization Gap |
|:---:|:---:|:---:|
| Site photos, handwritten logs, coordinates and spreadsheets live in separate folders, so engineers never see the full asset history in one place. | Manual visual surveys rely on subjective estimation without calibrated scales, so deterioration is hard to compare across inspection cycles. | Without a link between measured distress, condition ratings and spatial networks, urgent interventions are hard to rank before minor defects escalate. |

</div>

<div align="center">
  <img src="docs/assets/landing-challenge.png" alt="InfraScan landing page: The Infrastructure Challenge" width="92%"/>
  <br/>
  <sub><b>Figure 1.</b> The three structural gaps InfraScan addresses: fragmentation, subjectivity and prioritization delay.</sub>
</div>

## The Solution

**InfraScan** standardizes the entire inspection lifecycle into one deterministic, auditable pipeline: capture, quality gate, cascaded AI inference, calibrated metrology, ASTM D6433-style condition rating, geospatial persistence, alerting and engineer sign-off.

<div align="center">

| 11.4 ms Screening | Dual-Domain Detection | INT8 Pixel Masks | Explainable and Traceable |
|:---:|:---:|:---:|:---:|
| MobileNetV3 Tier-1 filter exits early on intact surfaces | Separate YOLOv8n models for Indian roadways (RDD2022) and close-up concrete (Crack500 / CFD) | Attention U-Net quantized from 30.04 MB to **9.53 MB** INT8 ONNX | Grad-CAM heatmaps, severity scoring, longitudinal deltas and PDF reports |

</div>

<div align="center">
  <img src="docs/assets/landing-hero.png" alt="InfraScan landing page hero with 3D structural digital twin" width="92%"/>
  <br/>
  <sub><b>Figure 2.</b> InfraScan landing page: computer vision, precision metrology and geospatial intelligence for defensible maintenance decisions.</sub>
</div>

> [!IMPORTANT]
> **Engineering decision-support disclaimer.** InfraScan assists civil engineers and asset managers with standardized triage and documentation. Image-based measurements are **not** a substitute for physical non-destructive testing (NDT) or structural load analysis. Critical findings flag mandatory review by a licensed structural engineer.

---

## Product Tour

A walkthrough of the live workstation at [infrascan.pages.dev](https://infrascan.pages.dev).

### 1 · Operations and Health Command

A consolidated fleet view: monitored assets, critical findings, distress hotspots, estimated M&R budget, ASTM D6433 condition-tier distribution and AI engine runtime status.

<div align="center">
  <img src="docs/assets/dashboard-overview.png" alt="InfraScan Infrastructure Operations and Health Command dashboard" width="95%"/>
  <br/>
  <sub><b>Figure 3.</b> Fleet dashboard: PCI-tier health distribution, 5/5 AI engines active, ONNX Runtime on CPU, role-aware field inspector focus.</sub>
</div>

### 2 · Inspection and Computer Vision Workspace

Upload a still photo or dashcam/drone frame against a registered PostGIS asset. The workspace exposes five synchronized evidence layers: **Raw Capture, Defect Overlays, Segmentation Mask, Explainability (Grad-CAM) and Metrology Analysis**, plus the BCI condition score, Eurocode 2 aperture thresholds and crack-width profile.

<div align="center">
  <img src="docs/assets/inspection-overlays.png" alt="Inspection workspace with YOLOv8 defect overlays, BCI score and crack width profile" width="95%"/>
  <br/>
  <sub><b>Figure 4.</b> Defect overlays (D00 / D10 / D40 classes with confidence), BCI condition assessment and crack-width profile along the centerline.</sub>
</div>

<br/>

<div align="center">
  <img src="docs/assets/inspection-gradcam.png" alt="Grad-CAM explainability heatmap over detected potholes" width="95%"/>
  <br/>
  <sub><b>Figure 5.</b> Grad-CAM saliency heatmap with adjustable opacity. Attention concentrates on the distressed pavement, not on the truck, sky or vegetation.</sub>
</div>

### 3 · Geospatial Damage Map

Six switchable GIS layers (asset distribution, structural health, defect distribution, maintenance priority, inspection coverage, geographic density) over Dark GIS, Street Map or Satellite basemaps, backed by PostGIS `Point(4326)` geometries.

<div align="center">
  <img src="docs/assets/gis-damage-map.png" alt="PostGIS and Leaflet damage map of Indian infrastructure assets" width="95%"/>
  <br/>
  <sub><b>Figure 6.</b> Interactive Leaflet map with asset explorer, condition filters, WGS84 coordinates and a data-coverage legend.</sub>
</div>

### 4 · Alert Center and Notification Intelligence

Structural hazard monitoring, severity filtering, acknowledgment audit trail and one-click navigation back to the inspection evidence.

<div align="center">
  <img src="docs/assets/alert-center.png" alt="Alert Center with critical and moderate structural alerts" width="95%"/>
  <br/>
  <sub><b>Figure 7.</b> Alert register with engineering context, acknowledgment persistence and evidence navigation.</sub>
</div>

<details>
<summary><b>Landing page: institutional stewardship and workstation access</b></summary>
<br/>
<div align="center">
  <img src="docs/assets/landing-cta.png" alt="InfraScan landing page: Institutional Stewardship and workstation access" width="92%"/>
  <br/>
  <sub><b>Figure 8.</b> Role-gated workstation access: sign in or register an institutional engineering role.</sub>
</div>
</details>

---

## System Architecture

A decoupled, zero-idle-cost cloud architecture separating edge static delivery, containerized AI compute and serverless spatial persistence.

```mermaid
flowchart TB
    subgraph Edge["Edge Frontend: Cloudflare Pages (infrascan.pages.dev)"]
        UI["React 19.3 + Vite 8.3 SPA"]
        MAP["Leaflet 1.9.4 GeoJSON Map"]
        XAI_UI["Multi-Layer Canvas and XAI Viewer"]
    end
    subgraph Backend["AI Compute Engine: Hugging Face Spaces (Docker, port 7860)"]
        API["FastAPI 0.115+ REST Gateway<br/>JWT, OAuth2, RBAC, CORS"]
        ORCH["AI Orchestrator and Preprocessor<br/>CLAHE, Denoising, Quality Gate"]
        MODELS["4-Stage Inference Pipeline<br/>PyTorch + YOLOv8 + ONNX Runtime INT8"]
        PDF["FPDF2 Engineering Report Builder"]
    end
    subgraph Data["Serverless Spatial Database: Neon PostgreSQL 16 + PostGIS"]
        PG[("Users, Assets, Inspections,<br/>Defects, Alerts")]
    end
    UI & MAP & XAI_UI -- "HTTPS / JSON + Multipart" --> API
    API --> ORCH --> MODELS
    API --> PDF
    API <-- "SQLAlchemy + GeoJSON" --> PG
    style Edge fill:#0f172a,stroke:#2dd4bf,color:#fff
    style Backend fill:#0b2a4a,stroke:#38bdf8,color:#fff
    style Data fill:#0f172a,stroke:#34d399,color:#fff
```

### End-to-end request lifecycle

1. **Acquisition.** An inspector selects a monitored asset (e.g. `BR-IND-01`) and uploads an image or video over multipart HTTPS.
2. **Quality gate.** OpenCV checks Laplacian-variance blur and luminance exposure, then applies CLAHE contrast enhancement and bilateral denoising (`preprocessor.py`).
3. **Cascaded inference.** Tier-1 screening, dual YOLOv8n localization and INT8 Attention U-Net segmentation (`ai_orchestrator.py`).
4. **Metrology, XAI and severity.** Skeleton-based length/width/density, Grad-CAM attribution and weighted severity scoring.
5. **Persistence and alerting.** Defects, artifact paths and model-version metadata commit to Neon PostGIS; Severe/Critical findings raise alerts.

### PostGIS relational schema

```mermaid
erDiagram
    USER ||--o{ INSPECTION : "conducts / reviews"
    INFRASTRUCTURE_ASSET ||--o{ INSPECTION : "monitored via"
    INSPECTION ||--o{ DEFECT_RECORD : "yields"
    INFRASTRUCTURE_ASSET ||--o{ NOTIFICATION_ALERT : "triggers"
    USER {
        uuid id PK
        string email
        string full_name
        enum role "admin | inspector | civil_engineer | manager"
    }
    INFRASTRUCTURE_ASSET {
        uuid id PK
        string asset_code "e.g. BR-IND-01"
        string name
        enum asset_type "bridge | road | tunnel | building"
        geometry coordinates "PostGIS Point(4326)"
    }
    INSPECTION {
        uuid id PK
        uuid asset_id FK
        uuid inspector_id FK
        enum status "pending | under_review | approved | critical_action"
        float max_crack_width_mm
        float total_crack_length_mm
        string severity_rating
    }
    DEFECT_RECORD {
        uuid id PK
        uuid inspection_id FK
        string defect_class
        float confidence
        json bbox_xyxy
        float area_px
    }
```

---

## 4-Stage Neural Inference Cascade

Each stage compensates for the blind spots of the others, and intact surfaces exit early to save downstream compute.

```mermaid
flowchart LR
    IMG["Raw Input"] --> PRE["Preprocessor<br/>Blur and Exposure Check<br/>CLAHE"]
    PRE --> T1["Tier-1 Screener<br/>MobileNetV3-Small (6.17 MB)<br/>98.8% Val Acc, 11.4 ms"]
    T1 -- "Intact Surface" --> CLEAN["No Visible Damage"]
    T1 -- "Crack Detected" --> T2A["Roadway Detector<br/>YOLOv8n RDD2022 India (6.18 MB)<br/>D00, D10, D20, D40"]
    T1 -- "Crack Detected" --> T2B["Close-Up Detector<br/>YOLOv8n Crack500/CFD (6.17 MB)<br/>Fine structural cracks"]
    T2A & T2B --> T3["Pixel Segmenter<br/>Attention U-Net INT8 ONNX (9.53 MB)<br/>0.764 mIoU, 0.842 Dice"]
    T3 --> GEO["Metrology and XAI<br/>Skeleton length, width, density<br/>Grad-CAM + Severity"]
    style T1 fill:#0f172a,stroke:#2dd4bf,color:#fff
    style T2A fill:#1d4ed8,stroke:#93c5fd,color:#fff
    style T2B fill:#1d4ed8,stroke:#93c5fd,color:#fff
    style T3 fill:#065f46,stroke:#34d399,color:#fff
    style GEO fill:#312e81,stroke:#a5b4fc,color:#fff
```

<details>
<summary><b>Why both detection and segmentation?</b></summary>
<br/>

| Dimension | YOLOv8n detection | Attention U-Net segmentation | Combined advantage |
|---|---|---|---|
| Output | Multi-class bounding boxes (D00 / D10 / D20 / D40) | Binary crack foreground mask | YOLO names the defect, U-Net isolates the exact fracture pixels |
| Metrology readiness | Boxes inflate the area of diagonal cracks | Exact mask enables skeletonization and width via EDT | Severity is scored on real crack geometry, not box area |
| Deployment | 6.18 MB PyTorch / 12.18 MB ONNX | 30.04 MB FP32 → 9.53 MB INT8 (3.15× smaller) | CPU-only serving without a GPU |

The Attention U-Net uses additive attention gates on skip connections to suppress aggregate and texture noise while preserving thin 1–3 px crack continuity.

</details>

---

## Model Benchmarks

All production weights live in `infrascan_backend/` and were evaluated on held-out splits. Numbers are reported as measured, including the modest detector scores, because honest metrics matter more than inflated ones.

| Stage | Model | Artifact | Format | Size | Metrics | Latency |
|---|---|---|---|---|---|---|
| Tier-1 Screener | MobileNetV3-Small (transfer learning) | `concrete_screening_resnet.pt` | PyTorch FP32 | 6.17 MB | **98.8%** val accuracy · **100.0%** specificity (SDNET2018) | 11.4 ms |
| Tier-2A Roadway | YOLOv8n, 15 epochs | `rdd2022_yolov8n.pt` / `.onnx` | PyTorch / ONNX | 6.18 MB | **0.226** mAP@50 · 0.0957 mAP@50:95 | 90.3 ms |
| Tier-2B Close-Up | YOLOv8n, 25 epochs | `infrascan_crack500_cfd/best.pt` | PyTorch FP32 | 6.17 MB | 0.179 peak mAP@50 · 0.563 precision | ~88.0 ms |
| Tier-2C Segmenter | 4-stage Attention U-Net | `attention_unet_int8.onnx` | INT8 ONNX | 9.53 MB (from 30.04 MB) | **0.764** mIoU · **0.842** Dice/F1 | 142.0 ms |
| Research baseline | Vision Transformer | `vit_crack_transformer.pt` | PyTorch FP32 | 327.73 MB | Offline comparison only | n/a |

**INT8 quantization impact.** Exporting the U-Net from FP32 PyTorch to static INT8 ONNX cut memory by **68.3%** (30.04 → 9.53 MB) and enabled sub-150 ms CPU segmentation. The ViT baseline was deliberately excluded from production because of its roughly 53× larger footprint.

---

## Datasets

InfraScan enforces strict task-to-annotation alignment: image-level classification data is never used for pixel-level width estimation, and roadway detectors are kept separate from close-up concrete detectors.

| Dataset | Domain | Annotation | Role |
|---|---|---|---|
| **SDNET2018** | Bridge decks, walls, pavements | Image-level (cracked / non-cracked) | Validates Tier-1 specificity |
| **Concrete Crack Images (227×227)** | Close-up concrete patches | Image-level | Trains the Tier-1 MobileNetV3 screener |
| **RDD2022 (India subset)** | Wide-angle Indian road dashcam / mobile imagery | Bounding boxes (D00, D10, D20, D40) | Trains the Tier-2A roadway detector |
| **CrackForest (CFD) + Crack500** | Close-up asphalt and concrete fractures | Boxes and pixel masks | Trains the Tier-2B detector and Tier-2C segmenter |

---

## Explainable AI (Grad-CAM)

Engineers cannot act on opaque predictions. InfraScan computes Gradient-weighted Class Activation Maps over the final convolutional features and blends a JET heatmap onto the inspection frame (`xai_explainer.py`). The workspace offers *Heatmap Blended*, *Grad-CAM Heatmap*, *Original Image* and *Segmentation + Grad-CAM* views with adjustable opacity, so reviewers can verify that attention follows the real fracture path instead of shadows, stains or formwork lines (see **Figure 5**).

> Grad-CAM visualizes neural attention gradients. It is **not** proof of structural failure.

## Crack Metrology and Standards

- **Skeletonization.** Morphological thinning reduces the segmentation mask to a 1-px medial axis for true curvilinear length and branch counting.
- **Euclidean Distance Transform.** Half-width at every skeleton pixel yields average and maximum crack width.
- **Calibration discipline.** With a reference scale (`pixels_per_mm`), results are reported in mm / mm². Without it, values are reported strictly in pixels so unverified physical claims are never fabricated.
- **Standards-aligned framing.** Condition tiers follow **ASTM D6433 (PCI)** and BCI scoring, with **IRC:SP:84** context and **Eurocode 2** crack-aperture reference thresholds (critical above 5.0 mm, mandatory certified-engineer sign-off above 6.0 mm).

$$\text{Crack Density (\%)} = \frac{\sum_{(x,y)} M(x,y)}{H \times W} \times 100 \qquad \text{Width}_{\max} = 2 \times \max_{(x,y) \in S} D_{\text{EDT}}(x,y)$$

## Severity and Maintenance Workflow

| Level | Interpretation | Alert | Workflow action |
|---|---|---|---|
| **No Visible Damage** | Tier-1 confirms an intact surface | Info | Logged as baseline |
| **Minor** | Isolated hairline cracking | Low | Scheduled preventative sealing |
| **Moderate** | Propagating cracks or localized surface loss | Medium | Civil Engineer review |
| **Severe** | Wide or interconnected cracking, significant spalling | High | Maintenance work order |
| **Critical** | Fracture beyond critical width / density thresholds | Critical | Fleet alert and mandatory licensed-engineer sign-off |

Longitudinal comparison (`/api/inspections/compare/{baseline}/{followup}`) reports crack length, max width and damaged-area deltas between inspections, so teams can answer the question that matters: *is this defect growing?*

---

## Production Engineering Challenges Solved

Deploying a deep learning + PostGIS + React stack on permanent $0 infrastructure surfaced four non-trivial problems:

| Challenge | Root cause | Resolution |
|---|---|---|
| **ZeroGPU Space startup rejection** | Free Hugging Face Spaces default to ZeroGPU and stop containers unless `@spaces.GPU` is registered | `import spaces` at the top of `app.py`, a bound `@spaces.GPU` warmup, Gradio launched non-blocking on 7861 and FastAPI served on 7860 |
| **Neon `max(uuid)` failure** | PostgreSQL has no built-in `max(uuid)` aggregate needed by grouped queries | Idempotent `CREATE OR REPLACE AGGREGATE max(uuid)` in `init_docker_db.py` |
| **CORS preflight blocking** | Wildcard origins combined with credentials violates the Fetch spec | Explicit `allow_origins` plus an `allow_origin_regex` for `*.infrascan.pages.dev` previews |
| **SPA 404s and env baking** | Client-side routes 404'd on refresh; Vite needs build-time API URL | `public/_redirects` (`/* /index.html 200`) and `VITE_API_BASE_URL` injected at build |

---

## API Reference (23 Routes)

Interactive OpenAPI docs are served at `/docs` and `/redoc` on the backend.

| Domain | Method | Endpoint | Description |
|---|---|---|---|
| System | `GET` | `/` · `/health` | Service status, Neon connectivity, active model count |
| AI engine | `GET` `POST` | `/api/ai/models-status` · `/api/ai/optimize-models` | Inspect loaded weights, trigger ONNX INT8 optimization |
| Auth | `POST` | `/api/auth/register` · `/login` · `/google` | JWT + bcrypt auth and Google OAuth |
| Auth | `GET` | `/api/auth/me` | Authenticated profile and role |
| Assets / GIS | `GET` `POST` | `/api/assets` · `/api/gis/infrastructure-map` | Asset registry and GeoJSON feature collections |
| Inspections | `POST` | `/api/inspections/{asset_id}/upload-image` | Full 4-stage inference, Grad-CAM and metrology persistence |
| Inspections | `POST` | `/api/inspections/{asset_id}/upload-video` | Multi-frame video defect extraction |
| Inspections | `GET` `PATCH` | `/api/assets/{asset_id}/inspections-history` · `/api/inspections/{id}/status` | Audit history and engineer review status |
| Progression | `GET` | `/api/inspections/compare/{baseline_id}/{followup_id}` | Longitudinal crack progression deltas |
| Analytics | `GET` | `/api/analytics/maintenance-priorities` | Risk-ranked maintenance queue |
| Reports | `GET` | `/api/inspections/{id}/export-report` · `/api/analytics/export-fleet-report` | FPDF2 single-inspection and fleet PDFs |
| Alerts | `GET` `POST` | `/api/notifications` · `/acknowledge/{id}` · `/acknowledge-all` · `/broadcast` | Severity alerts and fleet broadcasts |

---

## Repository Structure

```text
Infrascan/
├── infrascan_backend/          # FastAPI + PyTorch + ONNX Runtime AI backend
│   ├── app.py                  # Hugging Face Spaces entrypoint (ZeroGPU + FastAPI mount)
│   ├── main.py                 # 23 REST endpoints, CORS, static uploads
│   ├── ai_orchestrator.py      # 4-stage neural cascade coordinator
│   ├── preprocessor.py         # Quality gate, CLAHE, denoising
│   ├── classifier_service.py   # Tier-1 MobileNetV3 screener
│   ├── detector_service.py     # Dual YOLOv8n detectors (RDD2022 + Crack500/CFD)
│   ├── unet_segmentation.py    # Attention U-Net and ONNX Runtime INT8 inference
│   ├── crack_geometry.py       # Skeletonization, width/length metrology, density
│   ├── damage_severity_engine.py   # Weighted multi-factor severity scoring
│   ├── xai_explainer.py        # Grad-CAM overlay generator
│   ├── historical_comparison.py    # Baseline vs follow-up growth analysis
│   ├── maintenance_prioritization.py  # Risk-ranked intervention scheduler
│   ├── report_generator.py     # FPDF2 report builder
│   ├── database.py / models.py # SQLAlchemy + PostGIS models
│   ├── init_docker_db.py       # PostGIS extensions, max(uuid) aggregate, seeding
│   ├── models_store/           # Trained .pt and .onnx production weights
│   └── requirements.txt
├── infrascan-frontend/         # React 19 + Vite 8 + Leaflet SPA
│   ├── src/                    # Workstation UI, XAI overlays, GIS map, role views
│   ├── public/_redirects       # Cloudflare Pages SPA routing rule
│   └── package.json
├── docs/assets/                # README screenshots
└── README.md
```

## Local Development Setup

**Prerequisites:** Python 3.12, Node.js 18+, a Neon (or local) PostgreSQL 16 database with the PostGIS extension.

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/Infrascan.git
cd Infrascan
```

### 1 · Backend (FastAPI + AI engine)

```bash
cd infrascan_backend
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

export DATABASE_URL="postgresql://USER:PASSWORD@HOST/neondb?sslmode=require"
export JWT_SECRET="replace-with-a-long-random-secret"

python init_docker_db.py          # PostGIS extensions, aggregates, seed data
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2 · Frontend (React 19 + Vite 8)

```bash
cd infrascan-frontend
npm install
echo "VITE_API_BASE_URL=http://localhost:8000" > .env.local
npm run dev
```

### 3 · Seeded demo accounts (local development only)

| Role | Email | Capabilities |
|---|---|---|
| Inspector | `inspector@infrascan.com` | Upload images/videos, run AI scans, view asset history |
| Civil Engineer | `engineer@infrascan.com` | Approve/flag findings, inspect Grad-CAM and metrology, export PDFs |
| Manager | `manager@infrascan.com` | Fleet GIS overview, maintenance priorities, broadcast alerts |
| Administrator | `admin@infrascan.com` | Full platform, user and model administration |

> Default seed password is set in `init_docker_db.py`. Change it before exposing any instance publicly.

### Verification suite

```bash
python verify_ai_env.py
pytest test_inference.py test_segmentation_geometry.py test_severity_engine.py test_xai.py test_historical_comparison.py
```

---

## Limitations and Responsible Use

- **Decision support, not certification.** Outputs never replace a licensed structural engineer, NDT or load analysis.
- **Detector accuracy is modest.** Roadway mAP@50 is 0.226 after 15 epochs; longer training and more data are the clearest improvement path.
- **Physical units need calibration.** Without a `pixels_per_mm` reference, measurements are pixel-space only and should not be read as millimetres.
- **Dashcam imagery is a different domain** from close-up structural photography; results on wide scenes with vehicles, dust or shadows need human review.
- **Critical findings always route to human sign-off.**

## Roadmap

- [x] Role-based JWT authentication and multi-role workstation
- [x] 4-stage cascade: MobileNetV3, dual YOLOv8n, Attention U-Net INT8 ONNX
- [x] Grad-CAM explainability and skeleton-based crack metrology
- [x] Neon PostGIS and Leaflet damage mapping
- [x] Baseline vs follow-up comparison and FPDF2 PDF exports
- [x] Production deployment on Cloudflare Pages + Hugging Face Spaces
- [ ] ArUco / fiducial marker detection for single-shot scale calibration
- [ ] Drone orthomosaic stitching and 3D bridge-deck defect projection
- [ ] Active-learning loop from engineer sign-off corrections

## License and Acknowledgements

Released under the **MIT License**. Built with PyTorch, Ultralytics YOLOv8, ONNX Runtime, FastAPI, React, Vite, Leaflet, Neon PostGIS and public inspection datasets (SDNET2018, RDD2022, CrackForest, Crack500).

<div align="center">

### Engineered by Shubhadeep

[![GitHub](https://img.shields.io/badge/GitHub-YOUR__GITHUB__USERNAME-181717?style=for-the-badge&logo=github)]([https://github.com/YOUR_GITHUB_USERNAME](https://github.com/shubhadeep357))
[![LinkedIn](https://img.shields.io/badge/LinkedIn-YOUR__HANDLE-0A66C2?style=for-the-badge&logo=linkedin)]([https://www.linkedin.com/in/YOUR_LINKEDIN_HANDLE](https://www.linkedin.com/in/shubhadeep-saha1/))

<sub>If InfraScan helped or inspired you, consider giving the repo a star.</sub>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:2dd4bf,50:0f766e,100:0f172a&height=100&section=footer" width="100%" alt="footer"/>

</div>
