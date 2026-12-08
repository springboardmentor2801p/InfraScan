import React from "react";

const XAI_SUBMODES = [
  { id: "blended", label: "Heatmap Blended" },
  { id: "heatmap", label: "Grad-CAM Heatmap" },
  { id: "original", label: "Original Image" },
  { id: "comparison", label: "Segmentation + Grad-CAM" },
];

export function SaliencyControls({
  xaiSubMode = "blended",
  onSelectXaiSubMode,
  opacity = 0.45,
  onChangeOpacity,
  onResetOpacity,
  hasHeatmap = false,
  hasSegmentation = false,
}) {
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "6px",
        width: "100%",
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
        {/* Sub-mode selector */}
        <div
          role="group"
          aria-label="Grad-CAM explainability display modes"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "4px",
            flexWrap: "wrap",
          }}
        >
          {XAI_SUBMODES.map((m) => {
            const isDisabled =
              (m.id === "heatmap" && !hasHeatmap) ||
              (m.id === "blended" && !hasHeatmap) ||
              (m.id === "comparison" && (!hasHeatmap || !hasSegmentation));
            const isActive = xaiSubMode === m.id;

            return (
              <button
                key={m.id}
                type="button"
                disabled={isDisabled}
                onClick={() => onSelectXaiSubMode && onSelectXaiSubMode(m.id)}
                style={{
                  padding: "2px var(--space-2)",
                  fontSize: "0.6875rem",
                  fontWeight: isActive ? "var(--font-semibold)" : "var(--font-medium)",
                  color: isDisabled ? "#475569" : isActive ? "#ffffff" : "#cbd5e1",
                  backgroundColor: isActive ? "#0f766e" : "#1e293b",
                  borderWidth: "1px",
                  borderStyle: "solid",
                  borderColor: isActive ? "#2dd4bf" : "#334155",
                  borderRadius: "var(--radius-sm)",
                  cursor: isDisabled ? "not-allowed" : "pointer",
                  whiteSpace: "nowrap",
                }}
              >
                {m.label}
              </button>
            );
          })}
        </div>

        {/* Opacity Slider + Reset Control */}
        <div
          className="infrascan-tabular"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "var(--space-2)",
            color: "#cbd5e1",
            fontSize: "0.6875rem",
          }}
        >
          <label
            htmlFor="infrascan-gradcam-opacity-slider"
            style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
          >
            <span>Heatmap Opacity:</span>
            <input
              id="infrascan-gradcam-opacity-slider"
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={opacity}
              disabled={!hasHeatmap || xaiSubMode === "original"}
              aria-label="Grad-CAM heatmap overlay opacity"
              onChange={(e) => onChangeOpacity && onChangeOpacity(parseFloat(e.target.value))}
              style={{ width: "5.5rem", cursor: hasHeatmap ? "pointer" : "not-allowed" }}
            />
            <span className="infrascan-mono-metric" style={{ minWidth: "2.5rem", textAlign: "right", color: "#2dd4bf" }}>
              {Math.round(opacity * 100)}%
            </span>
          </label>

          <button
            type="button"
            disabled={!hasHeatmap || Math.abs(opacity - 0.45) < 0.01}
            onClick={onResetOpacity}
            title="Reset opacity to 45% default"
            style={{
              padding: "1px 6px",
              fontSize: "0.6875rem",
              backgroundColor: "#1e293b",
              border: "1px solid #334155",
              borderRadius: "var(--radius-sm)",
              color: !hasHeatmap || Math.abs(opacity - 0.45) < 0.01 ? "#475569" : "#fcd34d",
              cursor: !hasHeatmap || Math.abs(opacity - 0.45) < 0.01 ? "not-allowed" : "pointer",
            }}
          >
            Reset (45%)
          </button>
        </div>
      </div>

      {/* Attention Color Scale Legend */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
          flexWrap: "wrap",
          fontSize: "0.6875rem",
          color: "#94a3b8",
        }}
      >
        <div style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
          <span>Low Attention</span>
          <span
            aria-hidden="true"
            style={{
              display: "inline-block",
              width: "5.5rem",
              height: "0.45rem",
              borderRadius: "9999px",
              background: "linear-gradient(90deg, #1d4ed8 0%, #06b6d4 35%, #facc15 70%, #ef4444 100%)",
              border: "1px solid #334155",
            }}
          />
          <span>High Saliency</span>
        </div>
        <span>Grad-CAM visualizes neural attention gradients (not proof of structural failure).</span>
      </div>
    </div>
  );
}

export default SaliencyControls;
