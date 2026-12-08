import React, { useEffect, useRef, useState } from "react";
import { StatusBadge } from "../ui";
import { EvidenceToolbar } from "./EvidenceToolbar";
import { MetrologyCanvas } from "./MetrologyCanvas";
import { classifyCalibrationMetadata } from "./CalibrationPanel";

const CATEGORY_COLORS = {
  d00_longitudinal_crack: "#3b82f6",   // Electric Blue
  longitudinal_crack: "#3b82f6",
  d10_transverse_crack: "#f59e0b",     // Amber Gold
  transverse_crack: "#f59e0b",
  d20_alligator_crack: "#a855f7",      // Vivid Purple
  alligator_crack: "#a855f7",
  d40_pothole: "#ef4444",              // Crimson Red
  pothole: "#ef4444",
  general_concrete_crack: "#10b981",   // Emerald
  spalling: "#f97316",
  exposed_rebar: "#dc2626",
  wall_structural_crack: "#ec4899",
  efflorescence: "#8b5cf6",
};

function getDefectStrokeColor(defect, isSelected) {
  if (defect?.box_color) return defect.box_color;
  const key = String(defect?.defect_type || "").toLowerCase().replace(/\s+/g, "_");
  if (CATEGORY_COLORS[key]) return CATEGORY_COLORS[key];
  const sev = String(defect?.severity || "").toLowerCase();
  if (sev === "critical") return "#ef4444";
  return "#10b981";
}
export function EvidenceViewer({
  apiBase = "http://127.0.0.1:8000",
  inspectionResult = null,
  isUploading = false,
  activeCanvasLayer = "overlay",
  onSelectCanvasLayer,
  selectedDefectIndex = null,
  onSelectDefectIndex,
  hiddenDefectIndices = [],
  onShowAllDefects,
  highlightedProfileCoord = null,
  onSelectKeyframe,
}) {
  const [zoomLevel, setZoomLevel] = useState(1);
  const [panOffset, setPanOffset] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const dragStartRef = useRef({ x: 0, y: 0 });
  const viewportRef = useRef(null);
  const imgRef = useRef(null);

  const [maskOpacity, setMaskOpacity] = useState(0.85);
  const [showMaskUnderlay, setShowMaskUnderlay] = useState(true);
  const [imageLoadError, setImageLoadError] = useState(false);

  // Grad-CAM Explainability controls (default 45% opacity)
  const [xaiSubMode, setXaiSubMode] = useState("blended");
  const [xaiOpacity, setXaiOpacity] = useState(0.45);

  // Metrology & Pixel Ruler state
  const [rulerActive, setRulerActive] = useState(true);
  const [rulerPoints, setRulerPoints] = useState([]);
  const [rulerHoverPoint, setRulerHoverPoint] = useState(null);
  const [showCoordinateGrid, setShowCoordinateGrid] = useState(true);

  useEffect(() => {
    setZoomLevel(1);
    setPanOffset({ x: 0, y: 0 });
    setRulerPoints([]);
    setRulerHoverPoint(null);
    setImageLoadError(false);
  }, [inspectionResult?.inspection_id, activeCanvasLayer]);

  const urls = inspectionResult?.urls || {};
  const modeAvailability = {
    raw: Boolean(urls.raw_image),
    overlay: Boolean(urls.overlay_image || urls.processed_image || urls.raw_image),
    unet: Boolean(urls.mask_image),
    xai: Boolean(urls.gradcam_image),
    metrology: Boolean(urls.raw_image || urls.processed_image),
  };

  const calInfo = classifyCalibrationMetadata(
    inspectionResult?.crack_geometry || null,
    inspectionResult?.dimensions || null
  );

  const handleZoomIn = () => setZoomLevel((z) => Math.min(4, Math.round((z + 0.5) * 10) / 10));
  const handleZoomOut = () => {
    setZoomLevel((z) => {
      const next = Math.max(0.5, Math.round((z - 0.5) * 10) / 10);
      if (next === 1) setPanOffset({ x: 0, y: 0 });
      return next;
    });
  };
  const handleFitToCanvas = () => {
    setZoomLevel(1);
    setPanOffset({ x: 0, y: 0 });
  };
  const handleResetView = () => {
    setZoomLevel(1);
    setPanOffset({ x: 0, y: 0 });
  };

  const handleWheelZoom = (e) => {
    if (!inspectionResult) return;
    if (e.ctrlKey || e.altKey || zoomLevel !== 1) {
      e.preventDefault();
      if (e.deltaY < 0) handleZoomIn();
      else handleZoomOut();
    }
  };

  const clientToImageCoords = (clientX, clientY) => {
    const imgEl = imgRef.current;
    const natW = inspectionResult?.dimensions?.width || imgEl?.naturalWidth || 0;
    const natH = inspectionResult?.dimensions?.height || imgEl?.naturalHeight || 0;
    if (!imgEl || !natW || !natH) return null;

    const rect = imgEl.getBoundingClientRect();
    if (!rect.width || !rect.height) return null;

    const normX = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
    const normY = Math.max(0, Math.min(1, (clientY - rect.top) / rect.height));
    return {
      x: normX * natW,
      y: normY * natH,
    };
  };

  const handleMouseDown = (e) => {
    if (activeCanvasLayer === "metrology" && rulerActive) return;
    if (zoomLevel <= 1) return;
    setIsDragging(true);
    dragStartRef.current = { x: e.clientX - panOffset.x, y: e.clientY - panOffset.y };
  };

  const handleMouseMove = (e) => {
    if (activeCanvasLayer === "metrology" && rulerActive && rulerPoints.length === 1) {
      const pt = clientToImageCoords(e.clientX, e.clientY);
      setRulerHoverPoint(pt);
    }
    if (!isDragging || zoomLevel <= 1) return;
    setPanOffset({
      x: e.clientX - dragStartRef.current.x,
      y: e.clientY - dragStartRef.current.y,
    });
  };

  const handleMouseUp = () => setIsDragging(false);

  const handleViewportClick = (e) => {
    if (activeCanvasLayer !== "metrology" || !rulerActive || !inspectionResult) return;
    const pt = clientToImageCoords(e.clientX, e.clientY);
    if (!pt) return;

    setRulerPoints((prev) => {
      if (prev.length === 0 || prev.length >= 2) {
        return [pt];
      }
      return [prev[0], pt];
    });
    setRulerHoverPoint(null);
  };

  const resolvePrimaryImageSrc = () => {
    if (!inspectionResult) return null;
    if (activeCanvasLayer === "raw" || activeCanvasLayer === "metrology") {
      const path = urls.raw_image || urls.processed_image;
      return path ? `${apiBase}${path}` : null;
    }
    if (activeCanvasLayer === "unet") {
      if (!urls.mask_image) return null;
      if (showMaskUnderlay && urls.raw_image) {
        return `${apiBase}${urls.raw_image}`;
      }
      return `${apiBase}${urls.mask_image}`;
    }
    if (activeCanvasLayer === "xai") {
      if (!urls.gradcam_image) return null;
      if (xaiSubMode === "heatmap") {
        return `${apiBase}${urls.gradcam_image}`;
      }
      // For "original", "blended", or "comparison", base image is raw_image if available
      const basePath = urls.raw_image || urls.gradcam_image;
      return `${apiBase}${basePath}`;
    }
    if (Array.isArray(inspectionResult.detections) && inspectionResult.detections.length > 0 && urls.raw_image) {
      return `${apiBase}${urls.raw_image}`;
    }
    const fallbackPath = urls.overlay_image || urls.processed_image || urls.raw_image;
    return fallbackPath ? `${apiBase}${fallbackPath}` : null;
  };

  const primarySrc = resolvePrimaryImageSrc();
  const maskOverlaySrc =
    activeCanvasLayer === "unet" && showMaskUnderlay && urls.raw_image && urls.mask_image
      ? `${apiBase}${urls.mask_image}`
      : activeCanvasLayer === "xai" && xaiSubMode === "comparison" && urls.mask_image
      ? `${apiBase}${urls.mask_image}`
      : null;

  const gradcamOverlaySrc =
    activeCanvasLayer === "xai" &&
    urls.gradcam_image &&
    urls.raw_image &&
    (xaiSubMode === "blended" || xaiSubMode === "comparison")
      ? `${apiBase}${urls.gradcam_image}`
      : null;

  const imgWidth = inspectionResult?.dimensions?.width || 0;
  const imgHeight = inspectionResult?.dimensions?.height || 0;

  const resolutionText =
    imgWidth && imgHeight ? `${imgWidth} × ${imgHeight} px` : "Unavailable";

  const blurScoreText =
    inspectionResult?.image_quality?.blur_score !== undefined &&
    inspectionResult?.image_quality?.blur_score !== null
      ? String(inspectionResult.image_quality.blur_score)
      : "Unavailable";

  const detections = Array.isArray(inspectionResult?.detections) ? inspectionResult.detections : [];
  const selectedDefect =
    selectedDefectIndex !== null && detections[selectedDefectIndex]
      ? detections[selectedDefectIndex]
      : null;

  let manualRulerSummary = null;
  if (rulerPoints.length === 2) {
    const px = Math.hypot(
      rulerPoints[1].x - rulerPoints[0].x,
      rulerPoints[1].y - rulerPoints[0].y
    );
    manualRulerSummary = calInfo.hasValidCalibration
      ? `${px.toFixed(1)} px (${(px * calInfo.mmPerPx).toFixed(2)} mm)`
      : `${px.toFixed(1)} px (Calibration unavailable)`;
  }

  return (
    <section
      data-surface="technical"
      aria-label="Visual Evidence, Metrology & Explainability Workstation"
      style={{
        backgroundColor: "#090e1a",
        color: "#f8fafc",
        border: "1px solid #334155",
        borderRadius: "var(--radius-lg)",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        minWidth: 0,
      }}
    >
      <EvidenceToolbar
        activeLayer={activeCanvasLayer}
        onSelectLayer={onSelectCanvasLayer}
        modeAvailability={modeAvailability}
        detectionsCount={inspectionResult?.detections_count ?? detections.length}
        hiddenDefectCount={hiddenDefectIndices.length}
        onShowAllDefects={onShowAllDefects}
        zoomLevel={zoomLevel}
        onZoomIn={handleZoomIn}
        onZoomOut={handleZoomOut}
        onFitToCanvas={handleFitToCanvas}
        onResetView={handleResetView}
        maskOpacity={maskOpacity}
        onChangeMaskOpacity={setMaskOpacity}
        showMaskUnderlay={showMaskUnderlay}
        onToggleMaskUnderlay={setShowMaskUnderlay}
        xaiSubMode={xaiSubMode}
        onSelectXaiSubMode={setXaiSubMode}
        xaiOpacity={xaiOpacity}
        onChangeXaiOpacity={setXaiOpacity}
        onResetXaiOpacity={() => setXaiOpacity(0.45)}
        rulerActive={rulerActive}
        onToggleRuler={() => setRulerActive((prev) => !prev)}
        rulerPointsCount={rulerPoints.length}
        onResetRuler={() => {
          setRulerPoints([]);
          setRulerHoverPoint(null);
        }}
        showCoordinateGrid={showCoordinateGrid}
        onToggleCoordinateGrid={setShowCoordinateGrid}
        hasInspection={Boolean(inspectionResult)}
      />

      {/* Video Keyframe Scrubber */}
      {inspectionResult?.is_video_survey && Array.isArray(inspectionResult?.keyframes) && (
        <div
          style={{
            padding: "var(--space-2) var(--space-3)",
            backgroundColor: "#0f172a",
            borderBottom: "1px solid #334155",
            display: "flex",
            flexDirection: "column",
            gap: "var(--space-2)",
          }}
        >
          <div
            className="infrascan-tabular"
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: "var(--space-2)",
              fontSize: "var(--text-xs)",
              color: "#cbd5e1",
            }}
          >
            <strong style={{ color: "#2dd4bf" }}>
              Video Survey • {inspectionResult.video_telemetry?.duration_sec ?? "N/A"}s (
              {inspectionResult.video_telemetry?.keyframes_analyzed ?? 0} Keyframes)
            </strong>
            <span>
              Cumulative Crack: <strong>{inspectionResult.video_telemetry?.cumulative_crack_length_mm ?? 0} mm</strong> • Peak Width:{" "}
              <strong>{inspectionResult.video_telemetry?.peak_aperture_width_mm ?? 0} mm</strong>
            </span>
          </div>

          <div style={{ display: "flex", gap: "var(--space-1)", overflowX: "auto", paddingBottom: "2px" }}>
            {inspectionResult.keyframes.map((kf, kIdx) => {
              const isActiveKf = inspectionResult.urls?.processed_image === kf.urls?.processed_image;
              const hasDefects = (kf.detections_count || 0) > 0 || kf.crack_geometry?.crack_detected;
              return (
                <button
                  key={kIdx}
                  type="button"
                  onClick={() => onSelectKeyframe && onSelectKeyframe(kf)}
                  className="infrascan-mono-metric"
                  style={{
                    padding: "3px var(--space-2)",
                    fontSize: "0.6875rem",
                    color: isActiveKf ? "#ffffff" : "#cbd5e1",
                    backgroundColor: isActiveKf ? "#0f766e" : "#1e293b",
                    borderWidth: "1px",
                    borderStyle: "solid",
                    borderColor: isActiveKf ? "#2dd4bf" : hasDefects ? "#ef4444" : "#334155",
                    borderRadius: "var(--radius-sm)",
                    cursor: "pointer",
                    whiteSpace: "nowrap",
                  }}
                >
                  {kf.timestamp_sec}s {hasDefects ? `(${kf.detections_count})` : "OK"}
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* Main Zoomable / Pannable Evidence, Metrology & Explainability Canvas */}
      <div
        ref={viewportRef}
        onWheel={handleWheelZoom}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onClick={handleViewportClick}
        style={{
          position: "relative",
          width: "100%",
          minHeight: "26rem",
          maxHeight: "42rem",
          backgroundColor: "#090e1a",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          overflow: "hidden",
          cursor:
            activeCanvasLayer === "metrology" && rulerActive
              ? "crosshair"
              : zoomLevel > 1
              ? isDragging
                ? "grabbing"
                : "grab"
              : "default",
          userSelect: "none",
        }}
      >
        {isUploading ? (
          <div style={{ padding: "var(--space-8)", textAlign: "center" }}>
            <div
              aria-hidden="true"
              style={{
                width: "2rem",
                height: "2rem",
                margin: "0 auto var(--space-3)",
                borderRadius: "9999px",
                border: "3px solid #1e293b",
                borderTopColor: "#2dd4bf",
                animation: "infrascan-spin 700ms linear infinite",
              }}
            />
            <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "#f8fafc" }}>
              Executing Multi-Tier Computer Vision &amp; Explainability Pipeline...
            </div>
            <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "#94a3b8" }}>
              Running surface screening, defect localization, Attention U-Net segmentation, metrology, and Grad-CAM saliency.
            </p>
          </div>
        ) : !inspectionResult ? (
          <div style={{ padding: "var(--space-8) var(--space-5)", textAlign: "center", maxWidth: "30rem" }}>
            <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "#f8fafc" }}>
              No Inspection Capture Loaded
            </div>
            <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", lineHeight: "var(--leading-relaxed)", color: "#94a3b8" }}>
              Select a registered PostGIS infrastructure asset and submit a field image or video survey above to inspect Raw Capture, Defect Overlays, Segmentation Mask, Grad-CAM Explainability, and Interactive Metrology Analysis.
            </p>
          </div>
        ) : !primarySrc ? (
          <div style={{ padding: "var(--space-8) var(--space-5)", textAlign: "center", maxWidth: "30rem" }}>
            <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "#fcd34d" }}>
              {activeCanvasLayer === "xai"
                ? "Grad-CAM Explainability Heatmap Unavailable"
                : "Visualization Layer Unavailable"}
            </div>
            <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", lineHeight: "var(--leading-relaxed)", color: "#94a3b8" }}>
              {activeCanvasLayer === "xai"
                ? "The backend response for this capture did not include a Grad-CAM saliency map. No synthetic heatmap was generated."
                : `The backend response does not include an artifact for ${activeCanvasLayer}. Switch to another visualization tab above.`}
            </p>
          </div>
        ) : (
          <div
            style={{
              position: "relative",
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              transform: `translate(${panOffset.x}px, ${panOffset.y}px) scale(${zoomLevel})`,
              transformOrigin: "center center",
              transition: isDragging ? "none" : "transform 120ms ease-out",
            }}
          >
            <img
              ref={imgRef}
              src={primarySrc}
              alt={`Inspection evidence — ${activeCanvasLayer}`}
              draggable={false}
              onLoad={() => setImageLoadError(false)}
              onError={() => setImageLoadError(true)}
              style={{
                display: "block",
                maxWidth: "100%",
                maxHeight: "42rem",
                width: "auto",
                height: "auto",
                objectFit: "contain",
              }}
            />

            {imageLoadError && (
              <div
                role="alert"
                style={{
                  position: "absolute",
                  inset: "var(--space-4)",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  backgroundColor: "rgba(9, 14, 26, 0.94)",
                  border: "1px solid #ef4444",
                  borderRadius: "var(--radius-md)",
                  padding: "var(--space-4)",
                  textAlign: "center",
                  zIndex: 10,
                }}
              >
                <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-bold)", color: "#fca5a5" }}>
                  Evidence Artifact Failed to Load
                </div>
                <p style={{ margin: "4px 0 0 0", fontSize: "var(--text-xs)", color: "#cbd5e1", maxWidth: "26rem" }}>
                  Unable to retrieve image resource from backend storage ({primarySrc}). Verify backend media mount or retry capture analysis.
                </p>
              </div>
            )}

            {/* Aligned Attention U-Net Segmentation Mask Overlay */}
            {maskOverlaySrc && (
              <img
                src={maskOverlaySrc}
                alt="Aligned Attention U-Net segmentation mask"
                draggable={false}
                style={{
                  position: "absolute",
                  inset: 0,
                  width: "100%",
                  height: "100%",
                  objectFit: "contain",
                  opacity: activeCanvasLayer === "xai" ? 0.55 : maskOpacity,
                  mixBlendMode: "screen",
                  pointerEvents: "none",
                }}
              />
            )}

            {/* Aligned Grad-CAM Saliency Overlay with Adjustable Opacity */}
            {gradcamOverlaySrc && (
              <img
                src={gradcamOverlaySrc}
                alt="Grad-CAM saliency attention overlay"
                draggable={false}
                style={{
                  position: "absolute",
                  inset: 0,
                  width: "100%",
                  height: "100%",
                  objectFit: "contain",
                  opacity: xaiOpacity,
                  mixBlendMode: "screen",
                  pointerEvents: "none",
                }}
              />
            )}

            {/* Selected Defect Saliency Correspondence Overlay in Explainability Mode */}
            {activeCanvasLayer === "xai" &&
              selectedDefect &&
              imgWidth > 0 &&
              imgHeight > 0 && (
                <svg
                  viewBox={`0 0 ${imgWidth} ${imgHeight}`}
                  preserveAspectRatio="none"
                  style={{
                    position: "absolute",
                    inset: 0,
                    width: "100%",
                    height: "100%",
                    pointerEvents: "none",
                  }}
                >
                  <rect
                    x={selectedDefect.bbox_xmin}
                    y={selectedDefect.bbox_ymin}
                    width={Math.max(1, (selectedDefect.bbox_xmax || 0) - (selectedDefect.bbox_xmin || 0))}
                    height={Math.max(1, (selectedDefect.bbox_ymax || 0) - (selectedDefect.bbox_ymin || 0))}
                    fill="rgba(250, 204, 21, 0.12)"
                    stroke="#facc15"
                    strokeWidth="3"
                    strokeDasharray="6 3"
                  />
                  <text
                    x={(selectedDefect.bbox_xmin || 0) + 4}
                    y={Math.max(20, (selectedDefect.bbox_ymin || 0) - 6)}
                    fill="#fef08a"
                    stroke="#090e1a"
                    strokeWidth="3"
                    paintOrder="stroke"
                    fontSize="13"
                    fontWeight="700"
                  >
                    #{selectedDefectIndex + 1} {String(selectedDefect.defect_type || "").replace(/_/g, " ")} (
                    {((selectedDefect.confidence_score || 0) * 100).toFixed(0)}% • {selectedDefect.severity})
                  </text>
                </svg>
              )}

            {/* Mode 2: Defect Overlays */}
            {activeCanvasLayer === "overlay" &&
              detections.length > 0 &&
              imgWidth > 0 &&
              imgHeight > 0 && (
                <svg
                  viewBox={`0 0 ${imgWidth} ${imgHeight}`}
                  preserveAspectRatio="none"
                  style={{
                    position: "absolute",
                    inset: 0,
                    width: "100%",
                    height: "100%",
                    pointerEvents: "none",
                  }}
                >
                  {detections.map((d, idx) => {
                    if (hiddenDefectIndices.includes(idx)) return null;
                    const isSelected = selectedDefectIndex === idx;
                    const strokeColor = getDefectStrokeColor(d, isSelected);
                    const boxW = Math.max(1, (d.bbox_xmax || 0) - (d.bbox_xmin || 0));
                    const boxH = Math.max(1, (d.bbox_ymax || 0) - (d.bbox_ymin || 0));
                    const labelText = `#${idx + 1} ${String(d.defect_type || "").replace(/_/g, " ")} (${((d.confidence_score || 0) * 100).toFixed(0)}%)`;
                    const approxTextW = Math.min(imgWidth - 12, labelText.length * 7.2);
                    const rawX = (d.bbox_xmin || 0) + 4;
                    const labelX = Math.max(6, Math.min(imgWidth - approxTextW - 6, rawX));
                    const labelY =
                      (d.bbox_ymin || 0) > 26
                        ? d.bbox_ymin - 6
                        : Math.min(imgHeight - 8, (d.bbox_ymax || 0) + 18 + (idx % 2) * 16);

                    return (
                      <g
                        key={idx}
                        onClick={(e) => {
                          e.stopPropagation();
                          onSelectDefectIndex && onSelectDefectIndex(idx);
                        }}
                        style={{ cursor: "pointer", pointerEvents: "all" }}
                      >
                        <rect
                          x={d.bbox_xmin}
                          y={d.bbox_ymin}
                          width={boxW}
                          height={boxH}
                          fill={isSelected ? `${strokeColor}26` : "transparent"}
                          stroke={strokeColor}
                          strokeWidth={isSelected ? "4" : "2.5"}
                        />
                        <text
                          x={labelX}
                          y={labelY}
                          fill={strokeColor}
                          stroke="#090e1a"
                          strokeWidth="3"
                          paintOrder="stroke"
                          fontSize="12.5"
                          fontWeight="700"
                        >
                          {labelText}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              )}

            {/* Mode 5: Interactive Metrology Canvas & Pixel Ruler */}
            {activeCanvasLayer === "metrology" && imgWidth > 0 && imgHeight > 0 && (
              <MetrologyCanvas
                imageWidth={imgWidth}
                imageHeight={imgHeight}
                detections={detections}
                selectedDefectIndex={selectedDefectIndex}
                onSelectDefectIndex={onSelectDefectIndex}
                rulerActive={rulerActive}
                rulerPoints={rulerPoints}
                rulerHoverPoint={rulerHoverPoint}
                mmPerPx={calInfo.mmPerPx}
                hasValidCalibration={calInfo.hasValidCalibration}
                showCoordinateGrid={showCoordinateGrid}
                highlightedProfileCoord={highlightedProfileCoord}
              />
            )}
          </div>
        )}
      </div>

      {/* Technical Status & Manual Ruler Readout Footer Bar */}
      <div
        className="infrascan-tabular"
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-3)",
          flexWrap: "wrap",
          padding: "var(--space-2) var(--space-3)",
          backgroundColor: "#1e293b",
          borderTop: "1px solid #334155",
          fontSize: "var(--text-xs)",
          color: "#cbd5e1",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "var(--space-4)", flexWrap: "wrap" }}>
          <span>
            <span style={{ color: "#94a3b8" }}>Quality:</span>{" "}
            <strong style={{ color: inspectionResult ? "#6ee7b7" : "#94a3b8" }}>
              {inspectionResult?.image_quality?.status || "Unavailable"}
            </strong>
          </span>
          <span>
            <span style={{ color: "#94a3b8" }}>Resolution:</span>{" "}
            <strong className="infrascan-mono-metric">{resolutionText}</strong>
          </span>
          <span>
            <span style={{ color: "#94a3b8" }}>Blur:</span>{" "}
            <strong className="infrascan-mono-metric">{blurScoreText}</strong>
          </span>
          {manualRulerSummary && (
            <span>
              <span style={{ color: "#94a3b8" }}>Ruler Span:</span>{" "}
              <strong className="infrascan-mono-metric" style={{ color: "#38bdf8" }}>
                {manualRulerSummary}
              </strong>
            </span>
          )}
        </div>

        <StatusBadge
          status={isUploading ? "information" : inspectionResult ? "success" : "neutral"}
          showDot
        >
          {isUploading ? "Running Inference" : inspectionResult ? "Evidence Ready" : "Idle"}
        </StatusBadge>
      </div>
    </section>
  );
}

export default EvidenceViewer;



