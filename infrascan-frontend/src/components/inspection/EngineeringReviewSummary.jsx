import React from "react";
import { StatusBadge } from "../ui";

export function EngineeringReviewSummary({
  selectedAssetObj = null,
  inspectionResult = null,
  auditStatus = "Awaiting Review",
  criticalFindingsCount = 0,
  calibrationTier = "Unavailable",
  requiresCriticalPciSignOff = false,
  requiresWideCrackSignOff = false,
}) {
  const cond = inspectionResult?.condition_assessment || null;
  const indexName = cond?.condition_index_name || "PCI";
  const hasAnyMandatorySafeguard = requiresCriticalPciSignOff || requiresWideCrackSignOff;

  return (
    <div
      className="infrascan-tabular"
      style={{
        padding: "var(--space-3)",
        backgroundColor: "var(--color-bg-elevated)",
        border: "var(--border-default)",
        borderRadius: "var(--radius-md)",
        display: "flex",
        flexDirection: "column",
        gap: "6px",
        fontSize: "0.6875rem",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
          borderBottom: "var(--border-subtle)",
          paddingBottom: "4px",
        }}
      >
        <span style={{ fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)" }}>
          Engineering Review Summary
        </span>
        <StatusBadge status={hasAnyMandatorySafeguard ? "critical" : inspectionResult ? "information" : "neutral"} showDot={false}>
          {hasAnyMandatorySafeguard ? "Mandatory Engineer Sign-Off" : auditStatus}
        </StatusBadge>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "4px var(--space-3)" }}>
        <div>
          <span style={{ color: "var(--color-text-secondary)" }}>Asset:</span>{" "}
          <strong>{selectedAssetObj?.asset_code || inspectionResult?.asset_name || "Unselected"}</strong>
        </div>
        <div>
          <span style={{ color: "var(--color-text-secondary)" }}>Session:</span>{" "}
          <strong className="infrascan-mono-metric">
            {inspectionResult?.inspection_id ? String(inspectionResult.inspection_id).slice(0, 8) : "None"}
          </strong>
        </div>
        <div>
          <span style={{ color: "var(--color-text-secondary)" }}>Final {indexName}:</span>{" "}
          <strong className="infrascan-mono-metric">
            {typeof cond?.condition_index === "number" ? `${cond.condition_index}/100` : "Unavailable"}
          </strong>
        </div>
        <div>
          <span style={{ color: "var(--color-text-secondary)" }}>Critical Findings:</span>{" "}
          <strong style={{ color: criticalFindingsCount > 0 ? "var(--color-status-critical-fg)" : undefined }}>
            {inspectionResult ? criticalFindingsCount : "N/A"}
          </strong>
        </div>
        <div style={{ gridColumn: "1 / -1" }}>
          <span style={{ color: "var(--color-text-secondary)" }}>Calibration:</span>{" "}
          <strong>{calibrationTier}</strong>
        </div>
      </div>

      {hasAnyMandatorySafeguard && (
        <div
          style={{
            marginTop: "2px",
            padding: "4px 8px",
            backgroundColor: "var(--color-status-critical-bg)",
            border: "1px solid var(--color-status-critical-border)",
            borderRadius: "var(--radius-sm)",
            color: "var(--color-status-critical-fg)",
          }}
        >
          <strong>Active Safeguards:</strong>{" "}
          {[
            requiresCriticalPciSignOff ? `${indexName} < 40 (Critical Structural Condition)` : null,
            requiresWideCrackSignOff ? "Max Crack Width > 6.0 mm" : null,
          ]
            .filter(Boolean)
            .join(" • ")}{" "}
          — Certified Civil Engineer authorization required.
        </div>
      )}
    </div>
  );
}

export default EngineeringReviewSummary;
