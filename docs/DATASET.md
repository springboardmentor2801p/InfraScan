# InfraScan — Dataset Documentation & Data Provenance (`DATASET.md`)

This document accurately records:
1. All **five public civil infrastructure damage datasets** catalogued in [`Milestone_1/dataset_analysis/dataset_catalog.py`](../Milestone_1/dataset_analysis/dataset_catalog.py), with verified official URLs, creators/institutions, licenses, and exact usage status.
2. The **local synthetic and test images** that are actually present and processed by the application today.

---

## Important Transparency Statement

> **No external public dataset files are downloaded or stored inside this GitHub repository, and no neural network models were trained on these datasets in this codebase.**
>
> - All five public datasets below are **catalogued as structured metadata references** in `Milestone_1/dataset_analysis/dataset_catalog.py` (following the recommended dataset list in the project specification) to guide future deep-learning training and benchmarking.
> - `Milestone_1/dataset_analysis/eda_analyzer.py` computes a synthetic statistical profile from that metadata rather than scanning local dataset folders.
> - The current working application performs crack detection, segmentation, morphology classification, surface defect identification, and attention heatmap generation using **OpenCV, NumPy, and SciPy computer-vision algorithms** (no `.pt`, `.pth`, `.onnx`, or `.h5` weights are loaded).

---

## 1. Summary Table of the Five Public Datasets in `dataset_catalog.py`

| # | Exact Official Dataset Name | Official Source / Download URL | Authors / Institution | Infrastructure Damage Covered | Downloaded & Stored Locally? | Used for Actual Training or Testing? |
| :-: | :--- | :--- | :--- | :--- | :-: | :-: |
| **1** | **SDNET2018: A concrete crack image dataset for machine learning applications** | https://digitalcommons.usu.edu/all_datasets/48/ <br>DOI: https://doi.org/10.15142/T3TD19 | Marc Maguire, Sattar Dorafshan, & Robert J. Thomas (**Utah State University** / Clarkson University) | Cracked vs. non-cracked concrete bridge decks, walls, and pavements (with surface obstructions/shadows) | **No** *(catalogued only)* | **No** *(not used for training or testing)* |
| **2** | **Concrete Crack Images for Classification** | https://data.mendeley.com/datasets/5y9wdsg2zt/2 <br>DOI: https://doi.org/10.17632/5y9wdsg2zt.2 | Çağlar Fırat Özgenel (**Middle East Technical University — METU**, hosted on **Mendeley Data**) | Cracked vs. uncracked concrete building surfaces (walls, slabs, columns) | **No** *(catalogued only)* | **No** *(not used for training or testing)* |
| **3** | **RDD2022 (Road Damage Dataset 2022)** | Figshare: https://doi.org/10.6084/m9.figshare.21431547 <br>GitHub: https://github.com/sekilab/RoadDamageDetector | Deeksha Arya, Hiroya Maeda, Yoshihide Sekimoto, Sanjay Kumar Ghosh, & Durga Toshniwal (**Sekimoto Lab, University of Tokyo / IEEE BigData Cup 2022**) | Multi-class asphalt/road damage: longitudinal cracks (`D00`), transverse cracks (`D10`), alligator cracks (`D20`), potholes (`D40`), plus marking blur (`D43`, `D44`) | **No** *(catalogued only)* | **No** *(not used for training or testing)* |
| **4** | **CrackForest Dataset (CFD)** | https://github.com/cuilimeng/CrackForest-dataset | Yong Shi, Limeng Cui, Zhiquan Qi, Fan Meng, & Zhensong Chen | Urban asphalt/concrete road surface cracks with pixel-level binary masks under varied lighting/shadows | **No** *(catalogued only)* | **No** *(not used for training or testing)* |
| **5** | **CRACK500** | https://github.com/fyangneil/pavement-crack-detection | Fan Yang, Lei Zhang, Sijia Yu, Danil Prokhorov, Xue Mei, & Haibin Ling (**Temple University**) | High-resolution pavement and concrete surface cracks with pixel-level binary segmentation masks | **No** *(catalogued only)* | **No** *(not used for training or testing)* |

---

## 2. Detailed Dataset Profiles (Catalogued for Future Deep-Learning Training)

### 2.1 SDNET2018
- **Exact Official Name:** *SDNET2018: A concrete crack image dataset for machine learning applications*
- **Official Download / Source URL:** https://digitalcommons.usu.edu/all_datasets/48/ (DOI: `10.15142/T3TD19`)
- **Authors / Institution:** Marc Maguire, Sattar Dorafshan, and Robert J. Thomas — Utah State University & Clarkson University
- **License:** Creative Commons Attribution 4.0 International (**CC BY 4.0**)
- **Scale & Format:** 56,092 RGB images (`256×256` JPG) across three structural subsets: Bridge Decks (`D`), Pavements (`P`), and Walls (`W`).
- **Infrastructure Damage Type:** Binary concrete crack presence (`Cracked` vs. `Non-Cracked`) with real-world visual confounders (shadows, surface roughness, scaling, edges, joints, voids).
- **Local Storage Status:** **Not downloaded / not stored in this project** (metadata entry `SDNET2018` in `dataset_catalog.py` only).
- **Training / Testing Status:** **Not used** for training or evaluation in the current codebase. Planned as a future binary classification training dataset.

---

### 2.2 Concrete Crack Images for Classification
- **Exact Official Name:** *Concrete Crack Images for Classification*
- **Official Download / Source URL:** https://data.mendeley.com/datasets/5y9wdsg2zt/2 (Version 2; DOI: `10.17632/5y9wdsg2zt.2`)
- **Author / Institution:** Çağlar Fırat Özgenel — **Middle East Technical University (METU)**, published on **Mendeley Data**
  - *Correction Note:* Line 27 of `Milestone_1/dataset_analysis/dataset_catalog.py` currently displays `(Middlebury/Mendeley)`. The verified publisher and institution are **Mendeley Data** and **Middle East Technical University (METU)**, not Middlebury.
- **License:** Creative Commons Attribution 4.0 International (**CC BY 4.0**)
- **Scale & Format:** 40,000 RGB images (`227×227` JPG), balanced evenly into 20,000 `Positive` (cracked) and 20,000 `Negative` (uncracked) samples.
- **Infrastructure Damage Type:** Concrete surface cracks collected from campus buildings (walls, slabs, structural concrete surfaces).
- **Local Storage Status:** **Not downloaded / not stored in this project** (metadata entry `Concrete_Crack_Images` in `dataset_catalog.py` only).
- **Training / Testing Status:** **Not used** for training or evaluation in the current codebase. Planned as a balanced binary CNN classification benchmark for future training.

---

### 2.3 RDD2022 (Road Damage Dataset 2022)
- **Exact Official Name:** *RDD2022: A multi-national image dataset for automatic Road Damage Detection* (released for the Crowdsensing-based Road Damage Detection Challenge — CRDDC'2022)
- **Official Download / Source URL:**
  - Figshare Dataset Archive: https://doi.org/10.6084/m9.figshare.21431547
  - Official GitHub Repository: https://github.com/sekilab/RoadDamageDetector
- **Authors / Institution:** Deeksha Arya, Hiroya Maeda, Yoshihide Sekimoto, Sanjay Kumar Ghosh, Durga Toshniwal, et al. — Sekimoto Laboratory (University of Tokyo) & IIT Roorkee / IEEE BigData Cup 2022
- **License:** Creative Commons Attribution (**CC BY 4.0** / **CC BY-SA 4.0**; verify exact Figshare version terms prior to commercial reuse)
- **Scale & Format:** 47,420 road images (>55,000 bounding-box annotations in Pascal VOC XML format) spanning 6 countries: Japan, India, Czech Republic, Norway, United States, and China.
- **Infrastructure Damage Type:** Multi-class road pavement distress — longitudinal cracks (`D00`), transverse cracks (`D10`), alligator cracks (`D20`), potholes (`D40`), plus crosswalk/line blur (`D43`, `D44`).
- **Local Storage Status:** **Not downloaded / not stored in this project** (metadata entry `RDD2022` in `dataset_catalog.py` only).
- **Training / Testing Status:** **Not used** for training or evaluation in the current codebase. Planned as a future multi-class object detection training dataset (e.g., YOLOv8).

---

### 2.4 CrackForest Dataset (CFD)
- **Exact Official Name:** *CrackForest Dataset (CFD)*
- **Official Download / Source URL:** https://github.com/cuilimeng/CrackForest-dataset
- **Authors / Institution:** Yong Shi, Limeng Cui, Zhiquan Qi, Fan Meng, and Zhensong Chen
- **License:** **Non-commercial academic research purposes only** (per repository terms)
- **Scale & Format:** 118 urban road images (`480×320` JPG) paired with pixel-wise ground-truth segmentation masks (`.mat` / binary mask format).
- **Infrastructure Damage Type:** Thin road-surface cracks on urban concrete and asphalt pavements with shadows, oil spots, and water stains.
- **Local Storage Status:** **Not downloaded / not stored in this project** (metadata entry `CrackForest` in `dataset_catalog.py` only).
- **Training / Testing Status:** **Not used** for training or evaluation in the current codebase. Planned as a future pixel-level segmentation benchmark (e.g., U-Net / Attention U-Net).

---

### 2.5 CRACK500
- **Exact Official Name:** *CRACK500* (published alongside *Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection*)
- **Official Download / Source URL:** https://github.com/fyangneil/pavement-crack-detection
- **Authors / Institution:** Fan Yang, Lei Zhang, Sijia Yu, Danil Prokhorov, Xue Mei, and Haibin Ling — Temple University
- **License:** No standard open-source license file is included in the original GitHub repository (academic research use; contact authors before commercial deployment).
- **Scale & Format:** 500 full-resolution images (`~2000×1500` pixels) cropped into 3,368 patches (`640×360` JPG + PNG binary masks; official split: 1,896 train / 348 validation / 1,124 test).
- **Infrastructure Damage Type:** Complex branching pavement and concrete surface cracks requiring pixel-level boundary segmentation.
- **Local Storage Status:** **Not downloaded / not stored in this project** (metadata entry `Crack500` in `dataset_catalog.py` only).
- **Training / Testing Status:** **Not used** for training or evaluation in the current codebase. Planned as a future high-resolution crack segmentation dataset.

---

## 3. Data Actually Present & Used in This Codebase

To ensure complete transparency, the following data **is** actually created, stored, and processed when running or testing InfraScan:

### 3.1 Programmatically Generated Synthetic Concrete Images
- **Generator:** `generate_synthetic_concrete_image()` in [`shared/sample_data/seed_data.py`](../shared/sample_data/seed_data.py) plus synthetic NumPy/OpenCV fixtures in automated test suites.
- **Files Created Locally in `uploads/`:**
  - `sample_bridge_pier_crack.jpg` (`640×640` synthetic concrete texture with branching fissure)
  - `sample_dam_spalling.jpg` (`640×640` synthetic spalling cavity with rust-colored rebar lines)
  - `sample_road_pothole.jpg` (`640×640` synthetic dark asphalt pothole)
- **Automated Test Fixtures:**
  - `Milestone_4/tests/test_image_inference.py` generates 10 in-memory `640×640` test surfaces (5 pristine concrete + 5 cracked concrete) and 1 synthetic crack/mask pair to verify detection, segmentation Dice/IoU, and latency (`< 3000 ms`).
  - `Milestone_4/tests/test_milestone_4.py` generates a `3840×2160` (4K) synthetic crack image (`test_4k_bridge_pier.jpg`) to verify high-resolution coordinate alignment.
  - `Milestone_4/tests/test_e2e_workflow.py` generates `e2e_verified_crack_bridge.jpg` (`640×640`) to test the end-to-end inspection, analysis, and PDF/Excel/CSV export lifecycle.
- **Train/Validation/Test Split:** None — these images are used strictly for runtime demonstration and automated software testing.

### 3.2 Seeded Relational Database Records (`infrascan.db`)
- **8 Civil Infrastructure Assets** (one per category: Buildings, Bridges, Roads, Tunnels, Dams, Concrete structures, Retaining walls, Industrial structures) with San Francisco Bay Area demonstration coordinates.
- **5 Seeded Role Accounts** (`admin`, `civil_eng`, `inspector`, `maint_eng`, `manager`) and **5 RolePermission profiles**.
- **4 Seeded `ModelVersion` metadata entries** (describing planned/target architecture names; note that the listed `.pt` weight files do not exist on disk).

### 3.3 Local Manual Upload Samples (`uploads/`)
- During local UI testing, ad-hoc test images (e.g., `hairline-crack-wall.webp`, `133946141243744814.jpg`) were uploaded into the local `uploads/` directory (which is excluded from Git tracking via `.gitignore`). Their external origins are not tracked in the repository and they are not redistributed as part of the source code.

---

## 4. Planned Dataset Preparation Workflow (Future Deep-Learning Phase)

When transitioning from the current OpenCV/SciPy pipeline to trained deep-learning models (PyTorch / Ultralytics), the intended workflow is:
1. Download the desired datasets directly from the official URLs in Section 1 (outside Git version control).
2. Standardize image formats and annotations (YOLO `.txt` boxes from RDD2022 XML; binary PNG masks from CrackForest `.mat` and CRACK500).
3. Perform stratified train / validation / test splits (e.g., 70% / 15% / 15% or official CRACK500 splits) with zero data leakage between splits.
4. Apply the augmentation suite already prototyped in `Milestone_2/preprocessing_engine/preprocessing_pipeline.py` (rotation, flips, brightness/contrast, zoom, Gaussian noise).
5. Save trained model weights into `models/` and record genuine held-out test metrics in the `model_versions` table.
