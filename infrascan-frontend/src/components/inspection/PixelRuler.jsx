import React from "react";

export function PixelRuler({
  imageWidth = 0,
  imageHeight = 0,
  points = [],
  hoverPoint = null,
  mmPerPx = null,
  hasValidCalibration = false,
}) {
  if (!imageWidth || !imageHeight) return null;

  const p1 = points[0] || null;
  const p2 = points[1] || (p1 && hoverPoint ? hoverPoint : null);

  let pixelDist = null;
  let mmDist = null;
  if (p1 && p2) {
    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    pixelDist = Math.hypot(dx, dy);
    if (hasValidCalibration && typeof mmPerPx === "number" && mmPerPx > 0) {
      mmDist = pixelDist * mmPerPx;
    }
  }

  const labelX = p1 && p2 ? (p1.x + p2.x) / 2 : 0;
  const labelY = p1 && p2 ? Math.min(p1.y, p2.y) - 10 : 0;
  const isPreview = points.length === 1 && Boolean(hoverPoint);

  return (
    <g style={{ pointerEvents: "none" }}>
      {p1 && p2 && (
        <>
          <line
            x1={p1.x}
            y1={p1.y}
            x2={p2.x}
            y2={p2.y}
            stroke="#38bdf8"
            strokeWidth="2.5"
            strokeDasharray={isPreview ? "6 4" : undefined}
          />
          <text
            x={labelX}
            y={Math.max(18, labelY)}
            textAnchor="middle"
            fill="#38bdf8"
            stroke="#090e1a"
            strokeWidth="3.5"
            paintOrder="stroke"
            fontSize="13"
            fontWeight="700"
          >
            {pixelDist !== null ? `${pixelDist.toFixed(1)} px` : ""}
            {mmDist !== null ? ` (${mmDist.toFixed(2)} mm)` : ""}
          </text>
        </>
      )}

      {p1 && (
        <g>
          <circle cx={p1.x} cy={p1.y} r="5" fill="#2dd4bf" stroke="#090e1a" strokeWidth="2" />
          <text
            x={p1.x + 8}
            y={p1.y - 6}
            fill="#2dd4bf"
            stroke="#090e1a"
            strokeWidth="3"
            paintOrder="stroke"
            fontSize="11"
            fontWeight="700"
          >
            P1 ({Math.round(p1.x)}, {Math.round(p1.y)})
          </text>
        </g>
      )}

      {p2 && (
        <g>
          <circle
            cx={p2.x}
            cy={p2.y}
            r="5"
            fill={isPreview ? "#38bdf8" : "#2dd4bf"}
            stroke="#090e1a"
            strokeWidth="2"
          />
          {!isPreview && (
            <text
              x={p2.x + 8}
              y={p2.y - 6}
              fill="#2dd4bf"
              stroke="#090e1a"
              strokeWidth="3"
              paintOrder="stroke"
              fontSize="11"
              fontWeight="700"
            >
              P2 ({Math.round(p2.x)}, {Math.round(p2.y)})
            </text>
          )}
        </g>
      )}
    </g>
  );
}

export default PixelRuler;
