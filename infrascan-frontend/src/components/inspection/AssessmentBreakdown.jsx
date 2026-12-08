import React, { useState } from "react";
import { StatusBadge } from "../ui";

const CONDITION_BANDS = [
  { label: "Critical", range: "0–39", min: 0, max: 40, color: "#ef4444" },
  { label: "Poor", range: "40–54", min: 40, max: 55, color: "#f97316" },
  { label: "Fair", range: "55–69", min: 55, max: 70, color: "#f59e0b" },
  { label: "Satisfactory", range: "70–84", min: 70, max: 85, color: "#38bdf8" },
  { label: "Good / Sound", range: "85–100", min: 85, max: 100, color: "#10b981" },
];

function getConditionBadgeStatus(indexValue, rating) {
  const r = String(rating || "").toLowerCase();
  if (r.includes("critical") || r.includes("very poor") || (typeof indexValue === "number" && indexValue < 40)) {
    return "critical";
  }
  if (r === "poor" || (typeof indexValue === "number" && indexValue < 55)) {
    return "poor";
  }
  if (r === "fair" || (typeof indexValue === "number" && indexValue < 70)) {
    return "warning";
  }
  if (r === "satisfactory" || (typeof indexValue === "number" && indexValue < 85)) {
    return "information";
  }
  if (typeof indexValue === "number") {
    return "success";
  }
  return "neutral";
}

export function AssessmentBreakdown({
  conditionAssessment = null,
  selectedAssetObj = null,
  inspectionResult = null,
  detections = [],
  isUploading = false,
}) {
  const [expanded, setExpanded] = useState(false);

  const indexName =
    conditionAssessment?.condition_index_name ||
    (String(inspectionResult?.asset_type || selectedAssetObj?.asset_type || "") === "Bridge"
      ? "BCI"
      : "PCI");

  const hasValidScore =
    conditionAssessment !== null &&
    typeof conditionAssessment.condition_index === "number" &&
    !Number.isNaN(conditionAssessment.condition_index);

  const clampedScore = hasValidScore
    ? Math.max(0, Math.min(100, conditionAssessment.condition_index))
    : null;

  // Check if backend explicitly exposed deduct-value breakdown arrays/scalars
  const deductItems = Array.isArray(conditionAssessment?.deduct_values)
    ? conditionAssessment.deduct_values
    : Array.isArray(conditionAssessment?.distress_deducts)
    ? conditionAssessment.distress_deducts
    : null;

  const initialScore =
    typeof conditionAssessment?.initial_score === "number"
      ? conditionAssessment.initial_score
      : null;

  const correctedDeductValue =
    typeof conditionAssessment?.corrected_deduct_value === "number"
      ? conditionAssessment.corrected_deduct_value
      : typeof conditionAssessment?.cdv === "number"
      ? conditionAssessment.cdv
      : null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-2)" }}>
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
          B. ASTM D6433 / {indexName} Condition Assessment
        </span>
        {conditionAssessment && (
          <StatusBadge
            status={getConditionBadgeStatus(
              conditionAssessment.condition_index,
              conditionAssessment.structural_rating
            )}
          >
            {conditionAssessment.structural_rating || "Unrated"}
          </StatusBadge>
        )}
      </div>

      <div
        style={{
          padding: "var(--space-3) var(--space-4)",
          backgroundColor: "var(--color-bg-elevated)",
          border: "var(--border-default)",
          borderLeftWidth: "4px",
          borderLeftColor: conditionAssessment?.rating_color || "var(--color-border-strong)",
          borderRadius: "var(--radius-md)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-3)",
        }}
      >
        {isUploading ? (
          <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "var(--color-text-secondary)" }}>
            Computing {indexName} condition score...
          </div>
        ) : !hasValidScore ? (
          <div>
            <div style={{ fontSize: "var(--text-lg)", fontWeight: "var(--font-bold)", color: "var(--color-text-secondary)" }}>
              Unavailable
            </div>
            <div style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)", marginTop: "2px" }}>
              Execute an inspection capture to compute {indexName} structural health rating.
            </div>
          </div>
        ) : (
          <>
            {/* Score Readout */}
            <div
              className="infrascan-tabular"
              style={{
                display: "flex",
                alignItems: "baseline",
                justifyContent: "space-between",
                gap: "var(--space-2)",
              }}
            >
              <div>
                <span
                  style={{
                    fontSize: "var(--text-2xl)",
                    fontWeight: "var(--font-bold)",
                    color: conditionAssessment.rating_color || "var(--color-text-primary)",
                  }}
                >
                  {conditionAssessment.condition_index}
                </span>
                <span style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)", marginLeft: "4px" }}>
                  / 100 ({indexName})
                </span>
              </div>

              <span style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
                {conditionAssessment.structural_rating}
              </span>
            </div>

            {/* 0–100 Condition Scale Visualization */}
            <div>
              <div
                style={{
                  position: "relative",
                  height: "0.625rem",
                  width: "100%",
                  borderRadius: "var(--radius-sm)",
                  overflow: "hidden",
                  display: "flex",
                  border: "var(--border-subtle)",
                }}
                aria-label={`${indexName} condition scale showing ${clampedScore} out of 100`}
              >
                {CONDITION_BANDS.map((band) => (
                  <div
                    key={band.label}
                    title={`${band.label} (${band.range})`}
                    style={{
                      width: `${band.max - band.min}%`,
                      backgroundColor: band.color,
                      opacity: 0.85,
                    }}
                  />
                ))}
              </div>

              {/* Position Indicator */}
              <div style={{ position: "relative", height: "0.75rem", marginTop: "2px" }}>
                <div
                  style={{
                    position: "absolute",
                    left: `calc(${clampedScore}% - 5px)`,
                    top: 0,
                    width: 0,
                    height: 0,
                    borderLeft: "5px solid transparent",
                    borderRight: "5px solid transparent",
                    borderBottom: "6px solid var(--color-text-primary)",
                  }}
                />
              </div>

              <div
                className="infrascan-mono-metric"
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  fontSize: "0.625rem",
                  color: "var(--color-text-secondary)",
                }}
              >
                <span>0 (Critical)</span>
                <span>40</span>
                <span>55</span>
                <span>70</span>
                <span>85</span>
                <span>100 (Sound)</span>
              </div>
            </div>

            <div style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
              Recommended Action:{" "}
              <strong style={{ color: "var(--color-text-primary)" }}>
                {conditionAssessment.recommended_action || "Routine Monitoring"}
              </strong>
            </div>

            {/* Expandable Assessment Breakdown */}
            <div style={{ borderTop: "var(--border-subtle)", paddingTop: "var(--space-2)" }}>
              <button
                type="button"
                aria-expanded={expanded}
                onClick={() => setExpanded((prev) => !prev)}
                style={{
                  width: "100%",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  background: "transparent",
                  border: "none",
                  padding: 0,
                  fontSize: "0.6875rem",
                  fontWeight: "var(--font-semibold)",
                  color: "var(--color-accent-text)",
                  cursor: "pointer",
                }}
              >
                <span>Assessment Breakdown ({indexName} Scoring Basis)</span>
                <span className="infrascan-mono-metric">{expanded ? "▲ Hide" : "▼ Expand"}</span>
              </button>

              {expanded && (
                <div
                  className="infrascan-tabular"
                  style={{
                    marginTop: "var(--space-2)",
                    padding: "var(--space-2)",
                    backgroundColor: "var(--color-bg-surface)",
                    border: "var(--border-subtle)",
                    borderRadius: "var(--radius-sm)",
                    display: "flex",
                    flexDirection: "column",
                    gap: "6px",
                    fontSize: "0.6875rem",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <span style={{ color: "var(--color-text-secondary)" }}>Asset Type / Standard:</span>
                    <strong>
                      {inspectionResult?.asset_type || selectedAssetObj?.asset_type || "Infrastructure"} ({indexName})
                    </strong>
                  </div>

                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <span style={{ color: "var(--color-text-secondary)" }}>Assessment ID:</span>
                    <span className="infrascan-mono-metric">
                      {inspectionResult?.inspection_id ? String(inspectionResult.inspection_id).slice(0, 8) : "Unavailable"}
                    </span>
                  </div>

                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <span style={{ color: "var(--color-text-secondary)" }}>Localized Distresses Evaluated:</span>
                    <strong>{detections.length}</strong>
                  </div>

                  {initialScore !== null && (
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <span style={{ color: "var(--color-text-secondary)" }}>Initial Condition Score:</span>
                      <strong className="infrascan-mono-metric">{initialScore}</strong>
                    </div>
                  )}

                  {correctedDeductValue !== null && (
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <span style={{ color: "var(--color-text-secondary)" }}>Corrected Deduct Value (CDV):</span>
                      <strong className="infrascan-mono-metric">{correctedDeductValue}</strong>
                    </div>
                  )}

                  {deductItems && deductItems.length > 0 ? (
                    <div style={{ marginTop: "4px" }}>
                      <div style={{ fontWeight: "var(--font-semibold)", marginBottom: "2px" }}>
                        Individual Distress Deduct Values:
                      </div>
                      {deductItems.map((dv, i) => (
                        <div key={i} style={{ display: "flex", justifyContent: "space-between", color: "var(--color-text-secondary)" }}>
                          <span>{dv.defect_type || `Distress #${i + 1}`}</span>
                          <span className="infrascan-mono-metric">-{dv.deduct_value}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div style={{ color: "var(--color-text-secondary)", fontStyle: "italic", marginTop: "2px" }}>
                      Intermediate per-distress deduct values and CDV curves are computed inside the backend severity engine and not itemized in this API payload; final {indexName} score ({conditionAssessment.condition_index}/100) and classification ({conditionAssessment.structural_rating}) are shown directly from backend output.
                    </div>
                  )}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export default AssessmentBreakdown;
