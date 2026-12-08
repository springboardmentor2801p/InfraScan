import os
import time
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
import cv2
import numpy as np
import torch

from app.ai.models_arch import CrackUNet, CrackClassifierCNN, ResNetCrackClassifier
from app.ai.geometry import extract_crack_geometry
from app.ai.quality_assessment import ImageQualityAssessment
from app.ai.preprocessing import ImagePreprocessingPipeline
from app.ai.explainability import GradCAMExplainer

WEIGHTS_DIR = Path(__file__).resolve().parent / "weights"
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
MASKS_DIR = BACKEND_DIR / "uploads" / "masks"
PROCESSED_DIR = BACKEND_DIR / "uploads" / "processed"
MASKS_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

RDD_CLASSES = {
    0: "Longitudinal Crack (D00)",
    1: "Transverse Crack (D10)",
    2: "Alligator Crack (D20)",
    3: "Other Corruption (D44)",
    4: "Pothole (D40)"
}

class InfraScanInferenceEngine:
    """
    Singleton AI inference engine managing deep learning models:
    - CrackClassifierCNN (Concrete Surface Crack Classification)
    - CrackUNet (Semantic Crack Segmentation & Mask Generation)
    - YOLOv8n (Bounding-box Crack Object Detection)
    - Image Quality Assessment & Preprocessing Engine
    - Forensic Geometry Extraction Engine
    """
    _instance = None

    def __init__(self):
        self.device = torch.device("cpu")
        self.unet_model: Optional[CrackUNet] = None
        self.classifier_model: Optional[CrackClassifierCNN] = None
        self.explainer: Optional[GradCAMExplainer] = None
        self.yolo_model = None
        self.rdd_model = None
        self.preprocessing_pipeline = ImagePreprocessingPipeline(processed_dir=PROCESSED_DIR)
        self.unet_weights_name = "crackseg_unet_production.pth"
        self.cls_weights_name = "sdnet_classifier_production.pth"
        self.yolo_weights_name = "experimental_crack_yolov8n_baseline.pt"
        self.rdd_weights_name = "rdd2022_yolov8n_production.pt"
        self.model_version = "InfraScan-MultiModel-v2.1"
        self._load_models()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = InfraScanInferenceEngine()
        return cls._instance

    def _load_models(self):
        # 1. Initialize U-Net (Prefer production weights, fallback to base weights)
        self.unet_model = CrackUNet(in_channels=3, out_channels=1, base_features=16)
        unet_weights = WEIGHTS_DIR / "crackseg_unet_production.pth"
        if not unet_weights.exists():
            unet_weights = WEIGHTS_DIR / "crack_unet.pth"
        if unet_weights.exists():
            try:
                self.unet_model.load_state_dict(torch.load(str(unet_weights), map_location=self.device, weights_only=True))
                print(f"[AI] Loaded U-Net weights from {unet_weights.name}")
                self.unet_weights_name = unet_weights.name
            except Exception as e:
                print(f"[AI] Could not load U-Net weights: {e}")
        self.unet_model.to(self.device)
        self.unet_model.eval()

        # 2. Initialize Classifier (Prefer ResNet18 production weights, with fallback to 4-Stage CNN)
        resnet_weights = WEIGHTS_DIR / "resnet18_sdnet_production.pth"
        if resnet_weights.exists():
            try:
                self.classifier_model = ResNetCrackClassifier(architecture="resnet18", num_classes=2, pretrained=False)
                self.classifier_model.load_state_dict(torch.load(str(resnet_weights), map_location=self.device, weights_only=True))
                print(f"[AI] Loaded ResNet18 Classifier weights from {resnet_weights.name}")
                self.cls_weights_name = resnet_weights.name
            except Exception as e:
                print(f"[AI] Could not load ResNet18 weights: {e}. Falling back to 4-Stage CNN.")
                self.classifier_model = None

        if self.classifier_model is None:
            self.classifier_model = CrackClassifierCNN(in_channels=3, num_classes=2)
            cls_weights = WEIGHTS_DIR / "sdnet_classifier_production.pth"
            if not cls_weights.exists():
                cls_weights = WEIGHTS_DIR / "crack_classifier.pth"
            if cls_weights.exists():
                try:
                    self.classifier_model.load_state_dict(torch.load(str(cls_weights), map_location=self.device, weights_only=True))
                    print(f"[AI] Loaded Classifier weights from {cls_weights.name}")
                    self.cls_weights_name = cls_weights.name
                except Exception as e:
                    print(f"[AI] Could not load Classifier weights: {e}")
        self.classifier_model.to(self.device)
        self.classifier_model.eval()

        # Initialize Grad-CAM Explainer on target conv layer of classifier
        try:
            target_layer = self.classifier_model.conv1 if hasattr(self.classifier_model, "conv1") else getattr(self.classifier_model, "conv4", None)
            if target_layer is not None:
                self.explainer = GradCAMExplainer(self.classifier_model, target_layer, device=str(self.device))
                print(f"[AI] Initialized Grad-CAM explainability engine on {target_layer.__class__.__name__}.")
        except Exception as e:
            print(f"[AI] Could not initialize Grad-CAM explainer: {e}")
            self.explainer = None

        # 3. Initialize Baseline YOLOv8 Crack Detector (Preserved)
        yolo_weights = WEIGHTS_DIR / "experimental_crack_yolov8n_baseline.pt"
        if yolo_weights.exists():
            try:
                from ultralytics import YOLO
                self.yolo_model = YOLO(str(yolo_weights))
                print(f"[AI] Loaded YOLOv8 baseline detector from {yolo_weights.name}")
                self.yolo_weights_name = yolo_weights.name
            except Exception as e:
                print(f"[AI] YOLOv8 could not be loaded: {e}")
                self.yolo_model = None
        else:
            self.yolo_model = None

        # 4. Initialize RDD2022 Multi-Class Road Damage Detector (Prefer production checkpoint)
        rdd_weights = WEIGHTS_DIR / "rdd2022_yolov8n_production.pt"
        if not rdd_weights.exists():
            rdd_weights = WEIGHTS_DIR / "rdd2022_yolov8n_v2_finetuned.pt"
        if rdd_weights.exists():
            try:
                from ultralytics import YOLO
                self.rdd_model = YOLO(str(rdd_weights))
                print(f"[AI] Loaded RDD2022 multi-class detector from {rdd_weights.name}")
                self.rdd_weights_name = rdd_weights.name
            except Exception as e:
                print(f"[AI] RDD2022 YOLOv8 could not be loaded: {e}")
                self.rdd_model = None
        else:
            self.rdd_model = None

    def reload_weights(self):
        self._load_models()

    def infer(
        self,
        image_input: Any,
        pixel_scale_mm: Optional[float] = None,
        asset_id: Optional[str] = None,
        infrastructure_type: Optional[str] = None,
        rotate_deg: float = 0.0,
        crop_box: Optional[Dict[str, float]] = None,
        shadow_reduction: bool = False,
        perspective_correct: bool = False,
        tile_large: bool = False,
    ) -> Dict[str, Any]:
        """
        Execute asset-aware multi-model civil infrastructure damage inference:
        1. Quality Assessment & Non-destructive Geometric/Illumination Preprocessing
        2. Asset-Aware Model Routing (Roads vs Bridges vs Walls vs Tunnels vs Buildings vs Dams)
        3. Binary Crack Classification (SDNET2018 ResNet18 / 4-Stage CNN Fallback)
        4. U-Net Semantic Crack Segmentation & Binary Mask Generation (CrackSeg)
        5. YOLOv8 Bounding-Box Detection (RDD2022 for Roads; General Civil YOLO for Concrete)
        6. Forensic Geometry Extraction (Length, Width, Area, Density, Angle, Branching)
        7. Civil Engineering Severity Assessment (ACI 224R-01 Criteria)
        """
        start_time = time.time()

        # 1. Decode Image Input safely (with EXIF orientation correction when reading from disk path)
        if isinstance(image_input, (str, Path)):
            p_in = Path(image_input)
            try:
                bgr_img, _ = self.preprocessing_pipeline.correct_exif_orientation(p_in.read_bytes())
            except Exception:
                bgr_img = cv2.imread(str(p_in))
            if bgr_img is None:
                raise ValueError(f"Could not read image from {image_input}")
        elif isinstance(image_input, np.ndarray):
            bgr_img = image_input.copy()
        else:
            raise ValueError("Unsupported image input type")

        # 2. Image Quality Assessment on raw oriented capture
        quality_res = ImageQualityAssessment.evaluate(bgr_img)

        # Apply optional non-destructive geometry / shadow transforms (keeps file on disk untouched)
        if crop_box is not None:
            bgr_img = self.preprocessing_pipeline.crop_roi(
                bgr_img,
                crop_box.get("x", 0.0),
                crop_box.get("y", 0.0),
                crop_box.get("width", 1.0),
                crop_box.get("height", 1.0),
                normalized=True,
            )
        if abs(rotate_deg % 360.0) > 1e-3:
            bgr_img = self.preprocessing_pipeline.rotate_image(bgr_img, rotate_deg)
        if perspective_correct:
            bgr_img = self.preprocessing_pipeline.correct_perspective(bgr_img)
        if shadow_reduction:
            bgr_img = self.preprocessing_pipeline.reduce_shadows(bgr_img)

        orig_h, orig_w = bgr_img.shape[:2]

        # 3. Asset-Aware Infrastructure Domain Routing
        infra_raw = (infrastructure_type or "").strip().lower()
        is_resnet = "resnet" in self.cls_weights_name.lower()
        cls_prefix = "ResNet18 Advanced Classifier" if is_resnet else "SDNET2018 CNN"

        if any(k in infra_raw for k in ["road", "pavement", "asphalt", "highway", "street"]):
            infra_category = "Roads"
            active_detection_model = "YOLOv8n (RDD2022 Multi-Class Road Detector)"
            active_detector_checkpoint = self.rdd_weights_name
            active_segmentation_model = "CrackUNet (Road/Pavement Surface)"
            active_segmentor_checkpoint = self.unet_weights_name
            active_classifier_model = f"{cls_prefix} (Pavements Domain)"
            active_classifier_checkpoint = self.cls_weights_name
            dynamic_model_version = f"InfraScan-Roads-v2.1 (U-Net: {self.unet_weights_name} | YOLO: {self.rdd_weights_name} | Cls: {self.cls_weights_name})"
        elif any(k in infra_raw for k in ["bridge", "viaduct", "overpass", "pier", "deck"]):
            infra_category = "Bridges"
            active_detection_model = "YOLOv8n (General Civil Crack Detector)"
            active_detector_checkpoint = self.yolo_weights_name
            active_segmentation_model = "CrackUNet (Structural Surface)"
            active_segmentor_checkpoint = self.unet_weights_name
            active_classifier_model = f"{cls_prefix} (Decks Domain)"
            active_classifier_checkpoint = self.cls_weights_name
            dynamic_model_version = f"InfraScan-Bridges-v2.1 (U-Net: {self.unet_weights_name} | YOLO: {self.yolo_weights_name} | Cls: {self.cls_weights_name})"
        elif any(k in infra_raw for k in ["tunnel", "bore", "arch", "culvert"]):
            infra_category = "Tunnels"
            active_detection_model = "YOLOv8n (General Civil Crack Detector)"
            active_detector_checkpoint = self.yolo_weights_name
            active_segmentation_model = "CrackUNet (Subsurface Lining)"
            active_segmentor_checkpoint = self.unet_weights_name
            active_classifier_model = f"{cls_prefix} (Walls Domain)"
            active_classifier_checkpoint = self.cls_weights_name
            dynamic_model_version = f"InfraScan-Tunnels-v2.1 (U-Net: {self.unet_weights_name} | YOLO: {self.yolo_weights_name} | Cls: {self.cls_weights_name})"
        elif any(k in infra_raw for k in ["wall", "retaining"]):
            infra_category = "Concrete walls"
            active_detection_model = "YOLOv8n (General Civil Crack Detector)"
            active_detector_checkpoint = self.yolo_weights_name
            active_segmentation_model = "CrackUNet (Structural Surface)"
            active_segmentor_checkpoint = self.unet_weights_name
            active_classifier_model = f"{cls_prefix} (Walls Domain)"
            active_classifier_checkpoint = self.cls_weights_name
            dynamic_model_version = f"InfraScan-Walls-v2.1 (U-Net: {self.unet_weights_name} | YOLO: {self.yolo_weights_name} | Cls: {self.cls_weights_name})"
        elif any(k in infra_raw for k in ["building", "tower", "foundation", "facade"]):
            infra_category = "Buildings"
            active_detection_model = "YOLOv8n (General Civil Crack Detector)"
            active_detector_checkpoint = self.yolo_weights_name
            active_segmentation_model = "CrackUNet (Building/Masonry Facade)"
            active_segmentor_checkpoint = self.unet_weights_name
            active_classifier_model = f"{cls_prefix} (Walls Domain)"
            active_classifier_checkpoint = self.cls_weights_name
            dynamic_model_version = f"InfraScan-Buildings-v2.1 (U-Net: {self.unet_weights_name} | YOLO: {self.yolo_weights_name} | Cls: {self.cls_weights_name})"
        elif any(k in infra_raw for k in ["dam", "spillway", "marine", "industrial", "concrete"]):
            infra_category = "Other Concrete Infrastructure"
            active_detection_model = "YOLOv8n (General Civil Crack Detector)"
            active_detector_checkpoint = self.yolo_weights_name
            active_segmentation_model = "CrackUNet (Hydraulic/Industrial Concrete)"
            active_segmentor_checkpoint = self.unet_weights_name
            active_classifier_model = f"{cls_prefix} (Decks/Walls Domain)"
            active_classifier_checkpoint = self.cls_weights_name
            dynamic_model_version = f"InfraScan-Structural-v2.1 (U-Net: {self.unet_weights_name} | YOLO: {self.yolo_weights_name} | Cls: {self.cls_weights_name})"
        else:
            infra_category = "General Civil Infrastructure"
            active_detection_model = "YOLOv8n (General Civil Crack Detector)"
            active_detector_checkpoint = self.yolo_weights_name
            active_segmentation_model = "CrackUNet (Structural Surface)"
            active_segmentor_checkpoint = self.unet_weights_name
            active_classifier_model = f"{cls_prefix} (Civil Concrete)"
            active_classifier_checkpoint = self.cls_weights_name
            dynamic_model_version = f"InfraScan-Structural-v2.1 (U-Net: {self.unet_weights_name} | YOLO: {self.yolo_weights_name} | Cls: {self.cls_weights_name})"

        # 4. Visual Enhancement Preview (kept separate from natural RGB tensor used for trained weights)
        prep_res = self.preprocessing_pipeline.preprocess_full_pipeline(
            bgr_img,
            save_visual=True,
            file_prefix="enhanced",
            shadow_reduction=False,
        )
        applied_ops = []
        if crop_box is not None:
            applied_ops.append("ROI Crop")
        if abs(rotate_deg % 360.0) > 1e-3:
            applied_ops.append(f"Rotate ({round(rotate_deg % 360.0, 1)}°)")
        if perspective_correct:
            applied_ops.append("Perspective Rectification")
        if shadow_reduction:
            applied_ops.append("Shadow Reduction")
        applied_ops.extend(prep_res.get("operations_applied", []))

        tiles_info = None
        if tile_large or max(orig_h, orig_w) > 1024:
            tile_list = self.preprocessing_pipeline.generate_tiles(
                bgr_img, tile_size=512, overlap=64, save_tiles=bool(tile_large)
            )
            tiles_info = {
                "tiled": len(tile_list) > 1,
                "tile_size_px": 512,
                "overlap_px": 64,
                "tile_count": len(tile_list),
                "tiles": tile_list[:9],
            }

        # 5. Binary Crack Classifier Forward Pass (trained on natural RGB [0,1] 128x128)
        natural_rgb = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2RGB)
        cls_input = cv2.resize(natural_rgb, (128, 128), interpolation=cv2.INTER_AREA)
        cls_tensor = torch.tensor(cls_input, dtype=torch.float32).permute(2, 0, 1).unsqueeze(0) / 255.0
        cls_tensor = cls_tensor.to(self.device)

        with torch.no_grad():
            cls_out = self.classifier_model(cls_tensor)
            cls_probs = torch.softmax(cls_out, dim=1).cpu().numpy()[0]
            is_cracked_cls = bool(np.argmax(cls_probs) == 1)
            cls_confidence = float(cls_probs[1] if is_cracked_cls else cls_probs[0])

        # 6. U-Net Segmentation Forward Pass (CrackSeg Multi-Source U-Net)
        # Feed clean RGB tensor normalized to [0, 1] as per CrackSeg training standard
        unet_input = cv2.resize(natural_rgb, (256, 256), interpolation=cv2.INTER_AREA)
        unet_tensor = torch.from_numpy(unet_input).float().permute(2, 0, 1).unsqueeze(0) / 255.0
        unet_tensor = unet_tensor.to(self.device)

        with torch.no_grad():
            pred_mask = self.unet_model(unet_tensor).cpu().numpy()[0, 0]

        # Validated threshold (0.50 on sigmoid activation)
        raw_bin_256 = (pred_mask >= 0.50).astype(np.uint8) * 255

        # Morphological opening to suppress isolated 1-2 pixel noise speckles and surface texture
        open_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        clean_bin_256 = cv2.morphologyEx(raw_bin_256, cv2.MORPH_OPEN, open_kernel)

        # Connected component filtering: discard tiny speckles (< 20 pixels in 256x256)
        num_cc, labels, stats, _ = cv2.connectedComponentsWithStats(clean_bin_256)
        binary_mask_256 = np.zeros_like(clean_bin_256)
        for cc_idx in range(1, num_cc):
            cc_area = stats[cc_idx, cv2.CC_STAT_AREA]
            if cc_area >= 20:
                binary_mask_256[labels == cc_idx] = 255

        # Calculate genuine mean segmentation confidence across segmented defect pixels
        active_pixel_count = int(np.sum(binary_mask_256 > 0))
        seg_confidence = float(np.mean(pred_mask[binary_mask_256 > 0])) if active_pixel_count > 0 else 0.0

        # Suppress sparse noise if classifier strongly votes non-crack
        if not is_cracked_cls and cls_confidence > 0.85 and active_pixel_count < 150:
            binary_mask_256 = np.zeros_like(binary_mask_256)
            seg_confidence = 0.0
            active_pixel_count = 0

        # Resize mask back to original image size
        full_mask = cv2.resize(binary_mask_256, (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)
        total_img_pixels = orig_w * orig_h
        mask_pixel_count = int(np.sum(full_mask > 0))
        mask_density_pct = round(float((mask_pixel_count / max(1, total_img_pixels)) * 100), 3)

        # Mask reliability validation
        is_mask_reliable = True
        mask_warning = None
        if mask_density_pct > 45.0:
            is_mask_reliable = False
            mask_warning = f"High surface density ({mask_density_pct}%). Heavy texture or shading detected; physical dimensions should be cross-verified."

        # 7. Asset-Aware Object Detection Dispatch
        rdd_detections: List[Dict[str, Any]] = []
        yolo_detections: List[Dict[str, Any]] = []

        if infra_category == "Roads":
            # Road damage detection: execute RDD2022 multi-class model
            if self.rdd_model is not None:
                try:
                    rdd_results = self.rdd_model.predict(source=bgr_img, conf=0.04, iou=0.45, verbose=False)[0]
                    if rdd_results.boxes is not None and len(rdd_results.boxes) > 0:
                        for box in rdd_results.boxes:
                            coords = box.xyxy[0].cpu().numpy()
                            b_conf = float(box.conf[0].cpu().numpy())
                            cls_id = int(box.cls[0].cpu().numpy())
                            cls_name = RDD_CLASSES.get(cls_id, self.rdd_model.names.get(cls_id, f"Class {cls_id}"))
                            x1, y1, x2, y2 = [int(v) for v in coords]
                            w_box = max(1, x2 - x1)
                            h_box = max(1, y2 - y1)
                            rdd_detections.append({
                                "x": round(x1 / orig_w, 4),
                                "y": round(y1 / orig_h, 4),
                                "width": round(w_box / orig_w, 4),
                                "height": round(h_box / orig_h, 4),
                                "pixel_x": x1,
                                "pixel_y": y1,
                                "pixel_width": w_box,
                                "pixel_height": h_box,
                                "bbox": [x1, y1, x2, y2],
                                "bbox_norm": [round(x1 / orig_w, 4), round(y1 / orig_h, 4), round(x2 / orig_w, 4), round(y2 / orig_h, 4)],
                                "orig_width": orig_w,
                                "orig_height": orig_h,
                                "confidence": round(b_conf, 3),
                                "class_id": cls_id,
                                "class_name": cls_name,
                                "label": f"{cls_name} ({round(b_conf * 100, 1)}%)",
                                "source": "RDD2022 YOLOv8"
                            })
                except Exception as e:
                    print(f"[AI] Warning: RDD2022 YOLO prediction encountered: {e}")
        else:
            # Concrete structures (Bridges, Walls, Buildings, Tunnels, Dams, Other):
            # Execute general civil crack YOLO detector
            if self.yolo_model is not None:
                try:
                    yolo_results = self.yolo_model.predict(source=bgr_img, conf=0.04, iou=0.45, verbose=False)[0]
                    if yolo_results.boxes is not None and len(yolo_results.boxes) > 0:
                        for box in yolo_results.boxes:
                            coords = box.xyxy[0].cpu().numpy()
                            b_conf = float(box.conf[0].cpu().numpy())
                            cls_id = int(box.cls[0].cpu().numpy())
                            cls_name = self.yolo_model.names.get(cls_id, "crack")
                            x1, y1, x2, y2 = [int(v) for v in coords]
                            w_box = max(1, x2 - x1)
                            h_box = max(1, y2 - y1)
                            display_label = f"Structural Crack ({round(b_conf * 100, 1)}%)"
                            yolo_detections.append({
                                "x": round(x1 / orig_w, 4),
                                "y": round(y1 / orig_h, 4),
                                "width": round(w_box / orig_w, 4),
                                "height": round(h_box / orig_h, 4),
                                "pixel_x": x1,
                                "pixel_y": y1,
                                "pixel_width": w_box,
                                "pixel_height": h_box,
                                "bbox": [x1, y1, x2, y2],
                                "orig_width": orig_w,
                                "orig_height": orig_h,
                                "confidence": round(b_conf, 3),
                                "class_id": cls_id,
                                "class_name": "Structural Crack",
                                "label": display_label,
                                "source": "General Civil Crack YOLOv8"
                            })
                except Exception as e:
                    print(f"[AI] Warning: General Crack YOLO prediction encountered: {e}")

        # 8. Forensic Geometry Extraction (Length, Width, Area, Angle, Branching, Pattern)
        geom = extract_crack_geometry(full_mask, pixel_scale_mm=pixel_scale_mm)

        # STRICT SEPARATION:
        # 1. Detector bounding boxes (ONLY genuine YOLO / RDD detections)
        detector_boxes: List[Dict[str, Any]] = rdd_detections if infra_category == "Roads" else yolo_detections

        # 2. U-Net contour bounding regions (STRICTLY separate from YOLO, explicitly labelled)
        segmentation_regions: List[Dict[str, Any]] = []
        for idx, cbox in enumerate(geom.get("bounding_boxes", [])):
            cx, cy, cw, ch = cbox["x"], cbox["y"], cbox["width"], cbox["height"]
            segmentation_regions.append({
                "id": f"seg-reg-{idx}",
                "x": round(cx / orig_w, 4),
                "y": round(cy / orig_h, 4),
                "width": round(cw / orig_w, 4),
                "height": round(ch / orig_h, 4),
                "pixel_x": cx,
                "pixel_y": cy,
                "pixel_width": cw,
                "pixel_height": ch,
                "bbox": [cx, cy, cx + cw, cy + ch],
                "orig_width": orig_w,
                "orig_height": orig_h,
                "confidence": round(float(seg_confidence), 3),
                "class_id": 0,
                "class_name": "Segmentation Contour Region",
                "label": f"U-Net Region #{idx + 1}",
                "source": "U-Net Contour"
            })

        # 9. Save Generated Mask PNG
        mask_filename = f"mask_{uuid.uuid4().hex[:16]}.png"
        mask_disk_path = MASKS_DIR / mask_filename
        cv2.imwrite(str(mask_disk_path), full_mask)
        mask_url = f"/uploads/masks/{mask_filename}"

        inference_time_ms = round((time.time() - start_time) * 1000, 1)

        # 10. Multi-Modal Structural Classification & Severity Logic
        if infra_category == "Roads":
            has_defect = (
                geom["has_defect"]
                or (len(rdd_detections) > 0 and rdd_detections[0]["confidence"] > 0.04)
                or (is_cracked_cls and cls_confidence > 0.65)
            )
            if has_defect:
                if len(rdd_detections) > 0:
                    defect_type = f"Road Pavement Distress: {rdd_detections[0]['class_name']}"
                    crack_pattern = rdd_detections[0]["class_name"]
                    overall_confidence = round(float(0.6 * rdd_detections[0]["confidence"] + 0.4 * seg_confidence) if seg_confidence > 0 else float(rdd_detections[0]["confidence"]), 3)
                else:
                    defect_type = "Road Pavement Surface Crack"
                    crack_pattern = geom["crack_type"] if geom["crack_type"] != "None" else "Pavement Surface Crack"
                    overall_confidence = round(float(0.5 * cls_confidence + 0.5 * seg_confidence) if seg_confidence > 0 else float(cls_confidence), 3)
                severity = geom["severity"] if geom["severity"] != "Normal" else ("Moderate" if len(rdd_detections) > 0 else "Low")
            else:
                defect_type = "Road Surface Intact (No Critical Damage)"
                crack_pattern = "None"
                severity = "Normal"
                overall_confidence = round(float(cls_confidence), 3)
        else:
            # Concrete structures (Bridges, Walls, Buildings, Tunnels, Dams, Other)
            has_defect = (
                geom["has_defect"]
                or (len(yolo_detections) > 0 and yolo_detections[0]["confidence"] > 0.04)
                or (is_cracked_cls and cls_confidence > 0.65)
            )
            if has_defect:
                defect_type = f"{infra_category} Structural Crack" if infra_category != "General Civil Infrastructure" else "Concrete / Structural Crack"
                crack_pattern = geom["crack_type"] if geom["crack_type"] != "None" else "Structural Surface Crack"
                if seg_confidence > 0 and is_cracked_cls:
                    overall_confidence = round(float(0.5 * cls_confidence + 0.5 * seg_confidence), 3)
                elif seg_confidence > 0:
                    overall_confidence = round(float(seg_confidence), 3)
                elif is_cracked_cls:
                    overall_confidence = round(float(cls_confidence), 3)
                elif len(yolo_detections) > 0:
                    overall_confidence = round(float(yolo_detections[0]["confidence"]), 3)
                else:
                    overall_confidence = round(float(cls_confidence), 3)
                severity = geom["severity"] if geom["severity"] != "Normal" else ("Moderate" if len(yolo_detections) > 0 else "Low")
            else:
                defect_type = f"{infra_category} Surface Intact (No Critical Crack)"
                crack_pattern = "None"
                severity = "Normal"
                overall_confidence = round(float(cls_confidence), 3)

        # 11. Explainable AI (Grad-CAM Saliency & Attribution)
        explain_res = None
        if self.explainer is not None:
            try:
                target_cls = 1 if is_cracked_cls else 0
                explain_res = self.explainer.generate(bgr_img, target_class=target_cls, save_visual=True)
            except Exception as e:
                print(f"[AI] Grad-CAM generation warning: {e}")

        # Diagnostic telemetry printout for verification
        print(f"[AI PIPELINE DIAGNOSTIC] Asset ID: {asset_id} | Infrastructure Type: {infra_category}")
        print(f"[AI PIPELINE DIAGNOSTIC] Detector: {active_detection_model} | Checkpoint: {active_detector_checkpoint}")
        print(f"[AI PIPELINE DIAGNOSTIC] Segmentor: {active_segmentation_model} | Checkpoint: {active_segmentor_checkpoint}")
        print(f"[AI PIPELINE DIAGNOSTIC] Dimensions: {orig_w}x{orig_h} | YOLO Detections: {len(detector_boxes)} | Mask Pixels: {mask_pixel_count} ({mask_density_pct}%)")
        print(f"[AI PIPELINE DIAGNOSTIC] Confidence: Overall={overall_confidence}, Classifier={round(float(cls_confidence), 3)}, Segmentor={round(float(seg_confidence), 3)}")

        return {
            "has_defect": has_defect,
            "defect_type": defect_type,
            "crack_pattern": crack_pattern,
            "confidence_score": overall_confidence,
            "severity": severity,
            "orig_width": orig_w,
            "orig_height": orig_h,
            "asset_id": asset_id,
            "infrastructure_type": infra_category,
            "active_detection_model": active_detection_model,
            "active_detection_checkpoint": active_detector_checkpoint,
            "active_segmentation_model": active_segmentation_model,
            "active_segmentation_checkpoint": active_segmentor_checkpoint,
            "active_classifier_model": active_classifier_model,
            "active_classifier_checkpoint": active_classifier_checkpoint,
            "mask_url": mask_url,
            "mask_storage_key": mask_filename,
            "mask_pixel_count": mask_pixel_count,
            "mask_density_pct": mask_density_pct,
            "is_mask_reliable": is_mask_reliable,
            "mask_warning": mask_warning,
            "explainability": explain_res,
            "measurements": {
                "is_calibrated": geom["is_calibrated"],
                "unit": "mm" if geom["is_calibrated"] else "px",
                "length_px": geom["length_px"],
                "mean_width_px": geom["mean_width_px"],
                "max_width_px": geom["max_width_px"],
                "area_px": geom["area_px"],
                "crack_density_pct": geom.get("crack_density_pct", mask_density_pct),
                "dominant_angle": geom.get("dominant_angle", 0.0),
                "branching_count": geom.get("branching_count", 0),
                "length_mm": geom.get("length_mm"),
                "mean_width_mm": geom.get("mean_width_mm"),
                "max_width_mm": geom.get("max_width_mm"),
                "area_mm2": geom.get("area_mm2"),
                "is_mask_reliable": is_mask_reliable,
                "mask_warning": mask_warning
            },
            "bounding_boxes": detector_boxes,
            "yolo_detections": detector_boxes,
            "yolo_count": len(detector_boxes),
            "rdd_detections": rdd_detections if infra_category == "Roads" else [],
            "segmentation_regions": segmentation_regions,
            "segmentation_region_count": len(segmentation_regions),
            "quality_assessment": {
                "quality_status": quality_res["quality_status"],
                "quality_score": quality_res["quality_score"],
                "blur_variance": quality_res["blur_variance"],
                "is_blurry": quality_res["is_blurry"],
                "average_luminance": quality_res["average_luminance"],
                "is_low_light": quality_res["is_low_light"],
                "is_overexposed": quality_res["is_overexposed"],
                "contrast_score": quality_res["contrast_score"],
                "resolution": quality_res["resolution"],
                "warnings": quality_res["warnings"]
            },
            "preprocessing_info": {
                "processed_url": prep_res["processed_url"],
                "operations_applied": applied_ops,
                "enhanced_shape": prep_res["enhanced_shape"]
            },
            "classifier_result": {
                "prediction": "Cracked" if is_cracked_cls else "Non-Cracked",
                "is_cracked": is_cracked_cls,
                "crack_probability": round(float(cls_probs[1]), 4),
                "non_crack_probability": round(float(cls_probs[0]), 4),
                "confidence": round(float(cls_confidence), 4),
                "classification_scope": "Binary Crack Presence Only (Cracked vs Non-Cracked)",
                "model_name": active_classifier_model,
                "checkpoint": self.cls_weights_name,
            },
            "damage_capabilities": [
                {"category": "Concrete cracks", "source": "Trained AI Model", "detail": f"{active_classifier_model} + CrackUNet + YOLOv8"},
                {"category": "Potholes", "source": "Trained AI Model (Roads Only)" if infra_category == "Roads" else "Not Supported on Concrete Assets (Roads RDD2022 Only)", "detail": "RDD2022 Class D40"},
                {"category": "Surface deformation", "source": "Trained AI Model (Roads Only)" if infra_category == "Roads" else "Inspector Observation", "detail": "RDD2022 Road Distress Classes (D00/D10/D20/D44)" if infra_category == "Roads" else "Manual structural distortion observation"},
                {"category": "Concrete spalling", "source": "Not Supported by Current AI Model", "detail": "Inspector Observation (no labeled training dataset available)"},
                {"category": "Corrosion", "source": "Not Supported by Current AI Model", "detail": "Inspector Observation (no labeled training dataset available)"},
                {"category": "Exposed reinforcement", "source": "Not Supported by Current AI Model", "detail": "Inspector Observation (no labeled training dataset available)"},
                {"category": "Delamination", "source": "Not Supported by Current AI Model", "detail": "Inspector Observation (no labeled training dataset available)"},
                {"category": "Water leakage & staining", "source": "Not Supported by Current AI Model", "detail": "Inspector Observation (no labeled training dataset available)"},
                {"category": "Material erosion", "source": "Not Supported by Current AI Model", "detail": "Inspector Observation (no labeled training dataset available)"},
            ],
            "tiles_info": tiles_info,
            "model_version": dynamic_model_version,
            "inference_time_ms": inference_time_ms
        }
