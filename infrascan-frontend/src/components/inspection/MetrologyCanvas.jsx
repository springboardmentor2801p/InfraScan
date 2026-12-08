import React from "react";
import { PixelRuler } from "./PixelRuler";

export function MetrologyCanvas({
  imageWidth = 0,
  imageHeight = 0,
  detections = [],
  selectedDefectIndex = null,
  onSelectDefectIndex,
  rulerActive = false,
  rulerPoints = [],
  rulerHoverPoint = null,
  mmPerPx = null,
  hasValidCalibration = false,
  showCoordinateGrid = true,
  highlightedProfileCoord = null,
}) {
  if (!imageWidth || !imageHeight) return null;

  const gridStep = Math.max(64, Math.round(Math.max(imageWidth, imageHeight) / 10));
  const verticalLines = [];
  const horizontalLines = [];

  if (showCoordinateGrid) {
    for (let x = gridStep; x < imageWidth; x += gridStep) {
      verticalLines.push(x);
    }
    for (let y = gridStep; y < imageHeight; y += gridStep) {
      horizontalLines.push(y);
    }
  }

  return (
    <svg
      viewBox={`0 0 ${imageWidth} ${imageHeight}`}
      preserveAspectRatio="none"
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        pointerEvents: "none",
      }}
    >
      {/* Fine Technical Coordinate Grid */}
      {showCoordinateGrid && (
        <g opacity="0.22">
          {verticalLines.map((x) => (
            <line
              key={`vx-${x}`}
              x1={x}
              y1={0}
              x2={x}
              y2={imageHeight}
              stroke="#38bdf8"
              strokeWidth="1"
              strokeDasharray="3 5"
            />
          ))}
          {horizontalLines.map((y) => (
            <line
              key={`hy-${y}`}
              x1={0}
              y1={y}
              x2={imageWidth}
              y2={y}
              stroke="#38bdf8"
              strokeWidth="1"
              strokeDasharray="3 5"
            />
          ))}
        </g>
      )}

      {/* Synchronized Defect Geometry Regions */}
      {detections.map((d, idx) => {
        const isSelected = selectedDefectIndex === idx;
        const isCritical = String(d.severity || "").toLowerCase() === "critical";
        const strokeColor = isSelected ? "#ef4444" : isCritical ? "#f97316" : "#2dd4bf";
        const boxW = Math.max(1, (d.bbox_xmax || 0) - (d.bbox_xmin || 0));
        const boxH = Math.max(1, (d.bbox_ymax || 0) - (d.bbox_ymin || 0));

        return (
          <g
            key={idx}
            onClick={(e) => {
              if (rulerActive) return;
              e.stopPropagation();
              if (onSelectDefectIndex) onSelectDefectIndex(idx);
            }}
            style={{
              cursor: rulerActive ? "crosshair" : "pointer",
              pointerEvents: rulerActive ? "none" : "all",
            }}
          >
            <rect
              x={d.bbox_xmin}
              y={d.bbox_ymin}
              width={boxW}
              height={boxH}
              fill={isSelected ? "rgba(239, 68, 68, 0.14)" : "rgba(45, 212, 191, 0.05)"}
              stroke={strokeColor}
              strokeWidth={isSelected ? "3.5" : "2"}
            />
            <text
              x={(d.bbox_xmin || 0) + 4}
              y={Math.max(18, (d.bbox_ymin || 0) - 6)}
              fill={isSelected ? "#fca5a5" : "#2dd4bf"}
              stroke="#090e1a"
              strokeWidth="3"
              paintOrder="stroke"
              fontSize="12"
              fontWeight="700"
            >
              #{idx + 1} {String(d.defect_type || "").replace(/_/g, " ")} ({Math.round(boxW)}×{Math.round(boxH)}px)
            </text>
          </g>
        );
      })}

      {/* Chart-to-Image Synchronized Profile Sample Marker (when backend supplies sample coordinates) */}
      {highlightedProfileCoord &&
        typeof highlightedProfileCoord.x === "number" &&
        typeof highlightedProfileCoord.y === "number" && (
          <g>
            <circle
              cx={highlightedProfileCoord.x}
              cy={highlightedProfileCoord.y}
              r="7"
              fill="rgba(239, 68, 68, 0.35)"
              stroke="#ef4444"
              strokeWidth="2.5"
            />
            <circle
              cx={highlightedProfileCoord.x}
              cy={highlightedProfileCoord.y}
              r="2.5"
              fill="#ffffff"
            />
          </g>
        )}

      {/* Interactive Point-to-Point Pixel Ruler */}
      <PixelRuler
        imageWidth={imageWidth}
        imageHeight={imageHeight}
        points={rulerPoints}
        hoverPoint={rulerHoverPoint}
        mmPerPx={mmPerPx}
        hasValidCalibration={hasValidCalibration}
      />
    </svg>
  );
}

export default MetrologyCanvas;
