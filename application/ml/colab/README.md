# InfraScan Colab training handoff

The classification and U-Net Colab experiments and exports are complete. The YOLO notebook is prepared but must remain unrun until authoritative RDD class metadata is available. Notebooks do not access local paths, upload credentials, or download datasets. They mount Google Drive, require an available GPU before training, and save each run in a new timestamped folder under its configured Drive experiment path.

## Before opening Colab

1. Keep the already uploaded classification dataset in its existing `MyDrive/infrascan/dataset/classification/` layout shown below. The classification notebook does not create dataset folders.
2. Copy other public training datasets into their documented layouts below only when needed. Do not upload `.env`, credentials, database backups, uploaded inspection images, or other private data.
3. For RDD, provide `class_mapping_verified.json` only after checking original conversion metadata. The repository contains IDs 0–4 in the audited local copy, but no authoritative name mapping; the YOLO notebook allows auditing without this file and stops before YAML creation/training until it is verified.
4. In Colab, open a notebook and choose **Runtime → Change runtime type → T4 GPU** (or another available GPU). Run the GPU check cell before training. The notebook raises an error if no GPU is available; it does not silently start CPU training.
5. Run cells from top to bottom. Each notebook creates a new timestamped experiment directory, preserving prior runs.

Colab requires interactive Google Drive authentication at the `drive.mount` cell. No training has been run from this workspace.

## Recommended execution order and current status

1. The classification experiment is already trained, exported and integrated. **Skip `01_classification_training.ipynb` unless you intentionally plan a new full 40,000-image training run**; it will create a new experiment and will not overwrite existing weights.
2. Place the uppercase `RDD_SPLIT/{train,test}/{images,labels}` folder in Drive. The YOLO notebook checks common mounted locations and prompts for the full path if needed. Supply `class_mapping_verified.json` only after source class IDs are verified.
3. Open `02_yolo_detection_training.ipynb`, select a GPU runtime, run top-to-bottom, review validation metrics, then test metrics are calculated once using the untouched official test partition. Its defaults are pilot caps and are not a full RDD run.
4. Open `03_unet_segmentation_training.ipynb`, select a GPU runtime, run top-to-bottom, review the paired MAT/`.seg` validation, validation-selected checkpoint and held-out test report.
5. Download each ZIP and inspect the report, manifest, architecture/config and state-dict/weights. Do not replace local weights until compatibility and inference are verified and a backup is preserved.
6. The current local classifier, detector and U-Net weights are available for CPU inference. Existing detector/U-Net reports are limited pilots and do not certify the model quality.

### Final staged RDD GPU workflow

Use `06_rdd_india_yolo_final_colab.ipynb` for the final India-only source-based RDD experiment. It reads the original `RDD2022/India/train/{images,annotations/xmls}` layout, uses the verified supplied official `label_map.pbtxt` entries (embedded; a Drive copy is optional), audits VOC boxes and image dimensions, and creates a new four-class YOLO conversion (D00→0, D10→1, D20→2, D40→3) with that mapping recorded in the manifest. This does not recover or use the old local 0–4 mapping. Images without XML are excluded as unknown; images with unsupported categories are excluded as a whole; empty, valid XML annotations are explicit backgrounds. It creates a seeded validation split from annotated India training data and leaves official test images unused. Experiments are configurable and training is off until explicitly enabled: 5-epoch 416px smoke test, YOLO11n 30-epoch 512px and 50-epoch 640px runs, optional YOLO11s if GPU memory permits. Training runs from `/content`, uses a memory-based batch, early stopping, periodic checkpoint sync/resume, and epoch timing.

The inventory files `Directory_Structure_CRDDC_RDD2022.txt` and `File_List_CRDDC_RDD2022.txt` describe expected folders and filenames, but do not contain image/XML data. The supplied `rdd.zip` is about 12.4 GiB and contains seven country ZIPs inside an outer ZIP. The screenshot confirms `India.zip` is already at `My Drive/rdd/RDD2022/India.zip` (about 502 MB); the notebook detects that exact path, so Norway and the outer ZIP are not needed. The verified source label-map entries are embedded from the supplied `label_map.pbtxt`; uploading a copy is optional. The notebook can also use an extracted India folder or attempt the official CRDDC S3 download if no country archive is present (the full-download path needs about 30 GiB free). India metrics represent an India-only pilot, not a full RDD result. No YOLO run starts automatically; review the source audit and split manifest before setting `RUN_TRAINING=True`.

## Milestone 3 experiments

- `04_advanced_classification_comparison.ipynb` compares pretrained MobileNetV2, EfficientNet-B0 and ViT-B/16 on one seeded stratified 70/15/15 Concrete Crack Images split. Run only in a Colab GPU runtime; its checkpoints and metrics are stored separately from production weights.
- `05_optional_segformer_crackforest.ipynb` is an exploratory SegFormer-B0 comparison on the same 82/18/18 CrackForest split used by the existing U-Net export. Before running, copy `ml/outputs/incoming/unet_export/split_manifest.json` and `segmentation_report.json` into `MyDrive/infrascan/experiments/unet_reference/`. The 118-pair dataset is too small to support generalization claims.
- Neither notebook has been executed. Keep the current MobileNetV2 and U-Net in production pending review of Colab results. See `../outputs/milestone3_advanced_models_report.md` and `../outputs/milestone3_implementation_status.md`.

## Drive dataset layouts

### Classification

The classification notebook uses this existing Drive layout exactly (it does not create or search for dataset folders):

```text
MyDrive/infrascan/dataset/classification/
├── negative/
│   └── Negative/    # 20,000 uncracked images
└── positive/
    └── Positive/    # 20,000 cracked images
```

It checks the configured root and both exact class paths, recursively scans supported images inside those class directories, verifies each image with PIL, records unreadable or undersized files, and stops unless there are exactly 20,000 valid images in each class. It creates a seeded stratified 70/15/15 split, selects the checkpoint with validation data, and evaluates the held-out test data once. Outputs go to a unique experiment directory under `MyDrive/infrascan/experiments/classification/`. See `README_classification.md` for the cell sequence and manual Colab steps.

### Road Damage Dataset (RDD)

Use this Drive layout and keep source filenames unchanged:

```text
MyDrive/infrascan/RDD/RDD_SPLIT/
├── train/images/
├── train/labels/
├── test/images/
└── test/labels/
MyDrive/infrascan/RDD/class_mapping_verified.json
```

The notebook mounts Drive and checks likely uppercase `RDD_SPLIT` locations, then prompts for the actual mounted folder path if none match. The linked Drive folder could not be inspected from this workspace, so its provenance and mounted location are not claimed as verified. The optional mapping evidence file is `class_mapping_verified.json` beside `RDD_SPLIT`; for training it must be backed by original conversion/source metadata and contain `verified`, `source_url`, `conversion_source`, `verification_note`, and a `names` mapping for exactly the observed numeric IDs. Local inspection found 26,869 train images (11,040 matched labels) and 5,758 test images (all matched). There are 15,829 train images without label files, 3,959 empty train label files, and 1,790 empty test label files. Missing train labels are unknown and excluded, never silently treated as background; empty label files are explicit backgrounds. All available rows use five-column normalized YOLO boxes with IDs 0–4; image files, IDs, and boxes validated. The source-to-ID mapping remains unverified, so the notebook deliberately stops before dataset YAML creation and training until the mapping evidence is supplied. See `../outputs/rdd_dataset_audit.md` for full findings. The test partition remains separate for one final evaluation after validation-based selection. Default caps are pilot settings, not full-dataset training.

### CrackForest / CFD

Use the exact lowercase Drive structure:

```text
MyDrive/infrascan/dataset/crackforest/CrackForest-dataset-master/
├── image/
├── groundTruth/
└── seg/
```

Local inspection found 155 images, 118 matching MAT masks and 118 matching `.seg` files; 37 images have no ground truth and are excluded. All 118 pairs decode, have matching 480×320 dimensions (two originals are 320×480 and match their masks), and show no duplicate image content. The `.seg` files use ASCII row spans. Pixelwise comparison confirmed MAT values 1/2/3/4 map to `.seg` classes 0/1/2/3; class 0 / MAT 1 is background and the other classes are crack annotations. The U-Net notebook validates this paired correspondence before splitting.

## Running each notebook

- `01_classification_training.ipynb`: pretrained MobileNetV2, five-epoch GPU training, exact nested Drive paths, strict 20,000-image-per-class validation, validation-selected checkpoint, and held-out classification report.
- `02_yolo_detection_training.ipynb`: pretrained YOLOv8n, strict source class-map requirement, all-pair/image/box validation, seeded 1,000-image train/validation pilot and 200-image official-test sample by default, validation and test reports kept separate. Local full data inspection found many unlabeled train files; the notebook reports missing labels separately from explicitly empty labels and excludes missing-label images from candidates.
- `03_unet_segmentation_training.ipynb`: existing U-Net architecture, 256×256 inputs, Dice+BCE-with-logits loss, MAT/.seg cross-validation, threshold 0.35 for validation/test, and best-validation-IoU checkpoint.

Review each notebook's configuration cell before running. The classification notebook trains on the complete required dataset. The RDD caps/epochs are pilot settings. Increase them only after reviewing pilot metrics, GPU memory, runtime, and data balance. The test set must remain untouched until checkpoint selection is complete.

## Exports and local import

At the end of each notebook, a ZIP package is downloaded through the Colab browser and remains in the Drive experiment folder. Keep the report, configuration, split manifest, prediction examples, and checkpoint together.

The export includes local-loader-compatible weights:

| Notebook | Local backend path | Format |
|---|---|---|
| Classification | `application/ml/models/crack_classifier.pth` | PyTorch state dict only |
| YOLO | `application/ml/models/damage_detector.pt` | Ultralytics best checkpoint |
| U-Net | `application/ml/models/crack_unet.pth` | PyTorch state dict only |

Do not overwrite local weights directly. Extract to a temporary folder, preserve a backup of the current file, check the report and class mapping, then use the prepared `verify_colab_exports.py` script with a public sample image. Only copy the compatible checkpoint into `ml/models/` after inference succeeds and the report/checkpoint provenance matches. The notebooks also package configuration and reports for the corresponding `ml/outputs/` files.

## Local inference readiness

The intended backend environment is `application/backend/.venv` (Python 3.13). Its CPU inference dependencies are listed in `application/backend/requirements-ml.txt`. To restore them, run this from `application/backend`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

The CPU-only PyTorch/torchvision pair, classifier, and U-Net inference stack are available in this backend environment. Colab-only dependencies are not needed by the frontend. The API uses `application/ml/models/crack_classifier.pth` and the verified export at `application/ml/models/crack_unet_colab_epoch9.pth`; the earlier `crack_unet.pth` checkpoint remains preserved. Detector inference is withheld pending verified RDD class names.

## Application API and local development

Start the API from `application/backend` with its installed virtual environment:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Start the React application from `application/frontend`:

```powershell
npm install
npm run dev
```

Authenticated API routes used by the application:

- `GET /health`
- `POST /images/upload` (`asset_id` form field and `file` upload)
- `POST /images/{image_id}/inspect`
- `GET /images/{image_id}/analysis`
- `GET /images/{image_id}/mask`
- `GET /images/{image_id}/annotated`
- `GET /images/history`
- `GET /ml/reports/summary`

Inspection responses include independent `model_availability` values and an `inspection_status` of `complete` or `partial`. A missing detector or segmenter is reported as unavailable; its absence is not rendered as a negative prediction or an empty mask. The dashboard reads uploaded/completed counts and model metrics from the backend. The history response carries completion status per image.

The U-Net export includes a reproducible held-out test manifest and per-image metrics; the metrics were independently reproduced locally on CPU. YOLO remains pending the RDD source class map. API HTTP end-to-end verification and an authenticated browser walkthrough remain outstanding. See `../outputs/milestone2_implementation_audit.md` and `../outputs/milestone2_validation_report.md` for test outcomes and remaining work.
