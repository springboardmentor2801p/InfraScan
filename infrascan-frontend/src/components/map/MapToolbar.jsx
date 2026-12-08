import React from "react";
import { Button, StatusBadge } from "../ui";

export const GIS_LAYERS = [
  { id: "distribution", label: "1. Asset Distribution", desc: "All registered PostGIS assets by category" },
  { id: "health", label: "2. Structural Health", desc: "ASTM D6433 / BCI-PCI condition rating" },
  { id: "defects", label: "3. Defect Distribution", desc: "Logged structural distress hotspots" },
  { id: "priority", label: "4. Maintenance Priority", desc: "Intervention urgency ranking" },
  { id: "coverage", label: "5. Inspection Coverage", desc: "Assessed vs. uninspected assets" },
  { id: "density", label: "6. Geographic Density", desc: "Spatial cluster density overview" },
];

export const BASEMAP_OPTIONS = [
  { id: "dark", label: "Dark GIS" },
  { id: "street", label: "Street Map" },
  { id: "satellite", label: "Satellite" },
];

export function MapToolbar({
  activeLayer = "health",
  onSelectLayer,
  basemap = "dark",
  onSelectBasemap,
  onZoomIn,
  onZoomOut,
  onResetExtent,
  onFitAllAssets,
  isFullscreen = false,
  onToggleFullscreen,
  onRefreshData,
  isLoading = false,
  cursorCoords = null,
  showLegend = true,
  onToggleLegend,
  visibleCount = 0,
  totalValidCoords = 0,
}) {
  return (
    <div
      style={{
        backgroundColor: "var(--color-bg-surface)",
        border: "var(--border-default)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-2) var(--space-3)",
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-2)",
        boxShadow: "var(--shadow-xs)",
      }}
    >
      {/* Row 1: Layer Switcher + Basemap + Refresh & Fullscreen */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
          flexWrap: "wrap",
        }}
      >
        <div
          role="tablist"
          aria-label="Geospatial intelligence layers"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "4px",
            flexWrap: "wrap",
          }}
        >
          {GIS_LAYERS.map((layer) => {
            const isActive = activeLayer === layer.id;
            return (
              <button
                key={layer.id}
                type="button"
                role="tab"
                aria-selected={isActive}
                title={layer.desc}
                onClick={() => onSelectLayer && onSelectLayer(layer.id)}
                style={{
                  padding: "4px var(--space-2)",
                  fontFamily: "var(--font-sans)",
                  fontSize: "var(--text-xs)",
                  fontWeight: isActive ? "var(--font-semibold)" : "var(--font-medium)",
                  color: isActive ? "#ffffff" : "var(--color-text-primary)",
                  backgroundColor: isActive ? "var(--color-accent-primary)" : "var(--color-bg-elevated)",
                  borderWidth: "1px",
                  borderStyle: "solid",
                  borderColor: isActive ? "var(--color-accent-interactive)" : "var(--color-border)",
                  borderRadius: "var(--radius-sm)",
                  cursor: "pointer",
                  whiteSpace: "nowrap",
                }}
              >
                {layer.label}
              </button>
            );
          })}
        </div>

        <div style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-2)", flexWrap: "wrap" }}>
          {/* Basemap Selector */}
          <div
            role="group"
            aria-label="Basemap provider selection"
            style={{
              display: "inline-flex",
              alignItems: "center",
              backgroundColor: "var(--color-bg-elevated)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
              padding: "2px",
            }}
          >
            {BASEMAP_OPTIONS.map((bm) => {
              const active = basemap === bm.id;
              return (
                <button
                  key={bm.id}
                  type="button"
                  onClick={() => onSelectBasemap && onSelectBasemap(bm.id)}
                  style={{
                    padding: "2px 8px",
                    fontSize: "0.6875rem",
                    fontWeight: active ? "var(--font-semibold)" : "var(--font-medium)",
                    color: active ? "#ffffff" : "var(--color-text-secondary)",
                    backgroundColor: active ? "var(--color-brand-primary)" : "transparent",
                    border: "none",
                    borderRadius: "var(--radius-sm)",
                    cursor: "pointer",
                    whiteSpace: "nowrap",
                  }}
                >
                  {bm.label}
                </button>
              );
            })}
          </div>

          <Button
            variant="secondary"
            size="sm"
            loading={isLoading}
            onClick={onRefreshData}
            title="Refresh PostGIS spatial telemetry"
          >
            ↻ Sync GIS
          </Button>

          <Button
            variant="secondary"
            size="sm"
            onClick={onToggleFullscreen}
            aria-pressed={isFullscreen}
          >
            {isFullscreen ? "Exit Fullscreen" : "Fullscreen"}
          </Button>
        </div>
      </div>

      {/* Row 2: Spatial Navigation Tools + Coordinate Telemetry + Legend Toggle */}
      <div
        className="infrascan-tabular"
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-3)",
          flexWrap: "wrap",
          paddingTop: "4px",
          borderTop: "var(--border-subtle)",
          fontSize: "0.6875rem",
          color: "var(--color-text-secondary)",
        }}
      >
        <div style={{ display: "inline-flex", alignItems: "center", gap: "4px", flexWrap: "wrap" }}>
          <Button variant="secondary" size="sm" onClick={onZoomIn} aria-label="Zoom in map" style={{ minHeight: "1.65rem", padding: "0 8px" }}>
            + Zoom In
          </Button>
          <Button variant="secondary" size="sm" onClick={onZoomOut} aria-label="Zoom out map" style={{ minHeight: "1.65rem", padding: "0 8px" }}>
            − Zoom Out
          </Button>
          <Button variant="secondary" size="sm" onClick={onFitAllAssets} style={{ minHeight: "1.65rem", padding: "0 8px" }}>
            Fit All Assets ({totalValidCoords})
          </Button>
          <Button variant="secondary" size="sm" onClick={onResetExtent} style={{ minHeight: "1.65rem", padding: "0 8px" }}>
            Reset Extent
          </Button>
          <Button
            variant={showLegend ? "primary" : "secondary"}
            size="sm"
            onClick={onToggleLegend}
            style={{ minHeight: "1.65rem", padding: "0 8px" }}
          >
            {showLegend ? "Hide Legend" : "Show Legend"}
          </Button>
        </div>

        <div style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-3)", flexWrap: "wrap" }}>
          <StatusBadge status="information" showDot={false} tabular>
            Plotted: {visibleCount} / {totalValidCoords}
          </StatusBadge>
          <span className="infrascan-mono-metric">
            {cursorCoords
              ? `WGS84: ${cursorCoords.lat.toFixed(5)}°, ${cursorCoords.lng.toFixed(5)}°`
              : "WGS84: Hover map for coordinates"}
          </span>
        </div>
      </div>
    </div>
  );
}

export default MapToolbar;
