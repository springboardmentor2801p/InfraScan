"""
Milestone 1: Public Infrastructure Damage Dataset Catalog & Analysis
Datasets covered:
1. SDNET2018: Concrete crack classification
2. Concrete Crack Images for Classification: Binary crack classification
3. RDD2022: Road Damage Dataset (multi-class defect detection)
4. CrackForest Dataset (CFD): Crack segmentation & pixel-level localization
5. Crack500: Deep learning segmentation benchmarking & boundary analysis
"""

from typing import Dict, Any, List

DATASET_METADATA: Dict[str, Dict[str, Any]] = {
    "SDNET2018": {
        "name": "SDNET2018 Concrete Crack Dataset",
        "primary_task": "Classification / Crack Detection",
        "infrastructure_type": "Concrete bridges, decks, walls, and pavements",
        "sample_count": 56092,
        "classes": ["Cracked", "Non-Cracked"],
        "subcategories": ["Bridge Decks (D)", "Pavements (P)", "Walls (W)"],
        "image_resolution": "256x256",
        "format": "JPG",
        "annotation_type": "Image-level binary labels with obstruction tags (voids, shadows, surface distress)",
        "suitability_note": "Ideal for binary crack classification and surface distress baseline training. Does not contain pixel-level polygon masks."
    },
    "Concrete_Crack_Images": {
        "name": "Concrete Crack Images for Classification (Middlebury/Mendeley)",
        "primary_task": "Binary Crack Classification",
        "infrastructure_type": "Concrete building walls, slabs, and columns",
        "sample_count": 40000,
        "classes": ["Negative (No Crack)", "Positive (Crack)"],
        "subcategories": ["Positive (20,000)", "Negative (20,000)"],
        "image_resolution": "227x227",
        "format": "JPG",
        "annotation_type": "Balanced binary class folders",
        "suitability_note": "High-volume balanced benchmark for CNN transfer learning and baseline accuracy calibration."
    },
    "RDD2022": {
        "name": "Road Damage Dataset 2022 (RDD2022 / BigData 2022 Cup)",
        "primary_task": "Multi-Class Object Detection",
        "infrastructure_type": "Roads, asphalt pavements, expressway lanes",
        "sample_count": 47420,
        "classes": [
            "D00: Longitudinal Crack",
            "D10: Transverse Crack",
            "D20: Alligator Crack",
            "D40: Pothole / Rutting / Bump",
            "D43: Crosswalk Blur",
            "D44: White Line Blur"
        ],
        "subcategories": ["Japan", "India", "Czech Republic", "Norway", "United States", "China"],
        "image_resolution": "Variable (600x600 to 1920x1080)",
        "format": "JPG / XML (Pascal VOC format)",
        "annotation_type": "Bounding boxes (xmin, ymin, xmax, ymax) with class IDs",
        "suitability_note": "Primary dataset for multi-class defect localization, crack type classification, and YOLO model training."
    },
    "CrackForest": {
        "name": "CrackForest Dataset (CFD)",
        "primary_task": "Crack Segmentation",
        "infrastructure_type": "Urban concrete and asphalt road surfaces",
        "sample_count": 118,
        "classes": ["Background", "Crack Pixel"],
        "subcategories": ["Urban road pavements with shadows and varied illumination"],
        "image_resolution": "480x320",
        "format": "JPG / MATLAB ground truth (.mat) / PNG binary masks",
        "annotation_type": "Pixel-wise binary ground truth segmentation masks",
        "suitability_note": "Benchmark for thin crack boundary segmentation, precision/recall at pixel level, and U-Net training."
    },
    "Crack500": {
        "name": "Crack500 Dataset",
        "primary_task": "High-Resolution Crack Segmentation",
        "infrastructure_type": "Civil concrete structures and bridges",
        "sample_count": 500,  # 3,368 cropped patches
        "classes": ["Background", "Crack Pixel"],
        "subcategories": ["Train (1,896 patches)", "Validation (348 patches)", "Test (1,124 patches)"],
        "image_resolution": "2000x1500 (Full) / 640x360 (Patches)",
        "format": "JPG / PNG binary masks",
        "annotation_type": "Pixel-wise ground truth segmentation masks",
        "suitability_note": "Premier benchmark for crack boundary analysis, complex branching patterns, and IoU/Dice evaluation."
    }
}

def get_all_dataset_metadata() -> List[Dict[str, Any]]:
    return [{"dataset_key": k, **v} for k, v in DATASET_METADATA.items()]

def get_dataset_by_key(key: str) -> Dict[str, Any]:
    return DATASET_METADATA.get(key, {})
