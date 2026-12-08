"""
Milestone 1: Project Initialization, Dataset & Core Setup
=========================================================
Implements all Week 1 & 2 deliverables from the faculty specification:
- User Authentication & Role-Based Access (Module 1)
- Infrastructure Asset & Inspection Management (Module 2)
- Image Capture & Upload Module with Quality Pre-Flight (Module 3)
- Public Infrastructure Dataset Catalog & EDA Analyzer
"""

from Milestone_1.auth_module import auth_router
from Milestone_1.asset_management import asset_router, inspection_router
from Milestone_1.upload_validation import upload_router

__all__ = [
    "auth_router",
    "asset_router",
    "inspection_router",
    "upload_router",
]
