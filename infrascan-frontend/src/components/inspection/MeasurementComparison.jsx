import React from "react";
import { StatusBadge } from "../ui";

export function MeasurementComparison({
  assetHistory = null,
  currentInspectionResult = null,
}) {
  const timeline = Array.isArray(assetHistory?.timeline) ? assetHistory.timeline : [];

  // Identify previous session distinct from current inspection
  const currentId = currentInspectionResult?.inspection_id || timeline[0]?.inspection_id || null;
  const previousSession =
    timeline.find((item) => item.inspection_id && item.inspection_id !== currentId) || null;

  const currentWidth =
    typeof currentInspectionResult?.crack_geometry?.max_width_mm === "number"
      ? currentInspectionResult.crack_geometry.max_width_mm
      : typeof timeline[0]?.max_width_mm === "number"
      ? timeline[0].max_width_mm
      : null;

  const currentLength =
    typeof currentInspectionResult?.crack_geometry?.length_mm === "number"
      ? currentInspectionResult.crack_geometry.length_mm
      : typeof timeline[0]?.length_mm === "number"
      ? timeline[0].length_mm
      : null;

  const prevWidth =
    typeof previousSession?.max_width_mm === "number" ? previousSession.max_width_mm : null;
  const prevLength =
    typeof previousSession?.length_mm === "number" ? previousSession.length_mm : null;

  const hasComparableWidth = currentWidth !== null && prevWidth !== null;
  const hasComparableLength = currentLength !== null && prevLength !== null;
  const hasComparableData = Boolean(previousSession) && (hasComparableWidth || hasComparableLength);

  return (
    <div
      style={{
        border: "var(--border-subtle)",
        borderRadius: "var(--radius-md)",
        padding: "var(--space-3)",
        backgroundColor: "var(--color-bg-elevated)",
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-2)",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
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
          Longitudinal Measurement Comparison
        </span>
        <StatusBadge status={hasComparableData ? "information" : "neutral"} showDot={false}>
          {hasComparableData ? "Comparable Sessions" : "Unavailable"}
        </StatusBadge>
      </div>

      {!hasComparableData ? (
        <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
          {timeline.length < 2
            ? "At least two recorded inspection sessions with calibrated physical dimensions are required for longitudinal comparison."
            : "Prior inspection records for this asset do not contain compatible calibrated crack width/length measurements."}
        </div>
      ) : (
        <div
          className="infrascan-tabular"
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "var(--space-2)",
            fontSize: "0.6875rem",
          }}
        >
          <div style={{ color: "var(--color-text-secondary)" }}>
            Baseline Date: <strong className="infrascan-mono-metric">{previousSession.scheduled_date || "Recorded"}</strong>
          </div>

          {hasComparableWidth && (
            <div
              style={{
                padding: "var(--space-2)",
                backgroundColor: "var(--color-bg-surface)",
                border: "var(--border-subtle)",
                borderRadius: "var(--radius-sm)",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <span>Max Crack Width</span>
              <span className="infrascan-mono-metric">
                {prevWidth} mm &rarr; <strong>{currentWidth} mm</strong> (
                {currentWidth - prevWidth >= 0 ? "+" : ""}
                {(currentWidth - prevWidth).toFixed(2)} mm)
              </span>
            </div>
          )}

          {hasComparableLength && (
            <div
              style={{
                padding: "var(--space-2)",
                backgroundColor: "var(--color-bg-surface)",
                border: "var(--border-subtle)",
                borderRadius: "var(--radius-sm)",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <span>Centerline Length</span>
              <span className="infrascan-mono-metric">
                {prevLength} mm &rarr; <strong>{currentLength} mm</strong> (
                {currentLength - prevLength >= 0 ? "+" : ""}
                {(currentLength - prevLength).toFixed(2)} mm)
              </span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default MeasurementComparison;
