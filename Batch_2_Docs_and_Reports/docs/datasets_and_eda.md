# InfraScan — Datasets Inventory & Exploratory Data Analysis (EDA)

This document details the public civil infrastructure datasets inspected, audited, and utilized for training, evaluating, and benchmarking the InfraScan deep learning models.

---

## 1. Dataset Inventory Summary

| Dataset Name | Domain / Infrastructure Substrate | Modality & Task | Source Location | Total Sample Count | Annotation Format | Split Strategy |
|--------------|-----------------------------------|-----------------|-----------------|--------------------|-------------------|----------------|
| **SDNET2018** | Concrete Bridge Decks, Pavements, Walls | Image-level Binary Crack Classification | `C:\Users\kande\Downloads\archive (3)` | 56,092 images | Class directories (`C` = Cracked, `U` = Uncracked) | 70% Train (39,264), 15% Val (8,411), 15% Test (8,417) |
| **CrackForest (CFD) & CRACK500 (CrackSeg)** | Road surfaces, pavements, brick & stone masonry | Pixel-level Semantic Crack Segmentation | `C:\Users\kande\Downloads\archive (2)\crack_segmentation_dataset` | 11,298 image-mask pairs | Binary PNG masks (255 = Crack, 0 = Background) | 8,113 Train (71.8%), 1,490 Val (13.2%), 1,695 Test (15.0%) |
| **CCSS Road Crack Benchmark** | Asphalt and Portland cement concrete highways | Semantic Crack Segmentation with DCT artifacts | `C:\Users\kande\Downloads\archive (4)\CCSS-DATA-V4-withVal\benchmarkingDatasets` | 1,128 benchmark pairs | Binary PNG masks with JPEG DCT compression | Benchmark Split: 676 Train, 226 Val, 226 Test |
| **InfraScan-YOLO-Crack** | Multi-source civil infrastructure crack surfaces | Bounding-Box Crack Detection (Baseline) | `D:\InfraScan\backend\app\ai\datasets\yolo_crack` | 11,180 annotated frames | Standard YOLO `.txt` (`class x_center y_center width height`) | 8,113 Train, 1,372 Val, 1,695 Test (2,000 subset for rapid baseline) |
| **RDD2022 Multi-National Road Damage** | Asphalt & concrete roads across 6 countries (Japan, Norway, India, USA, Czech, China) | Multi-Class Object Detection (D00, D10, D20, D44, D40) | `C:\Users\kande\Downloads\archive (5)\RDD_SPLIT` | 38,385 native images (76,770 files, 10.31 GB) | Standard YOLO `.txt` (5 classes, normalized coordinates) | 2,500 Multi-Class Train Subset, 500 Val Subset, Dedicated Test Split |

---

## 2. SDNET2018 Concrete Crack Classification Dataset

### 2.1 Description & Structure
SDNET2018 is a benchmark dataset collected by Utah State University containing high-resolution digital imagery of concrete bridge decks, walls, and pavements.
- **Decks:** 13,620 images (Cracked: 2,056; Uncracked: 11,564)
- **Pavements:** 24,340 images (Cracked: 3,090; Uncracked: 21,250)
- **Walls:** 18,132 images (Cracked: 3,462; Uncracked: 14,670)
- **Total:** 56,092 images (Cracked: 8,608 ~ 15.3%; Uncracked: 47,484 ~ 84.7%)

### 2.2 Exploratory Data Analysis & Challenges
- **Class Imbalance:** Strong imbalance (15.3% cracked vs 84.7% uncracked). Requires class-weighted cross-entropy loss during training.
- **Surface Obstructions:** Voids, concrete surface pores, rough aggregate textures, shadows, and construction joints produce deceptive high-frequency responses that require edge-preserving denoising.
- **Image Resolution:** Native 256x256 px; standardized to 128x128 px for rapid CPU feature extraction.
- **Reproducible Manifest:** Audited and serialized in `docs/milestone1_pipeline/manifests/sdnet_audit_manifest.csv` with SHA-256 integrity verification.

---

## 3. CrackSeg Benchmark (CFD + Crack500 + DeepCrack)

### 3.1 Description & Structure
Multi-source dataset combining the canonical CrackForest Dataset (CFD), CRACK500 pavement dataset, and DeepCrack masonry dataset into a standardized pixel-level segmentation benchmark.
- **Total Pairs:** 11,298 paired RGB surface images and ground-truth segmentation masks.
- **CFD Samples:** 118 road pavement captures exhibiting complex thin crack networks.
- **Crack500 Samples:** High-resolution road surfaces with varying shadow angles and illumination levels.
- **Image Dimensions:** Variable native dimensions standardized to 256x256 px during U-Net training.

### 3.2 Mask Thresholding & DCT Ringing Suppression
- Ground-truth masks compressed as lossy JPEGs exhibit Gibbs ringing artifacts around crack borders (pixel intensities in the range 30–120).
- An empirical threshold $T = 128$ was validated: values $\ge 128$ are mapped to 255 (crack), while values $< 128$ are zeroed.
- Reproducible split manifest generated with fixed `seed=42` in `docs/milestone1_pipeline/manifests/crackseg_audit_and_split_manifest.csv`.

---

## 4. CCSS Road Crack Segmentation Benchmark

### 4.1 Description & Structure
CCSS-DATA-V4 contains 1,128 highway asphalt surface captures with challenging aggregate textures, oil stains, lane markings, and varying moisture levels.
- **Benchmarking Split:**
  - Training: 676 image-mask pairs
  - Validation: 226 image-mask pairs
  - Test: 226 image-mask pairs
- **Reproducible Manifest:** `docs/milestone1_pipeline/manifests/ccss_audit_manifest.csv`.

---

## 5. YOLO Crack Bounding-Box Dataset

### 5.1 Dataset Derivation & Integrity
- Bounding-box annotations were generated from verified ground-truth segmentation masks using contour bounding envelope extraction (`cv2.boundingRect` on clean binary masks).
- Minimum bounding box area threshold ($> 20 \text{ px}^2$) was enforced to filter isolated noise specks.
- All bounding box coordinates were normalized strictly to $[0.0, 1.0]$:
  $$\text{x\_center} = \frac{x + w/2}{W}, \quad \text{y\_center} = \frac{y + h/2}{H}, \quad \text{norm\_w} = \frac{w}{W}, \quad \text{norm\_h} = \frac{h}{H}$$
- Manifest and configuration: `backend/app/ai/datasets/yolo_crack/crack_yolo.yaml` and `crack_yolo_subset2000.yaml`.
- Verified coordinate bounds audit: 100% of generated bounding boxes adhere strictly to $0.0 \le x, y, w, h \le 1.0$. Zero out-of-bounds annotations.

---

## 6. RDD2022 Multi-National Road Damage Detection Challenge Dataset

### 6.1 Description & Multi-Country Scope
RDD2022 (Crowdsensing-based Road Damage Detection Challenge 2022) is an international benchmark for automated road condition monitoring collected from vehicle-mounted smartphone cameras across 6 nations:
- **Japan, Norway, India, United States, Czech Republic, and China.**
- **Storage Profile:** 10.31 GB across 76,770 files (38,385 images and 38,385 YOLO annotations).
- **Zero-Copy Architecture:** To avoid redundant 10 GB disk cloning on `D:\InfraScan`, the dataset is referenced via absolute paths directly in `backend/app/ai/datasets/rdd2022.yaml` and `rdd2022_subset2500.yaml`.
- **Master Audit Manifest:** `docs/milestone1_pipeline/manifests/rdd2022_audit_manifest.csv` (38,385 rows, 4.10 MB) verifying file existence, non-corruption, bounding-box coordinate validity, and class ID sanity.

### 6.2 Verified 5-Class Schema
Ground truth annotations conform to the official RDD2022 taxonomy:
- **Class 0 — Longitudinal Crack (D00):** Parallel to vehicular traffic flow.
- **Class 1 — Transverse Crack (D10):** Perpendicular to vehicular traffic flow.
- **Class 2 — Alligator Crack (D20):** Interconnected fatigue cracking / map cracking.
- **Class 3 — Other Corruption (D44):** Crosswalk blur, lane marking degradation, white line wear.
- **Class 4 — Pothole (D40):** Bowl-shaped depressions and surface cavity failures.

### 6.3 Balanced Multi-Class Subset Curation (seed=42)
To achieve tractable CPU training while preserving multi-class co-occurrence, a greedy multi-class coverage algorithm selected 2,500 training images and 500 validation images:
- **Subset Training Distribution:**
  - Class 0 (Longitudinal Crack D00): 887 images, 1,808 bounding boxes
  - Class 1 (Transverse Crack D10): 913 images, 1,434 bounding boxes
  - Class 2 (Alligator Crack D20): 1,207 images, 1,581 bounding boxes
  - Class 3 (Other Corruption D44): 1,010 images, 1,459 bounding boxes
  - Class 4 (Pothole D40): 778 images, 1,320 bounding boxes
  - **Total Training Bounding Boxes:** 7,602 annotations
- **Subset Validation Distribution:** 500 images, 1,278 bounding boxes
- **Manifest File:** `docs/milestone1_pipeline/manifests/rdd2022_train_subset2500_manifest.csv`
- **Integrity Guarantee:** Zero data leakage between training, validation, and official Kaggle test splits. All bounding box coordinates normalized strictly to $[0.0, 1.0]$.
