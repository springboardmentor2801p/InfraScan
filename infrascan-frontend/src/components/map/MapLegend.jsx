import React from "react";
import { GIS_LAYERS } from "./MapToolbar";

const CONDITION_ITEMS = [
  { label: "Critical (< 40)", color: "#ef4444" },
  { label: "Poor (40–54)", color: "#f97316" },
  { label: "Fair (55–69)", color: "#f59e0b" },
  { label: "Good / Satisfactory (70–100)", color: "#10b981" },
  { label: "Not Assessed", color: "#64748b" },
];

export function MapLegend({
  activeLayer = "health",
  stats = {},
}) {
  const activeLayerObj = GIS_LAYERS.find((l) => l.id === activeLayer) || GIS_LAYERS[1];

  return (
    <div
      className="infrascan-tabular"
      style={{
        backgroundColor: "rgba(15, 23, 42, 0.94)",
        color: "#f8fafc",
        border: "1px solid #334155",
        borderRadius: "var(--radius-md)",
        padding: "var(--space-3)",
        fontSize: "0.6875rem",
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-2)",
        boxShadow: "var(--shadow-md)",
        maxWidth: "19rem",
      }}
    >
      <div style={{ borderBottom: "1px solid #334155", paddingBottom: "4px" }}>
        <div style={{ fontWeight: "var(--font-bold)", color: "#2dd4bf", textTransform: "uppercase", letterSpacing: "0.04em" }}>
          GIS Legend &amp; Data Coverage
        </div>
        <div style={{ color: "#cbd5e1", marginTop: "2px" }}>
          Active Layer: <strong>{activeLayerObj.label}</strong>
        </div>
      </div>

      {/* Layer-Specific Symbology */}
      {activeLayer === "coverage" ? (
        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#14b8a6", border: "1.5px solid #ffffff" }} />
            <span>Assessed / Inspected ({stats.assessedCount ?? 0})</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#475569", border: "1.5px dashed #cbd5e1" }} />
            <span>Uninspected / Not Assessed ({stats.unassessedCount ?? 0})</span>
          </div>
        </div>
      ) : activeLayer === "priority" ? (
        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#ef4444" }} />
            <span>Immediate / Critical Priority</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#f97316" }} />
            <span>High Priority Intervention</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#f59e0b" }} />
            <span>Scheduled / Moderate</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#10b981" }} />
            <span>Routine Monitoring</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#64748b" }} />
            <span>Not Assessed</span>
          </div>
        </div>
      ) : activeLayer === "defects" ? (
        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#ef4444" }} />
            <span>Critical Distress Hotspot (&ge; 5 defects or Critical)</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#f59e0b" }} />
            <span>Active Surface Defects Logged (1–4)</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#10b981" }} />
            <span>0 Defects Logged (Assessed)</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: "10px", height: "10px", borderRadius: "9999px", backgroundColor: "#64748b" }} />
            <span>Not Assessed</span>
          </div>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
          {CONDITION_ITEMS.map((item) => (
            <div key={item.label} style={{ display: "flex", alignItems: "center", gap: "6px" }}>
              <span
                style={{
                  width: "10px",
                  height: "10px",
                  borderRadius: "9999px",
                  backgroundColor: item.color,
                  border: "1px solid rgba(255,255,255,0.65)",
                  flexShrink: 0,
                }}
              />
              <span>{item.label}</span>
            </div>
          ))}
        </div>
      )}

      {/* Spatial Data Transparency Counters */}
      <div
        className="infrascan-mono-metric"
        style={{
          borderTop: "1px solid #334155",
          paddingTop: "6px",
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: "3px 8px",
          color: "#94a3b8",
        }}
      >
        <span>Total Assets: <strong style={{ color: "#f8fafc" }}>{stats.totalAssets ?? 0}</strong></span>
        <span>Visible: <strong style={{ color: "#2dd4bf" }}>{stats.visibleCount ?? 0}</strong></span>
        <span>Valid Coords: <strong style={{ color: "#6ee7b7" }}>{stats.validCoordsCount ?? 0}</strong></span>
        <span>Missing Coords: <strong style={{ color: stats.missingCoordsCount > 0 ? "#fcd34d" : "#f8fafc" }}>{stats.missingCoordsCount ?? 0}</strong></span>
        <span>Assessed: <strong style={{ color: "#f8fafc" }}>{stats.assessedCount ?? 0}</strong></span>
        <span>Unassessed: <strong style={{ color: "#f8fafc" }}>{stats.unassessedCount ?? 0}</strong></span>
      </div>
    </div>
  );
}

export default MapLegend;
