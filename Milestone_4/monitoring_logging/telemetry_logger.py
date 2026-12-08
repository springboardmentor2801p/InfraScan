"""
Milestone 4: Structured Application Telemetry & Production Logging Engine
Provides enterprise logging for civil infrastructure inspection operations from PDF Section 9 & 10:
- Structured JSON-formatted operational events
- Automated request/response latency measurement
- Security & authentication audit trail logging
- AI inference performance telemetry
- Production health and exception reporting
"""

import os
import sys
import time
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional
from shared.config.settings import settings

# Setup standard logger
logger = logging.getLogger("infrascan.telemetry")
logger.setLevel(logging.INFO)

if not logger.handlers:
    console_handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [InfraScan-%(name)s]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

def log_event(
    event_category: str,
    event_name: str,
    details: Dict[str, Any],
    level: str = "INFO",
    user_id: Optional[int] = None,
    execution_time_ms: Optional[float] = None
) -> Dict[str, Any]:
    """Records a structured operational event."""
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "category": event_category,
        "event": event_name,
        "user_id": user_id,
        "latency_ms": execution_time_ms,
        "details": details
    }
    msg = json.dumps(payload, default=str)
    if level == "ERROR":
        logger.error(msg)
    elif level == "WARNING":
        logger.warning(msg)
    else:
        logger.info(msg)
    return payload

def log_inference_event(
    image_id: int,
    model_name: str,
    crack_detected: bool,
    severity: str,
    latency_ms: float
) -> None:
    """Logs an AI inference execution event."""
    log_event(
        event_category="AI_INFERENCE",
        event_name="DamageAssessmentCompleted",
        details={
            "image_id": image_id,
            "model_name": model_name,
            "crack_detected": crack_detected,
            "overall_severity": severity
        },
        level="INFO",
        execution_time_ms=latency_ms
    )

def log_security_event(
    event_type: str,
    username: str,
    ip_address: str,
    success: bool,
    notes: str = ""
) -> None:
    """Logs authentication or authorization security events."""
    log_event(
        event_category="SECURITY_AUTH",
        event_name=event_type,
        details={
            "username": username,
            "ip_address": ip_address,
            "success": success,
            "notes": notes
        },
        level="INFO" if success else "WARNING"
    )
