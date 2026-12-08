import React, { useState } from "react";
import { StatusBadge } from "../ui";

export function ExplainabilityPanel({
  hasInspection = false,
  urls = {},
  xaiTelemetry = null,
  pipelineTelemetry = null,
  selectedDefect = null,
  selectedDefectIndex = null,
  onSwitchToExplainabilityLayer,
}) {
  const [expanded, setExpanded] = useState(false);

  const hasHeatmap = Boolean(urls?.gradcam_image);
  const hasXaiError = Boolean(xaiTelemetry?.error);

  const generationStatus = !hasInspection
    ? "Awaiting Capture"
    : hasHeatmap
    ? "Generated"
    : hasXaiError
    ? "Failed / Fallback"
    : "Unavailable";

  const statusBadgeType = !hasInspection
    ? "neutral"
    : hasHeatmap
    ? "success"
    : hasXaiError
    ? "critical"
    : "warning";

  const telemetryEntries =
    xaiTelemetry && typeof xaiTelemetry === "object"
      ? Object.entries(xaiTelemetry).filter(([, val]) => val !== null && val !== undefined && val !== "")
      : [];

  return (
    <div
      style={{
        border: "var(--border-subtle)",
        borderRadius: "var(--radius-md)",
        backgroundColor: "var(--color-bg-elevated)",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          padding: "var(--space-2) var(--space-3)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
          flexWrap: "wrap",
          borderBottom: "var(--border-subtle)",
        }}
      >
        <span
          style={{
            fontSize: "0.6875rem",
            fontWeight: "var(--font-bold)",
            textTransform: "uppercase",
            letterSpacing: "0.05em",
            color: "var(--color-text-secondary)",
          }}
        >
          AI Attention &amp; XAI Analysis
        </span>

        <div style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-2)" }}>
          <StatusBadge status={statusBadgeType} showDot={false}>
            {generationStatus}
          </StatusBadge>
          {hasHeatmap && typeof onSwitchToExplainabilityLayer === "function" && (
            <button
              type="button"
              onClick={onSwitchToExplainabilityLayer}
              style={{
                padding: "2px 8px",
                fontSize: "0.6875rem",
                fontWeight: "var(--font-semibold)",
                color: "var(--color-accent-text)",
                backgroundColor: "var(--color-accent-subtle)",
                border: "1px solid var(--color-accent-interactive)",
                borderRadius: "var(--radius-sm)",
                cursor: "pointer",
              }}
            >
              Inspect Heatmap
            </button>
          )}
        </div>
      </div>

      <div
        className="infrascan-tabular"
        style={{
          padding: "var(--space-3)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-2)",
          fontSize: "0.6875rem",
        }}
      >
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-2)" }}>
          <div>
            <div style={{ color: "var(--color-text-secondary)" }}>Target Stage / Model</div>
            <div style={{ fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
              {xaiTelemetry?.method || "Tier 4 — Grad-CAM Saliency"}
            </div>
          </div>

          <div>
            <div style={{ color: "var(--color-text-secondary)" }}>Saliency Availability</div>
            <div style={{ fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
              {hasHeatmap ? "Available (Aligned)" : "Unavailable"}
            </div>
          </div>

          <div>
            <div style={{ color: "var(--color-text-secondary)" }}>Focused Defect</div>
            <div style={{ fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
              {selectedDefect
                ? `#${selectedDefectIndex + 1} ${String(selectedDefect.defect_type || "").replace(/_/g, " ")}`
                : "Frame-level saliency"}
            </div>
          </div>

          <div>
            <div style={{ color: "var(--color-text-secondary)" }}>Detection Confidence</div>
            <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
              {selectedDefect && typeof selectedDefect.confidence_score === "number"
                ? `${(selectedDefect.confidence_score * 100).toFixed(1)}%`
                : "Select defect"}
            </div>
          </div>

          {pipelineTelemetry?.total_inference_ms !== undefined &&
            pipelineTelemetry?.total_inference_ms !== null && (
              <div style={{ gridColumn: "1 / -1" }}>
                <div style={{ color: "var(--color-text-secondary)" }}>Pipeline Execution Time</div>
                <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-semibold)" }}>
                  {pipelineTelemetry.total_inference_ms} ms total frame runtime
                </div>
              </div>
            )}
        </div>

        {/* Mandatory Engineering Epistemic Safeguard */}
        <div
          style={{
            padding: "var(--space-2)",
            backgroundColor: "var(--color-bg-surface)",
            border: "var(--border-subtle)",
            borderRadius: "var(--radius-sm)",
            color: "var(--color-text-secondary)",
            lineHeight: "var(--leading-normal)",
          }}
        >
          <strong style={{ color: "var(--color-text-primary)" }}>Engineering Interpretation Note:</strong>{" "}
          Grad-CAM highlights pixel regions that strongly influenced neural network activation. It is a model-attention diagnostic—not proof of structural damage and not a substitute for physical metrology or certified engineer verification.
        </div>

        {/* Expandable XAI Metadata */}
        <button
          type="button"
          aria-expanded={expanded}
          onClick={() => setExpanded((prev) => !prev)}
          style={{
            alignSelf: "flex-start",
            background: "transparent",
            border: "none",
            padding: 0,
            fontSize: "0.6875rem",
            fontWeight: "var(--font-semibold)",
            color: "var(--color-accent-text)",
            cursor: "pointer",
          }}
        >
          {expanded ? "Hide XAI Telemetry Details ▲" : "Show XAI Telemetry Details ▼"}
        </button>

        {expanded && (
          <div
            style={{
              padding: "var(--space-2)",
              backgroundColor: "var(--color-bg-surface)",
              border: "var(--border-subtle)",
              borderRadius: "var(--radius-sm)",
              display: "flex",
              flexDirection: "column",
              gap: "4px",
            }}
          >
            {telemetryEntries.length > 0 ? (
              telemetryEntries.map(([k, v]) => (
                <div key={k} style={{ display: "flex", justifyContent: "space-between", gap: "var(--space-2)" }}>
                  <span style={{ color: "var(--color-text-secondary)" }}>{k}:</span>
                  <span className="infrascan-mono-metric" style={{ fontWeight: "var(--font-semibold)", textAlign: "right" }}>
                    {typeof v === "object" ? JSON.stringify(v) : String(v)}
                  </span>
                </div>
              ))
            ) : (
              <span style={{ color: "var(--color-text-secondary)" }}>
                No extended XAI telemetry fields returned for this capture.
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default ExplainabilityPanel;
