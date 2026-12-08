"""
Shared Configuration Package for InfraScan
==========================================
Provides environment variables, filesystem paths, and global application settings.
"""

from shared.config.settings import (
    settings,
    Settings,
    BASE_DIR,
    UPLOAD_DIR,
    REPORTS_DIR,
    SHARED_DIR,
)

__all__ = [
    "settings",
    "Settings",
    "BASE_DIR",
    "UPLOAD_DIR",
    "REPORTS_DIR",
    "SHARED_DIR",
]
