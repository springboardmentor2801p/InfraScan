"""
Milestone 3: Advanced Deep Learning Intelligence Engine
=======================================================
Implements PDF Section 5 Module 11:
Architectural foundation for advanced CNN and Vision Transformer damage models:
- ResNet-50 Feature Extractor
- Attention U-Net Semantic Segmentor
- SegFormer Hierarchical Vision Transformer Defect Classifier
- AdvancedModelZoo Benchmarking Suite
"""

from .models import (
    ResNet50FeatureExtractor,
    AttentionUNet,
    SegFormerDefectClassifier,
    AdvancedModelZoo
)

__all__ = [
    "ResNet50FeatureExtractor",
    "AttentionUNet",
    "SegFormerDefectClassifier",
    "AdvancedModelZoo"
]
