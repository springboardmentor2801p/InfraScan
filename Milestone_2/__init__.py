"""
Milestone 2: Crack Detection, Segmentation & Classification
===========================================================
Implements all Week 3 & 4 deliverables from the faculty specification:
- Infrastructure Image Preprocessing Engine (Module 4)
- Crack Detection Engine (Module 5)
- Crack Segmentation Engine (Module 6)
- Crack Type Classification Engine (Module 7)
- Crack Geometry & Measurement Engine (Module 9)
- AI Model Training & Evaluation Suite (Module 13)
"""

from Milestone_2.preprocessing_engine import PreprocessingPipeline
from Milestone_2.crack_detection import CrackDetectorYOLO
from Milestone_2.crack_segmentation import UNetCrackSegmentor
from Milestone_2.crack_classification import CrackTypeClassifier, CRACK_CATEGORIES
from Milestone_2.geometry_extraction import CrackGeometryEngine
from Milestone_2.evaluation import compute_segmentation_metrics, get_candidate_models_benchmark

__all__ = [
    "PreprocessingPipeline",
    "CrackDetectorYOLO",
    "UNetCrackSegmentor",
    "CrackTypeClassifier",
    "CRACK_CATEGORIES",
    "CrackGeometryEngine",
    "compute_segmentation_metrics",
    "get_candidate_models_benchmark",
]
