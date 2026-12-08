import React, { useMemo, useState } from "react";
import { StatusBadge } from "../ui";

function extractProfileSamples(crackGeometry, selectedDefect) {
  const candidates = [
    selectedDefect?.width_profile,
    selectedDefect?.profile_samples,
    selectedDefect?.width_samples,
    crackGeometry?.width_profile,
    crackGeometry?.profile_samples,
    crackGeometry?.width_samples,
    crackGeometry?.centerline_profile,
  ];

  for (const raw of candidates) {
    if (Array.isArray(raw) && raw.length > 0) {
      const normalized = raw
        .map((pt, idx) => {
          if (typeof pt === "number") {
            return { index: idx, distance_mm: idx, width_mm: pt, x: null, y: null };
          }
          if (pt && typeof pt === "object") {
            const widthVal = pt.width_mm ?? pt.aperture_mm ?? pt.width;
            const distVal = pt.distance_mm ?? pt.arc_length_mm ?? pt.station_mm ?? idx;
            if (typeof widthVal === "number" && !Number.isNaN(widthVal)) {
              return {
                index: idx,
                distance_mm: Number(distVal),
                width_mm: Number(widthVal),
                x: typeof pt.x === "number" ? pt.x : null,
                y: typeof pt.y === "number" ? pt.y : null,
              };
            }
          }
          return null;
        })
        .filter(Boolean);

      if (normalized.length > 0) return normalized;
    }
  }
  return [];
}

export function CrackWidthProfile({
  crackGeometry = null,
  selectedDefect = null,
  selectedDefectIndex = null,
  onHoverProfileSample,
}) {
  const [hoveredIdx, setHoveredIdx] = useState(null);

  const samples = useMemo(
    () => extractProfileSamples(crackGeometry, selectedDefect),
    [crackGeometry, selectedDefect]
  );

  const hasGeometry = crackGeometry !== null && typeof crackGeometry === "object";
  const crackDetected = hasGeometry && crackGeometry.crack_detected !== false;

  const meanWidth =
    typeof crackGeometry?.avg_width_mm === "number" ? crackGeometry.avg_width_mm : null;
  const maxWidth =
    typeof crackGeometry?.max_width_mm === "number" ? crackGeometry.max_width_mm : null;
  const lengthMm =
    typeof crackGeometry?.length_mm === "number" ? crackGeometry.length_mm : null;

  // Interactive SVG Chart Geometry (when real sample array exists)
  const chartSpec = useMemo(() => {
    if (samples.length === 0) return null;
    const width = 420;
    const height = 175;
    const padLeft = 42;
    const padRight = 16;
    const padTop = 16;
    const padBottom = 28;
    const plotW = width - padLeft - padRight;
    const plotH = height - padTop - padBottom;

    const minDist = Math.min(...samples.map((s) => s.distance_mm));
    const maxDist = Math.max(...samples.map((s) => s.distance_mm));
    const distSpan = Math.max(0.001, maxDist - minDist);

    const maxSampleW = Math.max(...samples.map((s) => s.width_mm), maxWidth || 0, 2.2);
    const yMax = Math.ceil(maxSampleW * 1.15 * 10) / 10;

    const toX = (d) => padLeft + ((d - minDist) / distSpan) * plotW;
    const toY = (w) => padTop + plotH - (Math.max(0, w) / yMax) * plotH;

    const polyPoints = samples
      .map((s) => `${toX(s.distance_mm).toFixed(1)},${toY(s.width_mm).toFixed(1)}`)
      .join(" ");

    return {
      width,
      height,
      padLeft,
      padRight,
      padTop,
      padBottom,
      plotW,
      plotH,
      minDist,
      maxDist,
      yMax,
      toX,
      toY,
      polyPoints,
    };
  }, [samples, maxWidth]);

  const hoveredSample =
    hoveredIdx !== null && samples[hoveredIdx] ? samples[hoveredIdx] : null;

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-2)",
        padding: "var(--space-3)",
        backgroundColor: "#0f172a",
        color: "#f8fafc",
        border: "1px solid #334155",
        borderRadius: "var(--radius-md)",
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
        <div>
          <div style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)", color: "#f8fafc" }}>
            Crack Width Profile {selectedDefectIndex !== null ? `(Defect #${selectedDefectIndex + 1})` : ""}
          </div>
          <div style={{ fontSize: "0.6875rem", color: "#94a3b8" }}>
            Centerline aperture distribution &amp; Eurocode 2 reference thresholds
          </div>
        </div>

        <StatusBadge status={samples.length > 0 ? "success" : hasGeometry ? "warning" : "neutral"} showDot={false}>
          {samples.length > 0
            ? `${samples.length} Samples`
            : hasGeometry
            ? "Aggregate Only"
            : "Unavailable"}
        </StatusBadge>
      </div>

      {!hasGeometry ? (
        <div style={{ fontSize: "var(--text-xs)", color: "#94a3b8", padding: "var(--space-2) 0" }}>
          Execute an inspection analysis to load crack aperture measurements.
        </div>
      ) : !crackDetected ? (
        <div style={{ fontSize: "var(--text-xs)", color: "#94a3b8", padding: "var(--space-2) 0" }}>
          No continuous crack centerline detected on this frame.
        </div>
      ) : samples.length > 0 && chartSpec ? (
        <div>
          {/* Hover Readout Bar */}
          <div
            className="infrascan-mono-metric"
            style={{
              display: "flex",
              justifyContent: "space-between",
              gap: "var(--space-2)",
              padding: "4px var(--space-2)",
              marginBottom: "var(--space-2)",
              backgroundColor: "#1e293b",
              borderRadius: "var(--radius-sm)",
              fontSize: "0.6875rem",
              color: "#cbd5e1",
            }}
          >
            {hoveredSample ? (
              <>
                <span>
                  Station: <strong style={{ color: "#2dd4bf" }}>{hoveredSample.distance_mm.toFixed(2)} mm</strong>
                </span>
                <span>
                  Aperture Width: <strong style={{ color: "#38bdf8" }}>{hoveredSample.width_mm.toFixed(3)} mm</strong>
                </span>
              </>
            ) : (
              <span>Hover over any profile station to inspect centerline aperture width</span>
            )}
          </div>

          <svg
            viewBox={`0 0 ${chartSpec.width} ${chartSpec.height}`}
            style={{ width: "100%", height: "auto", display: "block" }}
            onMouseLeave={() => {
              setHoveredIdx(null);
              if (onHoverProfileSample) onHoverProfileSample(null);
            }}
          >
            {/* Y-Axis & X-Axis */}
            <line
              x1={chartSpec.padLeft}
              y1={chartSpec.padTop}
              x2={chartSpec.padLeft}
              y2={chartSpec.padTop + chartSpec.plotH}
              stroke="#475569"
              strokeWidth="1"
            />
            <line
              x1={chartSpec.padLeft}
              y1={chartSpec.padTop + chartSpec.plotH}
              x2={chartSpec.padLeft + chartSpec.plotW}
              y2={chartSpec.padTop + chartSpec.plotH}
              stroke="#475569"
              strokeWidth="1"
            />

            {/* Eurocode 2 Threshold Reference Lines (0.4, 2.0, 5.0, 6.0 mm if within Y range) */}
            {[
              { val: 0.4, color: "#38bdf8", label: "0.4mm" },
              { val: 2.0, color: "#f59e0b", label: "2.0mm" },
              { val: 5.0, color: "#ef4444", label: "5.0mm" },
              { val: 6.0, color: "#dc2626", label: "6.0mm" },
            ]
              .filter((t) => t.val <= chartSpec.yMax)
              .map((t) => (
                <g key={t.val}>
                  <line
                    x1={chartSpec.padLeft}
                    y1={chartSpec.toY(t.val)}
                    x2={chartSpec.padLeft + chartSpec.plotW}
                    y2={chartSpec.toY(t.val)}
                    stroke={t.color}
                    strokeWidth="1"
                    strokeDasharray="3 3"
                    opacity="0.7"
                  />
                  <text
                    x={chartSpec.padLeft + chartSpec.plotW - 2}
                    y={chartSpec.toY(t.val) - 3}
                    textAnchor="end"
                    fill={t.color}
                    fontSize="8.5"
                    fontWeight="600"
                  >
                    {t.label}
                  </text>
                </g>
              ))}

            {/* Mean Aperture Reference Line */}
            {meanWidth !== null && meanWidth <= chartSpec.yMax && (
              <line
                x1={chartSpec.padLeft}
                y1={chartSpec.toY(meanWidth)}
                x2={chartSpec.padLeft + chartSpec.plotW}
                y2={chartSpec.toY(meanWidth)}
                stroke="#10b981"
                strokeWidth="1.2"
                strokeDasharray="5 3"
              />
            )}

            {/* Profile Curve */}
            <polyline
              fill="none"
              stroke="#2dd4bf"
              strokeWidth="2"
              points={chartSpec.polyPoints}
            />

            {/* Interactive Sample Nodes */}
            {samples.map((s, idx) => {
              const cx = chartSpec.toX(s.distance_mm);
              const cy = chartSpec.toY(s.width_mm);
              const isHovered = hoveredIdx === idx;
              return (
                <g key={idx}>
                  <circle
                    cx={cx}
                    cy={cy}
                    r={isHovered ? "4.5" : "2.5"}
                    fill={isHovered ? "#ef4444" : "#2dd4bf"}
                  />
                  <circle
                    cx={cx}
                    cy={cy}
                    r="8"
                    fill="transparent"
                    style={{ cursor: "crosshair" }}
                    onMouseEnter={() => {
                      setHoveredIdx(idx);
                      if (onHoverProfileSample) {
                        onHoverProfileSample(
                          typeof s.x === "number" && typeof s.y === "number"
                            ? { x: s.x, y: s.y }
                            : null
                        );
                      }
                    }}
                  />
                </g>
              );
            })}

            {/* Axis Labels */}
            <text
              x={chartSpec.padLeft - 6}
              y={chartSpec.padTop + 6}
              textAnchor="end"
              fill="#94a3b8"
              fontSize="9"
            >
              {chartSpec.yMax.toFixed(1)}
            </text>
            <text
              x={chartSpec.padLeft - 6}
              y={chartSpec.padTop + chartSpec.plotH}
              textAnchor="end"
              fill="#94a3b8"
              fontSize="9"
            >
              0
            </text>
            <text
              x={chartSpec.padLeft + chartSpec.plotW / 2}
              y={chartSpec.height - 6}
              textAnchor="middle"
              fill="#94a3b8"
              fontSize="9.5"
            >
              Distance along centerline ({chartSpec.minDist.toFixed(0)} – {chartSpec.maxDist.toFixed(0)} mm)
            </text>
          </svg>
        </div>
      ) : (
        /* Honest Aggregate-Only State (Never manufactures synthetic intermediate profile points) */
        <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-2)" }}>
          <div
            className="infrascan-tabular"
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
              gap: "var(--space-2)",
            }}
          >
            <div style={{ padding: "var(--space-2)", backgroundColor: "#1e293b", borderRadius: "var(--radius-sm)" }}>
              <div style={{ fontSize: "0.625rem", color: "#94a3b8", textTransform: "uppercase" }}>
                Centerline Span
              </div>
              <div className="infrascan-mono-metric" style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)", color: "#2dd4bf" }}>
                {lengthMm !== null ? `${lengthMm} mm` : "Unavailable"}
              </div>
            </div>

            <div style={{ padding: "var(--space-2)", backgroundColor: "#1e293b", borderRadius: "var(--radius-sm)" }}>
              <div style={{ fontSize: "0.625rem", color: "#94a3b8", textTransform: "uppercase" }}>
                Mean Aperture
              </div>
              <div className="infrascan-mono-metric" style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)", color: "#10b981" }}>
                {meanWidth !== null ? `${meanWidth} mm` : "Unavailable"}
              </div>
            </div>

            <div style={{ padding: "var(--space-2)", backgroundColor: "#1e293b", borderRadius: "var(--radius-sm)" }}>
              <div style={{ fontSize: "0.625rem", color: "#94a3b8", textTransform: "uppercase" }}>
                Peak Aperture
              </div>
              <div className="infrascan-mono-metric" style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)", color: "#f59e0b" }}>
                {maxWidth !== null ? `${maxWidth} mm` : "Unavailable"}
              </div>
            </div>
          </div>

          <div
            style={{
              padding: "var(--space-2)",
              backgroundColor: "rgba(148, 163, 184, 0.1)",
              border: "1px solid #334155",
              borderRadius: "var(--radius-sm)",
              fontSize: "0.6875rem",
              color: "#94a3b8",
            }}
          >
            Detailed station-by-station width profile samples were not included in this inspection payload; displaying verified aggregate metrology summary only.
          </div>
        </div>
      )}
    </div>
  );
}

export default CrackWidthProfile;
