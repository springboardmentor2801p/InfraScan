# InfraScan — Milestone 1: Reusable Dataset Loaders, Manifests & Dry-Run Verification

**Project:** InfraScan – AI-Powered Crack & Damage Assessment for Civil Infrastructure  
**Module:** Milestone 1 Dataset Pipeline & Dry-Run Smoke Tests  
**Status:** Verification Complete (Zero Full Training Runs Executed)  
**Date:** October 2026  

---

## 1. Executive Summary & Safeguard Adherence

In accordance with user instructions, Milestone 1 data pipeline engineering has been implemented and verified across all three downloaded datasets:
1. **`SDNET2018`** (`archive (3)`): Binary classification dataset.
2. **`CrackSeg`** (`archive (2)\crack_segmentation_dataset`): Multi-source semantic segmentation dataset.
3. **`CCSS-DATA`** (`archive (4)\CCSS-DATA-V4-withVal\benchmarkingDatasets`): High-fidelity road pavement segmentation benchmark.

### Strict Safeguard Compliance:
- **No Model Training Initiated**: Only single-batch CPU smoke tests were executed to verify tensor shapes, gradient flow, and loss finiteness.
- **Original Files Untouched**: All source images, masks, and metadata across all three archives remain 100% unaltered.
- **No External Packages Installed**: All augmentations, thresholding, and loader logic were built using the verified native environment (`cv2`, `numpy`, `torch`, `pandas`).
- **Zero Production Disruption**: Existing production model weights (`crack_unet.pth`, `crack_classifier.pth`), database tables, and API routes remain intact.
- **Dedicated Milestone 1 Storage**: All audit manifests, split manifests, diagnostics, and test results are consolidated under [`docs/milestone1_pipeline/`](file:///c:/Users/kande/Downloads/infrascan/docs/milestone1_pipeline).

---

## 2. Reusable Dataset Loaders & Augmentation Architecture

### Created Modules:
| File | Responsibility | Key Features |
| :--- | :--- | :--- |
| [`backend/app/ai/augmentations.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/augmentations.py) | Synchronized Image-Mask Augmentation | Synchronized geometric transforms (flips, 90° rotations); illumination jitter & blur applied strictly to images, never to masks. Deterministic identity for val/test. |
| [`backend/app/ai/sdnet_dataset.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/sdnet_dataset.py) | SDNET2018 Classification Loader | Enforces audit manifest filtering (excludes 4 conflicting and 11 redundant files). Outputs normalized RGB tensor `(3, 128, 128)` and class label `torch.long`. |
| [`backend/app/ai/crackseg_dataset.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/crackseg_dataset.py) | CrackSeg Segmentation Loader | Excludes 118 leaked training copies. Implements stratified train (8,063) / val (1,422) / test (1,695) splits (seed=42). Configurable $T=128$ thresholding. |
| [`backend/app/ai/ccss_dataset.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/ccss_dataset.py) | CCSS Road Segmentation Loader | Preserves predefined train (721), val (181), and test (226) splits. Preserves 27 defect-free negative samples. Configurable $T=128$ JPEG artifact cleaning. |
| [`backend/app/ai/test_dataset_pipelines.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/test_dataset_pipelines.py) | CPU-Safe Single-Batch Smoke Test | Runs forward/backward passes on classification and segmentation pipelines, checking loss finiteness and gradient health. |

---

## 3. Audit Manifests & Split Demarcation

All manifests are saved under [`docs/milestone1_pipeline/manifests/`](file:///c:/Users/kande/Downloads/infrascan/docs/milestone1_pipeline/manifests):

### 1. SDNET2018 Audit Manifest (`sdnet_audit_manifest.csv`)
- **Total Records:** 56,092
- **Training-Eligible Samples:** 56,077
- **Excluded Contradictory Label Files:** 4 files across 2 groups:
  - `Decks`: `7039-112.jpg` (Cracked) vs `7039-112_2.jpg` (Non-cracked)
  - `Walls`: `7074-105.jpg` (Cracked) vs `7074-105_2.jpg` (Non-cracked)
  - *Reason:* Identical byte hashes assigned to opposite ground-truth classes.
- **Excluded Redundant Duplicate Copies:** 11 files (secondary `_2.jpg` copies within the same folder and class).

### 2. CrackSeg Audit & Split Manifest (`crackseg_audit_and_split_manifest.csv`)
- **Total Records:** 11,298
- **Cross-Split Data Leakage Mitigation:**
  - 72 test images had byte-identical duplicates in the training folder due to multi-benchmark merging (e.g. `test/CFD_001.jpg` vs `train/forest_001.jpg`).
  - Total matching training files excluded from training eligibility: **118 files**.
- **Split Breakdown (Seed = 42, Stratified by Dataset Prefix and Crack Presence):**
  - **`train`**: 8,063 image-mask pairs
  - **`validation`**: 1,422 image-mask pairs
  - **`test`**: 1,695 image-mask pairs (100% untouched held-out set)
  - **`excluded_leaked`**: 118 image-mask pairs

### 3. CCSS Audit Manifest (`ccss_audit_manifest.csv`)
- **Total Records:** 1,128
- **Preserved Split Breakdown:**
  - **`train`**: 721 pairs
  - **`validation`**: 181 pairs
  - **`test`**: 226 pairs
- **Zero Leakage:** 0 duplicates across splits.
- **Defect-Free True Negatives:** 27 verified defect-free pavement captures preserved for false-positive evaluation.

---

## 4. CCSS Mask Transformation Diagnostic ($T = 128$)

Because CCSS masks were saved as JPEG files, high-contrast step boundaries generated Gibbs ringing ripples (pixel values $1\text{--}45$).

Representative samples were evaluated with $T = 128$:
- **Sample `017.jpg`**: Raw crack body ($\ge 128$) = 1,404 px. Clean mask ($T=128$) = 1,404 px (**100% retention**). 4,531 ringing ripple pixels ($1\text{--}50$) eliminated. Clean mask values: `[0, 255]`.
- **Sample `019.jpg`**: Raw crack body = 1,774 px. Clean mask = 1,774 px (**100% retention**). 2,840 ringing pixels eliminated.
- **Sample `020.jpg`**: Raw crack body = 2,789 px. Clean mask = 2,789 px (**100% retention**). 4,608 ringing pixels eliminated.
- **Sample `021.jpg`**: Raw crack body = 2,350 px. Clean mask = 2,350 px (**100% retention**). 3,467 ringing pixels eliminated.

*Conclusion:* Applying $T = 128$ in the data loader yields clean binary ground truth without shrinking or distorting actual crack centerlines.

---

## 5. CPU-Safe Single-Batch Smoke Test Results

The dry run script ([`test_dataset_pipelines.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/test_dataset_pipelines.py)) was executed on the 12-core CPU:

```
================================================================================
   INFRASCAN MILESTONE 1 — CPU DATASET PIPELINE DRY RUN & SMOKE TESTS
================================================================================

[1/3] Testing SDNET2018 Classification Pipeline...
  -> Total eligible samples: 56077
  -> Batch Images Tensor: [4, 3, 128, 128] dtype=torch.float32 range=[0.06, 0.88]
  -> Batch Labels: [0, 0, 0, 1]
  -> CrossEntropy Loss: 0.7179 (Finite=True)
  -> Backward Grad Norm: 7.1817 (NaN/Inf Free=True)
  -> Status: [PASSED]

[2/3] Testing CrackSeg Segmentation Pipeline (Train, Val, Test Splits)...
  -> Splits: Train=8063, Validation=1422, Test=1695
  -> Batch Images: [4, 3, 256, 256], Masks: [4, 1, 256, 256]
  -> Mask Unique Values: [0.0, 1.0]
  -> Hybrid Dice+BCE Loss: 0.8473 (Finite=True)
  -> Backward Grad Norm: 0.5444 (NaN/Inf Free=True)
  -> Status: [PASSED]

[3/3] Testing CCSS Road-Crack Segmentation Pipeline...
  -> Splits: Train=721, Validation=181, Test=226
  -> Batch Images: [4, 3, 256, 256], Masks: [4, 1, 256, 256]
  -> Mask Unique Values: [0.0, 1.0]
  -> Hybrid Dice+BCE Loss: 0.9284 (Finite=True)
  -> Backward Grad Norm: 0.5342 (NaN/Inf Free=True)
  -> Status: [PASSED]

================================================================================
OVERALL PIPELINE STATUS: [ALL TESTS PASSED]
================================================================================
```

---

## 6. Inventory of Created Files

| File Path | Description |
| :--- | :--- |
| [`backend/app/ai/augmentations.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/augmentations.py) | Synchronized geometric & photometric data augmentor. |
| [`backend/app/ai/sdnet_dataset.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/sdnet_dataset.py) | Reusable PyTorch dataset for SDNET2018 classification. |
| [`backend/app/ai/crackseg_dataset.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/crackseg_dataset.py) | Reusable PyTorch dataset for CrackSeg segmentation. |
| [`backend/app/ai/ccss_dataset.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/ccss_dataset.py) | Reusable PyTorch dataset for CCSS road crack segmentation. |
| [`backend/app/ai/generate_manifests.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/generate_manifests.py) | Reproducible manifest generation script with SHA-256 auditing. |
| [`backend/app/ai/test_dataset_pipelines.py`](file:///c:/Users/kande/Downloads/infrascan/backend/app/ai/test_dataset_pipelines.py) | CPU single-batch smoke test suite. |
| [`docs/milestone1_pipeline/manifests/sdnet_audit_manifest.csv`](file:///c:/Users/kande/Downloads/infrascan/docs/milestone1_pipeline/manifests/sdnet_audit_manifest.csv) | Full audit manifest for SDNET2018 (56,092 rows). |
| [`docs/milestone1_pipeline/manifests/crackseg_audit_and_split_manifest.csv`](file:///c:/Users/kande/Downloads/infrascan/docs/milestone1_pipeline/manifests/crackseg_audit_and_split_manifest.csv) | Full audit & split manifest for CrackSeg (11,298 rows). |
| [`docs/milestone1_pipeline/manifests/ccss_audit_manifest.csv`](file:///c:/Users/kande/Downloads/infrascan/docs/milestone1_pipeline/manifests/ccss_audit_manifest.csv) | Full audit manifest for CCSS (1,128 rows). |
| [`docs/milestone1_pipeline/ccss_threshold_validation.txt`](file:///c:/Users/kande/Downloads/infrascan/docs/milestone1_pipeline/ccss_threshold_validation.txt) | Detailed diagnostic on $T=128$ mask thresholding. |
| [`docs/milestone1_pipeline/dry_run_test_results.json`](file:///c:/Users/kande/Downloads/infrascan/docs/milestone1_pipeline/dry_run_test_results.json) | Structured smoke test outcomes and tensor metadata. |
| [`docs/milestone1_pipeline/dry_run_test_results.txt`](file:///c:/Users/kande/Downloads/infrascan/docs/milestone1_pipeline/dry_run_test_results.txt) | Raw console log of single-batch execution. |
| [`docs/milestone1_pipeline/milestone1_pipeline_implementation_summary.md`](file:///c:/Users/kande/Downloads/infrascan/docs/milestone1_pipeline/milestone1_pipeline_implementation_summary.md) | This comprehensive summary document. |

---

## 7. Next Steps for Milestone 2

With the dataset loaders, deduplication manifests, split hygiene, loss functions, and smoke tests fully verified, the codebase is ready for Milestone 2 activities:
1. **Multi-epoch training** for the `CrackClassifierCNN` on the 56,077 clean SDNET2018 samples.
2. **Multi-epoch training** for `CrackUNet` on the clean CCSS and CrackSeg segmentation splits using `DiceBCELoss`.
3. **Rigorous benchmark evaluation** on the held-out test splits (reporting mIoU, Dice/F1, Precision, Recall, and Confusion Matrices).
4. **Promotion and versioning** of new checkpoints in the Model Registry.
