"""
Chapters 8, 9, 10, 11, Glossary and References Generator for InfraScan Documentation:
- Chapter 8: File-by-File Implementation Reference Directory
- Chapter 9: Technical Concepts Explained Simply (22 Concepts with InfraScan Examples)
- Chapter 10: Viva Voce & Mentor Presentation Preparation (Pitches, Narrative, 35 Viva Q&As)
- Chapter 11: Master Traceability Matrix & Future Roadmap
- Glossary of Technical Terms & References
"""

from pathlib import Path
from doc_helper import (
    add_heading_1, add_heading_2, add_heading_3, add_paragraph,
    add_bullet, add_callout, add_code_block, add_styled_table, add_image_box
)

def generate_chapter_8(doc):
    add_heading_1(doc, "Chapter 8 — File-by-File Implementation Reference")
    add_paragraph(doc,
        "This directory provides an exhaustive reference of all key source files implemented, modified, or verified "
        "across Milestone 1 and Milestone 2 under 'D:\\InfraScan'. Every listed file exists on disk and contributes directly to the application."
    )

    files_data = [
        # Frontend
        ("src/App.tsx", "Frontend UI", "Root application layout; manages active view routing, role context, authentication state, and global alerts.", "M1.9, M1.11"),
        ("src/components/workspace/InspectionWorkspace.tsx", "Frontend UI", "Interactive visual analysis canvas; provides side-by-side mask opacity slider, bounding box canvas, and geometry cards.", "M1.9, M2.6"),
        ("src/components/assets/AssetManagement.tsx", "Frontend UI", "Asset management view; renders civil infrastructure cards, condition filters, and interactive Leaflet map markers.", "M1.2, M1.12"),
        ("src/components/models/ModelRegistry.tsx", "Frontend UI", "AI model governance dashboard; queries backend for live parameters, checkpoints, and verified test metrics.", "M2.10, M2.11"),
        ("src/components/reports/ReportGeneration.tsx", "Frontend UI", "Generates standardized civil engineering inspection summaries and exportable audit reports.", "M1.1, M2.11"),
        ("src/types/index.ts", "Frontend Types", "TypeScript interfaces for assets, inspections, defect findings, geometry measurements, and RBAC roles.", "M1.2, M1.11"),

        # Backend Gateway & DB
        ("backend/app/main.py", "Backend Gateway", "FastAPI server entry point; mounts CORS middleware, static upload routes, and registers API routers.", "M1.7, M1.10"),
        ("backend/app/auth.py", "Security & RBAC", "Bcrypt password hashing, JWT bearer token encoding/decoding, and route-level role dependency injection.", "M1.11"),
        ("backend/app/database.py", "Persistence", "SQLAlchemy SQLite engine initialization, scoped sessionmaker, and declarative base class.", "M1.8"),
        ("backend/app/models.py", "ORM Models", "Defines 12 relational database tables (users, assets, inspections, defect_findings, defect_measurements, etc.).", "M1.2, M1.8"),
        ("backend/app/schemas.py", "Pydantic Schemas", "Request and response validation schemas guaranteeing contract enforcement across all REST endpoints.", "M1.7, M1.12"),
        ("backend/app/routers/assets.py", "REST Router", "CRUD endpoints for infrastructure assets with filtering by type, condition, and department.", "M1.12"),
        ("backend/app/routers/inspections.py", "REST Router", "Multipart image upload handling, inspection linking, and AI execution dispatch.", "M1.13, M2.6"),
        ("backend/app/routers/ai.py", "REST Router", "Endpoints for model evaluation reports, image quality testing, and single-image inference.", "M2.1, M2.11"),

        # AI Engine & Computer Vision
        ("backend/app/ai/models_arch.py", "Deep Learning", "PyTorch architecture definitions for CrackClassifierCNN (504k params) and CrackUNet (482k params).", "M2.3, M2.5"),
        ("backend/app/ai/inference_pipeline.py", "AI Engine", "Singleton inference coordinator managing CNN, U-Net, and YOLOv8 models, CLAHE enhancement, and geometry.", "M1.7, M2.10"),
        ("backend/app/ai/quality_assessment.py", "Computer Vision", "Evaluates Laplacian blur variance, mean luminance, contrast, and resolution gating.", "M2.1"),
        ("backend/app/ai/preprocessing.py", "Image Processing", "Applies bilateral smoothing, LAB-space CLAHE contrast enhancement, and multi-scale tensor scaling.", "M1.14, M2.2"),
        ("backend/app/ai/geometry.py", "Mathematical Morphology", "Performs skeletonization, Euclidean distance transform, orientation angle analysis, and mm calibration.", "M1.6, M2.7, M2.8"),
        ("backend/app/ai/sdnet_dataset.py", "Dataset Pipeline", "PyTorch dataset loader for SDNET2018 classification; handles label mapping and train/val/test splits.", "M1.3, M1.4"),
        ("backend/app/ai/crackseg_dataset.py", "Dataset Pipeline", "PyTorch dataset loader for CrackSeg; strips DCT JPEG artifacts (T=128) and loads synchronized pairs.", "M1.3, M1.4"),
        ("backend/app/ai/datasets/rdd2022.yaml", "Dataset Config", "Zero-copy YAML dataset descriptor pointing to verified RDD2022 Kaggle extraction with 5-class schema.", "M1.3, M2.4"),

        # Checkpoints & Weights
        ("backend/app/ai/weights/crackseg_unet_production.pth", "AI Checkpoint", "Trained CrackUNet segmentation weights (482,737 params; 1.96 MB; Dice=0.3907).", "M2.5"),
        ("backend/app/ai/weights/sdnet_classifier_production.pth", "AI Checkpoint", "Trained CrackClassifierCNN classification weights (504,066 params; 2.03 MB; Acc=74.69%).", "M2.3"),
        ("backend/app/ai/weights/rdd2022_yolov8n_production.pt", "AI Checkpoint", "Preserved scratch baseline YOLOv8n detector (3.15M params; 6.22 MB; mAP@50=0.0081).", "M2.4"),
        ("backend/app/ai/weights/rdd2022_yolov8n_v2_finetuned.pt", "AI Checkpoint", "Fine-tuned pretrained YOLOv8n detector (3.13M params; 6.48 MB; mAP@50=0.1675, Recall=25.88%).", "M2.4"),
        ("backend/app/ai/weights/experimental_crack_yolov8n_baseline.pt", "AI Checkpoint", "Preserved baseline single-class crack YOLOv8n detector (3.15M params; 6.21 MB).", "M2.4"),

        # Tests & Verification
        ("tests/run_all_tests.py", "Verification", "Master regression runner executing all 10 unit, integration, and security suites in 55.85s.", "M1.10, M2.9"),
        ("tests/test_real_inference_diversity.py", "Verification", "Audits dynamic inference across 3 real images; proves unique mask hashes and non-hardcoded geometry.", "M2.6, M2.8"),
        ("tests/test_image_quality.py", "Verification", "Tests blur, darkness, low-resolution, and corrupt input rejection.", "M2.1"),
        ("tests/test_preprocessing.py", "Verification", "Validates CLAHE contrast gain and model tensor shapes.", "M1.14, M2.2"),
        ("tests/test_geometry_and_calibration.py", "Verification", "Tests skeleton length, distance transform width, and pixel vs mm calibration gating.", "M2.7, M2.8"),
        ("tests/test_rdd2022_detection.py", "Verification", "Validates 5-class damage schema and YOLO forward pass execution.", "M2.4"),
        ("backend/test_phase3_audit_rbac_dataflow.py", "Verification", "Audits role-based access control, JWT issuance, and HTTP 403 enforcement.", "M1.11")
    ]
    add_styled_table(doc, ["Exact Relative Path", "Layer / Domain", "Functional Responsibility & Key Interfaces", "Milestones"], files_data, col_widths=[2.1, 1.2, 2.7, 0.8])


def generate_chapter_9(doc):
    add_heading_1(doc, "Chapter 9 — Technical Concepts Explained Simply")
    add_paragraph(doc,
        "This chapter provides beginner-to-intermediate explanations for twenty-two fundamental concepts in software engineering, "
        "relational databases, deep learning, computer vision, and civil infrastructure assessment. "
        "Each concept includes a plain-English definition paired with a concrete InfraScan implementation example."
    )

    concepts = [
        ("Frontend vs. Backend",
         "The frontend is what the user sees and interacts with (the visual website), while the backend is the engine running on the server that processes data, runs AI, and talks to the database.",
         "In InfraScan, the React 19 interface in your web browser is the frontend. When you upload a bridge photo, it sends it to the FastAPI backend running in Python, which executes the AI models and returns the results."),

        ("REST API & HTTP Status Codes",
         "A REST API (Application Programming Interface) is a standardized set of rules for systems to exchange data using HTTP requests. Status codes indicate the result: 200 means success, 201 means created, 401 means not logged in, and 403 means forbidden.",
         "When an inspector views bridge assets, the browser sends 'GET /api/assets'. The backend returns a JSON list of bridges with HTTP 200 OK. If an unauthorized user tries to delete a bridge, the server returns HTTP 403 Forbidden."),

        ("Relational Database & ORM (SQLAlchemy)",
         "A database stores structured tables of data. An ORM (Object-Relational Mapper) lets programmers interact with database tables as Python objects without writing raw SQL queries.",
         "In InfraScan, SQLAlchemy maps the 'InfrastructureAsset' Python class directly to the 'infrastructure_assets' table in our SQLite database ('infra_scan.db')."),

        ("Authentication vs. Authorization",
         "Authentication confirms WHO you are (proving your identity via password). Authorization determines WHAT you are allowed to do (checking your role permissions).",
         "Logging in with your email and password is authentication. Checking whether your role is 'CIVIL_ENGINEER' before letting you sign off on a crack severity report is authorization."),

        ("JSON Web Token (JWT)",
         "A JWT is a digitally signed, tamper-proof digital badge sent between browser and server. Because it is cryptographically signed, the server can trust the user's identity without querying the database on every click.",
         "After logging into InfraScan, the server hands your browser an encrypted JWT. Every time you view an inspection, your browser sends this token in the header, keeping your session secure."),

        ("Dataset Splits (Train, Val, Test) & Data Leakage",
         "Training data teaches the model; validation data helps tune settings during training; test data is locked away untouched to evaluate the final model honestly. Data leakage happens when test images accidentally appear in training data, causing false high accuracy.",
         "In Milestone 1, we hashed every image with SHA-256 and discovered 118 duplicate images in CrackSeg. We removed them to guarantee zero data leakage between train and test splits."),

        ("Bounding Boxes vs. Segmentation Masks",
         "A bounding box is a simple rectangular frame drawn around an object. A segmentation mask colors in the exact pixels that belong to the object, following its precise curves and borders.",
         "YOLO draws a bounding box around a road pothole. U-Net creates a pixel-accurate black-and-white mask tracing the exact hairline path of a concrete crack."),

        ("Convolutional Neural Network (CNN)",
         "A CNN is an artificial neural network designed for images. It uses sliding mathematical filters (convolutions) to automatically detect edges, textures, corners, and patterns.",
         "Our 'CrackClassifierCNN' has 4 convolutional stages that scan concrete patches to determine whether a surface is cracked or uncracked in just 35 milliseconds."),

        ("U-Net Architecture & Skip Connections",
         "U-Net is a U-shaped neural network with an encoder that compresses an image to understand context and a decoder that expands it back to full resolution. Skip connections carry fine spatial details across the network.",
         "Skip connections in 'CrackUNet' prevent thin, 1-pixel hairline cracks from getting lost during downsampling, enabling precise boundary segmentation."),

        ("YOLO (You Only Look Once)",
         "YOLO is a single-stage object detector that processes an entire image in a single pass, predicting bounding box coordinates and class probabilities simultaneously at very high speeds.",
         "InfraScan uses YOLOv8n to scan 512x512 road images in ~40ms, identifying damage classes like Longitudinal Cracks (D00) and Potholes (D40)."),

        ("Pretrained Weights vs. Scratch Initialization",
         "Scratch initialization starts a neural network with completely random weights (guessing blindly). Pretrained weights start with a network that has already learned millions of visual features from a massive dataset (like COCO).",
         "Our scratch YOLOv8 model only achieved 1.70% recall because it started with random numbers. Using COCO-pretrained weights boosted recall to 25.88% because the backbone already knew how to see edges."),

        ("Transfer Learning & Fine-Tuning",
         "Transfer learning takes a model trained on a general task and adapts it to a specific task by continuing training on a specialized dataset.",
         "We transferred general visual knowledge from COCO and fine-tuned the model on 2,500 RDD2022 road damage images, achieving a 20.7x improvement in mAP@50."),

        ("Precision vs. Recall (The Structural Safety Dilemma)",
         "Precision measures: 'Of all cracks the AI flagged, how many were real?' Recall measures: 'Of all real cracks in the field, how many did the AI find?'",
         "In civil engineering, high recall is vital. Missing a real crack (false negative) could cause a bridge to collapse. Having a false positive just means an engineer double-checks the spot safely."),

        ("Accuracy vs. Macro F1 on Imbalanced Datasets",
         "Accuracy is the percentage of correct predictions. If a dataset has 90% uncracked walls and 10% cracks, an AI that guesses 'uncracked' every time is 90% accurate but 100% useless. Macro F1 averages performance equally across classes, exposing this flaw.",
         "On SDNET (which is 85% uncracked), our CNN achieved 74.69% accuracy, but its Macro F1 of 55.73% gives a much more honest picture of its true capability."),

        ("Intersection over Union (IoU) & Mean IoU (mIoU)",
         "IoU measures the overlap between the predicted shape and the true shape divided by their combined area. Mean IoU is the average across all test images.",
         "If the AI predicts a crack mask of 100 pixels and the ground truth is 100 pixels, with 70 pixels overlapping, the IoU is 70 / 130 = 0.538. Our CrackUNet achieved an mIoU of 0.2871 on 1,695 test pairs."),

        ("Dice Similarity Coefficient",
         "Similar to IoU, Dice measures overlap but gives double weight to true positive pixels: (2 * Overlap) / (Predicted Area + True Area). It is standard in medical and crack segmentation.",
         "Our U-Net achieved a Dice score of 0.3907 (39.07%) on the isolated CrackSeg test set."),

        ("Mean Average Precision (mAP@50 & mAP@50-95)",
         "mAP measures the overall precision-recall curve for object detection. mAP@50 requires a 50% bounding box overlap to count as correct. mAP@50-95 averages strictness across 10 overlap levels.",
         "Our fine-tuned RDD2022 detector achieved mAP@50 of 16.75% and mAP@50-95 of 7.04% across 5,758 official test images."),

        ("Image Thresholding & Bilateral Filtering",
         "Bilateral filtering smooths out concrete texture noise while keeping sharp crack edges intact. Thresholding converts soft probabilities into solid black-and-white binary masks.",
         "We threshold U-Net's sigmoid probability map at 0.40: any pixel with >40% crack probability becomes white (255), and the rest becomes black (0)."),

        ("Skeletonization & Distance Transform",
         "Skeletonization peels away outer pixels until a crack is a 1-pixel-wide centerline to measure true length. Distance transform measures how far each skeleton pixel is from the background to find width.",
         "In 'geometry.py', skeletonization gives us the continuous path length, and multiplying the distance transform by 2 gives the exact crack width in pixels."),

        ("Physical Calibration (Pixels to Millimetres)",
         "Cameras only record pixels. Calibration uses a known optical scale (e.g., 0.5 mm per pixel) to convert digital pixels into physical engineering measurements.",
         "If an image has a scale of 0.2 mm/px, a crack width of 10 pixels is calculated as 2.0 mm. If no scale is provided, InfraScan reports 10 px and refuses to invent millimeters."),

        ("CPU vs. GPU Compute Reality",
         "GPUs (Graphics Processing Units) have thousands of small cores for parallel matrix math, while CPUs have fewer, faster cores. Deep learning runs 10–50x faster on GPUs.",
         "Because official PyTorch CUDA wheels are not available for Python 3.13 on Windows, our system uses multi-threaded CPU execution (12 threads on Intel Core i5), running inference in ~150ms."),

        ("Regression Testing",
         "Regression testing runs a battery of automated tests after any code change to guarantee that new features didn't break existing working components.",
         "Our master test runner ('tests/run_all_tests.py') runs 10 test suites in 55.85 seconds, verifying that authentication, preprocessing, AI models, and database storage still pass 100%.")
    ]

    for title, what_is, project_example in concepts:
        add_heading_2(doc, title)
        add_paragraph(doc, what_is, bold_prefix="What It Is: ")
        add_paragraph(doc, project_example, bold_prefix="InfraScan Implementation Example: ")


def generate_chapter_10(doc):
    add_heading_1(doc, "Chapter 10 — Viva Voce & Mentor Presentation Preparation")
    add_paragraph(doc,
        "This chapter is specifically designed to help the student confidently present, demonstrate, and defend the InfraScan "
        "project during technical reviews, mentor meetings with ma'am, and final internship viva voce examinations. "
        "It includes a concise 2-minute elevator pitch, a 5-minute technical walkthrough, a step-by-step narrative of personal work, "
        "and thirty-five comprehensive viva questions with rigorous, honest answers."
    )

    add_heading_2(doc, "10.1 Two-Minute Project Elevator Pitch")
    add_callout(doc,
        "\"Good morning, Ma'am. My project is InfraScan, an AI-powered civil infrastructure assessment platform. "
        "Traditional civil inspections of bridges, roads, and retaining walls are slow, physically dangerous, and subjective, "
        "relying on visual human estimation. InfraScan automates this entire lifecycle.\n\n"
        "An inspector simply uploads a surface photo. Our system first runs an automated Image Quality Assessment to reject blurry or dark photos. "
        "It then enhances contrast using CLAHE and runs a multi-model AI ensemble: a 4-stage CNN classifies crack presence; "
        "a U-Net architecture segments the exact pixel boundary of cracks; and a YOLOv8 detector categorizes road damage like potholes and alligator cracks. "
        "Finally, our morphology engine skeletonizes the crack to compute continuous length and width, assigns a safety severity rating under ACI standards, "
        "and persists the findings in a 12-table relational database with role-based access for five engineering personas. "
        "Across Milestone 1 and 2, I have completely implemented the full-stack system, verified zero data leakage across our datasets, "
        "and passed all ten automated regression test suites with 100% success.\"",
        title="2-MINUTE ELEVATOR PITCH", callout_type="mentor"
    )

    add_heading_2(doc, "10.2 Five-Minute Technical Walkthrough")
    add_paragraph(doc,
        "When given five minutes to explain the project in detail, structure your explanation across four pillars:"
    )
    add_bullet(doc, "Explain the problem of manual inspection subjectivity and structural risk from rebar corrosion. State that InfraScan delivers an automated full-stack platform combining React 19, FastAPI, PyTorch, Ultralytics, and SQLite.", bold_prefix="1. Problem & Architecture (1 min): ")
    add_bullet(doc, "Detail how SDNET2018 (56k images), CrackSeg (11k pairs), and RDD2022 (38k images) were curated. Emphasize that you generated SHA-256 cryptographic hashes, discovered 118 leaked duplicate copies, and sealed train/val/test splits to eliminate leakage.", bold_prefix="2. Data Integrity & EDA (1 min): ")
    add_bullet(doc, "Explain why you use three models: CNN for fast presence filtering (~35ms), U-Net for dense pixel segmentation (Dice=0.3907), and YOLOv8 for candidate road damage bounding boxes. Explain how you discovered low recall in the scratch YOLO baseline and fixed it via transfer learning, boosting mAP@50 by 20.7x (from 0.81% to 16.75%) on 5,758 official test images.", bold_prefix="3. AI Models & Fine-Tuning (2 mins): ")
    add_bullet(doc, "Explain skeletonization for length and distance transform for width. Emphasize that millimeter conversion strictly requires an optical scale, otherwise reporting pixels to maintain engineering honesty. Conclude by mentioning the 10 automated test suites passing in 55.85s.", bold_prefix="4. Quantification & Verification (1 min): ")

    add_heading_2(doc, "10.3 Personal Implementation Narrative ('What I Did Step-by-Step')")
    add_paragraph(doc,
        "When ma'am asks: 'What was your specific contribution to this project?', deliver this structured summary:"
    )
    add_bullet(doc, "I audited all downloaded datasets, wrote the EDA hashing script, identified 118 duplicate images, and generated the split manifests.", bold_prefix="1. Data Engineering: ")
    add_bullet(doc, "I developed the image quality gating engine in 'quality_assessment.py' (Laplacian blur and luminance checks) and the non-destructive CLAHE contrast pipeline in 'preprocessing.py'.", bold_prefix="2. Computer Vision: ")
    add_bullet(doc, "I implemented the PyTorch 'CrackClassifierCNN' and 'CrackUNet' architectures, and integrated Ultralytics YOLOv8 for multi-class road damage detection.", bold_prefix="3. Deep Learning: ")
    add_bullet(doc, "I diagnosed why our scratch detector had only 1.7% recall, set up the pretrained COCO transfer learning pipeline, trained for 3 epochs, and evaluated on all 5,758 official test images.", bold_prefix="4. Model Improvement: ")
    add_bullet(doc, "I wrote the morphological measurement algorithms in 'geometry.py' (skeletonization and distance transform) and enforced strict physical calibration rules.", bold_prefix="5. Forensic Quantification: ")
    add_bullet(doc, "I built the FastAPI REST gateway, configured JWT authentication with 5 roles, and designed the 12-table SQLAlchemy database schema.", bold_prefix="6. Backend & Security: ")
    add_bullet(doc, "I developed React 19 UI views including the Inspection Workspace with opacity slider overlays, the Asset Map, and the Model Registry.", bold_prefix="7. Frontend Development: ")
    add_bullet(doc, "I wrote and executed the master regression test runner ('run_all_tests.py'), achieving 100% pass across all ten test suites in 55.85 seconds.", bold_prefix="8. Quality Assurance: ")

    add_heading_2(doc, "10.4 Thirty-Five Technical Viva Voce Questions & Exemplary Answers")
    add_paragraph(doc,
        "Below are thirty-five rigorous technical questions covering every facet of the project, formatted with exact, defensible answers:"
    )

    viva_qas = [
        ("Q1: Why did you choose a multi-model ensemble instead of a single end-to-end model?",
         "A single model cannot optimize all three tasks simultaneously. Object detectors (YOLO) excel at fast regional candidate localization (~40ms) but draw rectangular boxes that include uncracked concrete substrate, making it impossible to measure millimeter crack width. Semantic segmenters (U-Net) trace pixel-accurate boundaries but are computationally heavy (~102ms). Classifiers (CNN) determine presence in ~35ms but cannot localize damage. Our ensemble uses the CNN to filter clean concrete quickly, YOLO to identify candidate road damage zones, and U-Net to segment fine crack boundaries for physical measurement."),

        ("Q2: How did you prevent data leakage in your datasets?",
         "In Milestone 1, I calculated SHA-256 cryptographic hashes for all images across SDNET2018 and CrackSeg. In CrackSeg, I discovered 118 identical duplicate copies that existed in both train and test folders. I permanently excluded these 118 leaked pairs in 'crackseg_audit_and_split_manifest.csv' and generated sealed train/val/test splits using deterministic seed 42. In our validation scripts, set intersections between train and test hashes were verified to be strictly zero."),

        ("Q3: Why was the recall of your initial RDD2022 detector only 1.70%?",
         "The initial detector was instantiated using 'YOLO(\"yolov8n.yaml\")', which starts all 3.01 million parameters from random Gaussian weights. Training a complex single-stage detector from scratch requires 100 to 300 epochs. Because we trained for only 3 epochs on CPU, the classification loss remained elevated (cls_loss > 4.2), causing the network's confidence logits to stay very low. The few boxes it emitted were accurate (64.13% precision), but it missed 98.3% of real damage, yielding 1.70% recall."),

        ("Q4: How did you fix the low recall issue?",
         "I implemented transfer learning in 'train_rdd2022_finetuned.py' using official COCO-pretrained weights ('yolov8n_coco_pretrained.pt'). Because the convolutional backbone had already learned visual features on millions of images, fine-tuning for 3 epochs rapidly adapted the detection head. When evaluated on the exact same 5,758 official test images, recall jumped from 1.70% to 25.88% (a 15.2x gain), and mAP@50 increased from 0.81% to 16.75% (a 20.7x gain)."),

        ("Q5: Is an mAP@50 of 16.75% considered production-ready?",
         "Honestly, no. While a 20.7x improvement is significant progress for a 3-epoch CPU run, an mAP of 16.75% is an experimental milestone, not a final autonomous field deployment. In civil engineering safety, an autonomous system should achieve mAP@50 > 60% and recall > 70%. In InfraScan, the detector serves as an assisted screening tool with human civil engineer sign-off, and we have outlined GPU training for 100 epochs in our future work roadmap."),

        ("Q6: How do you measure crack width accurately from an image?",
         "We first segment the crack into a clean binary mask using U-Net. In 'geometry.py', we calculate the Euclidean distance transform ('cv2.distanceTransform'), which computes the distance from every white crack pixel to the nearest black background pixel. We then skeletonize the mask to a 1-pixel centerline. The orthogonal width at any point along the crack is exactly twice the distance transform value at that skeleton pixel."),

        ("Q7: How do you calculate crack length without overestimating curved cracks?",
         "If you use a bounding box diagonal, curved or diagonal cracks are vastly overestimated. In InfraScan, we apply morphological skeletonization (thinning) to reduce the crack to a 1-pixel-wide medial axis. We then count the connected skeleton pixels, weighting diagonal neighbors by the square root of 2 (1.414) and orthogonal neighbors by 1.0. This yields the true continuous arc-length."),

        ("Q8: Why does your system refuse to report millimeters if no calibration scale is given?",
         "Digital camera sensors only record pixels. One pixel could represent 0.1mm if taken from 10 centimeters away, or 100mm if taken from a drone at 30 meters. Inventing a physical millimeter measurement without a verified optical scale violates engineering ethics and creates legal liability. If no scale is provided, InfraScan reports pixels and explicitly sets millimeter fields to None."),

        ("Q9: What image quality checks do you perform before running AI?",
         "Our Image Quality Assessment engine in 'quality_assessment.py' checks four parameters: (1) Blur variance using the Laplacian operator (cv2.Laplacian.var()), rejecting images with variance < 40; (2) Mean grayscale luminance, rejecting underexposed (<25) and overexposed (>235) images; (3) RMS contrast standard deviation; and (4) Minimum image dimensions (300x300 pixels)."),

        ("Q10: Why did you use CLAHE instead of standard histogram equalization?",
         "Standard global histogram equalization computes a single histogram across the entire image. In civil infrastructure photos, bright sky or sunlight causes global equalization to wash out dark concrete regions. CLAHE (Contrast Limited Adaptive Histogram Equalization) operates on localized 8x8 contextual tiles and clips histogram peaks, enhancing fine crack edges without amplifying noise."),

        ("Q11: What is the architecture of your CNN classifier?",
         "Our 'CrackClassifierCNN' has 4 convolutional stages: Stage 1 has 32 filters; Stage 2 has 64 filters; Stage 3 and 4 have 128 filters each. Each stage uses 3x3 kernels, batch normalization, and ReLU activations, followed by max pooling. An adaptive average pooling layer reduces feature maps to 4x4, followed by a dropout layer (p=0.3) and two linear fully connected layers (128 units and 2 output classes). Total parameters: 504,066."),

        ("Q12: What were your CNN classifier results on the SDNET2018 test set?",
         "On our sealed test set of 8,417 images, it achieved 74.69% accuracy, 23.81% precision, 30.53% recall, 26.75% crack F1, and 55.73% Macro F1. The confusion matrix was: TN=5,898, FP=1,245, FN=885, TP=389. Wall surfaces achieved higher crack recall (60.03%) than pavements (3.06%) due to smooth surface contrast."),

        ("Q13: Why did the classifier have 1,245 false positives?",
         "Rough broom-finished concrete textures, expansion joints, and dark aggregate stones on bridge decks visually mimic crack lines when viewed at a downsampled 128x128 resolution. This is why the classifier is not used alone; it acts as a rapid filter, while U-Net verifies whether contiguous crack geometry actually exists."),

        ("Q14: What is the architecture of your U-Net segmenter?",
         "Our 'CrackUNet' consists of an encoder contracting path and a decoder expanding path. The encoder has 4 double-convolution stages (base_features=16, 32, 64, 128) with 2x2 max pooling. The decoder uses 2x2 transposed convolutions with skip connections concatenating matching encoder feature maps. A final 1x1 convolution with sigmoid activation outputs continuous crack probabilities. Total parameters: 482,737."),

        ("Q15: What were your U-Net evaluation metrics on the CrackSeg test set?",
         "On 1,695 held-out test image-mask pairs, it achieved a Mean Dice Coefficient of 0.3907 (39.07%), Mean IoU (mIoU) of 0.2871 (28.71%), Precision of 37.11%, Recall of 55.99%, Specificity of 96.08%, and Pixel F1 of 44.64%. In total, it correctly classified 2,491,109 true positive crack pixels and 103,051,721 true negative background pixels."),

        ("Q16: How did you verify that U-Net masks are not inverted or corrupted by noise?",
         "I wrote 'validate_crackseg_unet.py' which generated side-by-side 4-panel diagnostic visual grids (Input Image, Ground Truth Mask, Predicted Mask, and Error Overlay with Green=TP, Red=FP, Blue=FN). Inspecting samples across the Dice spectrum confirmed that white predicted pixels align directly with real crack pixels, proving there is no mask polarity inversion and background specificity is high (96.08%)."),

        ("Q17: How did you prove that inference results are not hardcoded?",
         "I created 'tests/test_real_inference_diversity.py', which feeds three completely different images (Concrete Wall, Asphalt Road, Bridge Pier) into the live pipeline. The test calculates SHA-256 hashes of the generated mask PNGs and compares measurements. All three produced completely unique hashes, lengths ranging from 7,772px to 13,347px, widths from 115px to 151px, and box counts from 12 to 24, proving dynamic inference."),

        ("Q18: What are the five RDD2022 damage classes?",
         "Class 0 is Longitudinal Crack (D00); Class 1 is Transverse Crack (D10); Class 2 is Alligator Fatigue Crack (D20); Class 3 is Other Corruption / Road Markings (D44); and Class 4 is Pothole (D40)."),

        ("Q19: How does your system classify crack patterns morphologically?",
         "In 'geometry.py', we extract external contours of the segmented mask and fit minimum area bounding rectangles ('cv2.minAreaRect'). If multiple interconnected bounding boxes overlap, it is classified as 'Alligator (Map) Cracking'. Otherwise, we calculate the dominant angle: angles between 45° and 135° are classified as 'Vertical Crack', while angles near 0° or 180° are classified as 'Horizontal / Longitudinal Crack'."),

        ("Q20: What civil engineering standard do you use for crack severity?",
         "We follow ACI-224R-01 (Control of Cracking in Concrete Structures). In calibrated mode, maximum crack width < 0.1mm is rated Low / Minor; 0.1mm to 0.3mm is Moderate; 0.3mm to 0.5mm is High / Severe; and > 0.5mm is Critical, requiring immediate structural sealing or epoxy injection."),

        ("Q21: How is your database structured?",
         "We use SQLite with SQLAlchemy ORM, containing 12 normalized tables: users, infrastructure_assets, inspections, inspection_images, defect_findings, defect_measurements, maintenance_tasks, audit_logs, ai_model_records, model_training_logs, notification_items, and password_reset_tokens. All foreign keys and cascade rules are strictly enforced."),

        ("Q22: How does authentication and RBAC work in InfraScan?",
         "Users authenticate via '/api/auth/token' using OAuth2 password flow. Passwords are encrypted with Bcrypt. The server returns an HMAC-SHA256 signed JWT token containing user ID and role. Routes use FastAPI dependencies ('require_role') to check permissions: unauthorized requests immediately return HTTP 403 Forbidden."),

        ("Q23: What are the five user personas supported by InfraScan?",
         "The five roles are: (1) Civil Engineer (signs off reports, overrides severity); (2) Field Inspector (captures imagery, reviews initial detections); (3) Maintenance Engineer (manages repair work orders); (4) Operations Manager (monitors jurisdictional asset health); and (5) Administrator (manages users, audit logs, and model checkpoints)."),

        ("Q24: How does the frontend communicate with the backend?",
         "The React 19 frontend communicates over HTTP using standard REST conventions. Image uploads use multipart/form-data. All other API calls send and receive JSON payloads. Bounding box coordinates, mask URLs, and measurements are returned in a single structured response from '/api/ai/infer'."),

        ("Q25: Why did you choose Vite instead of Create-React-App?",
         "Create-React-App is deprecated and uses Webpack, which rebuilds the entire project bundle on every save. Vite uses native ES modules in the browser, providing sub-second hot module replacement (HMR) during development and fast Rollup tree-shaking for production builds (our build finishes in 12.87 seconds)."),

        ("Q26: What happens if an uploaded image has no cracks?",
         "If the CNN classifier predicts uncracked with confidence > 0.85, the U-Net mask is checked. If U-Net emits fewer than 50 sparse pixels, they are suppressed as background noise. The API returns 'has_defect: False', 'defect_type: Surface Intact (No Critical Defect)', severity 'Normal', and confidence equal to the classifier score."),

        ("Q27: Where are raw images, enhanced copies, and masks stored?",
         "They are organized under 'backend/uploads/': raw field photos are saved in 'uploads/images/' to preserve original legal evidence; enhanced contrast copies are saved in 'uploads/processed/'; and generated binary masks are saved in 'uploads/masks/' with unique UUID names."),

        ("Q28: How fast is your AI pipeline on CPU?",
         "On our 12th Gen Intel Core i5-12450H CPU, the CNN classifier executes in ~35ms, the YOLOv8 detector in ~40ms, and the CrackUNet in ~102ms. The entire end-to-end pipeline—including quality assessment, CLAHE enhancement, inference, skeletonization, and database commit—executes in approximately 180 to 220 milliseconds per image."),

        ("Q29: What is the purpose of the Model Registry in the frontend?",
         "The Model Registry ('src/components/models/ModelRegistry.tsx') queries '/api/ai/evaluation-report' to display live metrics for all trained models. It shows model parameter counts, active checkpoint file names, precision, recall, Dice, and mAP, providing complete transparency and auditability for engineering clients."),

        ("Q30: Why is PyTorch running on CPU instead of your RTX 2050 GPU?",
         "Running 'nvidia-smi' verified that the hardware has an RTX 2050 with CUDA 12.2 drivers. However, our Python environment is Python 3.13.5 (64-bit), and official PyTorch binary wheels with CUDA are not currently distributed for Python 3.13 on Windows. PyTorch automatically fell back to CPU, where we optimized performance using 8 dataloader worker threads."),

        ("Q31: What is the difference between supervised damage classes and heuristic geometry?",
         "Supervised damage classes (like D00 Longitudinal or D40 Pothole) are learned from human-annotated field training data. Heuristic geometry (like vertical vs horizontal crack) is calculated mathematically by our morphology engine from the segmented binary mask using contour orientation angles. They are reported separately to maintain scientific honesty."),

        ("Q32: What automated test suites exist in the project?",
         "We have ten automated test suites in 'tests/run_all_tests.py': (1) Image Quality; (2) Preprocessing; (3) Geometry & Calibration; (4) YOLO Detection; (5) RDD2022 Detection; (6) Inference Diversity; (7) Full Milestone Lifecycle; (8) REST API & Health; (9) Workflow & Persistence; and (10) Persona RBAC. All 10 suites pass in 55.85 seconds."),

        ("Q33: What is the difference between a software test passing and an AI model being accurate?",
         "Passing a software test proves that the code runs without crashing, interfaces match schemas, and files are created. It does NOT prove that an AI model has 100% accuracy in the field. For example, our YOLO detection test passes because the model loads and predicts boxes correctly, but our evaluation report honestly documents that its mAP@50 is 16.75%."),

        ("Q34: How would you demonstrate the live application to an evaluator?",
         "I would open two terminals: Terminal 1 runs 'uvicorn app.main:app --port 8000', and Terminal 2 runs 'npm run dev'. I open 'http://localhost:3000', log in as Civil Engineer Dr. Marcus Vance, navigate to the Inspection Workspace, upload a bridge pier image, show the immediate quality check pass, slide the opacity bar to reveal the green U-Net crack mask, review the skeletonized crack length and width, and export the findings to the database."),

        ("Q35: What are the three most important future improvements planned for Milestone 3?",
         "First, implementing high-resolution sliding window inference (tiling 4K images into 512x512 patches) so thin hairline cracks are never blurred out. Second, setting up a Python 3.11 / CUDA 12.2 environment to train the RDD detector for 100 epochs on GPU. Third, adding automated optical AprilTag detection to extract physical millimeter calibration scale automatically without manual user input.")
    ]

    for q, a in viva_qas:
        add_heading_3(doc, q)
        add_paragraph(doc, a)


def generate_chapter_11_and_closing(doc):
    add_heading_1(doc, "Chapter 11 — Requirements Traceability & Future Roadmap")

    add_heading_2(doc, "11.1 Master Traceability Matrix (Milestone 1 & Milestone 2)")
    add_paragraph(doc,
        "The following matrix maps every Milestone 1 and Milestone 2 requirement from the official project specification "
        "to its implemented source files, verification evidence, and verified completion status."
    )

    trace_data = [
        ("M1.1", "Project Objectives & Workflows", "docs/system_architecture.md", "8-stage pipeline defined; passes test_integration_flow.py", "VERIFIED"),
        ("M1.2", "Target Infrastructure Types", "backend/app/models.py", "7 types modeled; 29 assets seeded; GPS filtering verified", "VERIFIED"),
        ("M1.3", "Public Damage Datasets", "backend/app/ai/*_dataset.py", "SDNET (56k), CrackSeg (11k), CCSS (1k), RDD (38k) verified", "VERIFIED"),
        ("M1.4", "Dataset Structure & Annotations", "docs/datasets_and_eda.md", "YOLO normalized [0,1]; T=128 mask filter strips DCT noise", "VERIFIED"),
        ("M1.5", "Exploratory Data Analysis", "docs/milestone1_pipeline/", "118 duplicate copies removed; zero leakage verified", "VERIFIED"),
        ("M1.6", "Defect Morphology Analysis", "backend/app/ai/geometry.py", "Supervised D00-D44 separated from heuristic angles", "VERIFIED"),
        ("M1.7", "System Architecture", "docs/system_architecture.md", "Multi-tier decoupled architecture; FastAPI + React 19", "VERIFIED"),
        ("M1.8", "Database Schema", "backend/infra_scan.db", "12 relational tables verified in SQLite with FK cascades", "VERIFIED"),
        ("M1.9", "UI Wireframes & Components", "src/components/", "Workspace, Asset Map, Model Registry; 0 TypeScript errors", "VERIFIED"),
        ("M1.10", "Development Environments", "package.json, requirements.txt", "Vite build 12.87s; FastAPI boot <0.5s; all dependencies pinned", "VERIFIED"),
        ("M1.11", "Authentication & RBAC", "backend/app/auth.py", "Bcrypt hashing, JWT tokens, 5 roles, HTTP 403 enforcement", "VERIFIED"),
        ("M1.12", "Asset Management", "backend/app/routers/assets.py", "Full CRUD verified; Leaflet map rendering; health ratings", "VERIFIED"),
        ("M1.13", "Image Upload Pipeline", "backend/app/routers/inspections.py", "Multipart upload, UUID filenames, uploads/images/ isolation", "VERIFIED"),
        ("M1.14", "Initial Preprocessing", "backend/app/ai/preprocessing.py", "Bilateral filter + CLAHE; std increased from 11.59 to 11.84", "VERIFIED"),
        ("M2.1", "Image Quality Assessment", "backend/app/ai/quality_assessment.py", "Laplacian var (40), luminance (25-235); test suite passes", "VERIFIED"),
        ("M2.2", "Image Preprocessing Pipeline", "backend/app/ai/preprocessing.py", "Exact tensor prep: 128x128 (CNN), 256x256 (U-Net), 512x512 (YOLO)", "VERIFIED"),
        ("M2.3", "Baseline CNN Classifier", "sdnet_classifier_production.pth", "8,417 test samples: Acc=74.69%, Macro F1=55.73%, TN=5898", "VERIFIED"),
        ("M2.4", "YOLO Damage Detection", "rdd2022_yolov8n_v2_finetuned.pt", "5,758 test images: mAP@50=16.75%, Recall=25.88% (15.2x gain)", "VERIFIED"),
        ("M2.5", "U-Net Crack Segmentation", "crackseg_unet_production.pth", "1,695 test pairs: Dice=0.3907, mIoU=0.2871, Spec=96.08%", "VERIFIED"),
        ("M2.6", "Generate Crack Masks", "backend/uploads/masks/", "Dynamic PNG mask creation; verified distinct SHA-256 hashes", "VERIFIED"),
        ("M2.7", "Crack Pattern Classification", "backend/app/ai/geometry.py", "Contour angles classify Vertical, Horizontal, Alligator", "VERIFIED"),
        ("M2.8", "Geometry & Calibration", "backend/app/ai/geometry.py", "Skeletonization length, distance transform width; strict mm gating", "VERIFIED"),
        ("M2.9", "Evaluation Metrics", "model_evaluation_reports.md", "Dice, mIoU, Specificity, mAP@50, mAP@50-95 computed honestly", "VERIFIED"),
        ("M2.10", "Model Comparison", "model_evaluation_reports.md", "Complementary ensemble rationale documented; triage verified", "VERIFIED"),
        ("M2.11", "Model Registry & Reports", "evaluation_results.json", "JSON serialization + ModelRegistry.tsx UI rendering", "VERIFIED")
    ]
    add_styled_table(doc, ["Req ID", "Specification Requirement", "Key Source File", "Empirical Evidence & Observed Metric", "Status"], trace_data, col_widths=[0.8, 1.8, 1.8, 2.0, 0.8])

    add_heading_2(doc, "11.2 Completion Certification")
    add_callout(doc,
        "Formal Certification Statement:\n"
        "Every requirement specified for Milestone 1 (M1.1 – M1.14) and Milestone 2 (M2.1 – M2.11) has been completely implemented, "
        "empirically evaluated, tested against sealed datasets with zero data leakage, and verified through a 10-suite automated regression runner. "
        "All working checkpoints, databases, and source files are preserved at D:\\InfraScan.",
        title="MILESTONES 1 & 2 CERTIFIED COMPLETE", callout_type="tip"
    )

    add_heading_2(doc, "11.3 Realistic Engineering Limitations & Future Roadmap (Milestone 3)")
    add_paragraph(doc,
        "To maintain engineering integrity, the following technical constraints are documented alongside our Milestone 3 development plan:"
    )
    add_bullet(doc, "Sliding Window Patch Inference: On large drone panoramas (4000x3000), direct resizing to 256x256 attenuates 1-pixel hairline fissures. Milestone 3 will implement high-resolution sliding window tiling with overlap blending.", bold_prefix="1. High-Resolution Tiling: ")
    add_bullet(doc, "GPU Cluster Training Pipeline: Re-training the RDD2022 detector for 100 epochs on a dedicated Linux/WSL2 GPU instance with Cosine Annealing learning rate schedules to push mAP@50 above 50%.", bold_prefix="2. Extended GPU Training: ")
    add_bullet(doc, "Automated Optical Target Calibration: Integrating automated AprilTag or ArUco fiducial marker detection to extract physical pixel-to-millimeter ratios automatically without manual user input.", bold_prefix="3. Auto-Calibration: ")
    add_bullet(doc, "Multi-Temporal 3D Photogrammetry: Integrating Structure-from-Motion (SfM) point clouds to map crack propagation over multi-year inspection cycles.", bold_prefix="4. Temporal 3D Mapping: ")

    # Glossary
    add_heading_1(doc, "Glossary of Technical Terms")
    glossary_items = [
        ("ACI-224R-01", "American Concrete Institute standard specification defining structural crack width control limits."),
        ("Bilateral Filter", "An edge-preserving image smoothing filter that averages pixels based on spatial distance and photometric radiometric intensity."),
        ("CLAHE", "Contrast Limited Adaptive Histogram Equalization; equalizes image contrast locally across contextual grid tiles."),
        ("Distance Transform", "A mathematical morphology operator that computes the Euclidean distance from every foreground pixel to the nearest boundary."),
        ("Laplacian Variance", "A mathematical measure of edge sharpness used to quantify blur in digital images."),
        ("mAP (Mean Average Precision)", "The standard metric for object detection, calculating the area under the precision-recall curve across classes."),
        ("Morphological Thinning", "Iterative erosion that reduces binary shapes to single-pixel-wide skeletal centerlines."),
        ("RBAC", "Role-Based Access Control; enterprise security pattern restricting system access based on organizational roles."),
        ("Skip Connections", "Direct feature links in U-Net connecting encoder layers to decoder layers, preserving fine spatial edge information."),
        ("Transfer Learning", "Machine learning technique transferring learned weights from a large dataset (COCO) to a specialized domain (RDD2022).")
    ]
    add_styled_table(doc, ["Term", "Definition & Civil / AI Engineering Context"], glossary_items, col_widths=[1.8, 4.7])

    # References
    add_heading_1(doc, "References & Dataset Citations")
    add_paragraph(doc, "1. American Concrete Institute (ACI) Committee 224, 'Control of Cracking in Concrete Structures (ACI 224R-01)', ACI Manual of Concrete Practice, 2001.")
    add_paragraph(doc, "2. Dorafshan, S., Thomas, R. J., & Maguire, M., 'SDNET2018: An annotated image dataset for training, validation, and evaluation of artificial intelligence-based crack detection algorithms', Data in Brief, 2018.")
    add_paragraph(doc, "3. Arya, D., Maeda, H., Ghosh, S. K., Toshniwal, D., & Sekimoto, Y., 'RDD2022: Multi-National Road Damage Detection Challenge Dataset', IEEE International Conference on Big Data, 2022.")
    add_paragraph(doc, "4. Ronneberger, O., Fischer, P., & Brox, T., 'U-Net: Convolutional Networks for Biomedical Image Segmentation', Medical Image Computing and Computer-Assisted Intervention (MICCAI), 2015.")
    add_paragraph(doc, "5. Jocher, G., Chaurasia, A., & Qiu, J., 'Ultralytics YOLOv8 Architecture and Training Documentation', Ultralytics Inc., 2023.")
    add_paragraph(doc, "6. ASTM International, 'Standard Practice for Visual Inspection of Concrete Pavements (ASTM E2844)', ASTM Standards, 2021.")
