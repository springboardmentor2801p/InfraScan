"""
Milestone 2: AI Model Evaluation & Metric Calculation Suite
===========================================================
Implements PDF Section 5 Module 13 & Section 9:
- Detection Metrics: Precision, Recall, F1-score, mAP@50, mAP@50:95
- Segmentation Metrics: Dice Similarity Coefficient, IoU (Jaccard Index),
  Pixel Accuracy, Boundary F1-score
- Multi-model evaluation benchmark comparison matrix
"""

from Milestone_2.evaluation.metrics_calculator import (
    compute_segmentation_metrics,
    get_candidate_models_benchmark,
)

__all__ = [
    "compute_segmentation_metrics",
    "get_candidate_models_benchmark",
]
