"""
Milestone 4: Infrastructure Inspection Dashboard Engine
=======================================================
Implements PDF Section 5 Module 17:
Aggregates operational telemetry for the 4 role-tailored dashboards:
- Inspector Dashboard: assigned field tasks, pending scans, completed history
- Civil Engineer Dashboard: measurements, severity distribution, AI reviews
- Infrastructure Manager Dashboard: portfolio health, urgent findings, trends
- Administrator Dashboard: user management, active models, system audit logs
"""

from Milestone_4.dashboards.dashboard_service import (
    get_inspector_dashboard,
    get_civil_engineer_dashboard,
    get_infrastructure_manager_dashboard,
    get_administrator_dashboard,
)

__all__ = [
    "get_inspector_dashboard",
    "get_civil_engineer_dashboard",
    "get_infrastructure_manager_dashboard",
    "get_administrator_dashboard",
]
