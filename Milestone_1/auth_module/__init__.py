"""
Milestone 1: Authentication & Role-Based Access Control (RBAC) Module
=====================================================================
Implements PDF Section 5 Module 1:
- User registration and login endpoints
- JWT token creation and decoding
- Direct bcrypt hashing with 72-byte truncation
- 5 User Roles: Civil Engineer, Infrastructure Inspector, Maintenance Engineer,
  Infrastructure Manager, Administrator
"""

from Milestone_1.auth_module.auth_routes import router as auth_router
from Milestone_1.auth_module.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)
from Milestone_1.auth_module.rbac import (
    get_current_user,
    require_roles,
    ROLE_CIVIL_ENGINEER,
    ROLE_INSPECTOR,
    ROLE_MAINTENANCE,
    ROLE_MANAGER,
    ROLE_ADMIN,
    ALL_ROLES,
)

__all__ = [
    "auth_router",
    "hash_password",
    "verify_password",
    "create_access_token",
    "decode_access_token",
    "get_current_user",
    "require_roles",
    "ROLE_CIVIL_ENGINEER",
    "ROLE_INSPECTOR",
    "ROLE_MAINTENANCE",
    "ROLE_MANAGER",
    "ROLE_ADMIN",
    "ALL_ROLES",
]
