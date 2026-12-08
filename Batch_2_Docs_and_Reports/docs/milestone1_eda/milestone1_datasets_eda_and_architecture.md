# InfraScan — Milestone 1 Comprehensive Dataset EDA & AI Architecture Plan

**Project:** InfraScan – AI-Powered Crack & Damage Assessment for Civil Infrastructure  
**Document:** Milestone 1 Dataset Inspection, Consolidation, Deduplication & Architecture Specification  
**Status:** Complete Audit & Verification (No Model Training Executed)  
**Date:** October 2026  

---

## 1. Executive Summary

Milestone 1 requires thorough exploration, quality checks, deduplication auditing, and architectural integration planning for all three downloaded datasets:
1. **Dataset 1 — SDNET2018-style Concrete Classification Dataset** (`archive (3)`)
2. **Dataset 2 — Merged Multi-Source Crack Segmentation Dataset** (`archive (2)\crack_segmentation_dataset`)
3. **Dataset 3 — CCSS Road-Crack Segmentation Benchmark Dataset** (`archive (4)\CCSS-DATA-V4-withVal\benchmarkingDatasets`)

All three datasets have been inspected directly on disk. Existing EDA reports were reviewed and incorporated. Specific audits were performed to verify class distributions, mask encodings, validation split existence, and cross-split train/test data leakage.

---

## 2. Comprehensive Dataset Inspection & Audit Results

### Dataset 1: SDNET2018-style Classification Dataset
- **Disk Path:** `C:\Users\kande\Downloads\archive (3)`
- **Task:** Image-Level Binary Crack Classification (Triage Screening)
- **Image Dimensions:** $256 \times 256 \times 3$ (100% uniform across all images)
- **Image Format:** JPEG (`.jpg`)
- **Total Images Verified:** 56,092 images (0 unreadable files)
- **Structural Sub-domains & Class Distribution:**

| Structural Domain | Cracked Images | Non-cracked Images | Total Images | Class Imbalance (% Cracked) |
| :--- | :--- | :--- | :--- | :--- |
| **Bridge Decks** | 2,025 | 11,595 | 13,620 | 14.87% |
| **Pavements** | 2,608 | 21,726 | 24,334 | 10.72% |
| **Walls** | 3,851 | 14,287 | 18,138 | 21.23% |
| **Total** | **8,484** | **47,608** | **56,092** | **15.13% Cracked** |

- **Deduplication & Quality Findings:**
  - Filenames are completely unique across categories (0 name collisions).
  - Byte-level hash check identified **13 exact duplicate image groups**.
  - **Label Conflict Alert:** 2 duplicate pairs have conflicting labels in the source dataset:
    - `7039-112.jpg` (`Decks/Cracked`) is byte-identical to `7039-112_2.jpg` (`Decks/Non-cracked`).
    - `7074-105.jpg` (`Walls/Cracked`) is byte-identical to `7074-105_2.jpg` (`Walls/Non-cracked`).
    - *Resolution:* Exclude these 2 conflicting pairs from training/testing splits to eliminate contradictory loss signals.
- **Segmentation Suitability:** **None.** Contains no pixel masks. Treating image-level binary labels as masks is invalid.

---

### Dataset 2: Merged Crack Segmentation Dataset
- **Disk Path:** `C:\Users\kande\Downloads\archive (2)\crack_segmentation_dataset`
- **Task:** Pixel-Level Semantic Crack Segmentation
- **Image Dimensions:** $448 \times 448 \times 3$ (Images) / $448 \times 448$ (Masks)
- **Formats:** Images are JPEG (`.jpg`); Masks are single-channel grayscale JPEG (`.jpg`).
- **Total Image-Mask Pairs:** 11,298 verified pairs (100% paired, 0 missing masks).
- **Reported Splits on Disk:**
  - `train/`: 9,603 pairs (8,370 cracked, 1,233 non-crack background-only = 12.84%).
  - `test/`: 1,695 pairs (1,474 cracked, 221 non-crack background-only = 13.04%).
  - `images/` & `masks/`: Master repository containing all 11,298 pairs.
- **Validation Split Audit:**
  - **No separate validation split exists on disk.** The dataset author provided only `train` and `test`.
  - *Hygiene Requirement:* Never use `test/` for tuning, validation, or early stopping. An internal validation set (e.g. 15% of `train`, $\approx 1,440$ pairs) must be partitioned from `train/` prior to any model training.
- **Cross-Split Data Leakage Audit:**
  - The dataset aggregates 12 distinct academic benchmarks (CFD, CrackTree200, Crack500, GAPs384, Sylvie Chambon, etc.).
  - Content hash inspection revealed that **72 images in the `test/` split have identical duplicates in the `train/` split** under different dataset prefixes (e.g., test sample `CFD_001.jpg` is byte-identical to training samples `forest_001.jpg` and `Sylvie_Chambon_001.jpg`).
  - *Leakage Mitigation:* Filter out these 72 duplicate occurrences from the training partition to ensure test set evaluation remains completely unseen and unbiased.
- **Mask Characteristics & Value Distribution:**
  - Mask pixels cluster into background ($0$: 2.17B pixels) and crack ($245\text{--}255$: 79.2M pixels).
  - Values $1\text{--}10$ represent JPEG DCT ringing along crack boundaries.
  - No pixels exist between $11$ and $244$.
  - Clean threshold $T = 128$ converts masks into unambiguous binary ground truth.

---

### Dataset 3: CCSS Road-Crack Segmentation Dataset
- **Disk Path:** `C:\Users\kande\Downloads\archive (4)\CCSS-DATA-V4-withVal\benchmarkingDatasets`
- **Task:** High-Fidelity Road Pavement Crack Segmentation & Standardized Benchmarking
- **Image Dimensions:** $512 \times 512 \times 3$ (Images) / $512 \times 512$ (Masks)
- **Formats:** Both images and masks are JPEG (`.jpg`).
- **Verified Verified Split Structure:**

| Split | Image-Mask Pairs | Resolution | Defect-Free Negative Images | Crack Coverage (% Pixels) |
| :--- | :--- | :--- | :--- | :--- |
| **Train** | 721 pairs | $512 \times 512$ | 16 | 0.86% |
| **Validation** | 181 pairs | $512 \times 512$ | 5 | 0.87% |
| **Test** | 226 pairs | $512 \times 512$ | 6 | 0.85% |
| **Total** | **1,128 pairs** | **$512 \times 512$** | **27 (2.39%)** | **0.86% Mean** |

- **Quality & Leakage Verification:**
  - 100% filename matching between images and labels across all splits.
  - **0 duplicate images** across splits (0 train/val/test data leakage).
  - 27 clean negative images provide genuine background-only evaluation to assess false alarm rates.
- **Mask Grayscale Value Analysis:**
  - $0$ (Background): 98.02%
  - $1\text{--}45$ (Ringing Zone): 1.11% (100% of these pixels lie within 9.5 px of crack boundaries; mean distance 3.0 px; 0% in distant background).
  - $46\text{--}205$ (Empty Basin): Exactly 0 pixels across the entire dataset.
  - $206\text{--}255$ (Crack Foreground): 0.87%
  - *Thresholding Strategy:* Any threshold $T \in [50, 200]$ (recommended: $T = 128$) cleanly isolates the crack mask without ringing artifacts.

---

## 3. Dataset Roles: Classification vs. Segmentation

```
+---------------------------------------------------------------------------------+
|                                 INFRASTRUCTURE CAPTURE                          |
|                       (High-Resolution Camera / Drone Inspection)               |
+---------------------------------------------------------------------------------+
                                       |
                                       v
         +-----------------------------------------------------------+
         |      TIER 1: RAPID TRIAGE CRACK CLASSIFICATION            |
         |         Model: 4-Stage CNN (CrackClassifierCNN)          |
         |         Supported By: DATASET 1 (SDNET2018)              |
         |         Annotation: Folder-level Binary Tags (Cracked/NC) |
         |         Outcome: P(Crack) > Threshold -> Proceed          |
         +-----------------------------------------------------------+
                        |                               |
          [Crack Detected]                   [No Defect Detected]
                        |                               |
                        v                               v
         +-----------------------------+     +----------------------+
         | TIER 2: PIXEL SEGMENTATION  |     | Log: Surface Intact  |
         |    Model: CrackUNet         |     | Skip Heavy Inference |
         |    Supported By:            |     +----------------------+
         |    - DATASET 2 (Large-scale)|
         |    - DATASET 3 (CCSS 512x512|
         |    Annotation: Dense Masks  |
         +-----------------------------+
                        |
                        v
         +-----------------------------------------------------------+
         |     TIER 3: FORENSIC GEOMETRY & STRUCTURAL SEVERITY       |
         |         Module: geometry.py (OpenCV Morphometry)          |
         |         - Skeletonization -> Crack Length (mm)           |
         |         - Distance Transform -> Mean & Max Width (mm)     |
         |         - Orientation & Pattern (Transverse, Longitudinal)|
         |         - Severity: Minor (<1mm), Moderate, Severe (>3mm) |
         +-----------------------------------------------------------+
```

### Strict Demarcation:
1. **Dataset 1 (SDNET2018)**: **CLASSIFICATION ONLY.**
   - Cannot be used to train segmentation networks (U-Net, SegFormer) because it has no spatial coordinates or masks.
   - Purpose: Calibrates rapid initial triage to reject defect-free civil assets before expensive pixel segmentation.
2. **Dataset 2 & Dataset 3**: **SEGMENTATION ONLY.**
   - Cannot be replaced by classification models.
   - Purpose: Generates pixel-accurate binary masks for crack width and length measurement.

---

## 4. Integration with Existing InfraScan Architecture

The existing codebase in `backend/app/ai` already contains the interfaces ready to receive the processed data:

1. **`models_arch.py`**:
   - `CrackClassifierCNN`: Matches Dataset 1 input format ($3 \times 128 \times 128$ or $256 \times 256$, binary output).
   - `CrackUNet`: Matches Dataset 2 and Dataset 3 mask segmentation ($3 \times 256 \times 256 \rightarrow 1 \times 256 \times 256$ Sigmoid).
2. **`geometry.py`**:
   - Consumes the binary mask produced by Tier 2 to compute skeleton length, distance-transform width, bounding boxes, and severity rating.
3. **`inference_pipeline.py`**:
   - Already chains the classifier check $\rightarrow$ U-Net mask prediction $\rightarrow$ geometric extraction $\rightarrow$ mask overlay rendering.
4. **FastAPI & React Model Registry (`ModelRegistry.tsx`)**:
   - Displays model cards, confusion matrices, dataset specifications, and version rollback/promotion.

---

## 5. Milestone 1 Remaining Tasks vs. Milestone 2 Roadmap

### Remaining Milestone 1 Tasks (Preparation & Verification):
1. **Dataset Loader Modules**:
   - Create clean, reproducible data loading utilities (`ccss_dataset.py`, `crackseg_dataset.py`, `sdnet_dataset.py`) implementing $T=128$ thresholding, JPEG artifact cleaning, and split hygiene.
   - Partition an internal validation set from Dataset 2 (excluding the 72 leaked test hashes).
2. **OpenCV Data Augmentation Pipeline**:
   - Implement deterministic and stochastic augmentations (random flips, 90° rotations, illumination jitter) without external package dependencies.
3. **Loss Function Formalization**:
   - Implement combined `DiceBCELoss` ($\mathcal{L}_{total} = 0.5 \mathcal{L}_{BCE} + 0.5 \mathcal{L}_{Dice}$) to handle the 99% background sparsity.
4. **Milestone 1 Verification Script**:
   - Run a single-batch synthetic forward/backward pass to confirm tensor shapes, gradient flow, and memory bounds on CPU before launching any training.

### Milestone 2 Tasks (Model Training, Optimization & Deployment):
1. **Full Model Training Runs**:
   - Execute multi-epoch training on CPU/GPU for `CrackClassifierCNN` on SDNET2018.
   - Execute multi-epoch training for `CrackUNet` on CCSS and CrackSeg datasets.
2. **Quantitative Benchmark Evaluation**:
   - Generate full test-set evaluation metrics (mIoU, Dice, Precision, Recall, Confusion Matrix) on held-out test splits.
   - Save verified metrics to `backend/app/ai/evaluation_results.json` and database logs (`model_training_logs`).
3. **Production Model Weights & Promotion**:
   - Export `.pth` checkpoints to `backend/app/ai/weights/`.
   - Update model records in the database and verify Admin promotion/rollback from `ModelRegistry.tsx`.
4. **Physical Scale Calibration & Validation**:
   - Validate millimeter crack measurement accuracy against calibrated optical targets.
