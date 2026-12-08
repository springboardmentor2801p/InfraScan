import React from "react";
import { StatusBadge } from "../ui";
import { CalibrationPanel } from "./CalibrationPanel";

function classifyEurocode2CrackWidth(maxWidthMm) {
  if (typeof maxWidthMm !== "number" || Number.isNaN(maxWidthMm) || maxWidthMm <= 0) {
    return null;
  }
  if (maxWidthMm > 5.0) {
    return {
      label: "Critical (> 5.0 mm)",
      badgeStatus: "critical",
      note: "Exceeds 5.0 mm Eurocode 2 critical structural aperture limit.",
    };
  }
  if (maxWidthMm > 2.0) {
    return {
      label: "Severe (> 2.0 mm)",
      badgeStatus: "poor",
      note: "Exceeds 2.0 mm Eurocode 2 severe cracking threshold.",
    };
  }
  if (maxWidthMm > 0.4) {
    return {
      label: "Moderate (> 0.4 mm)",
      badgeStatus: "warning",
      note: "Exceeds 0.4 mm Eurocode 2 serviceability reference limit.",
    };
  }
  return {
    label: "Reference (≤ 0.4 mm)",
    badgeStatus: "success",
    note: "Within 0.4 mm Eurocode 2 serviceability reference threshold.",
  };
}

export function GeometryMetrics({
  crackGeometry = null,
  segmentation = null,
  dimensions = null,
}) {
  const isAvailable = crackGeometry !== null && typeof crackGeometry === "object";
  const crackDetected = isAvailable && crackGeometry.crack_detected !== false;

  const formatMetric = (val, suffix = "mm") => {
    if (!isAvailable) return "Unavailable";
    if (!crackDetected) return "None detected";
    if (val === null || val === undefined || val === "") return "Unavailable";
    return `${val} ${suffix}`;
  };

  const maxWidth =
    crackDetected && typeof crackGeometry?.max_width_mm === "number"
      ? crackGeometry.max_width_mm
      : null;
  const meanWidth =
    crackDetected && typeof crackGeometry?.avg_width_mm === "number"
      ? crackGeometry.avg_width_mm
      : null;
  const minWidth =
    crackDetected && typeof crackGeometry?.min_width_mm === "number"
      ? crackGeometry.min_width_mm
      : null;
  const medianWidth =
    crackDetected && typeof crackGeometry?.median_width_mm === "number"
      ? crackGeometry.median_width_mm
      : null;

  const widthVariation =
    maxWidth !== null && minWidth !== null
      ? `${(maxWidth - minWidth).toFixed(2)} mm`
      : "Unavailable";

  const crackAreaMm2 =
    crackDetected && typeof crackGeometry?.crack_area_mm2 === "number"
      ? `${crackGeometry.crack_area_mm2} mm²`
      : crackDetected &&
        typeof segmentation?.crack_pixels === "number" &&
        typeof crackGeometry?.effective_mm_per_px === "number"
      ? `${(
          segmentation.crack_pixels *
          crackGeometry.effective_mm_per_px *
          crackGeometry.effective_mm_per_px
        ).toFixed(2)} mm²`
      : "Unavailable";

  const sampleCount =
    typeof crackGeometry?.sample_count === "number"
      ? String(crackGeometry.sample_count)
      : Array.isArray(crackGeometry?.width_profile)
      ? String(crackGeometry.width_profile.length)
      : "Unavailable";

  const eurocodeClass = classifyEurocode2CrackWidth(maxWidth);
  const requiresEngineerSignOff = maxWidth !== null && maxWidth > 6.0;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
      {/* Eurocode 2 Threshold Classification & Independent > 6.0 mm Safeguard */}
      {eurocodeClass && (
        <div
          style={{
            padding: "var(--space-2) var(--space-3)",
            backgroundColor: "var(--color-bg-elevated)",
            border: "var(--border-default)",
            borderRadius: "var(--radius-md)",
            display: "flex",
            flexDirection: "column",
            gap: "4px",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "var(--space-2)", flexWrap: "wrap" }}>
            <span style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", color: "var(--color-text-secondary)", textTransform: "uppercase" }}>
              Eurocode 2 Aperture Threshold
            </span>
            <StatusBadge status={eurocodeClass.badgeStatus}>{eurocodeClass.label}</StatusBadge>
          </div>
          <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
            {eurocodeClass.note}
          </div>

          {requiresEngineerSignOff && (
            <div
              style={{
                marginTop: "4px",
                padding: "4px var(--space-2)",
                backgroundColor: "var(--color-status-critical-bg)",
                border: "1px solid var(--color-status-critical-border)",
                borderRadius: "var(--radius-sm)",
                fontSize: "0.6875rem",
                fontWeight: "var(--font-semibold)",
                color: "var(--color-status-critical-fg)",
              }}
            >
              Mandatory Safeguard (&gt; 6.0 mm): Certified Civil Engineer sign-off required independently of severity scoring.
            </div>
          )}
        </div>
      )}

      {/* SECTION A — CRACK GEOMETRY */}
      <div>
        <div
          style={{
            fontSize: "0.6875rem",
            fontWeight: "var(--font-bold)",
            textTransform: "uppercase",
            letterSpacing: "0.05em",
            color: "var(--color-text-secondary)",
            marginBottom: "var(--space-1)",
          }}
        >
          A. Crack Geometry
        </div>

        <div
          className="infrascan-tabular"
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
            gap: "var(--space-2)",
          }}
        >
          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Centerline Length</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {formatMetric(crackGeometry?.length_mm, "mm")}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Max Aperture Width</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {formatMetric(crackGeometry?.max_width_mm, "mm")}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Mean Aperture Width</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {formatMetric(crackGeometry?.avg_width_mm, "mm")}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Crack Orientation</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {!isAvailable
                ? "Unavailable"
                : !crackDetected
                ? "None detected"
                : crackGeometry.orientation_deg !== null && crackGeometry.orientation_deg !== undefined
                ? `${crackGeometry.orientation_deg}°`
                : "Unavailable"}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Crack Area</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {crackAreaMm2}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Measurement Samples</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {sampleCount}
            </div>
          </div>
        </div>
      </div>

      {/* SECTION B — MEASUREMENT DISTRIBUTION */}
      <div>
        <div
          style={{
            fontSize: "0.6875rem",
            fontWeight: "var(--font-bold)",
            textTransform: "uppercase",
            letterSpacing: "0.05em",
            color: "var(--color-text-secondary)",
            marginBottom: "var(--space-1)",
          }}
        >
          B. Measurement Distribution
        </div>

        <div
          className="infrascan-tabular"
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
            gap: "var(--space-2)",
          }}
        >
          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Minimum Aperture</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {minWidth !== null ? `${minWidth} mm` : "Unavailable"}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Maximum Aperture</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {maxWidth !== null ? `${maxWidth} mm` : "Unavailable"}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Mean / Median Aperture</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {meanWidth !== null ? `${meanWidth} mm` : "Unavailable"} /{" "}
              {medianWidth !== null ? `${medianWidth} mm` : "N/A"}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Width Variation</div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)" }}>
              {widthVariation}
            </div>
          </div>
        </div>
      </div>

      {/* SECTION C — CALIBRATION INFORMATION */}
      <CalibrationPanel crackGeometry={crackGeometry} dimensions={dimensions} />
    </div>
  );
}

export default GeometryMetrics;
