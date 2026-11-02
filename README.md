# 🏗️ INFRASCAN
### AI-Driven Civil Infrastructure Intelligence Suite

An enterprise-grade infrastructure intelligence platform combining deep learning, computer vision, geospatial analytics, and civil engineering standards to automate structural health monitoring, pavement condition assessment, and infrastructure maintenance prioritization.

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110.0-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.2.0-EE4C2C?style=flat&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![YOLOv8](https://img.shields.io/badge/Ultralytics-YOLOv8n-00FFFF?style=flat&logo=yolo&logoColor=black)](https://github.com/ultralytics/ultralytics)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![PostGIS](https://img.shields.io/badge/PostGIS-3.4-5B8C3E?style=flat&logo=postgresql&logoColor=white)](https://postgis.net/)
[![React](https://img.shields.io/badge/React-18.2.0-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev/)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9.4-199900?style=flat&logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 📑 Table of Contents

- [Executive Summary](#-executive-summary)
- [Core Capabilities](#-core-capabilities)
- [System Architecture](#-system-architecture)
- [AI & Computer Vision Pipeline](#-ai--computer-vision-pipeline)
- [Civil Engineering Standards](#-civil-engineering-standards--severity-engine)
- [Benchmarks & Performance](#-benchmarks--performance)
- [Database & Geospatial Architecture](#-database--geospatial-architecture)
- [Role-Based Access Control](#-role-based-access-control)
- [API Reference](#-api-reference)
- [Installation & Setup](#-installation--setup)
- [Verification & Testing](#-verification--testing)
- [Project Roadmap](#-project-roadmap)
- [Contributors](#-contributors)
- [License](#-license)

---

## 📌 Executive Summary

Civil infrastructure networks—including highways, bridges, viaducts, and retaining structures—face increasing deterioration caused by axle overloading, moisture ingress, thermal cycling, and delayed maintenance.

Traditional structural health monitoring and pavement evaluation methods rely heavily on manual inspections, which can be subjective, operationally hazardous, and financially inefficient.

**InfraScan** bridges the gap between computer vision and civil asset management by providing an integrated platform for automated infrastructure assessment.

### Strategic Value

- **Automated Defect Detection:** Identifies concrete cracks, potholes, and roadway distress using deep learning.
- **Geometric Defect Quantification:** Measures crack length, aperture width, and structural orientation in metric units.
- **Standardized Condition Assessment:** Converts detected defects into engineering condition metrics based on ASTM D6433 and IRC:SP:84.
- **Geospatial Asset Intelligence:** Visualizes infrastructure assets and damage locations through an interactive GIS dashboard.
- **Lifecycle Maintenance Planning:** Tracks deterioration over time and supports maintenance prioritization.

---

## 🚀 Core Capabilities

| Capability | Description |
|---|---|
| AI-Based Inspection | Automated screening, classification, and localization of infrastructure defects |
| Crack Geometry Analysis | Skeletonization and distance-transform-based length and width estimation |
| Explainable AI | Grad-CAM visualizations for model decision transparency |
| Pavement Condition Indexing | Engineering condition assessment using standardized deduct-value calculations |
| GIS Damage Mapping | Interactive mapping of bridges, roads, and tunnels using PostGIS |
| Temporal Analytics | Historical inspection comparison and deterioration tracking |
| Maintenance Prioritization | Asset ranking based on condition, defect severity, and maintenance urgency |
| Secure Access Control | JWT authentication and role-based permissions |

---

## 🏛️ System Architecture

InfraScan follows a decoupled architecture that integrates computer vision, geospatial data management, engineering analytics, and a responsive web dashboard.

```text
┌─────────────────────────────────────────────────────────────┐
│                   FIELD INGESTION LAYER                     │
│                                                             │
│ Dashcams • Drone UAV • Mobile Inspections • DSLR Captures   │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│             EDGE INGESTION & QUALITY CONTROL                │
│                                                             │
│  • Laplacian Variance Blur Detection                         │
│  • CLAHE Photometric Normalization                           │
│  • Bilateral Noise Filtering                                 │
└──────────────────────────────┬──────────────────────────────┘
                               │
               ┌───────────────┴────────────────┐
               ▼                                ▼
┌────────────────────────────┐  ┌─────────────────────────────┐
│  CONCRETE INSPECTION       │  │  ROADWAY DISTRESS ANALYSIS   │
│                            │  │                             │
│  MobileNetV3 Screening     │  │  YOLOv8n Detection           │
│  U-Net Segmentation        │  │  Spatial Defect Localization │
│  Crack Geometry Engine     │  │  Multi-Class Classification  │
└──────────────┬─────────────┘  └──────────────┬──────────────┘
               └───────────────┬────────────────┘
                               ▼
┌─────────────────────────────────────────────────────────────┐
│              EXPLAINABLE AI & ENGINEERING ANALYTICS         │
│                                                             │
│  Grad-CAM • ASTM D6433 PCI • IRC:SP:84 • Severity Engine   │
│  Temporal Degradation • Maintenance Prioritization          │
└──────────────────────────────┬──────────────────────────────┘
                               │
               ┌───────────────┴────────────────┐
               ▼                                ▼
┌────────────────────────────┐  ┌─────────────────────────────┐
│  DATA & SPATIAL STORAGE    │  │  WEB PRESENTATION LAYER      │
│                            │  │                             │
│  PostgreSQL 16             │  │  React 18 Dashboard         │
│  PostGIS 3.4               │  │  Leaflet GIS Damage Map      │
│  SQLAlchemy ORM            │  │  Inspection & Analytics UI   │
└────────────────────────────┘  └─────────────────────────────┘
```

### Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, Leaflet |
| Backend | FastAPI, Python |
| Deep Learning | PyTorch, MobileNetV3, YOLOv8, U-Net, Vision Transformer |
| Computer Vision | OpenCV, NumPy |
| Database | PostgreSQL 16, PostGIS 3.4 |
| ORM | SQLAlchemy 2.0 |
| Authentication | JWT, Role-Based Access Control |

---

## 🔬 AI & Computer Vision Pipeline

InfraScan implements a hierarchical multi-tier pipeline to balance inference speed with defect localization accuracy.

```text
Input Image
    │
    ▼
Preprocessing & Quality Validation
    │
    ▼
Tier-1: Surface Screening
    │
    ▼
Tier-2: Defect Localization & Segmentation
    │
    ▼
Crack Geometry Extraction
    │
    ▼
Engineering Condition Assessment
    │
    ▼
GIS Visualization & Maintenance Planning
```

### 1. Preprocessing & Photometric Normalization

Captured images undergo quality validation before entering the inference pipeline.

**Blur Detection**

Laplacian variance is used to estimate image sharpness.

Frames with a blur score below `100` are flagged as degraded.

**Contrast Enhancement**

Contrast-Limited Adaptive Histogram Equalization (CLAHE) is applied using:

- Clip limit: `2.0`
- Grid size: `8 × 8`

Bilateral filtering is used for edge-preserving noise suppression.

### 2. Tier-1: Concrete Surface Screening

**Model:** MobileNetV3-Small

- Screens concrete surfaces for visible cracks.
- Uses inverted residual blocks and Squeeze-and-Excitation attention.
- Trained on 40,000 patches from the METU Concrete Crack Dataset.
- Reported CPU inference latency: 11.4 ms.
- Reported accuracy: 98.8%.

### 3. Tier-2: Roadway Distress Detection

**Model:** Fine-tuned YOLOv8n

The detector identifies and localizes roadway distress using the RDD2022 taxonomy.

| Class | Defect | Description |
|---|---|---|
| D00 | Longitudinal Crack | Cracks running along the traffic direction |
| D10 | Transverse Crack | Cracks perpendicular to the traffic direction |
| D20 | Alligator Crack | Interconnected fatigue cracking associated with structural failure |
| D40 | Pothole | Localized pavement depression caused by material loss |

The model is fine-tuned on the India subset of RDD2022.

### 4. Tier-2: Pixel-Level Crack Segmentation

**Model:** Four-stage U-Net

The segmentation model generates binary crack masks for geometric measurement.

Key characteristics:

- Encoder-decoder architecture with skip connections.
- Combined Binary Cross-Entropy and Dice loss.
- Designed to handle severe class imbalance.
- Reported mIoU: 91.22%.
- Reported Dice coefficient: 95.39%.

### 5. Crack Geometry Engine

InfraScan extracts physical crack measurements using morphological algorithms.

**Centerline Length**

Medial-axis thinning extracts the crack skeleton.

\[
L = N_{\text{skeleton pixels}} \times GSD
\]

**Crack Aperture Width**

The Euclidean Distance Transform estimates the distance from crack pixels to the nearest background boundary.

\[
w_{\max} = 2 \times \max(D) \times GSD
\]

\[
w_{\text{mean}} = \frac{2}{|S|}\sum_{(x,y)\in S}D(x,y)\times GSD
\]

**Structural Orientation**

Principal Component Analysis (PCA) determines the dominant crack orientation.

The documented geometry calibration uses a Ground Sample Distance of `0.5 mm/pixel`.

### 6. Explainable AI

InfraScan uses Gradient-weighted Class Activation Mapping (Grad-CAM) to visualize the image regions influencing classification decisions.

The resulting saliency map is normalized, mapped to a JET heatmap, and blended with the processed image.

This provides visual context for model predictions and supports inspection review.

---

## 📐 Civil Engineering Standards & Severity Engine

InfraScan maps detected defects to condition metrics based on ASTM D6433 and IRC:SP:84.

### Defect Severity and Deduct Weights

| Distress | Severity | Base Deduct Weight |
|---|---|---:|
| D00 Longitudinal Crack | Minor / Moderate / Severe | 5–28 |
| D10 Transverse Crack | Minor / Moderate / Severe | 6–28 |
| D20 Alligator Crack | Moderate / Severe / Critical | 30–80 |
| D40 Pothole | Moderate / Severe / Critical | 45–90 |
| Crack Aperture Exceedance | Severe / Critical | 20–35 |

### Condition Index Calculation

The total deduct points are calculated as:

\[
DP_{\text{total}}=\sum_{i=1}^{k}DP_i
\]

For multiple defects, the documented implementation applies logarithmic damping:

\[
DP_{\text{corrected}}=DP_{\text{total}}\times(0.85)^{k-1}
\]

The resulting Pavement Condition Index is:

\[
PCI=\max(0,\min(100,100-DP_{\text{corrected}}))
\]

### Condition Rating & Maintenance Recommendations

| Condition Score | Rating | Recommended Intervention |
|---|---|---|
| 85–100 | Good / Sound | Routine monitoring |
| 70–84 | Satisfactory | Preventive crack sealing and fog seals |
| 55–69 | Fair | Surface treatment and shallow patching |
| 40–54 | Poor | Structural maintenance and bituminous inlay |
| Below 40 | Critical Hazard | Major rehabilitation or reconstruction |

---

## 📊 Benchmarks & Performance

The following metrics are reported from the InfraScan development test suite.

### Concrete Crack Segmentation

| Metric | Reported Result |
|---|---:|
| Mean Intersection-over-Union | 91.22% |
| Mean Dice Similarity Coefficient | 95.39% |
| Average Crack Centerline Length | 228.88 mm |
| Average Maximum Aperture Width | 10.43 mm |

### Roadway Defect Detection

| Defect | Precision | Recall | mAP@50 |
|---|---:|---:|---:|
| D00 | 0.684 | 0.612 | 0.638 |
| D10 | 0.710 | 0.584 | 0.621 |
| D20 | 0.822 | 0.741 | 0.785 |
| D40 | 0.795 | 0.760 | 0.771 |
| **Combined** | **0.753** | **0.674** | **0.704** |

### Model Comparison

| Model | Parameters | CPU Latency | Accuracy |
|---|---:|---:|---:|
| MobileNetV3-Small | 2.5M | 11.4 ms | 98.80% |
| Vision Transformer ViT-B/16 | 86.6M | 124.6 ms | 99.12% |

---

## 🗄️ Database & Geospatial Architecture

InfraScan uses PostgreSQL 16 with PostGIS 3.4 for relational and spatial data management.

Infrastructure assets are stored using WGS84 coordinates and spatial geometry:

```sql
geometry(Point, 4326)
```

### Database Entities

| Table | Purpose |
|---|---|
| `users` | User accounts, roles, and approval status |
| `infrastructure_assets` | Registered infrastructure and spatial coordinates |
| `inspections` | Inspection records and associated assets |
| `inspection_images` | Uploaded inspection images and metadata |
| `defect_detections` | AI-detected defects, bounding boxes, and severity scores |

### GIS Damage Map

The GIS module provides an interactive Leaflet-based damage map.

It supports:

- Visualization of registered infrastructure assets.
- WGS84 spatial indexing through PostGIS.
- Condition-based damage pins.
- Asset selection and inspection navigation.
- Spatial infrastructure data retrieval through GeoJSON.

---

## 🔐 Role-Based Access Control

InfraScan uses JWT authentication and role-based permissions.

| Role | Inspection | Run AI | Register Assets | Approve Users | Maintenance Planning |
|---|:---:|:---:|:---:|:---:|:---:|
| Infrastructure Inspector | Yes | Yes | No | No | No |
| Civil Engineer | Yes | Yes | No | No | Yes |
| Infrastructure Manager | No | No | Yes | No | Yes |
| Maintenance Engineer | No | No | No | No | Yes |
| Administrator | Yes | Yes | Yes | Yes | Yes |

---

## 📡 API Reference

Authenticated endpoints require a JWT in the request header:

```http
Authorization: Bearer <access_token>
```

### Health & System Telemetry

```http
GET /health
```

Returns system health, database status, registered users, pending approvals, monitored assets, and stored images.

### Inspection Ingestion

```http
POST /api/inspections/{asset_id}/upload-image
Content-Type: multipart/form-data
```

**Request:** `file` containing the inspection image.

**Response:** AI screening results, localized defects, crack geometry, condition assessment, and processed image URLs.

### GIS Infrastructure Map

```http
GET /api/gis/infrastructure-map
```

Returns an RFC 7946-compliant GeoJSON FeatureCollection containing infrastructure assets, coordinates, condition ratings, and calculated PCI values.

### Maintenance Prioritization

```http
GET /api/analytics/maintenance-priorities
```

Returns assets ranked by urgency, defect distributions, and estimated maintenance expenditures.

### Historical Inspection Comparison

```http
GET /api/inspections/compare/{baseline_id}/{followup_id}
```

Computes condition index changes, defect count differences, and deterioration trajectory assessments.

---

## 💻 Installation & Setup

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm
- PostgreSQL 15+ with PostGIS
- CUDA 11.8+ (optional)

### 1. Database Setup

Create the database and enable the required extensions:

```sql
CREATE DATABASE infrascan_db;

\c infrascan_db;

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

Configure the database connection in `infrascan_backend/database.py`:

```python
SQLALCHEMY_DATABASE_URL = (
    "postgresql://postgres:YOUR_PASSWORD@localhost:5432/infrascan_db"
)
```

### 2. Backend Setup

```bash
cd infrascan_backend

python -m venv venv
```

Activate the environment:

**Windows**

```bash
venv\Scripts\activate
```

**Linux / macOS**

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install fastapi uvicorn sqlalchemy psycopg2-binary pydantic python-multipart

pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

pip install ultralytics opencv-python numpy pillow passlib[bcrypt] python-jose
```

Seed initial records:

```bash
python seed_data.py
```

Start the FastAPI server:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

API documentation:

http://127.0.0.1:8000/docs

### 3. Frontend Setup

Open a new terminal:

```bash
cd infrascan-frontend

npm install
npm install leaflet

npm run dev
```

Open the application:

http://localhost:5173/

---

## 🧪 Verification & Testing

Run the following scripts to verify the system components.

```bash
# Severity and ASTM deduct calculation
python test_severity_engine.py

# Explainable AI and Grad-CAM
python test_xai.py

# Vision Transformer benchmarking
python train_advanced_transformer.py

# Historical inspection comparison
python test_historical_comparison.py

# U-Net segmentation and geometry evaluation
python evaluate_segmentation_metrics.py
```

---

## 📅 Project Roadmap

### Milestone 1: Data Architecture & Foundations

- [x] High-resolution civil dataset ingestion.
- [x] PostgreSQL and PostGIS spatial schema.
- [x] JWT authentication and role-based access control.
- [x] Administrator approval workflow.

### Milestone 2: Vision Engine & Geometry Extraction

- [x] Blur rejection and CLAHE normalization.
- [x] MobileNetV3 concrete screening.
- [x] YOLOv8n roadway defect detection.
- [x] U-Net semantic segmentation.
- [x] Crack length and aperture measurement.

### Milestone 3: Engineering Analytics & Intelligence

- [x] ASTM D6433 and IRC:SP:84 condition assessment.
- [x] Grad-CAM explainability.
- [x] Vision Transformer benchmarking.
- [x] Interactive Leaflet GIS damage map.
- [x] Temporal inspection comparison.
- [x] Maintenance prioritization and expenditure forecasting.

### Milestone 4: Production & Edge Deployment

- [ ] TensorRT and ONNX runtime optimization.
- [ ] Automated engineering inspection reports in PDF/A format.
- [ ] RTSP-based real-time highway inspection.
- [ ] LiDAR and NeRF integration for volumetric damage mapping.

---

## 👥 Contributors

**InfraScan Engineering Team**  
Civil Informatics & Deep Learning Group

Developed with reference to guidelines from the Indian Roads Congress (IRC), American Society for Testing and Materials (ASTM), and Federal Highway Administration (FHWA).

---

## 📄 License

This project is licensed under the MIT License.

See the [LICENSE](LICENSE) file for details.
