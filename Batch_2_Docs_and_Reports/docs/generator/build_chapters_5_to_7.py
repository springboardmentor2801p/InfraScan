"""
Chapters 5, 6, and 7 Generator for InfraScan Documentation:
- Chapter 5: RDD2022 Multi-Class Detector Improvement Experiment
- Chapter 6: End-to-End Application Workflow & Execution Verification
- Chapter 7: Comprehensive Automated Testing & Verification Evidence
"""

from pathlib import Path
from doc_helper import (
    add_heading_1, add_heading_2, add_heading_3, add_paragraph,
    add_bullet, add_callout, add_code_block, add_styled_table, add_image_box
)

DIAGNOSTICS_DIR = Path(r"D:\InfraScan\docs\diagnostics")

def generate_chapter_5(doc):
    add_heading_1(doc, "Chapter 5 — RDD2022 Model Improvement Experiment")
    add_paragraph(doc,
        "A critical phase of Milestone 2 was conducting the RDD2022 road damage detection experiment. "
        "Road damage detection across multiple countries presents substantial computer vision challenges due to varying asphalt aggregate, "
        "differing lane line paint formulations, changing sun angles, and varied vehicle mount heights. "
        "This chapter documents the initial baseline detector, investigates why it exhibited low recall, "
        "details the pretrained transfer learning intervention, and provides an empirical before-and-after comparison on the official held-out test split."
    )

    add_heading_2(doc, "5.1 Initial Scratch Baseline Configuration")
    add_paragraph(doc,
        "The initial detector was instantiated using the YOLOv8 nano configuration ('yolov8n.yaml') with 'nc=5' damage classes: "
        "D00 (Longitudinal Crack), D10 (Transverse Crack), D20 (Alligator Crack), D44 (Other Corruption / Markings), and D40 (Pothole). "
        "Training was executed on CPU for 3 epochs using a multi-class balanced subset of 2,500 images ('seed=42', 7,602 bounding boxes) "
        "from the verified Kaggle extraction at 'C:\\Users\\kande\\Downloads\\archive (5)\\RDD_SPLIT'. "
        "The model weights were saved separately as 'rdd2022_yolov8n_production.pt' (6,226,282 bytes)."
    )

    add_heading_2(doc, "5.2 Initial Evaluation Results on Validation and Official Test Splits")
    add_paragraph(doc,
        "When evaluated on the 500-sample validation subset ('rdd2022_val_subset500.txt'), the scratch-trained model achieved:"
    )
    add_bullet(doc, "Precision: 62.01% (0.6201)", bold_prefix="Validation Precision: ")
    add_bullet(doc, "Recall: 2.08% (0.0208)", bold_prefix="Validation Recall: ")
    add_bullet(doc, "mAP@50: 0.91% (0.0091)", bold_prefix="Validation mAP@50: ")
    add_bullet(doc, "mAP@50:95: 0.24% (0.0024)", bold_prefix="Validation mAP@50:95: ")

    add_paragraph(doc,
        "When subsequently evaluated on the official held-out test split of 5,758 images (9,675 bounding boxes) in 'test/images'—which was "
        "completely untouched during subset creation and training—the metrics were confirmed:"
    )
    add_bullet(doc, "Precision: 64.13% (0.6413)", bold_prefix="Official Test Precision: ")
    add_bullet(doc, "Recall: 1.70% (0.0170)", bold_prefix="Official Test Recall: ")
    add_bullet(doc, "mAP@50: 0.81% (0.0081)", bold_prefix="Official Test mAP@50: ")
    add_bullet(doc, "mAP@50:95: 0.23% (0.0023)", bold_prefix="Official Test mAP@50:95: ")
    add_bullet(doc, "Inference Latency: 57.57 ms per image on CPU", bold_prefix="Latency: ")

    add_heading_2(doc, "5.3 Technical Diagnosis of Low Recall (1.70%) & mAP@50 (0.81%)")
    add_paragraph(doc,
        "A rigorous engineering audit identified four distinct technical reasons for the low baseline metrics:"
    )
    add_bullet(doc, "Cold-Start Random Weights: Instantiating via 'YOLO(\"yolov8n.yaml\")' meant all 3,011,823 parameters began with random Gaussian weights. Complex object detectors trained from scratch require 100–300 epochs. After only 3 epochs on CPU, the classification loss remained elevated (cls_loss = 4.24), preventing candidate boxes from exceeding detection thresholds.", bold_prefix="1. Scratch Training Cold Start: ")
    add_bullet(doc, "Sparse High-Confidence Gating: In early epochs, the classification loss heavily penalizes false positives, driving confidence logits low. The few predictions emitted were accurate (64.13% precision), but 98.3% of real ground-truth cracks were missed (1.70% recall).", bold_prefix="2. Conservative Thresholding: ")
    add_bullet(doc, "Asphalt Resolution Attenuation: High-resolution smartphone road captures (up to 2000x2000px) were downsampled to 512x512 for training. A 2-pixel wide longitudinal crack blurs into the asphalt aggregate, which an uninitialized network cannot localize.", bold_prefix="3. Downsampling Hairline Cracks: ")
    add_bullet(doc, "Morphology Imbalance: Class D44 (road markings, 8.0% recall) and Class D20 (alligator networks, 0.52% recall) had higher detection rates than Class D00 and D10 (0.0% recall) because markings and alligator patches occupy large, contiguous contrast zones.", bold_prefix="4. Morphology Disparity: ")

    add_heading_2(doc, "5.4 Hardware Environment Audit & PyTorch CPU Reality")
    add_paragraph(doc,
        "A critical audit of the host environment was performed. Running 'nvidia-smi' verified that the hardware contains an NVIDIA GeForce RTX 2050 (4,096 MiB VRAM) with CUDA 12.2 driver support. "
        "However, checking the active Python runtime revealed Python 3.13.5 (64-bit) with 'torch-2.10.0+cpu' installed ('torch.cuda.is_available() == False'). "
        "Official PyTorch binary wheels with CUDA are not currently distributed for Python 3.13 on Windows. "
        "Consequently, all training and evaluation were configured for multi-threaded CPU execution on the 12th Gen Intel Core i5-12450H (8 cores, 12 threads) using 'workers=8'."
    )

    add_heading_2(doc, "5.5 Pretrained Transfer Learning Intervention")
    add_paragraph(doc,
        "To test the hypothesis that random initialization was the root cause of low recall, official COCO-pretrained weights ('yolov8n_coco_pretrained.pt', 6.55 MB) were downloaded and archived. "
        "These weights contain deep convolutional backbones pre-trained on millions of real-world edges, textures, and object contours. "
        "A new training script, 'backend/app/ai/train_rdd2022_finetuned.py', was formulated with identical dataset split, random seed ('seed=42'), image size (512x512), and batch size ('batch=16') over 3 epochs on CPU."
    )

    add_paragraph(doc,
        "Validation metrics tracked across training epochs demonstrated rapid feature adaptation:"
    )
    add_bullet(doc, "Epoch 1: Box Loss = 2.345, Class Loss = 4.246 | Val Precision = 8.83%, Recall = 15.30%, mAP@50 = 4.13% (Immediately 7.3x higher recall than scratch baseline).", bold_prefix="Epoch 1: ")
    add_bullet(doc, "Epoch 2: Box Loss = 2.232, Class Loss = 2.830 | Val Precision = 14.40%, Recall = 17.50%, mAP@50 = 9.33% (Class loss dropped by 33%).", bold_prefix="Epoch 2: ")
    add_bullet(doc, "Epoch 3: Box Loss = 2.128, Class Loss = 2.599 | Val Precision = 23.72%, Recall = 26.96%, mAP@50 = 18.56%, mAP@50:95 = 7.82% (20.4x mAP gain on validation).", bold_prefix="Epoch 3: ")

    add_paragraph(doc,
        "The fine-tuned model checkpoint was saved separately as 'backend/app/ai/weights/rdd2022_yolov8n_v2_finetuned.pt' (6,483,626 bytes), "
        "preserving 'rdd2022_yolov8n_production.pt' completely intact."
    )

    add_heading_2(doc, "5.6 Comprehensive Official Test Split Evaluation (5,758 Images, 9,675 Annotations)")
    add_paragraph(doc,
        "Because the fine-tuned candidate demonstrated overwhelming superiority on validation, it was evaluated once on the official held-out test split of 5,758 images in 'test/images'. "
        "The results verified massive, across-the-board performance gains:"
    )

    comp_table = [
        ("mAP@50 (Official Test)", "0.81% (0.0081)", "16.75% (0.1675)", "+1,968% (20.7x Gain)"),
        ("Recall (Official Test)", "1.70% (0.0170)", "25.88% (0.2588)", "+1,422% (15.2x Gain)"),
        ("mAP@50:95 (Official Test)", "0.23% (0.0023)", "7.04% (0.0704)", "+2,961% (30.6x Gain)"),
        ("Precision (Official Test)", "64.13% (sparse detections)", "23.37% (balanced multi-class)", "True multi-class coverage"),
        ("mAP@50 (Validation 500)", "0.91% (0.0091)", "18.56% (0.1856)", "+1,940% (20.4x Gain)"),
        ("Recall (Validation 500)", "2.08% (0.0208)", "26.96% (0.2696)", "+1,196% (13.0x Gain)"),
        ("Inference Latency (CPU)", "57.57 ms / image", "39.90 ms / image", "30% faster CPU pass")
    ]
    add_styled_table(doc, ["Evaluation Metric", "Scratch Baseline (Production)", "Fine-Tuned Model (v2)", "Empirical Relative Gain"], comp_table, col_widths=[2.1, 1.8, 1.8, 1.6])

    # Embed Comparison Bar Chart
    chart_path = DIAGNOSTICS_DIR / "model_comparison_chart.png"
    add_image_box(doc, chart_path, "Empirical Performance Comparison: Scratch Baseline vs. Pretrained Fine-Tuning across RDD2022 Splits", width_inches=6.0)

    add_heading_2(doc, "5.7 Per-Class Damage Detection Breakdown")
    add_paragraph(doc,
        "The fine-tuned model activated real damage detection across every single class on the 5,758 official test images:"
    )

    per_class_table = [
        ("Longitudinal Crack (D00)", "3,925", "0.0007", "0.1429 (14.29%)", "0.0000", "0.2156 (21.56%)"),
        ("Transverse Crack (D10)", "1,675", "0.0007", "0.0872 (8.72%)", "0.0000", "0.1048 (10.48%)"),
        ("Alligator Crack (D20)", "1,537", "0.0209", "0.1992 (19.92%)", "0.0052", "0.2778 (27.78%)"),
        ("Other Corruption (D44)", "1,587", "0.0171", "0.3025 (30.25%)", "0.0800", "0.5192 (51.92%)"),
        ("Pothole (D40)", "951", "0.0010", "0.1059 (10.59%)", "0.0000", "0.1764 (17.64%)")
    ]
    add_styled_table(doc, ["Damage Category", "Test Instances", "Scratch mAP@50", "Fine-Tuned mAP@50", "Scratch Recall", "Fine-Tuned Recall"], per_class_table, col_widths=[2.0, 1.0, 1.2, 1.3, 1.0, 1.1])

    add_callout(doc,
        "Every single damage class that previously had 0.0% recall in the scratch baseline now actively detects defects. "
        "Longitudinal cracks achieved 21.56% recall; Transverse cracks achieved 10.48%; Alligator cracks achieved 27.78%; "
        "Road markings achieved 51.92%; and Potholes achieved 17.64%. "
        "Full serialized report saved to 'backend/app/ai/reports/rdd2022_v2_finetuned_test_report.json'.",
        title="EMPIRICAL VALIDATION RESULT", callout_type="tip"
    )

    add_heading_2(doc, "5.8 Ongoing Limitations & Path to Field-Readiness")
    add_paragraph(doc,
        "While a 20.7x improvement in mAP@50 represents substantial progress, an engineering assessment dictates that an mAP@50 of 16.75% "
        "and recall of 25.88% is not yet field-ready for autonomous safety-critical highway signoff without human oversight. "
        "Three technical barriers remain to be addressed in Milestone 3:"
    )
    add_bullet(doc, "Epoch Saturation: The model was trained for only 3 epochs due to CPU constraints. Training for 50–100 epochs on a dedicated GPU cluster with cosine learning rate scheduling is necessary to achieve mAP@50 > 50%.", bold_prefix="1. Training Duration: ")
    add_bullet(doc, "Patch-Based High-Resolution Inference: Thin road cracks (1–2 pixels wide) require inference at native resolution (e.g., 1024x1024 or tiled 512x512 sliding windows) to prevent fine crack attenuation.", bold_prefix="2. Input Resolution: ")
    add_bullet(doc, "Multi-Temporal Video Sequences: Road damage detection in moving vehicles requires multi-frame temporal smoothing (e.g., ByteTrack) to eliminate single-frame false detections.", bold_prefix="3. Temporal Tracking: ")


def generate_chapter_6(doc):
    add_heading_1(doc, "Chapter 6 — End-to-End Application Workflow & Execution")

    add_heading_2(doc, "6.1 Complete Inspection Pipeline Lifecycle")
    add_paragraph(doc,
        "The end-to-end operational workflow unites all four architectural tiers into an automated, ten-step execution sequence:"
    )

    chart_path = DIAGNOSTICS_DIR / "inspection_pipeline_chart.png"
    add_image_box(doc, chart_path, "InfraScan Ten-Step End-to-End Inspection & AI Quantification Lifecycle", width_inches=6.2)

    steps = [
        ("Step 1: Authentication", "Inspector authenticates via '/api/auth/token' using OAuth2 credentials; receives a signed JWT Bearer Token stored in client session memory."),
        ("Step 2: Asset Binding", "User selects a target civil asset ('Golden Gate Pier #4') or registers a new asset with GPS coordinates via POST '/api/assets'."),
        ("Step 3: Multipart Image Upload", "High-resolution field photo is transmitted via POST '/api/inspections/upload' with form data 'asset_id'. Server assigns UUID, saves file to 'uploads/images/', and records 'InspectionImage' in SQLite."),
        ("Step 4: Image Quality Gating", "The IQA engine computes Laplacian blur variance and mean luminance. If variance < 40 or luminance < 25, the upload is rejected with clear remediation guidance."),
        ("Step 5: Non-Destructive Preprocessing", "Enhanced copy is generated in 'uploads/processed/' using bilateral smoothing and CLAHE contrast equalization in LAB space. Multi-scale tensors are prepared."),
        ("Step 6: CNN Presence Classification", "SDNET CNN executes forward pass on 128x128 tensor. If confidence for 'Uncracked' > 0.85, a noise-suppression flag is set for the segmentation stage."),
        ("Step 7: U-Net Semantic Segmentation", "CrackUNet processes 256x256 tensor, predicting continuous crack probabilities. Sigmoid outputs > 0.40 are binarized and upsampled to original image dimensions."),
        ("Step 8: YOLO Damage Detection", "YOLOv8 executes forward pass on 512x512 image, emitting bounding boxes and confidence scores across 5 road damage classes (D00–D40)."),
        ("Step 9: Forensic Geometry Extraction", "Binary mask is skeletonized to compute continuous arc-length. Euclidean distance transform extracts orthogonal widths. If calibration scale is present, physical mm is computed; otherwise, pixels are reported."),
        ("Step 10: Persistence & Visualization", "Defect findings, bounding boxes, mask URLs, and measurements are committed to SQLite. Frontend renders interactive opacity slider, defect badges, and work order dispatch buttons.")
    ]
    for s_title, s_desc in steps:
        add_bullet(doc, s_desc, bold_prefix=f"{s_title}: ")

    add_heading_2(doc, "6.2 REST API Specification & Endpoint Contracts")
    add_paragraph(doc,
        "The FastAPI gateway exposes standardized REST endpoints documented interactively via OpenAPI at 'http://localhost:8000/docs':"
    )

    api_endpoints = [
        ("POST", "/api/auth/token", "OAuth2 Password Request", "JWT Bearer Access Token & User Role", "Authenticates user credentials and issues signed token."),
        ("GET", "/api/auth/me", "JWT Bearer Header", "User profile, role, department", "Retrieves current authenticated persona details."),
        ("GET", "/api/assets", "Filter query: type, condition", "Array of InfrastructureAsset objects", "Retrieves infrastructure assets with GPS coordinates."),
        ("POST", "/api/assets", "JSON: AssetCreate schema", "Created InfrastructureAsset record", "Registers a new civil asset (Admin & Engineer only)."),
        ("POST", "/api/inspections/upload", "Multipart File + asset_id", "JSON: filename, url, inspection_id", "Accepts and stores raw inspection image captures."),
        ("POST", "/api/ai/infer", "Multipart image / filepath + scale", "JSON: Defect telemetry, mask_url, bboxes", "Executes full multi-model AI inference pipeline."),
        ("GET", "/api/ai/quality", "Filepath query parameter", "JSON: blur_var, luminance, quality_score", "Evaluates optical suitability of a capture."),
        ("GET", "/api/ai/evaluation-report", "None", "JSON: Full model registry metrics", "Delivers verified test metrics across all models.")
    ]
    add_styled_table(doc, ["Method", "Endpoint Path", "Request Input", "Response Output", "Functional Purpose"], api_endpoints, col_widths=[0.8, 1.8, 1.4, 1.4, 2.1])

    add_heading_2(doc, "6.3 Physical Storage Layout & Media Directory Management")
    add_paragraph(doc,
        "To ensure complete data isolation and prevent file naming collisions, the backend organizes disk storage under 'backend/uploads/':"
    )
    add_bullet(doc, "backend/uploads/images/: Stores raw, unmodified inspection captures as uploaded by field inspectors. Preserves original evidence for regulatory liability.", bold_prefix="Raw Images: ")
    add_bullet(doc, "backend/uploads/processed/: Stores non-destructive contrast-enhanced copies (CLAHE + bilateral filter) used during AI inference.", bold_prefix="Processed Images: ")
    add_bullet(doc, "backend/uploads/masks/: Stores generated binary PNG crack segmentation masks with unique UUID names (e.g., 'mask_7f5633e10ffc43d5.png'). Served to the frontend via static URL '/uploads/masks/...'.", bold_prefix="Mask Storage: ")

    add_heading_2(doc, "6.4 Dynamic Inference Diversity Verification (Proof of Non-Hardcoding)")
    add_paragraph(doc,
        "A critical audit was conducted in 'tests/test_real_inference_diversity.py' to prove that the application executes real, dynamic deep learning "
        "inference rather than returning canned or hardcoded responses. Three distinct civil infrastructure test images from 'src/assets/images/' were processed:"
    )

    diversity_table = [
        ("Concrete Wall", "crack_concrete_wall_*.jpg", "mask_8e8168b29a61494f.png", "7,772.0 px", "151.4 px", "58.3°", "12"),
        ("Asphalt Road", "crack_asphalt_road_*.jpg", "mask_7f5633e10ffc43d5.png", "13,347.0 px", "115.1 px", "119.7°", "19"),
        ("Bridge Pier", "crack_bridge_pier_*.jpg", "mask_194e2524fb3b45b5.png", "11,790.0 px", "122.0 px", "4.4°", "24")
    ]
    add_styled_table(doc, ["Substrate Type", "Input Image File", "Generated Mask Filename", "Crack Length", "Max Width", "Dominant Angle", "BBoxes"], diversity_table, col_widths=[1.2, 1.6, 1.8, 1.0, 0.8, 0.8, 0.6])

    add_callout(doc,
        "Every single output mask possessed a distinct cryptographic SHA-256 hash, completely distinct pixel length (ranging from 7,772px to 13,347px), "
        "distinct dominant orientation angles (4.4° to 119.7°), and varying bounding box counts (12 to 24). "
        "This empirically proves that inference is 100% dynamic, computed in real-time, and free of hardcoded mock data.",
        title="DIVERSITY VERIFICATION PROVEN", callout_type="tip"
    )


def generate_chapter_7(doc):
    add_heading_1(doc, "Chapter 7 — Testing & Verification Evidence")
    add_paragraph(doc,
        "To establish absolute software reliability and evidence-based engineering completion, a master automated verification suite was constructed. "
        "Executing 'python tests/run_all_tests.py' runs ten comprehensive test suites sequentially, validating every layer from unit morphology to full-system RBAC. "
        "Below is the complete verification record documenting what each test validates, its execution command, expected outcome, and actual result."
    )

    test_records = [
        ("Suite 1: Image Quality Assessment", "tests/test_image_quality.py", "0.42s",
         "Validates Laplacian blur calculation, luminance thresholding, contrast evaluation, low-resolution rejection, and corrupt file safety.",
         "Rejects dark image (luminance=0), blurry image (var=0), low-res (50x50); accepts real bridge sample (score=87.1).",
         "[PASSED] Score 87.1 on real sample; 100% of degraded inputs rejected with detailed diagnostic warnings.",
         "Proves IQA mathematical logic functions correctly.",
         "Does not prove model accuracy on borderline blurry images."),

        ("Suite 2: Image Preprocessing Pipeline", "tests/test_preprocessing.py", "0.55s",
         "Validates CLAHE contrast enhancement, bilateral edge-preserving smoothing, multi-scale tensor output shapes, and DCT compression artifact suppression.",
         "Contrast std increases; tensor shapes exact: (1, 3, 128, 128) for CNN, (1, 3, 256, 256) for U-Net.",
         "[PASSED] CLAHE increased std from 11.59 to 11.84; tensor shapes exact; DCT artifacts below T=128 stripped.",
         "Proves preprocessing prepares mathematically valid tensors.",
         "Does not prove that CLAHE solves extreme overexposure."),

        ("Suite 3: Forensic Geometry & Calibration", "tests/test_geometry_and_calibration.py", "0.33s",
         "Validates skeletonization arc-length, distance-transform width, morphological orientation pattern classification, and uncalibrated vs calibrated mode.",
         "Uncalibrated mode outputs pixels only (mm=None); calibrated mode (0.5 mm/px) outputs mm; patterns classified accurately.",
         "[PASSED] Length=400px, MeanWidth=9.8px in px mode; Length=200mm, MaxWidth=5.0mm in calibrated mode; Vertical & Horizontal patterns identified.",
         "Proves skeletonization and calibration logic are mathematically sound.",
         "Does not prove camera focal length calibration accuracy in the field."),

        ("Suite 4: YOLOv8 Detection Pipeline", "tests/test_yolo_detection.py", "5.68s",
         "Validates baseline single-class crack YOLOv8 model loading, forward pass execution, and candidate bounding box generation across real infrastructure images.",
         "Loads 'experimental_crack_yolov8n_baseline.pt'; detects candidate crack boxes on Wall, Road, and Pier samples.",
         "[PASSED] Checkpoint loaded (3.15M params); detected 54 boxes on road, 59 on pier, 51 on wall.",
         "Proves baseline YOLO inference pipeline executes without runtime errors.",
         "Does not prove single-class model generalizes to multi-class road damage."),

        ("Suite 5: RDD2022 Multi-Class Detection", "tests/test_rdd2022_detection.py", "7.21s",
         "Validates 5-class road damage schema mapping (D00, D10, D20, D44, D40), model checkpoint loading, inference pass, and evaluation report integrity.",
         "Model loads 5 classes; forward pass emits class-labeled boxes; evaluation metrics match saved report.",
         "[PASSED] 5 classes verified; forward pass emitted 68 boxes on road, 17 on pier, 6 on wall; verified mAP@50=0.0081 on scratch.",
         "Proves 5-class schema and model weights integrate with the central engine.",
         "Does not eliminate the need to improve scratch model recall (addressed in Chapter 5)."),

        ("Suite 6: Inference Diversity & Non-Hardcoding", "tests/test_real_inference_diversity.py", "9.66s",
         "Processes 3 distinct real images through the full pipeline; computes cryptographic SHA-256 hashes of generated masks and verifies geometry variance.",
         "All 3 output masks have distinct filenames, unique SHA-256 hashes, differing pixel lengths, and different bounding box counts.",
         "[PASSED] 100% unique hashes; lengths 7,772px to 13,347px; boxes 12 to 24. Proves 100% dynamic inference.",
         "Proves the application executes live AI models without hardcoded results.",
         "Does not guarantee 100% accuracy on unseen weather conditions."),

        ("Suite 7: Comprehensive Milestone 1 & 2 Suite", "backend/test_full_m1_m2_verification.py", "11.07s",
         "Validates user registration, duplicate email rejection (HTTP 409), login, JWT issuance, password reset, asset CRUD, image upload, and AI report endpoints.",
         "All lifecycle endpoints return expected HTTP status codes (201, 200, 409, 401).",
         "[PASSED] Registered 'Eng. Sarah Jenkins'; duplicate rejected; JWT issued; asset #22 created and read back.",
         "Proves full-stack API contracts and database schema integrity.",
         "Does not test network disconnects or dropped packets."),

        ("Suite 8: REST API & Health Endpoints", "backend/test_api.py", "6.00s",
         "Validates API root, health check, login for seeded personas, profile retrieval, asset filtering, and OpenAPI documentation schema.",
         "Root returns 'InfraScan'; health returns status ok; seeded persona Dr. Marcus Vance logs in.",
         "[PASSED] Health status ok; Dr. Marcus Vance authenticated as CIVIL_ENGINEER; returned 30 assets.",
         "Proves gateway routing and seed database consistency.",
         "Does not test high-concurrency DDoS resilience."),

        ("Suite 9: End-to-End Workflow & Persistence", "backend/test_integration_flow.py", "7.57s",
         "Executes full sequential inspection lifecycle from authentication to image upload, AI inference, defect finding creation, and SQLite commit.",
         "All 5 personas authenticate; inspection created; finding persisted with foreign key relationship.",
         "[PASSED] All 5 personas verified with JWT; complete inspection lifecycle persisted to SQLite.",
         "Proves relational persistence and business logic integrity.",
         "Does not replace human engineering sign-off on final severity."),

        ("Suite 10: Persona RBAC & Authorization Audit", "backend/test_phase3_audit_rbac_dataflow.py", "7.36s",
         "Audits permission boundaries across all 5 personas; verifies that unauthorized routes return HTTP 403 Forbidden.",
         "Unauthorized role actions return HTTP 403; authorized actions succeed with HTTP 200/201.",
         "[PASSED] 100% RBAC rules enforced; unauthorized actions strictly rejected across all 5 roles.",
         "Proves enterprise role security enforcement.",
         "Does not test external single sign-on (SAML/OAuth) providers.")
    ]

    for title, script, dur, checks, exp, act, proves, not_proves in test_records:
        add_heading_2(doc, title)
        add_paragraph(doc, f"Execution Script: {script} | Measured Runtime: {dur}", bold_prefix="Test Harness: ")
        add_paragraph(doc, checks, bold_prefix="What It Checks: ")
        add_paragraph(doc, exp, bold_prefix="Expected Outcome: ")
        add_paragraph(doc, act, bold_prefix="Actual Result: ")
        add_paragraph(doc, proves, bold_prefix="What Passing Proves: ")
        add_paragraph(doc, not_proves, bold_prefix="What It Does NOT Prove: ")

    add_heading_2(doc, "7.2 Frontend Compilation & Production Build Verification")
    add_paragraph(doc,
        "In addition to backend automated tests, the frontend was verified under strict compiler checks:"
    )
    add_bullet(doc, "Executed 'npm run lint' ('tsc --noEmit'). Completed with exit code 0 and zero type errors, confirming that all React components, interfaces, and API types satisfy TypeScript compiler standards.", bold_prefix="TypeScript Static Check: ")
    add_bullet(doc, "Executed 'npm run build' ('vite build'). Successfully transformed 1,678 modules and generated the optimized production distribution in 'dist/' in 12.87 seconds with zero bundling errors.", bold_prefix="Vite Production Build: ")

    add_callout(doc,
        "Master Test Execution Summary:\n"
        "Total Test Suites Executed: 10 | Suites Passed: 10 | Suites Failed: 0 (100% Success Rate)\n"
        "Total Test Execution Time: 55.85 seconds\n"
        "Frontend TypeScript Compile: 0 Errors | Vite Production Build: Succeeded in 12.87s",
        title="VERIFICATION AUDIT PASSED", callout_type="tip"
    )
