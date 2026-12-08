"""Role-based access control, JWT authentication, and workflow constants for InfraScan."""

import base64
import hashlib
import hmac
import json
import time


ROLE_ADMIN = "admin"
ROLE_CIVIL_ENGINEER = "civil_engineer"
ROLE_INSPECTOR = "infrastructure_inspector"
ROLE_MAINTENANCE = "maintenance_engineer"
ROLE_MANAGER = "infrastructure_manager"

ALL_ROLES = (
    ROLE_INSPECTOR,
    ROLE_CIVIL_ENGINEER,
    ROLE_MAINTENANCE,
    ROLE_MANAGER,
    ROLE_ADMIN,
)

ALLOWED_ROLES = set(ALL_ROLES)

ROLE_DISPLAY_NAMES = {
    ROLE_INSPECTOR: "Infrastructure Inspector",
    ROLE_CIVIL_ENGINEER: "Civil Engineer",
    ROLE_MAINTENANCE: "Maintenance Engineer",
    ROLE_MANAGER: "Infrastructure Manager",
    ROLE_ADMIN: "Administrator",
}

ROLE_DASHBOARD_ENDPOINTS = {
    ROLE_INSPECTOR: "inspector_dashboard",
    ROLE_CIVIL_ENGINEER: "engineer_dashboard",
    ROLE_MAINTENANCE: "maintenance_dashboard",
    ROLE_MANAGER: "manager_dashboard",
    ROLE_ADMIN: "admin_dashboard",
}

ROLE_PERMISSIONS = {
    ROLE_CIVIL_ENGINEER: [
        "Analyze AI-generated damage results",
        "Review crack detection and segmentation",
        "Analyze crack geometry and severity",
        "Validate damage assessments",
        "Provide engineering and repair recommendations",
        "Generate engineering reports (PDF, CSV, Excel, JSON)",
    ],
    ROLE_INSPECTOR: [
        "Register infrastructure assets",
        "Manage assigned inspections",
        "Capture and upload infrastructure images",
        "Record GPS coordinates and inspection details",
        "Check image quality",
        "View AI analysis results",
        "Submit inspection reports",
    ],
    ROLE_MAINTENANCE: [
        "Create and manage maintenance work orders",
        "Schedule and assign repair activities",
        "Manage materials, equipment, and costs",
        "Track maintenance progress",
        "Upload repair photographs",
        "Verify repair completion",
    ],
    ROLE_MANAGER: [
        "Monitor all infrastructure assets",
        "Assign inspection tasks",
        "View damage maps and analytics",
        "Review engineering assessments",
        "Approve maintenance plans",
        "Monitor teams and maintenance activities",
        "Generate management reports (PDF, Excel)",
    ],
    ROLE_ADMIN: [
        "Manage users and accounts",
        "Assign roles and permissions",
        "Manage infrastructure data",
        "Manage AI models and versions",
        "Monitor system health and API performance",
        "Manage notifications, security, and system configurations",
    ],
}

INFRASTRUCTURE_TYPES = [
    "Road",
    "Bridge",
    "Building",
    "Tunnel",
    "Dam",
    "Concrete Structure",
    "Retaining Wall",
    "Industrial Structure",
    "Flyover",
    "Other",
]

ASSET_CONDITIONS = ["Good", "Fair", "Poor", "Critical"]

INSPECTION_STATUSES = [
    "Draft",
    "Submitted",
    "Under Review",
    "Validated",
    "Rejected",
    "Maintenance Assigned",
    "Completed",
]

ASSIGNMENT_STATUSES = ["Assigned", "In Progress", "Completed", "Cancelled"]

MAINTENANCE_STATUSES = ["Pending", "Scheduled", "In Progress", "Completed"]

MAINTENANCE_APPROVAL_STATUSES = [
    "Pending Approval",
    "Approved",
    "Revision Requested",
]

MAINTENANCE_PRIORITIES = [
    "Routine Monitoring",
    "Low",
    "Medium",
    "High",
    "Critical",
    "Urgent Engineering Review",
]


def get_role_label(role):
    """Return human-readable label for a role key."""
    if not role:
        return "Unknown"
    return ROLE_DISPLAY_NAMES.get(role, str(role).replace("_", " ").title())


def get_dashboard_endpoint(role):
    """Return the Flask endpoint name for a user's role-specific dashboard."""
    return ROLE_DASHBOARD_ENDPOINTS.get(role, "inspector_dashboard")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_jwt_token(user_id: int, username: str, role: str, secret_key: str, expires_in: int = 86400) -> str:
    """Create a signed HS256 JWT token for API authentication."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "iat": now,
        "exp": now + expires_in,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def verify_jwt_token(token: str, secret_key: str):
    """Verify an HS256 JWT token and return its payload dict or None."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None
