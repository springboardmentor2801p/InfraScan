"""
Milestone 4: Reporting, Testing, Integration & Deployment
=========================================================
Implements all Week 7 & 8 deliverables from the faculty specification:
- Infrastructure Inspection Dashboards (Module 17)
- Damage Visualization & Analysis Screen (Module 18)
- Automated Inspection Report Generation System (Module 19)
- Notification & Alert System (Module 20)
- Model Management & Versioning (Module 21)
- Final Integration, Testing & Deployment (Module 22)
"""

from Milestone_4.api_integration import app
from Milestone_4.dashboards import (
    get_inspector_dashboard,
    get_civil_engineer_dashboard,
    get_infrastructure_manager_dashboard,
    get_administrator_dashboard,
)
from Milestone_4.reporting_system import (
    generate_pdf_report,
    generate_excel_report,
    generate_csv_report,
)
from Milestone_4.notification_system import (
    create_system_alert,
    broadcast_alert_to_role,
    get_user_notifications,
    mark_notification_read,
    ALERT_LEVELS,
)
from Milestone_4.monitoring_logging import (
    check_system_health,
    get_audit_trail,
)

__all__ = [
    "app",
    "get_inspector_dashboard",
    "get_civil_engineer_dashboard",
    "get_infrastructure_manager_dashboard",
    "get_administrator_dashboard",
    "generate_pdf_report",
    "generate_excel_report",
    "generate_csv_report",
    "create_system_alert",
    "broadcast_alert_to_role",
    "get_user_notifications",
    "mark_notification_read",
    "ALERT_LEVELS",
    "check_system_health",
    "get_audit_trail",
]
