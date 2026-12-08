import React, { useState } from "react";
import { StatusBadge } from "../ui";

export function classifyCalibrationMetadata(crackGeometry, dimensions) {
  const mmPerPx =
    typeof crackGeometry?.effective_mm_per_px === "number" &&
    crackGeometry.effective_mm_per_px > 0
      ? crackGeometry.effective_mm_per_px
      : null;

  const rawMode = String(crackGeometry?.calibration_mode || "").toLowerCase();

  let tier = "Unavailable";
  let badgeStatus = "neutral";
  let sourceLabel = "Unavailable";
  let reliabilityMessage =
    "Calibration metadata unavailable. Pixel measurements remain active; physical mm conversion is disabled.";

  if (mmPerPx !== null) {
    if (rawMode.includes("aruco")) {
      tier = "Calibrated Measurement";
      badgeStatus = "success";
      sourceLabel = "Tier 1 — ArUco 4×4 Fiducial Marker";
      reliabilityMessage = "Verified physical scale derived from detected ArUco 4×4 fiducial target.";
    } else if (rawMode.includes("exif") || rawMode.includes("focal")) {
      tier = "Estimated Measurement";
      badgeStatus = "information";
      sourceLabel = "Tier 2 — EXIF Focal-Length Optical Model";
      reliabilityMessage = "Estimated physical scale from camera EXIF focal length and standoff distance.";
    } else {
      tier = "Default Fallback Measurement";
      badgeStatus = "warning";
      sourceLabel = rawMode
        ? `Tier 3 — ${String(crackGeometry.calibration_mode).replace(/_/g, " ")}`
        : "Tier 3 — Standard Fallback (0.5 mm/px)";
      reliabilityMessage =
        "Fallback nominal scale (0.5 mm/px) applied because no ArUco fiducial or EXIF standoff metadata was detected. Do not treat as field-calibrated without physical verification.";
    }
  }

  const resolution =
    dimensions?.width && dimensions?.height
      ? `${dimensions.width} × ${dimensions.height} px`
      : "Unavailable";

  return {
    mmPerPx,
    hasValidCalibration: mmPerPx !== null,
    tier,
    badgeStatus,
    sourceLabel,
    reliabilityMessage,
    resolution,
    confidence: crackGeometry?.calibration_confidence ?? null,
  };
}

export function CalibrationPanel({ crackGeometry = null, dimensions = null }) {
  const [expanded, setExpanded] = useState(true);
  const info = classifyCalibrationMetadata(crackGeometry, dimensions);

  return (
    <div
      style={{
        border: "var(--border-subtle)",
        borderRadius: "var(--radius-md)",
        backgroundColor: "var(--color-bg-elevated)",
        overflow: "hidden",
      }}
    >
      <button
        type="button"
        aria-expanded={expanded}
        onClick={() => setExpanded((prev) => !prev)}
        style={{
          width: "100%",
          padding: "var(--space-2) var(--space-3)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
          background: "transparent",
          border: "none",
          cursor: "pointer",
          textAlign: "left",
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
          C. Calibration &amp; GSD Transparency
        </span>

        <div style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-2)" }}>
          <StatusBadge status={info.badgeStatus} showDot={false}>
            {info.tier}
          </StatusBadge>
          <span className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
            {expanded ? "▲" : "▼"}
          </span>
        </div>
      </button>

      {expanded && (
        <div
          className="infrascan-tabular"
          style={{
            padding: "0 var(--space-3) var(--space-3)",
            borderTop: "var(--border-subtle)",
            paddingTop: "var(--space-2)",
            display: "flex",
            flexDirection: "column",
            gap: "var(--space-2)",
            fontSize: "0.6875rem",
          }}
        >
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-2)" }}>
            <div>
              <div style={{ color: "var(--color-text-secondary)" }}>Effective GSD</div>
              <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
                {info.mmPerPx !== null ? `${info.mmPerPx} mm/px` : "Unavailable"}
              </div>
            </div>

            <div>
              <div style={{ color: "var(--color-text-secondary)" }}>Capture Resolution</div>
              <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
                {info.resolution}
              </div>
            </div>

            <div style={{ gridColumn: "1 / -1" }}>
              <div style={{ color: "var(--color-text-secondary)" }}>Calibration Source</div>
              <div style={{ fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
                {info.sourceLabel}
              </div>
            </div>

            {info.confidence !== null && (
              <div style={{ gridColumn: "1 / -1" }}>
                <div style={{ color: "var(--color-text-secondary)" }}>Calibration Quality / Confidence</div>
                <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-semibold)" }}>
                  {info.confidence}
                </div>
              </div>
            )}
          </div>

          <div
            style={{
              padding: "var(--space-2)",
              borderRadius: "var(--radius-sm)",
              backgroundColor:
                info.badgeStatus === "warning"
                  ? "var(--color-status-warning-bg)"
                  : "var(--color-bg-surface)",
              border:
                info.badgeStatus === "warning"
                  ? "1px solid var(--color-status-warning-border)"
                  : "var(--border-subtle)",
              color:
                info.badgeStatus === "warning"
                  ? "var(--color-status-warning-fg)"
                  : "var(--color-text-secondary)",
            }}
          >
            {info.reliabilityMessage}
          </div>
        </div>
      )}
    </div>
  );
}

export default CalibrationPanel;
