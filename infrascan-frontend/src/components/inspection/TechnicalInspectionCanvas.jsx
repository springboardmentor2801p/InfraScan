import React from "react";
import { StatusBadge } from "../ui";

const VISUALIZATION_MODES = [
  { id: "raw", label: "1. Raw Capture" },
  { id: "overlay", label: "2. Defect Overlays" },
  { id: "unet", label: "3. Segmentation Mask" },
  { id: "xai", label: "4. Explainability (Grad-CAM)" },
];

export function TechnicalInspectionCanvas({
  apiBase = "http://127.0.0.1:8000",
  inspectionResult = null,
  isUploading = false,
  activeCanvasLayer = "overlay",
  onSelectCanvasLayer,
  selectedDefectIndex = null,
  onSelectDefectIndex,
  onSelectKeyframe,
}) {
  const urls = inspectionResult?.urls || {};
  const hasGradcam = Boolean(urls.gradcam_image);
  const hasMask = Boolean(urls.mask_image);
  const hasOverlay = Boolean(urls.overlay_image || urls.processed_image);
  const hasRaw = Boolean(urls.raw_image);

  const resolveActiveImageUrl = () => {
    if (!inspectionResult) return null;
    if (activeCanvasLayer === "raw") {
      return hasRaw ? `${apiBase}${urls.raw_image}` : null;
    }
    if (activeCanvasLayer === "unet") {
      return hasMask ? `${apiBase}${urls.mask_image}` : null;
    }
    if (activeCanvasLayer === "xai") {
      return hasGradcam ? `${apiBase}${urls.gradcam_image}` : null;
    }
    return hasOverlay
      ? `${apiBase}${urls.overlay_image || urls.processed_image}`
      : hasRaw
      ? `${apiBase}${urls.raw_image}`
      : null;
  };

  const activeImageUrl = resolveActiveImageUrl();

  const isModeAvailable = (modeId) => {
    if (!inspectionResult) return false;
    if (modeId === "raw") return hasRaw;
    if (modeId === "overlay") return hasOverlay || hasRaw;
    if (modeId === "unet") return hasMask;
    if (modeId === "xai") return hasGradcam;
    return false;
  };

  const resolutionText =
    inspectionResult?.dimensions?.width && inspectionResult?.dimensions?.height
      ? `${inspectionResult.dimensions.width} × ${inspectionResult.dimensions.height} px`
      : "Unavailable";

  const blurScoreText =
    inspectionResult?.image_quality?.blur_score !== undefined &&
    inspectionResult?.image_quality?.blur_score !== null
      ? String(inspectionResult.image_quality.blur_score)
      : "Unavailable";

  const imageQualityStatus = inspectionResult?.image_quality?.status || "Unavailable";

  const processingStatusText = isUploading
    ? "Running Inference"
    : inspectionResult
    ? "Verified"
    : "Idle";

  return (
    <section
      data-surface="technical"
      aria-label="Technical Inspection Visualization Workspace"
      style={{
        backgroundColor: "var(--color-bg-app)",
        color: "var(--color-text-primary)",
        border: "1px solid #334155",
        borderRadius: "var(--radius-lg)",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        minWidth: 0,
      }}
    >
      {/* Visualization Mode Navigation Bar */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
          flexWrap: "wrap",
          padding: "var(--space-2) var(--space-3)",
          backgroundColor: "#1e293b",
          borderBottom: "1px solid #334155",
        }}
      >
        <div
          role="tablist"
          aria-label="Inspection visualization layers"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-1)",
            flexWrap: "wrap",
          }}
        >
          {VISUALIZATION_MODES.map((mode) => {
            const isActive = activeCanvasLayer === mode.id;
            const available = isModeAvailable(mode.id);
            const label =
              mode.id === "overlay" && inspectionResult
                ? `${mode.label} (${inspectionResult.detections_count ?? 0})`
                : mode.label;

            return (
              <button
                key={mode.id}
                type="button"
                role="tab"
                aria-selected={isActive}
                disabled={inspectionResult ? !available && mode.id === "xai" : false}
                onClick={() => onSelectCanvasLayer(mode.id)}
                style={{
                  padding: "var(--space-1) var(--space-3)",
                  fontFamily: "var(--font-sans)",
                  fontSize: "var(--text-xs)",
                  fontWeight: isActive ? "var(--font-semibold)" : "var(--font-medium)",
                  color: isActive ? "#ffffff" : available || !inspectionResult ? "#cbd5e1" : "#64748b",
                  backgroundColor: isActive ? "#0f766e" : "transparent",
                  borderWidth: "1px",
                  borderStyle: "solid",
                  borderColor: isActive ? "#14b8a6" : "#334155",
                  borderRadius: "var(--radius-sm)",
                  cursor: inspectionResult && !available && mode.id === "xai" ? "not-allowed" : "pointer",
                  whiteSpace: "nowrap",
                  transition: "background-color var(--transition-fast), border-color var(--transition-fast)",
                }}
              >
                {label}
              </button>
            );
          })}
        </div>

        <span
          className="infrascan-mono-metric"
          style={{
            fontSize: "0.6875rem",
            color: "#94a3b8",
            textTransform: "uppercase",
            letterSpacing: "0.04em",
          }}
        >
          Technical Canvas
        </span>
      </div>

      {/* Video Survey Keyframe Scrubber (Preserved when video is analyzed) */}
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

      {/* Main Aspect-Preserving Technical Viewport */}
      <div
        style={{
          position: "relative",
          width: "100%",
          minHeight: "24rem",
          maxHeight: "38rem",
          backgroundColor: "#090e1a",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          overflow: "hidden",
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
              Executing Multi-Tier Computer Vision &amp; Metrology Pipeline...
            </div>
            <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "#94a3b8" }}>
              Screening surface quality, localizing structural distress, and calibrating aperture geometry.
            </p>
          </div>
        ) : !inspectionResult ? (
          <div style={{ padding: "var(--space-8) var(--space-5)", textAlign: "center", maxWidth: "28rem" }}>
            <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "#f8fafc" }}>
              No Inspection Capture Loaded
            </div>
            <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", lineHeight: "var(--leading-relaxed)", color: "#94a3b8" }}>
              Select a registered infrastructure asset and upload an image or video capture above to inspect raw imagery, bounding-box overlays, segmentation masks, and Grad-CAM saliency maps.
            </p>
          </div>
        ) : !activeImageUrl ? (
          <div style={{ padding: "var(--space-8) var(--space-5)", textAlign: "center", maxWidth: "28rem" }}>
            <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "#fcd34d" }}>
              Visualization Layer Unavailable
            </div>
            <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "#94a3b8" }}>
              The selected visualization layer ({activeCanvasLayer}) was not returned for this inspection frame. Switch to another layer tab above.
            </p>
          </div>
        ) : (
          <div
            style={{
              position: "relative",
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              maxWidth: "100%",
              maxHeight: "38rem",
            }}
          >
            <img
              src={activeImageUrl}
              alt={`Inspection visualization — ${activeCanvasLayer}`}
              style={{
                display: "block",
                maxWidth: "100%",
                maxHeight: "38rem",
                width: "auto",
                height: "auto",
                objectFit: "contain",
              }}
            />

            {activeCanvasLayer === "overlay" &&
              Array.isArray(inspectionResult.detections) &&
              inspectionResult.dimensions?.width &&
              inspectionResult.dimensions?.height && (
                <svg
                  viewBox={`0 0 ${inspectionResult.dimensions.width} ${inspectionResult.dimensions.height}`}
                  preserveAspectRatio="none"
                  style={{
                    position: "absolute",
                    inset: 0,
                    width: "100%",
                    height: "100%",
                    pointerEvents: "none",
                  }}
                >
                  {inspectionResult.detections.map((d, idx) => {
                    const isSelected = selectedDefectIndex === idx;
                    return (
                      <g
                        key={idx}
                        onClick={() => onSelectDefectIndex && onSelectDefectIndex(idx)}
                        style={{ cursor: "pointer", pointerEvents: "all" }}
                      >
                        <rect
                          x={d.bbox_xmin}
                          y={d.bbox_ymin}
                          width={d.bbox_xmax - d.bbox_xmin}
                          height={d.bbox_ymax - d.bbox_ymin}
                          fill="transparent"
                          stroke={isSelected ? "#38bdf8" : "#14b8a6"}
                          strokeWidth={isSelected ? "4" : "2.5"}
                        />
                        <text
                          x={d.bbox_xmin + 6}
                          y={Math.max(d.bbox_ymin - 8, 22)}
                          fill={isSelected ? "#38bdf8" : "#ffffff"}
                          fontSize="14"
                          fontWeight="700"
                        >
                          #{idx + 1} {String(d.defect_type || "").replace(/_/g, " ")} (
                          {((d.confidence_score || 0) * 100).toFixed(0)}%)
                        </text>
                      </g>
                    );
                  })}
                </svg>
              )}
          </div>
        )}
      </div>

      {/* Compact Technical Workspace Status Bar */}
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
            <span style={{ color: "#94a3b8" }}>Image Quality:</span>{" "}
            <strong style={{ color: inspectionResult ? "#6ee7b7" : "#94a3b8" }}>
              {imageQualityStatus}
            </strong>
          </span>
          <span>
            <span style={{ color: "#94a3b8" }}>Resolution:</span>{" "}
            <strong className="infrascan-mono-metric">{resolutionText}</strong>
          </span>
          <span>
            <span style={{ color: "#94a3b8" }}>Blur Score:</span>{" "}
            <strong className="infrascan-mono-metric">{blurScoreText}</strong>
          </span>
        </div>

        <StatusBadge
          status={isUploading ? "information" : inspectionResult ? "success" : "neutral"}
          showDot
        >
          {processingStatusText}
        </StatusBadge>
      </div>
    </section>
  );
}

export default TechnicalInspectionCanvas;