from pathlib import Path
import cv2
import numpy as np

try:
    from ultralytics import YOLO
    HAS_ULTRALYTICS = True
except (ImportError, OSError) as e:
    YOLO = None
    HAS_ULTRALYTICS = False
    print(f"[AI ENGINE] Ultralytics unavailable ({e})")

RDD_CLASS_MAPPING = {
    0: {"name": "D00_Longitudinal_Crack", "severity_base": "Minor"},
    1: {"name": "D10_Transverse_Crack", "severity_base": "Moderate"},
    2: {"name": "D20_Alligator_Crack", "severity_base": "Severe"},
    3: {"name": "D40_Pothole", "severity_base": "Critical"},
}


class RoadDistressDetector:
    """
    Dual-Domain Tier-2 Neural Object Detector using ONLY InfraScan-trained weights:
    1. Wide Roadway Model: models_store/rdd2022_yolov8n.pt (trained on Rda200/India at imgsz=512)
    2. Close-Up / Wall Structural Model: runs/detect/runs_closeup/infrascan_crack500_cfd/weights/best.pt (imgsz=512)
    """

    def __init__(self):
        self.road_model = None
        self.closeup_model = None
        self.is_custom_trained = False
        self.backend = "Unavailable"

        if not HAS_ULTRALYTICS or YOLO is None:
            return

        road_candidates = [
            Path("models_store") / "rdd2022_yolov8n.pt",
            Path("runs/detect/runs_rdd/train_job/weights/best.pt"),
            Path("runs_rdd/train_job/weights/best.pt"),
            Path("rdd2022_yolov8n.pt"),
        ]
        closeup_candidates = [
            Path("runs/detect/runs_closeup/infrascan_crack500_cfd/weights/best.pt"),
            Path("runs_closeup/infrascan_crack500_cfd/weights/best.pt"),
        ]

        sel_road = next((p for p in road_candidates if p.exists()), None)
        sel_closeup = next((p for p in closeup_candidates if p.exists()), None)
        dummy = np.zeros((512, 512, 3), dtype=np.uint8)

        if sel_road is not None:
            try:
                self.road_model = YOLO(str(sel_road), task="detect")
                _ = self.road_model(dummy, imgsz=512, device="cpu", verbose=False)
                self.is_custom_trained = True
                print(f"[AI ENGINE] Loaded trained RDD2022 India Roadway model: {sel_road}")
            except Exception as e:
                print(f"[AI ENGINE] Roadway model load error: {e}")
                self.road_model = None

        if sel_closeup is not None:
            try:
                self.closeup_model = YOLO(str(sel_closeup), task="detect")
                _ = self.closeup_model(dummy, imgsz=512, device="cpu", verbose=False)
                self.is_custom_trained = True
                print(f"[AI ENGINE] Loaded trained Crack500/CFD Close-Up model: {sel_closeup}")
            except Exception as e:
                print(f"[AI ENGINE] Close-up model load error: {e}")
                self.closeup_model = None

        loaded_parts = []
        if self.road_model is not None:
            loaded_parts.append("YOLOv8n-RDD2022-India")
        if self.closeup_model is not None:
            loaded_parts.append("YOLOv8n-Crack500-CFD")
        self.backend = " + ".join(loaded_parts) if loaded_parts else "Unavailable"

    def _refine_crack_orientation_class(self, raw_cls_id: int, box_w: float, box_h: float) -> str:
        if raw_cls_id == 3:
            return "D40_Pothole"
        if raw_cls_id == 2:
            aspect = max(box_w, box_h) / max(1.0, min(box_w, box_h))
            if aspect <= 1.65:
                return "D20_Alligator_Crack"
        if box_h >= box_w * 1.35:
            return "D00_Longitudinal_Crack"
        if box_w >= box_h * 1.35:
            return "D10_Transverse_Crack"
        return RDD_CLASS_MAPPING.get(raw_cls_id % 4, RDD_CLASS_MAPPING[2])["name"]

    def detect_defects(self, image_path: str, confidence_threshold: float = 0.22, asset_type: str = "Road"):
        if not self.is_custom_trained:
            return []

        probe = cv2.imread(image_path)
        if probe is None:
            return []
        img_h, img_w = probe.shape[:2]

        asset_l = (asset_type or "").lower()
        is_surface = max(img_h, img_w) <= 450 or any(
            k in asset_l for k in ("wall", "building", "pier", "column", "girder", "abutment", "tunnel", "slab")
        )

        active_model = self.closeup_model if (is_surface and self.closeup_model is not None) else self.road_model
        if active_model is None:
            active_model = self.closeup_model or self.road_model
        if active_model is None:
            return []

        eff_conf = 0.14 if is_surface else confidence_threshold
        results = active_model(image_path, imgsz=512, conf=eff_conf, iou=0.45, device="cpu", verbose=False)[0]

        detections = []
        total_area = max(1, img_h * img_w)

        for box in results.boxes:
            coords = box.xyxy[0].tolist()
            if len(coords) < 4:
                continue

            conf = float(box.conf[0].item())
            cls_id = int(box.cls[0].item())
            if conf < eff_conf:
                continue

            xmin, ymin, xmax, ymax = coords[0], coords[1], coords[2], coords[3]
            box_w = max(1.0, xmax - xmin)
            box_h = max(1.0, ymax - ymin)
            box_area = box_w * box_h
            area_ratio = box_area / total_area

            if not is_surface:
                if area_ratio > 0.18:
                    continue
                if ymin < (img_h * 0.45):
                    continue
                if ymin > (img_h * 0.89) and (box_w > img_w * 0.35):
                    continue
                if box_h > (img_h * 0.32) and cls_id != 0:
                    continue

            defect_name = self._refine_crack_orientation_class(cls_id, box_w, box_h)
            base_info = RDD_CLASS_MAPPING.get(cls_id % 4, RDD_CLASS_MAPPING[0])
            severity = base_info["severity_base"]

            if area_ratio > 0.14:
                severity = "Critical"
            elif area_ratio > 0.06 and severity == "Minor":
                severity = "Moderate"

            severity_scores = {"Minor": 28.0, "Moderate": 56.0, "Severe": 80.0, "Critical": 94.0}
            detections.append({
                "defect_type": defect_name,
                "confidence_score": round(conf, 4),
                "bbox_xmin": round(xmin, 2),
                "bbox_ymin": round(ymin, 2),
                "bbox_xmax": round(xmax, 2),
                "bbox_ymax": round(ymax, 2),
                "severity": severity,
                "severity_score": severity_scores[severity],
            })

        return detections


distress_detector = RoadDistressDetector()
