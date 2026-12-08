import React from "react";
import { StatusBadge } from "../ui";

function getSeverityBadgeStatus(severity) {
  const s = String(severity || "").toLowerCase();
  if (s === "critical") return "critical";
  if (s === "severe" || s === "poor") return "poor";
  if (s === "moderate" || s === "fair") return "warning";
  if (s === "minor" || s === "good" || s === "satisfactory") return "success";
  return "neutral";
}

export function DefectRegister({
  hasInspection = false,
  detections = [],
  selectedDefectIndex = null,
  onSelectDefectIndex,
  hiddenDefectIndices = [],
  onToggleDefectVisibility,
}) {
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
          Localized Defect Register ({hasInspection ? detections.length : 0})
        </span>

        {selectedDefectIndex !== null && (
          <button
            type="button"
            onClick={() => onSelectDefectIndex && onSelectDefectIndex(null)}
            style={{
              background: "transparent",
              border: "none",
              padding: 0,
              fontSize: "0.6875rem",
              fontWeight: "var(--font-semibold)",
              color: "var(--color-accent-text)",
              cursor: "pointer",
            }}
          >
            Clear Highlight
          </button>
        )}
      </div>

      {!hasInspection ? (
        <div
          style={{
            padding: "var(--space-3)",
            backgroundColor: "var(--color-bg-elevated)",
            border: "var(--border-subtle)",
            borderRadius: "var(--radius-md)",
            fontSize: "var(--text-xs)",
            color: "var(--color-text-secondary)",
          }}
        >
          Unavailable until an inspection capture is processed.
        </div>
      ) : detections.length === 0 ? (
        <div
          style={{
            padding: "var(--space-3)",
            backgroundColor: "var(--color-bg-elevated)",
            border: "var(--border-subtle)",
            borderRadius: "var(--radius-md)",
            fontSize: "var(--text-xs)",
            color: "var(--color-text-secondary)",
          }}
        >
          No localized structural defects detected in this capture.
        </div>
      ) : (
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "var(--space-2)",
            maxHeight: "15rem",
            overflowY: "auto",
          }}
        >
          {detections.map((d, idx) => {
            const isSelected = selectedDefectIndex === idx;
            const isHidden = hiddenDefectIndices.includes(idx);
            const hasCoords =
              typeof d.bbox_xmin === "number" &&
              typeof d.bbox_ymin === "number" &&
              typeof d.bbox_xmax === "number" &&
              typeof d.bbox_ymax === "number";

            const spanPx = hasCoords
              ? `${Math.round(d.bbox_xmax - d.bbox_xmin)}×${Math.round(d.bbox_ymax - d.bbox_ymin)} px`
              : null;

            return (
              <div
                key={d.defect_id || idx}
                className="infrascan-tabular"
                style={{
                  display: "flex",
                  alignItems: "stretch",
                  justifyContent: "space-between",
                  gap: "var(--space-2)",
                  backgroundColor: isSelected
                    ? "var(--color-accent-subtle)"
                    : "var(--color-bg-elevated)",
                  borderWidth: "1px",
                  borderStyle: "solid",
                  borderColor: isSelected
                    ? "var(--color-accent-interactive)"
                    : "var(--color-border-subtle)",
                  borderRadius: "var(--radius-md)",
                  opacity: isHidden ? 0.62 : 1,
                }}
              >
                <button
                  type="button"
                  onClick={() => hasCoords && onSelectDefectIndex && onSelectDefectIndex(idx)}
                  disabled={!hasCoords}
                  style={{
                    flex: "1 1 auto",
                    minWidth: 0,
                    padding: "var(--space-2) var(--space-3)",
                    background: "transparent",
                    border: "none",
                    textAlign: "left",
                    cursor: hasCoords ? "pointer" : "default",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "var(--space-2)" }}>
                    <span style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
                      #{idx + 1} {String(d.defect_type || "Defect").replace(/_/g, " ")}
                    </span>
                    <StatusBadge status={getSeverityBadgeStatus(d.severity)} showDot={false}>
                      {d.severity || "Unrated"}
                    </StatusBadge>
                  </div>

                  <div
                    className="infrascan-mono-metric"
                    style={{
                      marginTop: "3px",
                      fontSize: "0.6875rem",
                      color: "var(--color-text-secondary)",
                      display: "flex",
                      flexWrap: "wrap",
                      gap: "var(--space-2)",
                    }}
                  >
                    <span>
                      Conf:{" "}
                      <strong style={{ color: "var(--color-text-primary)" }}>
                        {typeof d.confidence_score === "number"
                          ? `${(d.confidence_score * 100).toFixed(1)}%`
                          : "N/A"}
                      </strong>
                    </span>
                    <span>•</span>
                    <span>
                      Severity: <strong>{d.severity_score ?? "N/A"}/100</strong>
                    </span>
                    {spanPx && (
                      <>
                        <span>•</span>
                        <span>ROI: {spanPx}</span>
                      </>
                    )}
                  </div>
                </button>

                {hasCoords && typeof onToggleDefectVisibility === "function" && (
                  <button
                    type="button"
                    onClick={() => onToggleDefectVisibility(idx)}
                    aria-label={isHidden ? `Show overlay #${idx + 1}` : `Hide overlay #${idx + 1}`}
                    title={isHidden ? "Show overlay in viewer" : "Hide overlay in viewer"}
                    style={{
                      padding: "0 var(--space-2)",
                      background: "transparent",
                      borderLeft: "1px solid var(--color-border-subtle)",
                      borderTop: "none",
                      borderRight: "none",
                      borderBottom: "none",
                      fontSize: "0.6875rem",
                      fontWeight: "var(--font-semibold)",
                      color: isHidden ? "var(--color-text-secondary)" : "var(--color-accent-text)",
                      cursor: "pointer",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {isHidden ? "Show" : "Hide"}
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default DefectRegister;
