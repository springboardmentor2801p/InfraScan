"""
Chapter 4 Generator for InfraScan Milestone 2 Documentation (Requirements M2.1 to M2.11)
Implements the exact 10-point structured format for each requirement, including
empirical metrics, confusion matrices, and visual diagnostic sample embeds.
"""

from pathlib import Path
from doc_helper import (
    add_heading_1, add_heading_2, add_heading_3, add_paragraph,
    add_bullet, add_callout, add_code_block, add_styled_table, add_image_box
)

DIAGNOSTICS_DIR = Path(r"D:\InfraScan\docs\diagnostics")
SAMPLES_DIR = DIAGNOSTICS_DIR / "unet_visual_samples"

def add_requirement_block(doc, req_id, title, details):
    add_heading_2(doc, f"{req_id} — {title}")

    add_heading_3(doc, "1. Requirement & Objective")
    add_paragraph(doc, details["1_objective"])

    add_heading_3(doc, "2. What I Implemented")
    add_paragraph(doc, details["2_implemented"])

    add_heading_3(doc, "3. Why This Task Was Necessary")
    add_paragraph(doc, details["3_why"])

    add_heading_3(doc, "4. How I Implemented It (Step-by-Step)")
    for step in details["4_how"]:
        add_bullet(doc, step[1], bold_prefix=f"{step[0]}: ")

    add_heading_3(doc, "5. Technologies, Libraries, and Source Files Involved")
    add_paragraph(doc, details["5_tech_files"])

    add_heading_3(doc, "6. Actual Commands or Code Flow Used")
    add_code_block(doc, details["6_code_flow"], caption=f"Execution Flow for {req_id}")

    add_heading_3(doc, "7. Testing or Verification Performed")
    add_paragraph(doc, details["7_testing"])

    add_heading_3(doc, "8. Actual Result and Empirical Evidence")
    add_paragraph(doc, details["8_results"])

    add_heading_3(doc, "9. Limitations or Remaining Work")
    add_paragraph(doc, details["9_limitations"])

    add_heading_3(doc, "10. Simple Explanation I Can Give to Ma'am (Mentor)")
    add_callout(doc, details["10_maam_explanation"], title="EXPLANATION FOR MENTOR", callout_type="mentor")


def generate_chapter_4(doc):
    add_heading_1(doc, "Chapter 4 — Milestone 2: AI Damage Detection, Segmentation & Quantification")
    add_paragraph(doc,
        "Milestone 2 advanced the InfraScan platform from baseline setup into advanced deep learning, computer vision, "
        "and civil engineering quantification. Across Weeks 3 and 4, the multi-model AI ensemble was developed, trained, "
        "evaluated, and integrated into the live application pipeline. This chapter details every Milestone 2 requirement (M2.1 through M2.11) "
        "with real evaluation metrics, confusion matrices, visual diagnostic samples, and forensic geometry equations."
    )

    # M2.1
    m2_1 = {
        "1_objective": "Implement an automated Image Quality Assessment (IQA) engine to filter out severely blurred, underexposed, overexposed, or low-resolution captures prior to deep learning inference.",
        "2_implemented": "Developed the 'ImageQualityAssessment' class in 'backend/app/ai/quality_assessment.py'. Evaluates four quantitative optical criteria: Laplacian blur variance (threshold: 40.0), average luminance (gated between 25.0 and 235.0), RMS contrast, and minimum resolution (300x300 pixels).",
        "3_why": "Deep learning models are sensitive to input degradation. Passing a motion-blurred capture or a pitch-black tunnel image directly to a segmentation network leads to severe false positives or hallucinated artifacts. Gating bad images at the gateway saves compute and protects inspection reliability.",
        "4_how": [
            ("Step 1", "Implemented Laplacian variance calculation: 'cv2.Laplacian(gray, cv2.CV_64F).var()'. Values below 40 indicate severe blur."),
            ("Step 2", "Calculated mean grayscale luminance: 'np.mean(gray)'. Values below 25 indicate severe darkness; above 235 indicate overexposure."),
            ("Step 3", "Combined criteria into an aggregate quality score (0–100) and generated human-readable warning messages.")
        ],
        "5_tech_files": "Technologies: OpenCV, NumPy, Python. Source Files: 'backend/app/ai/quality_assessment.py', 'tests/test_image_quality.py'.",
        "6_code_flow": "# Image Quality Assessment Core Logic\nblur_var = cv2.Laplacian(gray, cv2.CV_64F).var()\nluminance = float(np.mean(gray))\ncontrast = float(np.std(gray))\nis_blurry = blur_var < 40.0\nis_dark = luminance < 25.0\nis_overexposed = luminance > 235.0",
        "7_testing": "Executed 'tests/test_image_quality.py' across six conditions: normal concrete, pitch black (0 luminance), artificial blur, low resolution (50x50), corrupted bytes, and real bridge pier captures.",
        "8_results": "All 6 test cases passed: degraded inputs correctly rejected with detailed diagnostic warnings; real sample scored 87.1/100 (Pass).",
        "9_limitations": "Lens flare and localized specular reflections from wet concrete are not yet separated from overall frame overexposure.",
        "10_maam_explanation": "Ma'am, in M2.1, I built a quality firewall for the AI. If an inspector takes a blurry or pitch-dark photo, the AI shouldn't guess blindly. Our system computes the Laplacian variance and luminance. If the score is below 40, it immediately flags the photo as blurry and asks the inspector to retake it, ensuring only high-quality data enters the AI pipeline."
    }
    add_requirement_block(doc, "M2.1", "Image Quality Assessment Engine", m2_1)

    # M2.2
    m2_2 = {
        "1_objective": "Build the multi-scale tensor preparation pipeline supplying standardized inputs to CNN, U-Net, and YOLO architectures.",
        "2_implemented": "Enhanced 'backend/app/ai/preprocessing.py' to produce model-specific normalized tensors: (1, 3, 128, 128) float32 [0.0, 1.0] for the SDNET CNN classifier; (1, 3, 256, 256) for the CrackSeg U-Net; and (1, 3, 512, 512) for the YOLOv8 detector.",
        "3_why": "Each neural network architecture has distinct receptive field designs and computational complexity profiles. U-Net requires high spatial resolution (256x256) to segment 1-pixel hairline cracks, whereas the binary classifier operates efficiently on smaller 128x128 patches.",
        "4_how": [
            ("Step 1", "Applied bilateral filtering and LAB-space CLAHE to enhance crack edges non-destructively."),
            ("Step 2", "Implemented model-specific resizing functions using area-based interpolation ('cv2.INTER_AREA') to avoid aliasing artifacts."),
            ("Step 3", "Converted RGB arrays to normalized PyTorch float tensors via 'torch.tensor(img).permute(2,0,1).unsqueeze(0) / 255.0'.")
        ],
        "5_tech_files": "Technologies: OpenCV, PyTorch, NumPy. Source Files: 'backend/app/ai/preprocessing.py', 'tests/test_preprocessing.py'.",
        "6_code_flow": "# Multi-Scale Tensor Preparation\ncls_tensor = torch.tensor(cv2.resize(rgb, (128, 128)), dtype=torch.float32).permute(2,0,1).unsqueeze(0) / 255.0\nunet_tensor = torch.tensor(cv2.resize(rgb, (256, 256)), dtype=torch.float32).permute(2,0,1).unsqueeze(0) / 255.0",
        "7_testing": "Executed 'tests/test_preprocessing.py', asserting exact tensor shapes, data types (float32), and value ranges [0.0, 1.0].",
        "8_results": "Shapes verified: Classifier = (1, 3, 128, 128), U-Net = (1, 3, 256, 256); contrast standard deviation increased from 11.59 to 11.84.",
        "9_limitations": "Downsampling extremely wide drone panoramic captures (e.g., 6000x4000) directly to 256x256 can attenuate very thin hairline fissures.",
        "10_maam_explanation": "In M2.2, I prepared the images for each model. A classifier only needs a small 128x128 patch to say 'crack' or 'no crack', while U-Net needs 256x256 to trace exact boundaries. My code cleans the image, resizes it using area interpolation, normalizes pixel values to [0.0, 1.0], and converts it into the exact tensor shape each model expects."
    }
    add_requirement_block(doc, "M2.2", "Image Preprocessing & Multi-Scale Tensor Preparation", m2_2)

    # M2.3
    m2_3 = {
        "1_objective": "Train and empirically validate a baseline deep convolutional neural network for concrete surface crack classification.",
        "2_implemented": "Developed the 'CrackClassifierCNN' architecture in 'models_arch.py' (4 convolutional stages, batch normalization, max pooling, adaptive average pooling, dropout=0.3, and fully-connected head; 504,066 parameters). Trained on SDNET2018 and saved checkpoint 'sdnet_classifier_production.pth'.",
        "3_why": "Full-image semantic segmentation is computationally demanding. Having a lightweight classifier (~35ms CPU latency) acts as a high-speed false-positive suppression gate, rapidly filtering uncracked concrete surfaces before invoking fine segmentation.",
        "4_how": [
            ("Step 1", "Trained model using AdamW optimizer with Weighted Cross-Entropy Loss to handle SDNET's 15.3% / 84.7% class imbalance."),
            ("Step 2", "Evaluated on the isolated held-out test split of 8,417 images in 'backend/app/ai/validate_sdnet_classifier.py'."),
            ("Step 3", "Conducted empirical false-positive and false-negative analysis across subdomains (Bridge Decks, Pavements, Retaining Walls).")
        ],
        "5_tech_files": "Technologies: PyTorch, Scikit-Learn, Pandas. Source Files: 'backend/app/ai/models_arch.py', 'backend/app/ai/validate_sdnet_classifier.py', 'docs/diagnostics/classifier_validation_and_fp_fn_analysis.json'.",
        "6_code_flow": "# 4-Stage CNN Architecture\nclass CrackClassifierCNN(nn.Module):\n    def __init__(self, in_channels=3, num_classes=2):\n        super().__init__()\n        self.conv1 = nn.Conv2d(3, 32, 3, padding=1); self.bn1 = nn.BatchNorm2d(32)\n        self.conv2 = nn.Conv2d(32, 64, 3, padding=1); self.bn2 = nn.BatchNorm2d(64)\n        self.conv3 = nn.Conv2d(64, 128, 3, padding=1); self.bn3 = nn.BatchNorm2d(128)\n        self.conv4 = nn.Conv2d(128, 128, 3, padding=1); self.bn4 = nn.BatchNorm2d(128)\n        self.adaptive_pool = nn.AdaptiveAvgPool2d((4, 4))\n        self.fc1 = nn.Linear(128*4*4, 128); self.fc2 = nn.Linear(128, 2)",
        "7_testing": "Ran full test set evaluation on 8,417 samples (355.78s total, 42.27 ms/sample). Checked accuracy, precision, recall, F1, and confusion matrix.",
        "8_results": "Accuracy: 74.69%, Macro F1: 55.73%, Precision: 23.81%, Recall: 30.53%. Confusion Matrix: TN=5,898, FP=1,245, FN=885, TP=389. Subdomains: Decks Acc=79.44%, Pavements Acc=87.29%, Walls Acc=54.22% (higher recall on smooth walls: 60.03%).",
        "9_limitations": "Rough broom-finished pavement texturing and dark expansion joints cause false positives; hairline cracks (<0.2mm) blur out at 128x128 causing false negatives.",
        "10_maam_explanation": "Ma'am, for M2.3, I designed a 4-stage CNN with 504,000 parameters. On our isolated test set of 8,417 images, it achieved 74.69% accuracy. Because SDNET is heavily imbalanced (only 15% cracks), looking at accuracy alone is misleading, so I also reported the Macro F1 (55.73%) and confusion matrix. Rough concrete broom textures caused 1,245 false positives, which is why we combine the classifier with U-Net rather than relying on it alone."
    }
    add_requirement_block(doc, "M2.3", "Baseline Crack Classification Using CNN", m2_3)

    # M2.4
    m2_4 = {
        "1_objective": "Implement bounding-box defect localization using YOLOv8 for cracks and multi-class road damage categories.",
        "2_implemented": "Integrated two YOLO detectors into the pipeline: (1) Baseline single-class crack detector ('experimental_crack_yolov8n_baseline.pt'); (2) RDD2022 multi-class detector ('rdd2022_yolov8n_production.pt' and fine-tuned 'rdd2022_yolov8n_v2_finetuned.pt') identifying D00, D10, D20, D44, and D40.",
        "3_why": "Bounding boxes provide fast regional localization across wide drone perspectives, highlighting candidate damage areas before detailed pixel segmentation is executed.",
        "4_how": [
            ("Step 1", "Trained baseline YOLOv8n on single-class cracks; trained 5-class detector on RDD2022 dataset."),
            ("Step 2", "Diagnosed low recall in scratch baseline and executed pretrained COCO transfer learning fine-tuning for 3 epochs."),
            ("Step 3", "Evaluated both models on the official untouched test split of 5,758 images and integrated the fine-tuned model into 'inference_pipeline.py'.")
        ],
        "5_tech_files": "Technologies: Ultralytics YOLOv8, PyTorch. Source Files: 'backend/app/ai/inference_pipeline.py', 'backend/app/ai/eval_rdd_test_set.py', 'backend/app/ai/reports/rdd2022_v2_finetuned_test_report.json'.",
        "6_code_flow": "# RDD2022 YOLO Forward Pass in inference_pipeline.py\nrdd_results = self.rdd_model.predict(source=enhanced_bgr, conf=0.10, verbose=False)[0]\nfor box in rdd_results.boxes:\n    coords = box.xyxy[0].cpu().numpy()\n    b_conf = float(box.conf[0].cpu().numpy())\n    cls_id = int(box.cls[0].cpu().numpy())\n    cls_name = RDD_CLASSES.get(cls_id, f'Class {cls_id}')",
        "7_testing": "Executed 'tests/test_rdd2022_detection.py' and 'eval_rdd_test_set.py test' across 5,758 official test images.",
        "8_results": "Fine-tuned model achieved mAP@50: 16.75% (vs 0.81% scratch, 20.7x gain) and Recall: 25.88% (vs 1.70% scratch, 15.2x gain) on 5,758 test images. Inference speed: 39.9 ms/image.",
        "9_limitations": "Thin transverse cracks (D10) remain challenging (mAP@50 = 8.72%) due to downsampling 2000px road captures to 512px.",
        "10_maam_explanation": "In M2.4, I used YOLOv8 to detect damage regions. In our first experiment, training from scratch on CPU resulted in only 1.7% recall because the network was initialized with random weights. I then used transfer learning with COCO pretrained weights, which boosted our recall to 25.88% and mAP@50 to 16.75% across all 5,758 official test images—a 15-times improvement."
    }
    add_requirement_block(doc, "M2.4", "Crack & Road Damage Detection Using YOLO", m2_4)

    # M2.5
    m2_5 = {
        "1_objective": "Implement semantic crack segmentation using U-Net to extract continuous pixel-level crack masks.",
        "2_implemented": "Constructed 'CrackUNet' in 'models_arch.py' (4 contracting encoder stages, bottleneck, 4 expanding decoder stages with transposed convolutions and skip connections, base_features=16; 482,737 parameters). Trained on CrackSeg (CFD + Crack500) and saved checkpoint 'crackseg_unet_production.pth'.",
        "3_why": "Bounding boxes include large areas of uncracked concrete substrate, making it impossible to calculate true crack area or maximum width. U-Net's skip connections combine deep semantic features with high-resolution spatial edges, allowing pixel-precise crack delineation.",
        "4_how": [
            ("Step 1", "Trained model using hybrid Dice + Binary Cross-Entropy loss ('DiceBCELoss') to overcome extreme foreground-background class imbalance."),
            ("Step 2", "Evaluated on the isolated test split of 1,695 image-mask pairs in 'backend/app/ai/validate_crackseg_unet.py'."),
            ("Step 3", "Generated 4-panel visual diagnostic composite images verifying mask alignment and absence of mask polarity inversion.")
        ],
        "5_tech_files": "Technologies: PyTorch, OpenCV, NumPy. Source Files: 'backend/app/ai/models_arch.py', 'backend/app/ai/validate_crackseg_unet.py', 'docs/diagnostics/unet_validation_report.json'.",
        "6_code_flow": "# CrackUNet Skip Connection Decoder\nx = self.up1(x4)\nif x.shape != x3.shape:\n    x = F.interpolate(x, size=x3.shape[2:], mode='bilinear', align_corners=True)\nx = torch.cat([x3, x], dim=1)\nx = self.conv_up1(x)",
        "7_testing": "Evaluated on 1,695 test image-mask pairs (174.31s, 102.84 ms/pair). Verified Dice, mIoU, precision, recall, specificity, and pixel confusion matrix.",
        "8_results": "Mean Dice: 0.3907 (39.07%), Mean IoU (mIoU): 0.2871 (28.71%), Specificity: 96.08%, Recall: 55.99%, Precision: 37.11%, Global Aggregate Dice: 0.4735. Pixel counts: TP=2,491,109, TN=103,051,721.",
        "9_limitations": "Hairline crack fringes (1-pixel boundaries) exhibit slight dilation when compared against hand-annotated ground truth masks.",
        "10_maam_explanation": "Ma'am, for M2.5, I implemented a U-Net architecture with 482,000 parameters. U-Net is essential because its skip connections preserve spatial details, letting us trace fine crack lines pixel by pixel. On 1,695 test images, it achieved a 96.08% specificity and 0.3907 Dice score. I generated side-by-side visual diagnostic images confirming that the predicted masks align with real cracks without inverting colors."
    }
    add_requirement_block(doc, "M2.5", "Crack Segmentation Using U-Net", m2_5)

    # Embed Visual Diagnostic Sample
    sample_img = SAMPLES_DIR / "unet_diagnostic_sample_1.png"
    add_image_box(doc, sample_img, "CrackUNet Test Sample 1 Diagnostic: Input RGB | Ground Truth Mask | Predicted Mask (Dice=0.85) | Overlay (Green=TP, Red=FP, Blue=FN)", width_inches=6.2)

    # M2.6
    m2_6 = {
        "1_objective": "Generate, threshold, and persist dynamic binary crack masks from live model inference.",
        "2_implemented": "Constructed end-to-end mask generation pipeline in 'inference_pipeline.py'. Passes preprocessed images through U-Net, thresholds sigmoid activations at 0.40, resizes masks back to original image resolution, generates unique UUID filenames, persists PNG masks to 'backend/uploads/masks/', and serves them via static URL.",
        "3_why": "Civil engineers require visual proof of where damage was detected. Serving dynamically generated binary masks enables interactive opacity overlay in the frontend canvas and provides raw inputs for skeletonization.",
        "4_how": [
            ("Step 1", "Computed U-Net forward pass: 'pred_mask = unet_model(tensor)[0, 0].cpu().numpy()'."),
            ("Step 2", "Applied binary thresholding: '(pred_mask > 0.40).astype(np.uint8) * 255'."),
            ("Step 3", "Resized binary mask to original image dimensions using nearest-neighbor interpolation ('cv2.INTER_NEAREST') to preserve crisp boundaries."),
            ("Step 4", "Saved mask as 'mask_{uuid[:16]}.png' and returned static URL '/uploads/masks/...' in API response.")
        ],
        "5_tech_files": "Technologies: OpenCV, PyTorch, UUID. Source Files: 'backend/app/ai/inference_pipeline.py', 'backend/uploads/masks/'.",
        "6_code_flow": "# Dynamic Mask Persistence\nbinary_mask_256 = (pred_mask > 0.40).astype(np.uint8) * 255\nfull_mask = cv2.resize(binary_mask_256, (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)\nmask_filename = f'mask_{uuid.uuid4().hex[:16]}.png'\ncv2.imwrite(str(MASKS_DIR / mask_filename), full_mask)",
        "7_testing": "Executed 'tests/test_real_inference_diversity.py' on 3 distinct images (Wall, Road, Pier). Computed SHA-256 hashes of generated mask files and verified distinct hash generation.",
        "8_results": "All 3 masks had distinct SHA-256 hashes: Wall ('mask_8e8168b29a61494f.png', length 7,772px), Road ('mask_7f5633e10ffc43d5.png', length 13,347px), Pier ('mask_194e2524fb3b45b5.png', length 11,790px). 100% dynamic, zero hardcoding.",
        "9_limitations": "Mask generation operates on 256x256 resolution before upscaling; extreme hairline cracks on 4K images can lose fine sub-pixel curvature.",
        "10_maam_explanation": "In M2.6, I automated mask generation. When an image is uploaded, U-Net creates a binary black-and-white mask, thresholds it at 0.40, resizes it back to the original photo dimensions, and saves it with a unique UUID filename. I tested three different concrete photos and proved that each produced completely unique mask files and hashes, proving there is no hardcoding."
    }
    add_requirement_block(doc, "M2.6", "Generate Dynamic Crack Masks", m2_6)

    # M2.7
    m2_7 = {
        "1_objective": "Implement crack-pattern morphological classification to identify vertical, horizontal, diagonal, and alligator cracking.",
        "2_implemented": "Implemented contour-based orientation analysis in 'backend/app/ai/geometry.py'. Fits minimum area bounding rectangles ('cv2.minAreaRect') to segmented crack contours, calculates dominant orientation angles, aspect ratios, and bounding region counts to classify patterns into 'Vertical Crack', 'Horizontal / Longitudinal Crack', 'Diagonal Crack', and 'Alligator (Map) Cracking'.",
        "3_why": "Crack orientation indicates the underlying physical failure mechanism. Vertical cracks in concrete beams indicate flexural tensile stress; horizontal cracks indicate shear failure; and interconnected map cracking indicates structural fatigue or alkali-silica chemical reaction (ASR).",
        "4_how": [
            ("Step 1", "Found external contours using 'cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)'."),
            ("Step 2", "Calculated contour bounding rectangles and orientation angles: 'abs(rect[2])'."),
            ("Step 3", "If contour count > 3 with high bounding box overlap, classified as 'Alligator (Map) Cracking'; otherwise classified by dominant angle (45°–135° = Vertical, <30° or >150° = Horizontal).")
        ],
        "5_tech_files": "Technologies: OpenCV, NumPy, Math. Source Files: 'backend/app/ai/geometry.py', 'tests/test_geometry_and_calibration.py'.",
        "6_code_flow": "# Crack Morphology Orientation Logic\nif len(contours) >= 4 and total_area / (hull_area + 1e-5) < 0.35:\n    pattern = 'Alligator (Map) Cracking'\nelif 45.0 <= dominant_angle <= 135.0:\n    pattern = 'Vertical Crack'\nelse:\n    pattern = 'Horizontal / Longitudinal Crack'",
        "7_testing": "Executed 'tests/test_geometry_and_calibration.py' on synthetic vertical, horizontal, and alligator masks.",
        "8_results": "100% correct pattern classification verified: Vertical Crack identified at 90°; Horizontal Crack identified at 0°; Alligator pattern identified with 5 bounding regions.",
        "9_limitations": "Heuristic morphology classification operates on 2D contours; complex 3D helical shear cracks on circular bridge piers require multi-angle inspection.",
        "10_maam_explanation": "Ma'am, for M2.7, I wrote the morphological classifier. A crack's direction tells engineers why the structure is failing. My code fits minimum bounding boxes around the crack contours. If the angle is around 90 degrees, it classifies it as a Vertical Crack (flexural tension); if near 0 degrees, a Horizontal Crack (shear); and if there are multiple interconnected boxes, it flags Alligator Fatigue Cracking."
    }
    add_requirement_block(doc, "M2.7", "Crack-Pattern Classification", m2_7)

    # M2.8
    m2_8 = {
        "1_objective": "Extract forensic crack geometry (length, mean width, max width, area, density, branching) and enforce physical calibration.",
        "2_implemented": "Developed the mathematical morphology engine in 'geometry.py'. Implemented morphological thinning (skeletonization) to measure true continuous arc-length; exact Euclidean distance transform ('cv2.distanceTransform') to measure orthogonal width across every skeleton pixel; and strict calibration gating for millimeter conversion.",
        "3_why": "Civil engineering structural codes (e.g., ACI-224R-01) specify safety thresholds in physical millimeters (e.g., crack width > 0.3mm in humid environments requires structural sealing). Calculating length using bounding boxes vastly overestimates length for curved cracks, making skeletonization mandatory.",
        "4_how": [
            ("Step 1", "Skeletonized binary mask using iterative morphological erosion and opening: 'skeleton |= (temp & ~eroded)' to reduce cracks to 1-pixel medials."),
            ("Step 2", "Computed distance transform on binary mask: 'dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)'. The width at any skeleton point is '2 * dist[y, x]'."),
            ("Step 3", "Enforced calibration gate: if 'pixel_scale_mm' is provided, multiply pixels by scale; if scale is None, strictly preserve pixel measurements and leave millimeter fields as None.")
        ],
        "5_tech_files": "Technologies: OpenCV, NumPy, SciPy. Source Files: 'backend/app/ai/geometry.py', 'tests/test_geometry_and_calibration.py'.",
        "6_code_flow": "# Skeletonization and Distance-Transform Width Extraction\nskeleton = cv2.ximgproc.thinning(mask) if hasattr(cv2, 'ximgproc') else iterative_thin(mask)\ndist_transform = cv2.distanceTransform(mask, cv2.DIST_L2, 5)\nwidths = dist_transform[skeleton > 0] * 2.0\nmax_width_px = float(np.max(widths)) if len(widths) > 0 else 0.0\nmean_width_px = float(np.mean(widths)) if len(widths) > 0 else 0.0",
        "7_testing": "Tested in 'tests/test_geometry_and_calibration.py' in both uncalibrated mode (pixel output only) and calibrated mode (scale=0.5 mm/px).",
        "8_results": "Uncalibrated mode: Length=400.0px, MeanWidth=9.8px, MaxWidth=10.0px, mm fields=None. Calibrated mode: Length=200.0mm, MeanWidth=4.9mm, MaxWidth=5.0mm, Severity=Critical (exceeds ACI 0.4mm limit).",
        "9_limitations": "Physical scale currently requires manual input or known reference target; automated AprilTag detection is planned for Milestone 3.",
        "10_maam_explanation": "In M2.8, I implemented the forensic measurement engine. To measure crack length accurately, I used skeletonization to thin the crack down to a 1-pixel centerline, and distance transform to calculate width perpendicular to the crack. Most importantly, I enforced an honest calibration rule: if no calibration scale is provided, the system reports pixels and leaves millimeters as None, preventing fabricated numbers."
    }
    add_requirement_block(doc, "M2.8", "Crack Geometry Extraction & Calibration", m2_8)

    # M2.9
    m2_9 = {
        "1_objective": "Formulate, compute, and document standard evaluation metrics across classification, segmentation, and detection tasks.",
        "2_implemented": "Built automated evaluation pipelines computing: Accuracy, Precision, Recall, F1-Score, and Macro F1 for classification; Dice Similarity Coefficient, Mean IoU (mIoU), Specificity, and Boundary F1 for segmentation; and Precision, Recall, mAP@50, and mAP@50-95 for object detection.",
        "3_why": "Different computer vision tasks require specific evaluation metrics. Reporting classification accuracy on imbalanced datasets hides low recall; similarly, bounding box mAP cannot measure pixel boundary accuracy. Standardized metrics provide an objective audit of model performance.",
        "4_how": [
            ("Step 1", "Implemented Dice and IoU calculation: 'Dice = 2*TP / (2*TP + FP + FN)', 'IoU = TP / (TP + FP + FN)'."),
            ("Step 2", "Computed pixel confusion matrix accumulating TP, FP, FN, and TN across all 1,695 test segmentation pairs."),
            ("Step 3", "Utilized Ultralytics pycocotools integration to compute mAP@50 and mAP@50:95 across 10 IoU thresholds [0.50:0.95:0.05].")
        ],
        "5_tech_files": "Technologies: Scikit-Learn, NumPy, PyTorch, Ultralytics. Source Files: 'backend/app/ai/validate_crackseg_unet.py', 'backend/app/ai/eval_rdd_test_set.py'.",
        "6_code_flow": "# Mathematical Metric Definitions\nIoU = TP / (TP + FP + FN + 1e-7)\nDice = (2.0 * TP) / (2.0 * TP + FP + FN + 1e-7)\nSpecificity = TN / (TN + FP + 1e-7)\nmAP50_95 = mean([AP(iou_thresh) for iou_thresh in np.linspace(0.50, 0.95, 10)])",
        "7_testing": "Executed validation scripts across all three models and verified numerical consistency against saved JSON reports.",
        "8_results": "CNN: Acc=74.69%, Macro F1=55.73%; U-Net: Dice=0.3907, mIoU=0.2871, Specificity=96.08%; YOLOv8 Fine-Tuned: mAP@50=16.75%, Recall=25.88% across 5,758 official test images.",
        "9_limitations": "mAP calculation under COCO standards penalizes bounding boxes that slightly misalign on long, curved cracks.",
        "10_maam_explanation": "Ma'am, for M2.9, I implemented the evaluation metrics. For U-Net, I measured the Dice score and IoU, which calculate pixel overlap between predicted cracks and ground truth masks. For YOLO, I computed mAP@50 and mAP@50-95. Computing these metrics on sealed test sets ensures our evaluation is scientifically reproducible and honest."
    }
    add_requirement_block(doc, "M2.9", "Segmentation & Detection Evaluation Metrics", m2_9)

    # M2.10
    m2_10 = {
        "1_objective": "Conduct comparative architectural analysis between classification, detection, and segmentation paradigms, defining their complementary roles.",
        "2_implemented": "Compiled comparative evaluation matrices in 'docs/model_evaluation_reports.md' and established the multi-model ensemble selection rationale: CNN for high-speed gating (~35ms), YOLO for spatial candidate localization (~40ms), and U-Net for dense pixel boundary tracing (~102ms).",
        "3_why": "Relying on a single model architecture creates operational failure points. Object detectors cannot measure millimeter crack widths; segmentation models are too slow to run on every uncracked wall patch; and classifiers cannot localize defects. Combining them creates a robust, multi-stage inspection ensemble.",
        "4_how": [
            ("Step 1", "Benchmarked inference latency and memory footprints across all three models on CPU."),
            ("Step 2", "Documented the architectural strengths and failure modes of each network type."),
            ("Step 3", "Constructed the multi-model triage logic in 'InfraScanInferenceEngine' in 'inference_pipeline.py'.")
        ],
        "5_tech_files": "Technologies: Markdown, PyTorch, Ultralytics. Source Files: 'docs/model_evaluation_reports.md', 'backend/app/ai/inference_pipeline.py'.",
        "6_code_flow": "# Multi-Model Complementary Decision Logic\nhas_defect = (geom['has_defect'] or (len(rdd_detections) > 0 and rdd_detections[0]['confidence'] > 0.15) or (is_cracked_cls and cls_confidence > 0.65))\nif not is_cracked_cls and cls_confidence > 0.85 and np.sum(binary_mask_256 > 0) < 50:\n    binary_mask_256 = np.zeros_like(binary_mask_256) # Suppress sparse U-Net noise",
        "7_testing": "Executed 'tests/test_real_inference_diversity.py' verifying all three models execute cooperatively in the central engine.",
        "8_results": "Multi-model engine executed in ~150ms total latency; CNN suppression gate successfully eliminated sparse background noise on intact surfaces.",
        "9_limitations": "Ensemble weights are currently fixed via heuristic gating; learned fusion heads (e.g., cross-attention) are planned for Milestone 3.",
        "10_maam_explanation": "In M2.10, I compared all three model architectures. A classifier is fast but can't find boundaries; YOLO is great at candidate boxes but can't measure crack width; U-Net gives pixel-accurate masks but is slower. In InfraScan, we combine them: the CNN filters clean concrete quickly, YOLO finds road damage boxes, and U-Net extracts the exact crack path for millimeter measurement."
    }
    add_requirement_block(doc, "M2.10", "Architectural Comparison & Selection Rationale", m2_10)

    # M2.11
    m2_11 = {
        "1_objective": "Generate structured model evaluation reports, serialize empirical metrics, and integrate with the Model Registry UI.",
        "2_implemented": "Built automated JSON serialization pipelines writing to 'backend/app/ai/reports/' and 'docs/diagnostics/'. Exposed GET endpoint '/api/ai/evaluation-report' and built the 'ModelRegistry.tsx' frontend view displaying real-time metrics, parameter counts, and active checkpoints.",
        "3_why": "AI governance requires full transparency. Municipal clients and evaluation committees need to inspect model versions, parameter counts, and test metrics directly in the software interface without digging into raw code files.",
        "4_how": [
            ("Step 1", "Serialized evaluation results to 'backend/app/ai/evaluation_results.json' with per-class breakdowns and test sample counts."),
            ("Step 2", "Created FastAPI endpoint '/api/ai/evaluation-report' serving the structured JSON."),
            ("Step 3", "Constructed 'ModelRegistry.tsx' in React to render responsive metric cards, confusion matrix tables, and active checkpoint badges.")
        ],
        "5_tech_files": "Technologies: FastAPI, React 19, JSON. Source Files: 'backend/app/ai/evaluation_results.json', 'backend/app/routers/ai.py', 'src/components/models/ModelRegistry.tsx'.",
        "6_code_flow": "@router.get('/evaluation-report')\ndef get_evaluation_report():\n    report_path = BACKEND_DIR / 'app' / 'ai' / 'evaluation_results.json'\n    with open(report_path, 'r', encoding='utf-8') as f:\n        return json.load(f)",
        "7_testing": "Tested by calling '/api/ai/evaluation-report' in 'test_full_m1_m2_verification.py' and verifying the frontend Model Registry renders all four models.",
        "8_results": "Endpoint returns full JSON with all active models; Model Registry UI renders parameter counts, checkpoints, and empirical metrics cleanly.",
        "9_limitations": "Model Registry currently displays static evaluation reports; real-time A/B testing telemetry collection will be added in Milestone 3.",
        "10_maam_explanation": "Ma'am, for M2.11, I integrated the Model Registry. The backend saves all verified test metrics into structured JSON files and serves them via an API. In the frontend, engineers can click on 'Model Registry' to view every active model, its parameter count, checkpoint file name, and verified accuracy metrics, making our AI system fully transparent and auditable."
    }
    add_requirement_block(doc, "M2.11", "Model Evaluation Reports & Model Registry Integration", m2_11)
