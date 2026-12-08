"""
Shared Sample & Seed Data Package for InfraScan
===============================================
Provides baseline database bootstrapping:
- 5 User accounts across all roles (Civil Engineer, Inspector, Maintenance Lead, Manager, Admin)
- 8 Infrastructure assets representing all target categories
- Initial model version registry entries
- Concrete texture synthesis utilities for verification and offline testing
"""

from shared.sample_data.seed_data import (
    seed_database,
    generate_synthetic_concrete_image,
    hash_password,
    verify_password,
)

__all__ = [
    "seed_database",
    "generate_synthetic_concrete_image",
    "hash_password",
    "verify_password",
]
