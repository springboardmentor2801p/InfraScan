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

export function DistressAnalysis({
  hasInspection = false,
  detections = [],
  selectedDefectIndex = null,
  onSelectDefectIndex,
  crackGeometry = null,
  segmentation = null,
  urls = {},
}) {
  if (!hasInspection || detections.length === 0) return null;

  const activeIdx =
    selectedDefectIndex !== null && detections[selectedDefectIndex]
      ? selectedDefectIndex
      : 0;
  const defect = detections[activeIdx];
  const isCrackType = /crack/i.test(String(defect.defect_type || ""));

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
          flexWrap: "wrap",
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
          Distress Classification Breakdown (#{activeIdx + 1})
        </span>
        <StatusBadge status={getSeverityBadgeStatus(defect.severity)}>
          {defect.severity || "Unrated"}
        </StatusBadge>
      </div>

      {/* Quick Defect Selector Pills for Synchronized Multi-View Inspection */}
      {detections.length > 1 && (
        <div style={{ display: "flex", gap: "4px", flexWrap: "wrap" }}>
          {detections.map((d, idx) => {
            const isSel = activeIdx === idx;
            return (
              <button
                key={idx}
                type="button"
                onClick={() => onSelectDefectIndex && onSelectDefectIndex(idx)}
                className="infrascan-mono-metric"
                style={{
                  padding: "2px 7px",
                  fontSize: "0.6875rem",
                  fontWeight: isSel ? "var(--font-bold)" : "var(--font-medium)",
                  color: isSel ? "#ffffff" : "var(--color-text-primary)",
                  backgroundColor: isSel ? "var(--color-accent-primary)" : "var(--color-bg-surface)",
                  border: "var(--border-default)",
                  borderRadius: "var(--radius-sm)",
                  cursor: "pointer",
                }}
              >
                #{idx + 1}
              </button>
            );
          })}
        </div>
      )}

      <div
        className="infrascan-tabular"
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: "var(--space-2)",
          fontSize: "0.6875rem",
        }}
      >
        <div>
          <div style={{ color: "var(--color-text-secondary)" }}>Defect Category</div>
          <div style={{ fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
            {String(defect.defect_type || "Unknown").replace(/_/g, " ")}
          </div>
        </div>

        <div>
          <div style={{ color: "var(--color-text-secondary)" }}>Confidence / Severity Score</div>
          <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-bold)" }}>
            {typeof defect.confidence_score === "number"
              ? `${(defect.confidence_score * 100).toFixed(1)}%`
              : "N/A"}{" "}
            • {defect.severity_score ?? "N/A"}/100
          </div>
        </div>

        {isCrackType && (
          <>
            <div>
              <div style={{ color: "var(--color-text-secondary)" }}>Measured Crack Width</div>
              <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-semibold)" }}>
                {typeof defect.max_width_mm === "number"
                  ? `${defect.max_width_mm} mm`
                  : typeof crackGeometry?.max_width_mm === "number"
                  ? `${crackGeometry.max_width_mm} mm (frame max)`
                  : "Unavailable"}
              </div>
            </div>

            <div>
              <div style={{ color: "var(--color-text-secondary)" }}>Measured Crack Length</div>
              <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-semibold)" }}>
                {typeof defect.length_mm === "number"
                  ? `${defect.length_mm} mm`
                  : typeof crackGeometry?.length_mm === "number"
                  ? `${crackGeometry.length_mm} mm (frame span)`
                  : "Unavailable"}
              </div>
            </div>
          </>
        )}

        <div>
          <div style={{ color: "var(--color-text-secondary)" }}>Segmentation Region</div>
          <div style={{ fontWeight: "var(--font-semibold)" }}>
            {urls?.mask_image
              ? `Mask Available (${segmentation?.crack_pixels ?? "N/A"} px)`
              : "Unavailable"}
          </div>
        </div>

        <div>
          <div style={{ color: "var(--color-text-secondary)" }}>AI Attention Region</div>
          <div style={{ fontWeight: "var(--font-semibold)" }}>
            {urls?.gradcam_image ? "Grad-CAM Aligned" : "Unavailable"}
          </div>
        </div>
      </div>
    </div>
  );
}

export default DistressAnalysis;
