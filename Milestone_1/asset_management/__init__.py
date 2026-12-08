"""
Milestone 1: Infrastructure Asset & Inspection Management Module
================================================================
Implements PDF Section 5 Module 2:
- CRUD routes for 8 civil infrastructure asset types:
  Buildings, Bridges, Roads, Tunnels, Dams, Concrete structures,
  Retaining walls, Industrial structures
- Inspection lifecycle tracking: create, assign inspector, record findings,
  review status, and historical query routes
"""

from Milestone_1.asset_management.asset_routes import (
    router as asset_router,
    SUPPORTED_ASSET_TYPES,
)
from Milestone_1.asset_management.inspection_routes import (
    router as inspection_router,
)

__all__ = [
    "asset_router",
    "inspection_router",
    "SUPPORTED_ASSET_TYPES",
]
