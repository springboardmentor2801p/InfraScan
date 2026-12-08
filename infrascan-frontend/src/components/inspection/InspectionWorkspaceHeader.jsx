import React from "react";
import { Button, StatusBadge } from "../ui";

function getAuditStatusVariant(status) {
  const normalized = String(status || "").toLowerCase();
  if (normalized.includes("approved") || normalized.includes("verified")) return "success";
  if (normalized.includes("maintenance") || normalized.includes("scheduled")) return "information";
  if (normalized.includes("reject") || normalized.includes("fail")) return "critical";
  if (normalized.includes("progress") || normalized.includes("processing")) return "warning";
  return "warning";
}

export function InspectionWorkspaceHeader({
  asset = null,
  inspectionResult = null,
  auditStatus = "Awaiting Review",
  isUploading = false,
  onOpenHistory,
}) {
  const activeSessionId = inspectionResult?.inspection_id
    ? String(inspectionResult.inspection_id).slice(0, 8)
    : null;

  const displayStatus = isUploading
    ? "Processing"
    : inspectionResult
    ? auditStatus || "Awaiting Review"
    : "No Active Session";

  const statusVariant = isUploading
    ? "information"
    : inspectionResult
    ? getAuditStatusVariant(displayStatus)
    : "neutral";

  return (
    <section
      aria-label="Inspection Workspace Header"
      style={{
        backgroundColor: "var(--color-bg-surface)",
        border: "var(--border-default)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4) var(--space-5)",
        boxShadow: "var(--shadow-xs)",
        display: "flex",
        alignItems: "flex-start",
        justifyContent: "space-between",
        gap: "var(--space-4)",
        flexWrap: "wrap",
      }}
    >
      <div style={{ minWidth: 0, flex: "1 1 22rem" }}>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-2)",
            flexWrap: "wrap",
            marginBottom: "var(--space-1)",
          }}
        >
          <StatusBadge status={statusVariant}>{displayStatus}</StatusBadge>

          {asset && (
            <span
              className="infrascan-mono-metric"
              style={{
                fontSize: "0.6875rem",
                padding: "2px var(--space-2)",
                backgroundColor: "var(--color-bg-elevated)",
                border: "var(--border-subtle)",
                borderRadius: "var(--radius-sm)",
                color: "var(--color-text-primary)",
              }}
            >
              Asset: {asset.name} ({asset.asset_code})
            </span>
          )}

          {activeSessionId && (
            <span
              className="infrascan-mono-metric"
              style={{
                fontSize: "0.6875rem",
                padding: "2px var(--space-2)",
                backgroundColor: "var(--color-accent-subtle)",
                border: "1px solid var(--color-accent-interactive)",
                borderRadius: "var(--radius-sm)",
                color: "var(--color-accent-text)",
                fontWeight: "var(--font-semibold)",
              }}
            >
              Session #{activeSessionId}
            </span>
          )}
        </div>

        <h1
          style={{
            margin: 0,
            fontFamily: "var(--font-sans)",
            fontSize: "var(--text-xl)",
            fontWeight: "var(--font-bold)",
            lineHeight: "var(--leading-tight)",
            color: "var(--color-text-primary)",
            letterSpacing: "-0.01em",
          }}
        >
          Inspection &amp; Computer Vision
        </h1>

        <p
          style={{
            margin: "var(--space-1) 0 0 0",
            fontFamily: "var(--font-sans)",
            fontSize: "var(--text-sm)",
            lineHeight: "var(--leading-normal)",
            color: "var(--color-text-secondary)",
          }}
        >
          Multi-tier structural distress detection, calibrated crack metrology, and ASTM D6433 engineering sign-off.
        </p>
      </div>

      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "var(--space-2)",
          flexWrap: "wrap",
          flexShrink: 0,
        }}
      >
        {asset && typeof onOpenHistory === "function" && (
          <Button
            variant="secondary"
            size="sm"
            onClick={() => onOpenHistory(asset.asset_id)}
          >
            Inspection History ({asset.asset_code})
          </Button>
        )}
      </div>
    </section>
  );
}

export default InspectionWorkspaceHeader;