import React from "react";
import { SaliencyControls } from "./SaliencyControls";

const VISUALIZATION_MODES = [
  { id: "raw", label: "1. Raw Capture", shortDesc: "Unprocessed field capture" },
  { id: "overlay", label: "2. Defect Overlays", shortDesc: "AI bounding boxes & labels" },
  { id: "unet", label: "3. Segmentation Mask", shortDesc: "Attention U-Net pixel mask" },
  { id: "xai", label: "4. Explainability (Grad-CAM)", shortDesc: "Neural attention heatmap" },
  { id: "metrology", label: "5. Metrology Analysis", shortDesc: "Interactive pixel ruler & calibrated geometry" },
];

export function EvidenceToolbar({
  activeLayer = "overlay",
  onSelectLayer,
  modeAvailability = {},
  detectionsCount = 0,
  hiddenDefectCount = 0,
  onShowAllDefects,
  zoomLevel = 1,
  onZoomIn,
  onZoomOut,
  onFitToCanvas,
  onResetView,
  maskOpacity = 0.85,
  onChangeMaskOpacity,
  showMaskUnderlay = true,
  onToggleMaskUnderlay,
  xaiSubMode = "blended",
  onSelectXaiSubMode,
  xaiOpacity = 0.45,
  onChangeXaiOpacity,
  onResetXaiOpacity,
  rulerActive = false,
  onToggleRuler,
  rulerPointsCount = 0,
  onResetRuler,
  showCoordinateGrid = true,
  onToggleCoordinateGrid,
  hasInspection = false,
}) {
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        backgroundColor: "#1e293b",
        borderBottom: "1px solid #334155",
      }}
    >
      {/* Primary 5-Mode Switcher + Zoom/Fit/Reset Controls */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
          flexWrap: "wrap",
          padding: "var(--space-2) var(--space-3)",
        }}
      >
        <div
          role="tablist"
          aria-label="Evidence visualization modes"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-1)",
            flexWrap: "wrap",
          }}
        >
          {VISUALIZATION_MODES.map((mode) => {
            const isActive = activeLayer === mode.id;
            const available = Boolean(modeAvailability[mode.id]);
            const label =
              mode.id === "overlay" && hasInspection
                ? `${mode.label} (${detectionsCount})`
                : mode.label;

            return (
              <button
                key={mode.id}
                type="button"
                role="tab"
                aria-selected={isActive}
                title={mode.shortDesc}
                onClick={() => onSelectLayer(mode.id)}
                style={{
                  padding: "var(--space-1) var(--space-2)",
                  fontFamily: "var(--font-sans)",
                  fontSize: "var(--text-xs)",
                  fontWeight: isActive ? "var(--font-semibold)" : "var(--font-medium)",
                  color: isActive ? "#ffffff" : available || !hasInspection ? "#cbd5e1" : "#94a3b8",
                  backgroundColor: isActive ? "#0f766e" : "#0f172a",
                  borderWidth: "1px",
                  borderStyle: "solid",
                  borderColor: isActive ? "#2dd4bf" : "#334155",
                  borderRadius: "var(--radius-sm)",
                  cursor: "pointer",
                  whiteSpace: "nowrap",
                  transition: "background-color var(--transition-fast), border-color var(--transition-fast)",
                }}
              >
                {label}
              </button>
            );
          })}
        </div>

        {/* Zoom, Fit & Reset Controls */}
        <div
          className="infrascan-tabular"
          role="group"
          aria-label="Viewport zoom and pan controls"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "2px",
            backgroundColor: "#0f172a",
            border: "1px solid #334155",
            borderRadius: "var(--radius-sm)",
            padding: "2px",
          }}
        >
          <button
            type="button"
            onClick={onZoomOut}
            disabled={!hasInspection || zoomLevel <= 0.5}
            aria-label="Zoom out"
            title="Zoom out"
            style={{
              width: "1.5rem",
              height: "1.5rem",
              backgroundColor: "transparent",
              border: "none",
              color: !hasInspection || zoomLevel <= 0.5 ? "#475569" : "#e2e8f0",
              fontWeight: "var(--font-bold)",
              cursor: !hasInspection || zoomLevel <= 0.5 ? "not-allowed" : "pointer",
            }}
          >
            −
          </button>

          <span
            className="infrascan-mono-metric"
            style={{
              minWidth: "2.9rem",
              textAlign: "center",
              fontSize: "0.6875rem",
              color: "#cbd5e1",
            }}
          >
            {Math.round(zoomLevel * 100)}%
          </span>

          <button
            type="button"
            onClick={onZoomIn}
            disabled={!hasInspection || zoomLevel >= 4}
            aria-label="Zoom in"
            title="Zoom in"
            style={{
              width: "1.5rem",
              height: "1.5rem",
              backgroundColor: "transparent",
              border: "none",
              color: !hasInspection || zoomLevel >= 4 ? "#475569" : "#e2e8f0",
              fontWeight: "var(--font-bold)",
              cursor: !hasInspection || zoomLevel >= 4 ? "not-allowed" : "pointer",
            }}
          >
            +
          </button>

          <button
            type="button"
            onClick={onFitToCanvas}
            disabled={!hasInspection}
            title="Fit image to available canvas"
            style={{
              padding: "0 var(--space-2)",
              height: "1.5rem",
              backgroundColor: "transparent",
              borderLeft: "1px solid #334155",
              borderTop: "none",
              borderRight: "none",
              borderBottom: "none",
              fontSize: "0.6875rem",
              fontWeight: "var(--font-semibold)",
              color: !hasInspection ? "#475569" : "#cbd5e1",
              cursor: !hasInspection ? "not-allowed" : "pointer",
            }}
          >
            Fit
          </button>

          <button
            type="button"
            onClick={onResetView}
            disabled={!hasInspection || zoomLevel === 1}
            title="Reset zoom and pan"
            style={{
              padding: "0 var(--space-2)",
              height: "1.5rem",
              backgroundColor: zoomLevel !== 1 ? "#1e293b" : "transparent",
              borderLeft: "1px solid #334155",
              borderTop: "none",
              borderRight: "none",
              borderBottom: "none",
              fontSize: "0.6875rem",
              fontWeight: "var(--font-semibold)",
              color: !hasInspection || zoomLevel === 1 ? "#475569" : "#2dd4bf",
              cursor: !hasInspection || zoomLevel === 1 ? "not-allowed" : "pointer",
            }}
          >
            Reset
          </button>
        </div>
      </div>

      {/* Mode-Specific Contextual Sub-Toolbar */}
      {hasInspection && (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "var(--space-3)",
            flexWrap: "wrap",
            padding: "6px var(--space-3)",
            backgroundColor: "#0f172a",
            borderTop: "1px solid #334155",
            fontSize: "0.6875rem",
            color: "#94a3b8",
          }}
        >
          {activeLayer === "raw" && (
            <span>
              Mode: <strong style={{ color: "#e2e8f0" }}>Raw Capture</strong> • Wheel-zoom or drag to pan surface texture.
            </span>
          )}

          {activeLayer === "overlay" && (
            <>
              <span>
                Mode: <strong style={{ color: "#2dd4bf" }}>Defect Overlays</strong> • Click any box or register item to synchronize selection.
              </span>
              {hiddenDefectCount > 0 && (
                <button
                  type="button"
                  onClick={onShowAllDefects}
                  style={{
                    background: "transparent",
                    border: "1px solid #334155",
                    borderRadius: "var(--radius-sm)",
                    padding: "1px var(--space-2)",
                    color: "#2dd4bf",
                    fontSize: "0.6875rem",
                    cursor: "pointer",
                  }}
                >
                  Show All Overlays ({hiddenDefectCount} hidden)
                </button>
              )}
            </>
          )}

          {activeLayer === "unet" && (
            <>
              <span>
                Mode: <strong style={{ color: "#38bdf8" }}>Attention U-Net Segmentation Mask</strong>
              </span>
              <div style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-3)" }}>
                <label style={{ display: "inline-flex", alignItems: "center", gap: "4px", cursor: "pointer", color: "#cbd5e1" }}>
                  <input
                    type="checkbox"
                    checked={showMaskUnderlay}
                    onChange={(e) => onToggleMaskUnderlay && onToggleMaskUnderlay(e.target.checked)}
                  />
                  Align over Raw Capture
                </label>
                <label className="infrascan-tabular" style={{ display: "inline-flex", alignItems: "center", gap: "6px", color: "#cbd5e1" }}>
                  Opacity:
                  <input
                    type="range"
                    min="0.15"
                    max="1"
                    step="0.05"
                    value={maskOpacity}
                    onChange={(e) => onChangeMaskOpacity && onChangeMaskOpacity(parseFloat(e.target.value))}
                    style={{ width: "4.5rem" }}
                  />
                  <span className="infrascan-mono-metric">{Math.round(maskOpacity * 100)}%</span>
                </label>
              </div>
            </>
          )}

          {activeLayer === "xai" && (
            <SaliencyControls
              xaiSubMode={xaiSubMode}
              onSelectXaiSubMode={onSelectXaiSubMode}
              opacity={xaiOpacity}
              onChangeOpacity={onChangeXaiOpacity}
              onResetOpacity={onResetXaiOpacity}
              hasHeatmap={Boolean(modeAvailability.xai)}
              hasSegmentation={Boolean(modeAvailability.unet)}
            />
          )}

          {activeLayer === "metrology" && (
            <>
              <div style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-2)", flexWrap: "wrap" }}>
                <button
                  type="button"
                  onClick={onToggleRuler}
                  style={{
                    padding: "2px var(--space-2)",
                    borderRadius: "var(--radius-sm)",
                    borderWidth: "1px",
                    borderStyle: "solid",
                    borderColor: rulerActive ? "#38bdf8" : "#334155",
                    backgroundColor: rulerActive ? "rgba(56, 189, 248, 0.18)" : "#1e293b",
                    color: rulerActive ? "#38bdf8" : "#cbd5e1",
                    fontWeight: "var(--font-semibold)",
                    fontSize: "0.6875rem",
                    cursor: "pointer",
                  }}
                >
                  {rulerActive ? "Pixel Ruler: Active (Click P1 & P2)" : "Enable Pixel Ruler"}
                </button>

                {rulerPointsCount > 0 && (
                  <button
                    type="button"
                    onClick={onResetRuler}
                    style={{
                      padding: "2px var(--space-2)",
                      borderRadius: "var(--radius-sm)",
                      border: "1px solid #334155",
                      backgroundColor: "#1e293b",
                      color: "#fcd34d",
                      fontSize: "0.6875rem",
                      cursor: "pointer",
                    }}
                  >
                    Clear Ruler
                  </button>
                )}

                <label style={{ display: "inline-flex", alignItems: "center", gap: "4px", cursor: "pointer", color: "#cbd5e1" }}>
                  <input
                    type="checkbox"
                    checked={showCoordinateGrid}
                    onChange={(e) => onToggleCoordinateGrid && onToggleCoordinateGrid(e.target.checked)}
                  />
                  Coordinate Grid
                </label>
              </div>

              <span>
                {rulerActive
                  ? rulerPointsCount === 0
                    ? "Click image to set start point (P1)"
                    : rulerPointsCount === 1
                    ? "Click image to set end point (P2)"
                    : "Click image again to start a new measurement"
                  : "Enable Pixel Ruler for manual point-to-point distance measurement"}
              </span>
            </>
          )}
        </div>
      )}
    </div>
  );
}

export default EvidenceToolbar;
