"""
Milestone 1: Public Dataset Catalog & Exploratory Data Analysis (EDA) Module
============================================================================
Implements PDF Section 6 Milestone 1 dataset tasks:
- Catalog metadata for 5 public benchmarks:
  SDNET2018, Concrete Crack Images, RDD2022, CrackForest (CFD), Crack500
- Exploratory data analysis (EDA) profiling:
  Sample distribution, defect classes, resolution profiles, and augmentation recommendations
"""

from Milestone_1.dataset_analysis.dataset_catalog import (
    DATASET_METADATA,
    get_all_dataset_metadata,
    get_dataset_by_key,
)
from Milestone_1.dataset_analysis.eda_analyzer import (
    generate_eda_report,
)

__all__ = [
    "DATASET_METADATA",
    "get_all_dataset_metadata",
    "get_dataset_by_key",
    "generate_eda_report",
]
