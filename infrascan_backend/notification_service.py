"""
InfraScan Real-Time Structural Notifications & Alerts Engine (Milestone 4 - Task 4)
Manages automated hazard alerts (PCI < 55, Critical/Severe defects, wide crack apertures),
audit sign-off notifications, work-order dispatches, and acknowledgment states.
"""

from pathlib import Path
from datetime import datetime
import json
import uuid
from typing import Optional, List, Dict, Any

ALERTS_LEDGER_PATH = Path("uploads") / "alerts_ledger.json"


class NotificationService:
    def __init__(self, storage_path: Path = ALERTS_LEDGER_PATH):
        self.storage_path = storage_path
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.storage_path.exists():
            self._save_alerts([])

    def _load_alerts(self) -> List[Dict[str, Any]]:
        try:
            if not self.storage_path.exists():
                return []
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_alerts(self, alerts: List[Dict[str, Any]]) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(alerts, f, indent=2)

    def create_alert(
        self,
        title: str,
        message: str,
        severity: str = "Info",
        category: str = "System",
        asset_id: Optional[str] = None,
        asset_name: Optional[str] = None,
        asset_code: Optional[str] = None,
        inspection_id: Optional[str] = None,
        condition_score: Optional[float] = None,
        triggered_by: str = "InfraScan AI Engine"
    ) -> Dict[str, Any]:
        """Creates and persists a new structural alert or operational notification."""
        alerts = self._load_alerts()
        new_alert = {
            "alert_id": str(uuid.uuid4()),
            "title": title,
            "message": message,
            "severity": severity,  # Critical, Severe, Moderate, Info, Success
            "category": category,  # Hazard_Alert, Work_Order, Audit_SignOff, Broadcast
            "asset_id": asset_id,
            "asset_name": asset_name,
            "asset_code": asset_code,
            "inspection_id": inspection_id,
            "condition_score": condition_score,
            "triggered_by": triggered_by,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "is_read": False,
            "acknowledged_by": None,
            "acknowledged_at": None
        }
        alerts.insert(0, new_alert)
        # Keep most recent 200 alerts
        self._save_alerts(alerts[:200])
        return new_alert

    def evaluate_and_trigger_inspection_alerts(
        self,
        asset_id: str,
        asset_name: str,
        asset_code: str,
        inspection_id: str,
        condition_assessment: Dict[str, Any],
        detections: List[Dict[str, Any]],
        geometry: Dict[str, Any],
        inspector_name: str
    ) -> List[Dict[str, Any]]:
        """
        Automatically inspects AI inference outputs against ASTM D6433 / Eurocode 2
        thresholds and dispatches prioritized alerts when structural risks are found.
        """
        created = []
        pci = float(condition_assessment.get("condition_index", 100.0))
        rating = str(condition_assessment.get("structural_rating", "Good"))
        action = str(condition_assessment.get("recommended_action", "Routine Monitoring"))
        max_width_mm = float(geometry.get("max_width_mm", 0.0)) if geometry else 0.0
        length_mm = float(geometry.get("length_mm", 0.0)) if geometry else 0.0

        # 1. Critical Structural Hazard Alert (PCI < 40)
        if pci < 40.0:
            created.append(
                self.create_alert(
                    title=f"CRITICAL HAZARD: {asset_name} ({asset_code})",
                    message=f"Condition Index dropped to {pci}/100 ({rating}). Immediate action required: {action}.",
                    severity="Critical",
                    category="Hazard_Alert",
                    asset_id=asset_id,
                    asset_name=asset_name,
                    asset_code=asset_code,
                    inspection_id=inspection_id,
                    condition_score=pci,
                    triggered_by=inspector_name
                )
            )
        # 2. Fair / Poor Condition Warning (40 <= PCI < 70)
        elif pci < 70.0:
            created.append(
                self.create_alert(
                    title=f"Structural Degradation Warning: {asset_name}",
                    message=f"Condition Index recorded at {pci}/100 ({rating}) with {len(detections)} localized defect(s). Recommended: {action}.",
                    severity="Severe" if pci < 55.0 else "Moderate",
                    category="Hazard_Alert",
                    asset_id=asset_id,
                    asset_name=asset_name,
                    asset_code=asset_code,
                    inspection_id=inspection_id,
                    condition_score=pci,
                    triggered_by=inspector_name
                )
            )

        # 3. Eurocode 2 / ACI 224R Aperture Exceedance Alert (Width >= 3.0 mm)
        if geometry and geometry.get("crack_detected", False) and max_width_mm >= 3.0:
            created.append(
                self.create_alert(
                    title=f"Wide Crack Aperture ({max_width_mm} mm) on {asset_code}",
                    message=f"Sub-pixel metrology measured {max_width_mm} mm max width over {length_mm} mm centerline length.",
                    severity="Critical" if max_width_mm >= 5.0 else "Severe",
                    category="Hazard_Alert",
                    asset_id=asset_id,
                    asset_name=asset_name,
                    asset_code=asset_code,
                    inspection_id=inspection_id,
                    condition_score=pci,
                    triggered_by="Sub-Pixel Metrology Engine"
                )
            )

        return created

    def list_alerts(self, unread_only: bool = False, severity: Optional[str] = None) -> Dict[str, Any]:
        alerts = self._load_alerts()
        unread_count = sum(1 for a in alerts if not a.get("is_read", False))
        critical_unread = sum(
            1 for a in alerts
            if not a.get("is_read", False) and a.get("severity") in {"Critical", "Severe"}
        )

        filtered = alerts
        if unread_only:
            filtered = [a for a in filtered if not a.get("is_read", False)]
        if severity and severity.lower() != "all":
            filtered = [a for a in filtered if str(a.get("severity", "")).lower() == severity.lower()]

        return {
            "total_alerts": len(alerts),
            "unread_count": unread_count,
            "critical_unread_count": critical_unread,
            "alerts": filtered
        }

    def acknowledge_alert(self, alert_id: str, user_name: str) -> Optional[Dict[str, Any]]:
        alerts = self._load_alerts()
        updated_item = None
        for a in alerts:
            if a.get("alert_id") == alert_id:
                a["is_read"] = True
                a["acknowledged_by"] = user_name
                a["acknowledged_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                updated_item = a
                break
        if updated_item:
            self._save_alerts(alerts)
        return updated_item

    def acknowledge_all(self, user_name: str) -> int:
        alerts = self._load_alerts()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        count = 0
        for a in alerts:
            if not a.get("is_read", False):
                a["is_read"] = True
                a["acknowledged_by"] = user_name
                a["acknowledged_at"] = now_str
                count += 1
        self._save_alerts(alerts)
        return count


notification_engine = NotificationService()