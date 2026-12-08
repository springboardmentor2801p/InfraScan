"""Central role and permission policy for InfraScan API routes."""
from typing import FrozenSet

from fastapi import Depends, HTTPException, status


OFFICIAL_ROLES = (
    "Civil Engineer",
    "Infrastructure Inspector",
    "Maintenance Engineer",
    "Infrastructure Manager",
    "Administrator",
)

PERMISSIONS = frozenset({
    "users.view", "users.create", "users.update", "users.deactivate", "roles.manage",
    "assets.view", "assets.create", "assets.update", "assets.delete",
    "inspections.view", "inspections.create", "inspections.update", "inspections.assign",
    "assignments.view_assigned",
    "images.upload", "analysis.view", "analysis.run",
    "engineering_review.view", "engineering_review.update",
    "reports.view", "reports.generate", "maintenance.view", "maintenance.create",
    "maintenance.update", "maintenance.assign", "dashboard.view", "analytics.view",
    "mapping.view", "audit_logs.view", "models.view", "models.manage", "system.health.view",
})

ROLE_PERMISSIONS: dict[str, FrozenSet[str]] = {
    "Civil Engineer": frozenset({
        "assets.view", "inspections.view", "analysis.view", "reports.view",
        "dashboard.view",
        "engineering_review.view", "engineering_review.update", "reports.generate",
    }),
    "Infrastructure Inspector": frozenset({
        "assets.view", "assets.create", "inspections.view", "inspections.create", "inspections.update",
        "images.upload", "assignments.view_assigned", "analysis.view", "analysis.run",
        "dashboard.view", "reports.generate",
    }),
    "Maintenance Engineer": frozenset({
        "assets.view", "inspections.view",
        "maintenance.view", "maintenance.create", "dashboard.view",
        "maintenance.update", "maintenance.assign",
    }),
    "Infrastructure Manager": frozenset({
        "assets.view", "inspections.view", "analysis.view", "reports.view",
        "maintenance.view", "dashboard.view", "analytics.view", "mapping.view",
        "inspections.assign", "maintenance.create",
        "maintenance.assign", "engineering_review.view", "reports.generate",
    }),
    # Administrators manage the platform but do not upload inspection or repair photos.
    "Administrator": frozenset(PERMISSIONS - {"images.upload"}),
    # The existing Viewer role has no official equivalent. Keep its compatibility
    # policy minimal until account owners explicitly reassign it.
    "Legacy Viewer": frozenset({"assets.view"}),
    "Legacy Reviewer": frozenset({
        "assets.view", "inspections.view", "analysis.view", "engineering_review.view",
        "reports.view",
    }),
}

_ROLE_LOOKUP = {role.casefold(): role for role in (*OFFICIAL_ROLES, "Legacy Viewer", "Legacy Reviewer")}
_ROLE_ALIASES = {
    "admin": "Administrator",
    "administrator": "Administrator",
    "inspector": "Infrastructure Inspector",
    "viewer": "Legacy Viewer",
    "reviewer": "Legacy Reviewer",
}


def canonical_role(role: str | None) -> str | None:
    value = str(role or "").strip().casefold()
    return _ROLE_ALIASES.get(value, _ROLE_LOOKUP.get(value))


def permissions_for_role(role: str | None) -> FrozenSet[str]:
    canonical = canonical_role(role)
    return ROLE_PERMISSIONS.get(canonical or "", frozenset())


def has_permission(user, permission: str) -> bool:
    return permission in permissions_for_role(getattr(user, "role", None))


def require_permission(permission: str):
    if permission not in PERMISSIONS:
        raise ValueError(f"Unknown InfraScan permission: {permission}")
    from auth_dependencies import get_current_user

    def check(current_user=Depends(get_current_user)):
        if not has_permission(current_user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission required: {permission}",
            )
        return current_user

    check.__name__ = f"require_{permission.replace('.', '_')}"
    return check
