import React from "react";
import { Button, StatusBadge } from "../ui";

function getSeverityBadge(severity) {
  const s = String(severity || "").toLowerCase();
  if (s === "critical") return "critical";
  if (s === "severe" || s === "warning") return "warning";
  if (s === "moderate") return "poor";
  if (s === "success") return "success";
  if (s === "system") return "neutral";
  return "information";
}

export function AlertIntelligencePanel({
  alertItem = null,
  linkedAsset = null,
  linkedPriorityRecord = null,
  linkedInspection = null,
  currentUser = null,
  isAcknowledging = false,
  actionError = null,
  onAcknowledgeAlert,
  onNavigateInspection,
  onNavigateMap,
  onNavigateMaintenance,
  onOpenAssetHistory,
}) {
  if (!alertItem) {
    return (
      <aside
        aria-label="Alert Intelligence Panel"
        style={{
          backgroundColor: "var(--color-bg-surface)",
          border: "var(--border-default)",
          borderRadius: "var(--radius-lg)",
          padding: "var(--space-5) var(--space-4)",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          textAlign: "center",
          minWidth: 0,
        }}
      >
        <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
          Select a Notification Record
        </div>
        <p style={{ margin: "var(--space-2) 0 0 0", fontSize: "var(--text-xs)", lineHeight: "var(--leading-relaxed)", color: "var(--color-text-secondary)" }}>
          Click any notification in the register to review full hazard details, linked PCI/BCI structural context, and cross-module navigation controls.
        </p>
      </aside>
    );
  }

  const hasLinkedAsset = Boolean(alertItem.asset_id);
  const indexName = String(linkedAsset?.asset_type || linkedPriorityRecord?.asset_type || "") === "Bridge" ? "BCI" : "PCI";

  const conditionScore =
    typeof linkedPriorityRecord?.condition_score === "number"
      ? linkedPriorityRecord.condition_score
      : typeof linkedInspection?.condition_score === "number"
      ? linkedInspection.condition_score
      : null;

  const structuralRating =
    linkedPriorityRecord?.rating || linkedInspection?.structural_rating || null;

  return (
    <aside
      aria-label="Alert Intelligence Panel"
      style={{
        backgroundColor: "var(--color-bg-surface)",
        border: "var(--border-default)",
        borderRadius: "var(--radius-lg)",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        minWidth: 0,
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: "var(--space-3) var(--space-4)",
          borderBottom: "var(--border-subtle)",
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: "var(--space-2)",
        }}
      >
        <div style={{ minWidth: 0 }}>
          <div className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
            Alert ID: {String(alertItem.alert_id).slice(0, 8)} • {alertItem.category || "Operational"}
          </div>
          <h2 style={{ margin: "2px 0 0 0", fontSize: "var(--text-base)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
            {alertItem.title}
          </h2>
        </div>

        <StatusBadge status={getSeverityBadge(alertItem.severity)}>
          {String(alertItem.severity || "INFO").toUpperCase()}
        </StatusBadge>
      </div>

      {/* Body */}
      <div
        className="infrascan-tabular"
        style={{
          padding: "var(--space-3) var(--space-4)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-3)",
          fontSize: "var(--text-xs)",
        }}
      >
        {/* A. ALERT INFORMATION */}
        <div style={{ padding: "var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            A. Alert Information
          </div>
          <p style={{ margin: "0 0 8px 0", lineHeight: "var(--leading-relaxed)", color: "var(--color-text-primary)" }}>
            {alertItem.message}
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px" }}>
            <div>
              <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Timestamp</div>
              <strong className="infrascan-mono-metric">{alertItem.created_at || "Unavailable"}</strong>
            </div>
            <div>
              <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Status</div>
              <strong>{alertItem.is_read ? "Acknowledged / Read" : "Unread"}</strong>
            </div>
            <div>
              <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Triggered By</div>
              <strong>{alertItem.triggered_by || "Automated Pipeline"}</strong>
            </div>
            <div>
              <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Acknowledged By</div>
              <strong>{alertItem.acknowledged_by || (alertItem.is_read ? "Recorded" : "Pending")}</strong>
            </div>
          </div>
        </div>

        {/* B. ENGINEERING CONTEXT */}
        <div style={{ padding: "var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            B. Engineering Context
          </div>
          {!hasLinkedAsset ? (
            <div style={{ color: "var(--color-text-secondary)" }}>
              System-wide or fleet broadcast notification — no individual infrastructure asset is linked to this record.
            </div>
          ) : (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px" }}>
              <div>
                <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Associated Asset</div>
                <strong>{alertItem.asset_name || linkedAsset?.name || alertItem.asset_code}</strong>
              </div>
              <div>
                <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Inspection Session</div>
                <strong className="infrascan-mono-metric">
                  {alertItem.inspection_id ? `#${String(alertItem.inspection_id).slice(0, 8)}` : "Not linked"}
                </strong>
              </div>
              <div>
                <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>{indexName} Score</div>
                <strong className="infrascan-mono-metric">
                  {conditionScore !== null ? `${conditionScore} / 100` : "Unavailable"}
                </strong>
              </div>
              <div>
                <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Structural Rating</div>
                <strong>{structuralRating || "Unavailable"}</strong>
              </div>
              <div>
                <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Defect Classification / Severity</div>
                <strong>
                  {linkedInspection?.highest_severity
                    ? `Highest: ${linkedInspection.highest_severity}`
                    : typeof linkedPriorityRecord?.defects_count === "number"
                    ? `${linkedPriorityRecord.defects_count} defect(s) logged`
                    : "Unavailable"}
                </strong>
              </div>
              <div>
                <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Latest Inspection Date</div>
                <strong className="infrascan-mono-metric">
                  {linkedInspection?.scheduled_date || "Unavailable"}
                </strong>
              </div>
              <div style={{ gridColumn: "1 / -1" }}>
                <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Prescribed Engineering Action</div>
                <strong>
                  {linkedPriorityRecord?.recommended_action ||
                    linkedInspection?.recommended_action ||
                    "Unavailable"}
                </strong>
              </div>
            </div>
          )}
        </div>

        {/* C. ALERT ACTIONS (Backend-Verified Acknowledgment) */}
        <div style={{ padding: "var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)", display: "flex", flexDirection: "column", gap: "var(--space-2)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)" }}>
            C. Acknowledgment &amp; Persistence
          </div>

          {!alertItem.is_read ? (
            currentUser ? (
              <Button
                variant="primary"
                size="sm"
                fullWidth
                loading={isAcknowledging}
                disabled={isAcknowledging}
                onClick={() => onAcknowledgeAlert && onAcknowledgeAlert(alertItem.alert_id)}
              >
                ✓ Acknowledge &amp; Mark as Read
              </Button>
            ) : (
              <div style={{ color: "var(--color-text-secondary)" }}>
                Sign in with an authorized account to acknowledge alerts.
              </div>
            )
          ) : (
            <div style={{ color: "var(--color-text-secondary)" }}>
              Status: <strong>Acknowledged</strong>. Backend notification API persists acknowledgment and does not support reverting to unread.
            </div>
          )}

          {actionError && (
            <div
              role="alert"
              style={{
                padding: "6px 8px",
                backgroundColor: "var(--color-status-critical-bg)",
                border: "1px solid var(--color-status-critical-border)",
                borderRadius: "var(--radius-sm)",
                color: "var(--color-status-critical-fg)",
              }}
            >
              {actionError}
            </div>
          )}
        </div>

        {/* D. EVIDENCE & CROSS-MODULE NAVIGATION */}
        <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-2)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)" }}>
            D. Evidence Navigation
          </div>

          {!hasLinkedAsset ? (
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
              Asset-specific navigation controls are disabled because no asset ID is attached to this alert.
            </div>
          ) : (
            <>
              <Button
                variant="secondary"
                size="sm"
                fullWidth
                onClick={() => onNavigateInspection && onNavigateInspection(alertItem.asset_id)}
              >
                Open Inspection Workspace &amp; Assessment
              </Button>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-2)" }}>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => onNavigateMap && onNavigateMap(alertItem.asset_id)}
                >
                  Locate on Damage Map
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => onNavigateMaintenance && onNavigateMaintenance(alertItem.asset_id)}
                >
                  Maintenance Matrix
                </Button>
              </div>

              <Button
                variant="ghost"
                size="sm"
                fullWidth
                onClick={() => onOpenAssetHistory && onOpenAssetHistory(alertItem.asset_id)}
              >
                View Longitudinal Inspection History
              </Button>
            </>
          )}
        </div>
      </div>
    </aside>
  );
}

export default AlertIntelligencePanel;
