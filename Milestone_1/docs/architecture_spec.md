# InfraScan – System Architecture Specification (Milestone 1)

## 1. Executive Summary
InfraScan is an AI-powered civil infrastructure inspection and damage assessment platform that automates the detection, segmentation, quantitative measurement, and severity assessment of cracks and surface defects across civil structures.

## 2. High-Level Architectural Flow
```
[ Field Data Acquisition ]
   │
   ├─► Mobile Smartphone Camera
   ├─► UAV / Drone High-Res Imagery
   └─► Digital SLR / Archival Repositories
   │
   ▼
[ Image Ingestion & Quality Validation Layer (Module 3) ]
   │
   ├─► Format & Resolution Check (>= 224x224, <= 25MB)
   ├─► Laplacian Variance Blur Filter (Threshold: 100.0)
   ├─► Mean Luminance Low-Light Detector (Threshold: 45.0)
   └─► MD5 Hash De-duplication & EXIF Orientation Transposition
   │
   ▼
[ Preprocessing & ROI Engine (Module 4) ]
   │
   ├─► Bilateral Filtering (Edge-preserving noise suppression)
   ├─► CLAHE (Contrast-Limited Adaptive Histogram Equalization)
   └─► Unsharp Masking & Normalization [0, 1]
   │
   ▼
[ Deep Learning Inference Core (Modules 5, 6, 7, 8, 11) ]
   │
   ├─► Detection Engine: YOLOv8 / Faster R-CNN (BBoxes & Confidence)
   ├─► Segmentation Engine: U-Net / Attention U-Net (Pixel-Level Masks)
   ├─► Defect Classifier: Multi-type Crack Morphology & Classification
   └─► Multi-Class Surface Defect Engine: Spalling, Corrosion, Potholes
   │
   ▼
[ Quantitative Geometry & Explainable AI (Modules 9, 10, 12) ]
   │
   ├─► Morphological Skeleton Thinning & Branching Analysis
   ├─► Calibrated Physical Length / Width (mm) & Crack Density (%)
   ├─► Multi-factor Engineering Severity Scoring (Minor to Critical)
   └─► Grad-CAM / Attention Saliency Heatmap Generation
   │
   ▼
[ Geospatial Mapping & Analytics Engine (Modules 14, 15, 16) ]
   │
   ├─► Leaflet / OpenStreetMap GPS Geotagging & Defect Hotspots
   ├─► Historical Inspection Alignment & Damage Progression Tracking
   └─► Automated Maintenance Work Order Generation & Prioritization
   │
   ▼
[ Presentation & Enterprise Delivery (Modules 17, 18, 19, 20) ]
   │
   ├─► Role-Tailored Dashboards (Inspector, Civil Eng, Manager, Admin)
   ├─► Automated Engineering Inspection Reports (PDF, CSV, Excel, JSON)
   └─► Real-Time Multi-Tier Notification & Alert Dispatch
```

## 3. Technology Stack Alignment
* **Backend:** FastAPI (Python 3.14 / ASGI), Pydantic v2, SQLAlchemy ORM.
* **Database:** SQLite (Embedded, zero-config default) with seamless PostgreSQL / PostGIS configuration support.
* **Computer Vision & AI:** OpenCV, Scikit-image, NumPy, SciPy, PyTorch / ONNX inference runtimes.
* **Report Generation:** ReportLab (Vector PDF synthesis), OpenPyXL (Excel), CSV engine.
* **Frontend:** Responsive HTML5 / Tailwind CSS / Modern JavaScript client with Leaflet.js interactive maps and Chart.js analytics.
