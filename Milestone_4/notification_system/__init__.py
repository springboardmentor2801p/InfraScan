"""
Milestone 4: Notification & Alert System Engine
===============================================
Implements PDF Section 5 Module 20:
Manages event-driven notifications across 5 alert levels:
- Informational, Low, Medium, High, Critical
- Handles role-targeted broadcasts, unread queries, and read receipt tracking
"""

from Milestone_4.notification_system.alert_service import (
    create_system_alert,
    broadcast_alert_to_role,
    get_user_notifications,
    mark_notification_read,
    ALERT_LEVELS,
)

__all__ = [
    "create_system_alert",
    "broadcast_alert_to_role",
    "get_user_notifications",
    "mark_notification_read",
    "ALERT_LEVELS",
]
