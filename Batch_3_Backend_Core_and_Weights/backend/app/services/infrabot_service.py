"""
Isolated optional InfraBot assistant service.
Never imports or mutates core SQLAlchemy database tables, AI inference pipelines,
authentication state, inspections, or maintenance workflows.
"""
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from app.config import ENABLE_INFRABOT, INFRABOT_MODEL, INFRABOT_PROVIDER

STATE_FILE = Path(__file__).resolve().parent.parent / "infrabot_state.json"
_runtime_enabled: Optional[bool] = None

ROLE_DISPLAY_NAMES = {
    "CIVIL_ENGINEER": "Civil Engineer",
    "INSPECTOR": "Infrastructure Inspector",
    "MAINTENANCE_ENGINEER": "Maintenance Engineer",
    "MANAGER": "Infrastructure Manager",
    "ADMIN": "Administrator",
}

ROLE_DEFAULT_SUGGESTIONS: Dict[str, List[str]] = {
    "CIVIL_ENGINEER": [
        "Explain PE engineering review workflow",
        "Show ACI 224R-01 crack width limits",
        "Explain asset-aware model routing",
        "How does Grad-CAM work?",
    ],
    "INSPECTOR": [
        "Explain the Inspector's complete inspection workflow",
        "What image quality checks are performed?",
        "Explain asset-aware model routing",
        "Explain crack geometry & scale calibration",
    ],
    "MAINTENANCE_ENGINEER": [
        "Explain Maintenance Engineer responsibilities",
        "How do work orders and repair photos work?",
        "Show ACI 224R-01 crack width limits",
        "What can I access in my current role?",
    ],
    "MANAGER": [
        "Explain Infrastructure Manager responsibilities",
        "Summarize the 5 RBAC roles",
        "Explain damage progression and reports",
        "Explain asset-aware model routing",
    ],
    "ADMIN": [
        "Explain Administrator permissions and audit health",
        "How does AI Model Registry promote & rollback work?",
        "Summarize the 5 RBAC roles",
        "Explain model architectures and metrics",
    ],
}

_PURE_GREETING_TOKENS: Set[str] = {
    "hi", "hlo", "helo", "hello", "hey", "hy", "hola", "namaste",
    "howdy", "yo", "sup", "gm", "greetings",
}
_GREETING_PHRASES: Tuple[str, ...] = (
    "good morning", "good afternoon", "good evening", "how are you",
    "whats up", "what's up", "hi there", "hello there", "hey there",
    "hlo infrabot", "hi infrabot", "hello infrabot",
)
_THANKS_TOKENS: Set[str] = {
    "thanks", "thankyou", "thx", "ty", "bye", "goodbye", "ok", "okay", "cool",
}
_THANKS_PHRASES: Tuple[str, ...] = (
    "thank you", "thanks a lot", "see you", "got it", "sounds good",
)


def _load_runtime_enabled() -> bool:
    global _runtime_enabled
    if _runtime_enabled is not None:
        return _runtime_enabled
    try:
        if STATE_FILE.exists():
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("enabled"), bool):
                _runtime_enabled = data["enabled"]
                return _runtime_enabled
    except Exception:
        pass
    _runtime_enabled = True
    return _runtime_enabled


def set_runtime_enabled(enabled: bool) -> bool:
    global _runtime_enabled
    _runtime_enabled = bool(enabled)
    try:
        STATE_FILE.write_text(json.dumps({"enabled": _runtime_enabled}), encoding="utf-8")
    except Exception:
        pass
    return _runtime_enabled


def _resolve_provider_and_key() -> tuple[str, str]:
    api_key = (
        os.getenv("INFRABOT_API_KEY")
        or os.getenv("GEMINI_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or ""
    ).strip()
    if not api_key:
        return ("none", "")
    if INFRABOT_PROVIDER in ("gemini", "openai"):
        return (INFRABOT_PROVIDER, api_key)
    if os.getenv("GEMINI_API_KEY") or api_key.startswith("AIza"):
        return ("gemini", api_key)
    return ("openai", api_key)


def get_status() -> Dict[str, Any]:
    env_enabled = bool(ENABLE_INFRABOT)
    runtime_enabled = _load_runtime_enabled() if env_enabled else False
    effective_enabled = env_enabled and runtime_enabled
    provider, key = _resolve_provider_and_key()
    llm_configured = bool(key)
    default_model = INFRABOT_MODEL or (
        "gemini-2.0-flash" if provider == "gemini" else ("gpt-4o-mini" if provider == "openai" else "offline-guidance")
    )

    if not env_enabled:
        mode = "disabled"
        msg = "InfraBot is disabled via ENABLE_INFRABOT=false. Core InfraScan features operate normally."
    elif not runtime_enabled:
        mode = "disabled"
        msg = "InfraBot is paused by Administrator toggle. Core InfraScan features operate normally."
    elif llm_configured:
        mode = "llm"
        msg = f"InfraBot connected ({provider}: {default_model})."
    else:
        mode = "offline-guidance"
        msg = "Local verified InfraScan documentation mode active (external LLM optional)."

    return {
        "enabled": effective_enabled,
        "env_enabled": env_enabled,
        "runtime_enabled": runtime_enabled,
        "llm_configured": llm_configured,
        "provider": provider,
        "model": default_model,
        "mode": mode,
        "message": msg,
    }


def _normalize_text(text: str) -> str:
    lowered = (text or "").lower().replace("’", "'")
    lowered = re.sub(r"[^a-z0-9\-\./'\s]", " ", lowered)
    return re.sub(r"\s+", " ", lowered).strip()


def _tokenize(normalized: str) -> Set[str]:
    # Extract alphanumeric tokens while keeping compound identifiers like grad-cam or 224r-01
    raw_tokens = re.findall(r"[a-z0-9]+(?:[\-/\.][a-z0-9]+)*", normalized)
    tokens: Set[str] = set()
    for tok in raw_tokens:
        tokens.add(tok)
        for sub in re.split(r"[\-/\.]+", tok):
            if sub:
                tokens.add(sub)
    return tokens


def _has_phrase(normalized: str, phrase: str) -> bool:
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", normalized))


def _role_label(user_role: str) -> str:
    norm = (user_role or "").upper().strip()
    return ROLE_DISPLAY_NAMES.get(norm, norm or "Authenticated User")


def _role_suggestions(user_role: str) -> List[str]:
    norm = (user_role or "").upper().strip()
    return ROLE_DEFAULT_SUGGESTIONS.get(norm, ROLE_DEFAULT_SUGGESTIONS["CIVIL_ENGINEER"])


def _is_imperative_action_request(normalized: str, tokens: Set[str]) -> bool:
    # Informational phrasing ("how do i ...", "what can ...", "explain ...") is a question, not a mutation command
    if any(_has_phrase(normalized, q) for q in (
        "how do", "how does", "how can", "how to", "what is", "what are", "who can", "explain", "describe", "tell me", "show me", "can an", "can a",
    )) or normalized.endswith("?"):
        # Still check explicit imperative requests like "can you delete asset 1?" or "please approve inspection 2"
        if not any(_has_phrase(normalized, p) for p in (
            "can you approve", "can you delete", "can you promote", "can you rollback", "can you create", "can you assign", "can you update",
            "please approve", "please delete", "please promote", "please rollback", "please create", "please assign", "please update",
        )):
            return False

    action_phrases = (
        "approve inspection", "sign off inspection", "delete asset", "delete task", "delete user",
        "create user", "create asset", "create work order", "promote model", "rollback model",
        "roll back model", "validate model", "change role", "update role", "run inference",
    )
    if any(_has_phrase(normalized, p) for p in action_phrases):
        return True

    imperative_starts = ("approve ", "delete ", "promote ", "rollback ", "create ", "assign ", "update ")
    target_nouns = {"inspection", "asset", "model", "user", "role", "task", "order"}
    return normalized.startswith(imperative_starts) and bool(tokens & target_nouns)


# Weighted keyword/phrase intent rules: higher total score wins; tie-breaker favors more specific technical topics.
_INTENT_RULES: List[Tuple[str, Dict[str, int], Dict[str, int]]] = [
    (
        "inspector_workflow",
        {
            "complete inspection workflow": 8,
            "inspector workflow": 8,
            "inspection workflow": 7,
            "field inspection workflow": 8,
            "field workflow": 6,
            "inspection process": 6,
            "step by step inspection": 7,
            "how to inspect": 6,
            "run an inspection": 6,
            "perform an inspection": 6,
            "field capture": 5,
            "submit inspection": 5,
            "inspection steps": 6,
        },
        {"workflow": 3, "inspect": 2, "inspection": 2, "inspector": 2, "upload": 2, "capture": 2, "submit": 2, "steps": 2},
    ),
    (
        "engineering_review",
        {
            "engineering review": 8,
            "pe review": 8,
            "pe sign-off": 8,
            "pe sign off": 8,
            "sign off": 6,
            "sign-off": 6,
            "review queue": 6,
            "review workflow": 7,
            "approve inspection": 6,
            "validate assessment": 6,
        },
        {"pe": 3, "review": 2, "reviewed": 2, "signoff": 5, "approval": 2},
    ),
    (
        "asset_aware_routing",
        {
            "asset-aware": 8,
            "asset aware": 8,
            "model routing": 8,
            "domain routing": 8,
            "road vs": 6,
            "roads vs": 6,
            "bridge vs": 6,
            "which model": 6,
            "how are models selected": 7,
            "auto routing": 7,
            "multi-domain": 6,
        },
        {"routing": 6, "route": 5, "routed": 5, "dispatch": 4, "dispatched": 4, "rdd2022": 4, "d00": 5, "d10": 5, "d20": 5, "d40": 5, "d44": 5},
    ),
    (
        "model_registry",
        {
            "model registry": 9,
            "ai model registry": 9,
            "promote model": 8,
            "model promotion": 8,
            "rollback model": 8,
            "model rollback": 8,
            "validate candidate": 8,
            "candidate model": 6,
        },
        {"registry": 7, "promote": 6, "promoted": 6, "promotion": 6, "rollback": 7, "archived": 4, "candidate": 4},
    ),
    (
        "gradcam_xai",
        {
            "grad-cam": 9,
            "grad cam": 9,
            "explainable ai": 8,
            "saliency map": 7,
            "receptive field": 6,
            "activation map": 7,
        },
        {"gradcam": 9, "xai": 8, "heatmap": 7, "heatmaps": 7, "saliency": 7, "explainability": 7, "attribution": 5},
    ),
    (
        "aci_guidance",
        {
            "aci 224r-01": 10,
            "aci 224r": 10,
            "crack width limit": 8,
            "crack width limits": 8,
            "width limit": 7,
            "width limits": 7,
            "severity threshold": 7,
            "severity thresholds": 7,
            "severity criteria": 7,
            "preliminary severity": 6,
        },
        {"aci": 8, "224r": 9, "224r-01": 9, "severity": 4, "threshold": 4, "thresholds": 4, "hairline": 5, "allowable": 5},
    ),
    (
        "crack_geometry",
        {
            "crack geometry": 9,
            "forensic geometry": 9,
            "distance transform": 8,
            "scale calibration": 8,
            "optical calibration": 8,
            "crack width": 5,
            "crack length": 6,
            "crack density": 6,
            "branching nodes": 7,
            "dominant angle": 6,
            "mm/px": 7,
            "uncalibrated mode": 7,
        },
        {"geometry": 7, "skeleton": 7, "skeletonization": 8, "calibrate": 6, "calibrated": 6, "calibration": 6, "uncalibrated": 6, "branching": 5, "orientation": 5, "px": 3},
    ),
    (
        "model_architecture",
        {
            "model architecture": 8,
            "model architectures": 8,
            "model metrics": 7,
            "evaluation metrics": 7,
            "4-stage cnn": 7,
            "binary classifier": 6,
            "semantic segmentation": 6,
            "bounding box": 5,
        },
        {"architecture": 7, "architectures": 7, "resnet18": 7, "resnet": 6, "crackunet": 7, "unet": 6, "yolov8": 6, "yolov8n": 6, "yolo": 5, "sdnet2018": 6, "sdnet": 5, "crackseg": 6, "ccss": 5, "miou": 6, "dice": 6, "roc": 4, "accuracy": 4, "metrics": 4},
    ),
    (
        "image_quality_preprocessing",
        {
            "image quality": 8,
            "quality check": 7,
            "quality assessment": 8,
            "image preprocessing": 8,
            "shadow reduction": 7,
            "perspective correction": 7,
            "duplicate check": 6,
            "laplacian variance": 7,
        },
        {"quality": 4, "blur": 6, "blurry": 6, "laplacian": 7, "luminance": 6, "preprocess": 6, "preprocessing": 6, "exif": 6, "clahe": 6, "phash": 6, "tiling": 5},
    ),
    (
        "maintenance_workflow",
        {
            "work order": 7,
            "work orders": 7,
            "repair photo": 7,
            "repair photos": 7,
            "maintenance workflow": 8,
            "maintenance lifecycle": 8,
            "post-repair": 6,
            "actual cost": 5,
        },
        {"repair": 4, "repairs": 4, "remediation": 5, "materials": 3, "equipment": 3},
    ),
    (
        "reports_progression_map",
        {
            "inspection report": 7,
            "inspection reports": 7,
            "export report": 7,
            "damage progression": 8,
            "historical comparison": 7,
            "geospatial map": 8,
            "geospatial damage map": 8,
            "damage analytics": 7,
        },
        {"report": 4, "reports": 4, "export": 5, "pdf": 5, "csv": 5, "progression": 6, "geospatial": 6, "analytics": 4, "baseline": 3},
    ),
    (
        "role_civil_engineer",
        {
            "civil engineer": 8,
            "dr marcus vance": 8,
            "marcus vance": 8,
            "licensed pe": 6,
            "civil engineer responsibilities": 9,
            "civil engineer role": 9,
        },
        {"civil": 3},
    ),
    (
        "role_inspector",
        {
            "infrastructure inspector": 8,
            "inspector role": 8,
            "inspector permissions": 9,
            "inspector responsibilities": 9,
            "what can inspector": 8,
            "what does inspector": 8,
            "sarah lin": 8,
        },
        {"inspector": 4},
    ),
    (
        "role_maintenance_engineer",
        {
            "maintenance engineer": 9,
            "maintenance role": 8,
            "maintenance permissions": 9,
            "maintenance responsibilities": 9,
            "carlos rodriguez": 8,
        },
        {"maintenance": 3},
    ),
    (
        "role_manager",
        {
            "infrastructure manager": 9,
            "manager role": 8,
            "manager permissions": 9,
            "manager responsibilities": 9,
            "elena rostova": 8,
            "assign inspection": 6,
            "assign inspections": 6,
        },
        {"manager": 5},
    ),
    (
        "role_admin",
        {
            "system administrator": 9,
            "administrator role": 8,
            "admin role": 8,
            "admin permissions": 9,
            "admin responsibilities": 9,
            "david chen": 8,
            "audit & system health": 8,
            "audit system health": 8,
            "user management": 6,
            "role governance": 6,
        },
        {"administrator": 6, "admin": 5, "audit": 5, "telemetry": 4},
    ),
    (
        "rbac_overview",
        {
            "five roles": 8,
            "5 roles": 8,
            "all roles": 8,
            "role permissions": 7,
            "five-role": 8,
            "compare roles": 8,
            "current role": 7,
            "my role": 7,
            "what can i access": 8,
        },
        {"rbac": 8, "roles": 6, "role": 4, "permissions": 5},
    ),
    (
        "general_help",
        {
            "what can you do": 8,
            "how can you help": 8,
            "who are you": 8,
            "what are you": 8,
            "what is infrabot": 8,
            "what is infrascan": 8,
            "about infrascan": 8,
            "how does infrascan work": 8,
            "what modules": 6,
            "what features": 6,
        },
        {"help": 5, "overview": 5, "capabilities": 5, "modules": 4, "infrascan": 2, "infrabot": 2},
    ),
]


def _classify_intent(message: str) -> str:
    normalized = _normalize_text(message)
    if not normalized:
        return "empty"
    tokens = _tokenize(normalized)

    if _is_imperative_action_request(normalized, tokens):
        return "readonly_action_guard"

    best_intent = "unknown"
    best_score = 0
    for intent_name, phrase_weights, token_weights in _INTENT_RULES:
        score = 0
        for phrase, weight in phrase_weights.items():
            if _has_phrase(normalized, phrase):
                score += weight
        for tok, weight in token_weights.items():
            if tok in tokens:
                score += weight
        if score > best_score:
            best_score = score
            best_intent = intent_name

    # Pure greetings / conversational small talk only win when no specific domain intent scored meaningfully
    is_greeting = bool(tokens & _PURE_GREETING_TOKENS) or any(_has_phrase(normalized, p) for p in _GREETING_PHRASES)
    is_thanks = bool(tokens & _THANKS_TOKENS) or any(_has_phrase(normalized, p) for p in _THANKS_PHRASES)

    if best_score < 4:
        if is_greeting:
            return "greeting"
        if is_thanks:
            return "thanks_bye"
        if best_score == 0:
            return "unknown"

    # Special safeguard: if someone writes "role" + specific "maintenance" -> prefer role_maintenance_engineer unless "work order"/"photo" also asked
    if best_intent == "unknown":
        return "unknown"
    return best_intent


def _role_access_note(user_role: str, intent: str) -> str:
    role = (user_role or "").upper().strip()
    if intent == "engineering_review" and role not in ("CIVIL_ENGINEER", "ADMIN"):
        return (
            f"\n\nAccess Note ({_role_label(role)}): Performing PE review sign-off "
            f"(PUT /api/inspections/{{id}}/review) is restricted to Civil Engineers and Administrators."
        )
    if intent == "model_registry":
        if role == "CIVIL_ENGINEER":
            return (
                "\n\nAccess Note (Civil Engineer): You have read-only access to the AI Model Registry tab; "
                "validating, promoting, and rolling back models are Administrator-only actions."
            )
        if role != "ADMIN":
            return (
                f"\n\nAccess Note ({_role_label(role)}): AI Model Registry is hidden for your role; "
                "read-only viewing is available to Civil Engineers, and model Validate/Promote/Rollback require Administrator access."
            )
    if intent in ("inspector_workflow", "image_quality_preprocessing") and role in ("MAINTENANCE_ENGINEER", "MANAGER"):
        return (
            f"\n\nAccess Note ({_role_label(role)}): The Inspection Workspace module is restricted to "
            "Infrastructure Inspectors, Civil Engineers, and Administrators."
        )
    if intent == "role_admin" and role != "ADMIN":
        return (
            f"\n\nAccess Note ({_role_label(role)}): User Governance and Audit & System Health are strictly Administrator-only."
        )
    return ""


def _build_offline_response(message: str, user_role: str, context: Dict[str, Any]) -> Tuple[str, str, List[str], bool]:
    """
    Returns (intent, reply_text, suggestions, needs_external_llm).
    """
    role_norm = (user_role or "").upper().strip()
    role_name = _role_label(role_norm)
    asset_name = context.get("assetName")
    active_tab = context.get("activeTab")
    intent = _classify_intent(message)
    ctx_suffix = f" (Current view: {active_tab}" + (f", asset: {asset_name}" if asset_name else "") + ")" if active_tab else ""

    if intent == "greeting":
        text = (
            f"Hello! Welcome to InfraScan{ctx_suffix}.\n"
            f"You are signed in as {role_name}, and I am InfraBot — your optional, read-only guide for InfraScan workflows, "
            "role permissions, asset-aware AI routing, ACI 224R-01 guidance, Grad-CAM explainability, and model registry rules.\n"
            "How can I help you today?"
        )
        return intent, text, _role_suggestions(role_norm), False

    if intent == "thanks_bye":
        text = (
            "You're welcome! Let me know anytime if you need help with InfraScan workflows, role permissions, "
            "ACI 224R-01 criteria, or AI model behavior."
        )
        return intent, text, _role_suggestions(role_norm), False

    if intent == "general_help":
        text = (
            f"InfraScan is an AI-powered crack and damage assessment platform for civil infrastructure{ctx_suffix}. "
            f"As an optional read-only assistant for your {role_name} session, I can immediately answer questions about:\n"
            "• Role permissions & dashboards across all 5 roles (Civil Engineer, Inspector, Maintenance Engineer, Manager, Administrator)\n"
            "• Step-by-step field inspection workflow, image quality checks, & PE engineering review\n"
            "• Asset-aware AI routing (Roads -> RDD2022 YOLOv8n vs. Civil Concrete -> General YOLOv8n + CrackUNet + ResNet18)\n"
            "• Model architectures & verified holdout metrics, Grad-CAM heatmaps, and Model Registry governance\n"
            "• Crack geometry extraction, optical calibration (mm/px vs. px), and ACI 224R-01 guidance"
        )
        return intent, text, _role_suggestions(role_norm), False

    if intent == "readonly_action_guard":
        text = (
            f"Read-Only Safety Notice: InfraBot is strictly read-only and cannot modify database records, approve PE reviews, "
            "create work orders, delete assets, or promote/rollback AI models.\n"
            f"Your current role is {role_name}. Use the permitted InfraScan module directly in the workspace "
            "(for example: Civil Engineers approve inspections in Inspection Workspace -> PE Review; "
            "Administrators promote/rollback models in AI Model Registry and manage users on the Admin Role Dashboard)."
        )
        return intent, text, ["Summarize the 5 RBAC roles", "Explain PE engineering review workflow", "How does Model Registry work?"], False

    if intent == "inspector_workflow":
        text = (
            "Infrastructure Inspector Complete Inspection Workflow in InfraScan:\n"
            "1. Review Assignments (Role Dashboard): Check pending scheduled inspections assigned by an Infrastructure Manager or Civil Engineer (with target due date & priority).\n"
            "2. Register Asset if Missing (Asset Inventory): Inspectors can create new infrastructure assets (POST /api/assets) with infrastructure type, GPS coordinates, and material, but cannot edit or delete existing assets.\n"
            "3. Upload & Validate Image Quality (Inspection Workspace): Upload a field photo (JPEG/PNG/WebP, up to 15 MB). InfraScan runs EXIF orientation correction, perceptual-hash duplicate detection, and ImageQualityAssessment (min 200x200 px, blur variance >= 85 recommended / < 40 rejected, luminance 30-240, RMS contrast).\n"
            "4. Run Asset-Aware AI Inference: Trigger POST /api/ai/infer. Roads route to RDD2022 YOLOv8n (D00/D10/D20/D40/D44); bridges, tunnels, walls, buildings, and dams route to General Civil Crack YOLOv8n + CrackUNet segmentation + ResNet18 binary classifier + Grad-CAM saliency + centerline geometry.\n"
            "5. Calibration & Forensic Tags: Supply an optional physical mm/px scale calibration factor (otherwise geometry stays in uncalibrated px units), add field notes, and record manual forensic tags (e.g., spalling, corrosion, exposed rebar, delamination — human observations, not automated AI classes).\n"
            "6. Submit for PE Sign-Off (POST /api/inspections): Submitted scans enter 'Review-Required' / 'Pending Review' status so a licensed Civil Engineer can verify and approve them."
            + _role_access_note(role_norm, intent)
        )
        return intent, text, ["What are Inspector permissions?", "What image quality checks are performed?", "Explain PE engineering review workflow"], False

    if intent == "engineering_review":
        text = (
            "Civil Engineering Review (PE Sign-Off) Workflow:\n"
            "• Who Can Sign Off: Only licensed Civil Engineers (CIVIL_ENGINEER) and Administrators (ADMIN) can submit PE reviews via PUT /api/inspections/{id}/review.\n"
            "• What Is Verified: In the Inspection Workspace / Engineering Review Queue, the reviewer examines YOLO detections, CrackUNet masks, Grad-CAM attribution, calibrated (mm) or uncalibrated (px) crack geometry, preliminary severity, and field notes.\n"
            "• Outcome: The reviewer confirms or overrides overall_severity and maintenance_priority, records engineer_review_notes, and stamps Approved (or requests revision). Approving marks the inspection 'Completed' with reviewer identity/timestamp and generates a PE Sign-off notification."
            + _role_access_note(role_norm, intent)
        )
        return intent, text, ["Explain Civil Engineer responsibilities", "Show ACI 224R-01 crack width limits", "How does Grad-CAM work?"], False

    if intent == "aci_guidance":
        text = (
            "ACI 224R-01 Reference & InfraScan Severity Assessment:\n"
            "• ACI 224R-01 Crack Width Reference Bands (when calibrated in mm):\n"
            "  - Hairline (< 0.1 mm): Normal / Routine monitoring\n"
            "  - Narrow (0.1 - 0.3 mm): Minor / Moderate exposure watch\n"
            "  - Medium (0.3 - 0.7 mm): Moderate to Severe deterioration\n"
            "  - Wide (>= 1.0 mm): Severe to Critical structural concern\n"
            "• Automated Pipeline Rules (geometry.py):\n"
            "  - Calibrated mode (positive mm/px scale provided): Low (< 0.35 mm), Medium (0.35 - < 1.0 mm), High (1.0 - < 2.5 mm), Critical (>= 2.5 mm max width; Workspace highlights > 3.0 mm).\n"
            "  - Uncalibrated mode (no scale bar): Severity uses scale-independent crack surface density % (Low < 1.0%, Medium < 5.0%, High < 15.0%, Critical >= 15.0%; Workspace flags > 16.0 px critical width cue).\n"
            "• Important: Automated ratings are preliminary and require licensed Civil Engineer verification."
        )
        return intent, text, ["Explain crack geometry & scale calibration", "Explain PE engineering review workflow", "How does Grad-CAM work?"], False

    if intent == "crack_geometry":
        text = (
            "Crack Geometry Extraction & Scale Calibration in InfraScan:\n"
            "• Skeletonization & Width (geometry.py): The U-Net binary mask undergoes morphological thinning into a 1-pixel centerline skeleton to measure arc-length (length_px), while OpenCV Euclidean distance transform along the skeleton extracts mean_width_px and 98th-percentile max_width_px.\n"
            "• Pattern & Branching: cv2.fitEllipse computes dominant_angle to classify Vertical, Horizontal/Longitudinal, Diagonal/Shear, or Alligator/Map cracking (when > 4 bounding boxes & low aspect ratio). 8-neighbor skeleton connectivity counts branching_count, and crack_density_pct measures crack-to-surface pixel ratio.\n"
            "• Calibrated vs. Uncalibrated Units: Physical mm and mm² values are computed ONLY when an engineer supplies a positive optical pixel_scale_mm (mm/px); otherwise InfraScan outputs exact pixel geometry (px) with metric mm fields set to null."
        )
        return intent, text, ["Show ACI 224R-01 crack width limits", "Explain model architectures and metrics", "How does Grad-CAM work?"], False

    if intent == "asset_aware_routing":
        text = (
            "Asset-Aware AI Model Routing in InfraScan:\n"
            "• Roads & Pavements (Roads, Asphalt, Highways, Streets) -> Dispatches RDD2022 YOLOv8n (rdd2022_yolov8n_production.pt) for 5 road distress classes: D00 (Longitudinal Crack), D10 (Transverse Crack), D20 (Alligator Crack), D44 (Other Corruption), and D40 (Pothole), alongside CrackUNet (crackseg_unet_production.pth) and ResNet18 Classifier (Pavements domain).\n"
            "• Structural Concrete Assets (Bridges, Tunnels, Concrete/Retaining Walls, Buildings, Dams & Industrial) -> Dispatches General Civil Crack YOLOv8n (experimental_crack_yolov8n_baseline.pt) + CrackUNet (crackseg_unet_production.pth) + ResNet18 Classifier (resnet18_sdnet_production.pth, Decks/Walls domain).\n"
            "• Forensic Boundary: Spalling, corrosion, exposed rebar, delamination, and water seepage remain human inspector forensic observation tags rather than autonomous AI classes."
        )
        return intent, text, ["Explain model architectures and metrics", "How does Model Registry work?", "Explain crack geometry & scale calibration"], False

    if intent == "model_architecture":
        text = (
            "InfraScan AI Models & Verified Holdout Test Metrics (evaluation_results.json):\n"
            "• ResNet18 Classifier (resnet18_sdnet_production.pth, 11.18M params, 128x128 RGB): Binary Crack vs. Non-Cracked on SDNET2018 (8,417 test samples) — 90.38% accuracy, 66.02% precision, 75.04% recall, 70.24% crack F1, 91.97% ROC-AUC.\n"
            "• 4-Stage CNN Baseline (sdnet_classifier_production.pth, 504K params): 74.69% accuracy, 26.75% crack F1 on 8,417 test samples (Production rollback baseline).\n"
            "• CrackUNet (crackseg_unet_production.pth, 482K params, 256x256 RGB): Encoder-decoder with skip connections; 28.71% mIoU, 39.07% Dice, 41.58% F1 on 1,695 CrackSeg test pairs (Production). (CCSS Road U-Net: 18.74% mIoU, 28.38% Dice on 226 test pairs).\n"
            "• YOLOv8n Detectors (3.15M params): General Civil YOLOv8n (3.99% mAP@50 on 1,695 contour boxes); RDD2022 YOLOv8n Production (64.13% precision, 1.70% recall, 0.81% mAP@50 on 5,758 test images); RDD2022 Finetuned v2.1 Candidate (23.37% precision, 25.88% recall, 16.75% mAP@50).\n"
            "• Strict Separation: Classifiers output patch-level crack probability only, U-Net generates pixel masks, and YOLO bounding boxes are kept strictly separate from U-Net contours."
        )
        return intent, text, ["Explain asset-aware model routing", "How does Grad-CAM work?", "How does Model Registry work?"], False

    if intent == "gradcam_xai":
        text = (
            "Explainable AI (Grad-CAM) in InfraScan:\n"
            "• Mechanism: GradCAMExplainer hooks forward activations and full backward gradients on ResNet18's target Conv2d layer (128x128 RGB input), averages gradients per channel to weight activations, applies ReLU, and bilinearly upsamples to image dimensions.\n"
            "• Visual & Quantitative Outputs: Blends a JET heatmap overlay (65% original image + 35% heatmap) and reports target_class, focus_region sector (e.g., Upper-Left Sector), peak_coords (x, y), salient_area_pct (area with normalized activation >= 0.60), and an attribution summary so Civil Engineers can verify model focus before PE sign-off."
        )
        return intent, text, ["Explain PE engineering review workflow", "Explain model architectures and metrics", "Show ACI 224R-01 crack width limits"], False

    if intent == "model_registry":
        text = (
            "AI Model Registry & Governance in InfraScan:\n"
            "• Registry Tracking: Displays verified models (ResNet18, 4-Stage CNN, CrackUNet, CCSS U-Net, General YOLOv8n, RDD2022 YOLOv8n v2.0 & Finetuned v2.1) with dataset splits, mAP@50/Accuracy, Dice, F1, inference latency, and status (Candidate, Validated, Production, Archived).\n"
            "• Governance Actions (Administrator Only): Admins can Validate a Candidate with verified non-zero metrics (POST /api/ai/models/{id}/validate), Promote a Validated/Archived model to Production while archiving the previous Production model for that task (POST /api/ai/models/{id}/promote), or Rollback (POST /api/ai/models/{id}/rollback). Every state transition writes an AuditLog entry."
            + _role_access_note(role_norm, intent)
        )
        return intent, text, ["Explain model architectures and metrics", "Explain Administrator permissions", "Explain asset-aware model routing"], False

    if intent == "image_quality_preprocessing":
        text = (
            "Image Quality Assessment & Non-Destructive Preprocessing:\n"
            "• Quality Gate (ImageQualityAssessment): Validates JPEG/PNG/WebP format, minimum resolution (200x200 px up to 8192 px), sharpness via Laplacian variance (>= 85 good, 40-85 warning, < 40 critical blur rejection), luminance (30-240), and RMS contrast (> 22 recommended).\n"
            "• Non-Destructive Preprocessing: Corrects EXIF orientation, checks perceptual-hash (pHash) duplicates, and supports optional ROI crop, rotation, perspective rectification, shadow reduction, CLAHE enhancement preview, and 512x512 tiling without modifying original files on disk."
            + _role_access_note(role_norm, intent)
        )
        return intent, text, ["Explain the Inspector's complete inspection workflow", "Explain crack geometry & scale calibration"], False

    if intent == "maintenance_workflow":
        text = (
            "Maintenance & Work Orders Lifecycle in InfraScan:\n"
            "• Creation & Scheduling: Civil Engineers, Maintenance Engineers, Managers, and Administrators can create work orders (POST /api/maintenance) linked to damaged assets/inspections with priority and target completion dates.\n"
            "• Execution & Tracking: Maintenance Engineers update status across Pending, Scheduled, In Progress, Repaired, and Verified (PUT /api/maintenance/{id}), logging materials_used, equipment_used, actual_cost_usd, and repair_notes.\n"
            "• Repair Proof & Deletion Boundaries: Maintenance Engineers, Civil Engineers, and Admins upload post-repair verification images (POST /api/maintenance/{id}/repair-photo). Only Managers and Administrators can delete work orders."
        )
        return intent, text, ["Explain Maintenance Engineer responsibilities", "Explain PE engineering review workflow", "Summarize the 5 RBAC roles"], False

    if intent == "reports_progression_map":
        text = (
            "Inspection Reports, Damage Progression & Geospatial Map:\n"
            "• Inspection Reports: Accessible to all 5 roles with RBAC-filtered exports in PDF (print view), Excel (.xls), CSV, and JSON formats.\n"
            "• Damage Progression: Accessible to Civil Engineers, Inspectors, Managers, and Administrators (GET /api/inspections/compare) to compare baseline vs. follow-up scans of the same asset using calibrated mm or uncalibrated px deltas with resolution/calibration warnings.\n"
            "• Geospatial Damage Map & Analytics: Interactive asset map available to all 5 roles; portfolio Damage Analytics is available to Civil Engineers, Managers, and Administrators."
        )
        return intent, text, ["Summarize the 5 RBAC roles", "Explain crack geometry & scale calibration"], False

    if intent == "role_civil_engineer":
        text = (
            "Civil Engineer Role (CIVIL_ENGINEER — e.g., Dr. Marcus Vance, PE):\n"
            "• Accessible Modules (9/10): Role Dashboard, Asset Inventory (create/edit, no delete), Inspection Workspace, Geospatial Damage Map, Damage Progression, Damage Analytics, Maintenance & Work Orders (create/update/verify & upload repair photos), AI Model Registry (read-only), and Inspection Reports. Hidden: Audit & System Health.\n"
            "• Key Responsibilities: Run AI inspections, calibrate mm/px scale, inspect Grad-CAM heatmaps & crack geometry, validate & sign off field inspections (PUT /api/inspections/{id}/review), assign inspections, create/verify work orders, and export reports.\n"
            "• Restrictions: Cannot delete assets, promote/rollback AI models, or manage users/system audit logs."
        )
        return intent, text, ["Explain PE engineering review workflow", "Show ACI 224R-01 crack width limits", "How does Grad-CAM work?"], False

    if intent == "role_inspector":
        text = (
            "Infrastructure Inspector Role (INSPECTOR — e.g., Sarah Lin, CWI):\n"
            "• Accessible Modules (6/10): Role Dashboard, Asset Inventory (register new assets only — cannot edit/delete), Inspection Workspace, Geospatial Damage Map, Damage Progression, and Inspection Reports. Hidden: Damage Analytics, Maintenance & Work Orders, AI Model Registry, Audit & System Health.\n"
            "• Key Responsibilities: View assigned inspection tasks, register new field assets, validate image quality, run asset-aware AI triage, record GPS/weather/forensic surface tags, and submit inspections for PE review.\n"
            "• Restrictions: Cannot sign off PE reviews (HTTP 403), edit/delete assets, manage maintenance work orders, or access AI Model Registry/Audit logs."
        )
        return intent, text, ["Explain the Inspector's complete inspection workflow", "What image quality checks are performed?", "Explain PE engineering review workflow"], False

    if intent == "role_maintenance_engineer":
        text = (
            "Maintenance Engineer Role (MAINTENANCE_ENGINEER — e.g., Carlos Rodriguez):\n"
            "• Accessible Modules (5/10): Role Dashboard, Asset Inventory (read-only), Geospatial Damage Map, Maintenance & Work Orders, and Inspection Reports. Hidden: Inspection Workspace, Damage Progression, Damage Analytics, AI Model Registry, Audit & System Health.\n"
            "• Key Responsibilities: Manage assigned remediation work orders, log materials, equipment, and actual repair costs, update status through Repaired, and upload post-repair verification photos.\n"
            "• Restrictions: Cannot run AI inspections, approve PE reviews, create/edit/delete assets, delete work orders, or access AI Model Registry/Audit logs."
        )
        return intent, text, ["How do work orders and repair photos work?", "Show ACI 224R-01 crack width limits", "Summarize the 5 RBAC roles"], False

    if intent == "role_manager":
        text = (
            "Infrastructure Manager Role (MANAGER — e.g., Elena Rostova):\n"
            "• Accessible Modules (7/10): Role Dashboard, Asset Inventory (full create/edit/delete), Geospatial Damage Map, Damage Progression, Damage Analytics, Maintenance & Work Orders (approve plans & delete if needed), and Inspection Reports. Hidden: Inspection Workspace, AI Model Registry, Audit & System Health.\n"
            "• Key Responsibilities: Monitor portfolio health/risk KPIs, assign field inspections to Inspectors, analyze progression trends, approve maintenance budgets/plans, and dispatch operational notifications.\n"
            "• Restrictions: Cannot execute PE engineering sign-off (Civil Engineer/Admin), run AI Inspection Workspace directly, validate/promote AI models, or manage users/audit logs."
        )
        return intent, text, ["How do work orders and repair photos work?", "Explain damage progression and reports", "Summarize the 5 RBAC roles"], False

    if intent == "role_admin":
        text = (
            "Administrator Role (ADMIN — e.g., David Chen):\n"
            "• Accessible Modules (10/10): All platform screens unlocked, including exclusive User & Role Governance (create users, change roles, delete users), AI Model Registry actions (Validate, Promote, Rollback), System Notifications broadcast/deletion, InfraBot runtime toggle, and Audit & System Health telemetry.\n"
            "• Restrictions & Integrity: Even Administrators maintain AuditLog traceability for governance actions and cannot bypass model empirical metric requirements during validation."
        )
        return intent, text, ["How does Model Registry work?", "Summarize the 5 RBAC roles", "Explain model architectures and metrics"], False

    if intent == "rbac_overview":
        text = (
            f"InfraScan Five-Role RBAC Permissions (Your current role: {role_name}):\n"
            "• Civil Engineer (9/10 screens, no Audit): Run AI inspections, Grad-CAM/geometry calibration, PE review sign-off, create/edit assets, verify repairs, read-only Model Registry, reports.\n"
            "• Infrastructure Inspector (6/10 screens): Register new assets (no edit/delete), field capture & quality check, AI inspection submission, map, progression, reports; no PE sign-off or maintenance.\n"
            "• Maintenance Engineer (5/10 screens): Read-only assets/map/reports, execute work orders, log materials/equipment/actual costs, upload post-repair verification photos; no AI workspace or PE sign-off.\n"
            "• Infrastructure Manager (7/10 screens): Full asset CRUD, assign inspections, analytics, progression, approve maintenance plans, reports; no Inspection Workspace, Model Registry, or Audit.\n"
            "• Administrator (10/10 screens): Full system & AI governance — user/role management, Model Validate/Promote/Rollback, notifications broadcast, InfraBot toggle, and Audit & System Health."
        )
        return intent, text, ["Explain Civil Engineer responsibilities", "Explain the Inspector's complete inspection workflow", "Explain Maintenance Engineer responsibilities"], False

    # Unknown / out-of-scope fallback (genuine candidate for external LLM if configured)
    fallback_text = (
        f"I don't have a specific verified InfraScan answer for \"{message.strip()}\" in my offline knowledge base{ctx_suffix}.\n"
        "Here is what I can answer immediately without an external LLM:\n"
        "• Five-role RBAC permissions (Civil Engineer, Inspector, Maintenance Engineer, Manager, Administrator)\n"
        "• Complete Inspector field workflow, image quality checks, & PE engineering review\n"
        "• Asset-aware AI routing (Roads RDD2022 vs. Civil Concrete YOLOv8n/CrackUNet/ResNet18)\n"
        "• Model architectures & metrics, Grad-CAM XAI, crack geometry calibration, ACI 224R-01 guidance, & Model Registry"
    )
    return "unknown", fallback_text, _role_suggestions(role_norm), True


def _local_guidance(message: str, user_role: str, context: Dict[str, Any]) -> tuple[str, List[str]]:
    _, text, suggestions, _ = _build_offline_response(message, user_role, context)
    return text, suggestions


def _call_external_llm(provider: str, api_key: str, model: str, message: str, user_role: str, context: Dict[str, Any]) -> str:
    system_prompt = (
        "You are InfraBot, an optional read-only civil engineering assistant inside InfraScan "
        "(AI-Powered Crack & Damage Assessment for Civil Infrastructure). "
        "Be concise, grounded, and accurate: Roads use RDD2022 YOLOv8n (D00, D10, D20, D40, D44); "
        "concrete civil structures use General Crack YOLOv8n, CrackUNet, and ResNet18 + Grad-CAM. "
        "AI triage requires licensed Civil Engineer review. Do not invent metrics or pretend you executed actions."
    )
    user_prompt = (
        f"User role: {user_role}. Context: activeTab={context.get('activeTab', 'unknown')}, "
        f"assetName={context.get('assetName', 'none')}.\nQuestion: {message}"
    )

    if provider == "gemini":
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = json.dumps({
            "contents": [{"role": "user", "parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 512},
        }).encode("utf-8")
        req = urllib.request.Request(endpoint, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    endpoint = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 512,
    }).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()


def answer_query(message: str, user_role: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    ctx = context or {}
    st = get_status()
    if not st["enabled"]:
        return {
            "ok": False,
            "disabled": True,
            "llm_configured": st["llm_configured"],
            "mode": "disabled",
            "intent": "disabled",
            "needs_external_llm": False,
            "reply": st["message"],
            "suggestions": [],
        }

    cleaned = (message or "").strip()
    if not cleaned:
        return {
            "ok": False,
            "disabled": False,
            "llm_configured": st["llm_configured"],
            "mode": st["mode"],
            "intent": "empty",
            "needs_external_llm": False,
            "reply": "Please enter a question about InfraScan inspection workflows, AI models, role permissions, or ACI 224R-01 standards.",
            "suggestions": _role_suggestions(user_role),
        }

    intent, guidance_text, suggestions, needs_external_llm = _build_offline_response(cleaned, user_role, ctx)
    provider, api_key = _resolve_provider_and_key()

    # Keep greetings, farewells, and read-only action guards instantaneous and strictly offline
    if intent in ("greeting", "thanks_bye", "readonly_action_guard"):
        return {
            "ok": True,
            "disabled": False,
            "llm_configured": st["llm_configured"],
            "mode": "offline-guidance",
            "intent": intent,
            "needs_external_llm": False,
            "reply": guidance_text,
            "suggestions": suggestions,
        }

    if not api_key:
        if needs_external_llm:
            reply = (
                guidance_text
                + "\n\nNote: Answering open-ended questions outside InfraScan's local documentation requires an optional "
                "external LLM API key (INFRABOT_API_KEY, GEMINI_API_KEY, or OPENAI_API_KEY). Core InfraScan inspections "
                "and AI models operate locally without any external key."
            )
            mode = "offline-fallback"
        else:
            reply = guidance_text
            mode = "offline-guidance"

        return {
            "ok": True,
            "disabled": False,
            "llm_configured": False,
            "mode": mode,
            "intent": intent,
            "needs_external_llm": needs_external_llm,
            "reply": reply,
            "suggestions": suggestions,
        }

    try:
        llm_reply = _call_external_llm(provider, api_key, st["model"], cleaned, user_role, ctx)
        return {
            "ok": True,
            "disabled": False,
            "llm_configured": True,
            "mode": "llm",
            "intent": intent,
            "needs_external_llm": needs_external_llm,
            "reply": llm_reply,
            "suggestions": suggestions,
        }
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, KeyError, IndexError, ValueError):
        return {
            "ok": False,
            "disabled": False,
            "llm_configured": True,
            "provider_error": True,
            "mode": "provider-unavailable",
            "intent": intent,
            "needs_external_llm": needs_external_llm,
            "reply": (
                "InfraBot's external LLM provider is currently unreachable or returned an error. "
                "All core InfraScan inspections, AI models, and maintenance tools continue operating normally.\n\n"
                + guidance_text
            ),
            "suggestions": suggestions,
        }
