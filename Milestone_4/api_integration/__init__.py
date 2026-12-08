"""
Milestone 4: Unified FastAPI Application Gateway
================================================
Implements PDF Section 5 Module 22:
Central REST API gateway that mounts all 22 modules, authentication,
inspection management, end-to-end AI analysis, geospatial routing,
reporting endpoints, and static image storage.
"""

from Milestone_4.api_integration.main import app

__all__ = [
    "app",
]
