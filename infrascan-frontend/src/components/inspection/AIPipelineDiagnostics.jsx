import React, { useState } from "react";
import { Card, CardBody, StatusBadge } from "../ui";

const PIPELINE_TIMELINE_STAGES = [
  {
    step: 1,
    id: "tier1",
    label: "MobileNetV3 Surface Screener",
    latencyKey: "screening_ms",
    matchPattern: /tier\s*1|mobilenet|screen/i,
  },
  {
    step: 2,
    id: "tier2a",
    label: "YOLOv8n Civil Distress Detector",
    latencyKey: "yolo_ms",
    matchPattern: /tier\s*2a|yolo/i,
  },
  {
    step: 3,
    id: "tier2b",
    label: "Attention U-Net Segmentation",
    latencyKey: "attention_unet_ms",
    matchPattern: /tier\s*2b|attention|u-?net/i,
  },
  {
    step: 4,
    id: "tier2c",
    label: "ROI and Multi-Scale Black-Hat Fusion",
    latencyKey: null,
    matchPattern: /tier\s*2c|black-?hat|roi|fusion/i,
  },
  {
    step: 5,
    id: "tier3",
    label: "Sub-Pixel Homography Metrology",
    latencyKey: "metrology_ms",
    matchPattern: /tier\s*3|metrology|sub-?pixel/i,
  },
  {
    step: 6,
    id: "tier4",
    label: "Grad-CAM / XAI and ASTM D6433 Assessment",
    latencyKey: null,
    matchPattern: /tier\s*4|grad-?cam|astm|scoring|xai/i,
  },
];

export function AIPipelineDiagnostics({
  aiModelsStatus = null,
  pipelineTelemetry = null,
  segmentationInfo = null,
  xaiTelemetry = null,
  urls = {},
  isUploading = false,
}) {
  const [expanded, setExpanded] = useState(false);

  const models = Array.isArray(aiModelsStatus?.models) ? aiModelsStatus.models : [];
  const configuredCount = models.length;
  const activeCount = models.filter(
    (m) => String(m.status || "").toLowerCase() === "active"
  ).length;

  let pipelineStatusLabel = "Unavailable Telemetry";
  let pipelineBadgeStatus = "neutral";
  if (isUploading) {
    pipelineStatusLabel = "Processing";
    pipelineBadgeStatus = "information";
  } else if (configuredCount > 0 && activeCount === configuredCount) {
    pipelineStatusLabel = "Operational";
    pipelineBadgeStatus = "success";
  } else if (activeCount > 0) {
    pipelineStatusLabel = "Partial / Fallback";
    pipelineBadgeStatus = "warning";
  } else if (aiModelsStatus) {
    pipelineStatusLabel = "Failed";
    pipelineBadgeStatus = "critical";
  }

  const totalLatencyText =
    pipelineTelemetry?.total_inference_ms !== undefined &&
    pipelineTelemetry?.total_inference_ms !== null
      ? `${pipelineTelemetry.total_inference_ms} ms`
      : "Unavailable";

  const providersText = Array.isArray(aiModelsStatus?.execution_providers)
    ? aiModelsStatus.execution_providers.join(", ")
    : pipelineTelemetry?.device || "Unavailable";

  const resolveStageDetails = (stage) => {
    const matchedModel = models.find(
      (m) =>
        stage.matchPattern.test(String(m.tier || "")) ||
        stage.matchPattern.test(String(m.name || ""))
    );

    let executionState = "Unavailable Telemetry";
    let badgeType = "neutral";

    const rawStatus = String(matchedModel?.status || "").toLowerCase();
    if (isUploading) {
      executionState = "Processing";
      badgeType = "information";
    } else if (rawStatus === "active") {
      executionState = "Successful";
      badgeType = "success";
    } else if (rawStatus.includes("fallback") || rawStatus.includes("degraded")) {
      executionState = "Fallback";
      badgeType = "warning";
    } else if (rawStatus.includes("partial")) {
      executionState = "Partial";
      badgeType = "warning";
    } else if (rawStatus.includes("fail") || rawStatus.includes("error")) {
      executionState = "Failed";
      badgeType = "critical";
    } else if (pipelineTelemetry && stage.latencyKey && pipelineTelemetry[stage.latencyKey] !== undefined) {
      executionState = "Successful";
      badgeType = "success";
    }

    const durationText =
      stage.latencyKey &&
      pipelineTelemetry &&
      pipelineTelemetry[stage.latencyKey] !== undefined &&
      pipelineTelemetry[stage.latencyKey] !== null
        ? `${pipelineTelemetry[stage.latencyKey]} ms`
        : "Unavailable";

    let outputAvailability = "Not executed";
    if (pipelineTelemetry || urls?.raw_image) {
      if (stage.id === "tier1") outputAvailability = "Quality & screening telemetry";
      if (stage.id === "tier2a") outputAvailability = urls?.overlay_image ? "Bounding-box overlays" : "Detections JSON";
      if (stage.id === "tier2b") outputAvailability = urls?.mask_image ? "Segmentation mask PNG" : "Unavailable";
      if (stage.id === "tier2c") outputAvailability = "ROI & morphological fusion";
      if (stage.id === "tier3") outputAvailability = "Calibrated mm geometry";
      if (stage.id === "tier4") {
        outputAvailability = urls?.gradcam_image
          ? "Grad-CAM heatmap + ASTM D6433 score"
          : "ASTM D6433 score (Grad-CAM unavailable)";
      }
    }

    let note = null;
    if (stage.id === "tier2b" && segmentationInfo?.inference_backend) {
      note = `Runtime: ${segmentationInfo.inference_backend}`;
    } else if (stage.id === "tier4" && xaiTelemetry?.error) {
      note = `XAI Fallback/Error: ${xaiTelemetry.error}`;
    }

    return {
      modelName: matchedModel?.name || "Configured Stage",
      provider: matchedModel?.provider || providersText,
      executionState,
      badgeType,
      durationText,
      outputAvailability,
      note,
    };
  };

  return (
    <Card
      title="AI Pipeline Explainability Summary"
      subtitle="Six-stage computer vision, segmentation, metrology, and XAI execution timeline"
      actions={
        <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)" }}>
          <StatusBadge status={pipelineBadgeStatus}>
            Pipeline: {pipelineStatusLabel}
          </StatusBadge>
          <button
            type="button"
            aria-expanded={expanded}
            aria-controls="infrascan-2d-pipeline-timeline"
            onClick={() => setExpanded((prev) => !prev)}
            style={{
              padding: "var(--space-1) var(--space-3)",
              fontFamily: "var(--font-sans)",
              fontSize: "var(--text-xs)",
              fontWeight: "var(--font-semibold)",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-elevated)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-md)",
              cursor: "pointer",
            }}
          >
            {expanded ? "Hide Stage Timeline ▲" : "Inspect 6-Stage Timeline ▼"}
          </button>
        </div>
      }
    >
      <CardBody style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
        {/* Simplified Operational Summary */}
        <div
          className="infrascan-tabular"
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(12rem, 1fr))",
            gap: "var(--space-2)",
          }}
        >
          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)", textTransform: "uppercase" }}>
              Active Engines
            </div>
            <div style={{ marginTop: "2px", fontSize: "var(--text-sm)", fontWeight: "var(--font-bold)" }}>
              {configuredCount > 0 ? `${activeCount} / ${configuredCount} Active` : "Unavailable"}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)", textTransform: "uppercase" }}>
              Pipeline Version
            </div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", color: "var(--color-accent-text)" }}>
              {aiModelsStatus?.pipeline_version || "Unavailable"}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)", textTransform: "uppercase" }}>
              Execution Provider
            </div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)" }}>
              {providersText}
            </div>
          </div>

          <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)", textTransform: "uppercase" }}>
              Total Pipeline Latency
            </div>
            <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-sm)", fontWeight: "var(--font-bold)" }}>
              {totalLatencyText}
            </div>
          </div>
        </div>

        {/* Expandable 6-Stage Execution Timeline */}
        {expanded && (
          <div
            id="infrascan-2d-pipeline-timeline"
            style={{
              borderTop: "var(--border-subtle)",
              paddingTop: "var(--space-3)",
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(17.5rem, 1fr))",
              gap: "var(--space-2)",
            }}
          >
            {PIPELINE_TIMELINE_STAGES.map((stage) => {
              const details = resolveStageDetails(stage);
              return (
                <div
                  key={stage.id}
                  className="infrascan-tabular"
                  style={{
                    padding: "var(--space-3)",
                    backgroundColor: "var(--color-bg-surface)",
                    border: "var(--border-subtle)",
                    borderRadius: "var(--radius-md)",
                    display: "flex",
                    flexDirection: "column",
                    gap: "4px",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: "var(--space-2)" }}>
                    <span style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
                      {stage.step}. {stage.label}
                    </span>
                    <StatusBadge status={details.badgeType} showDot={false}>
                      {details.executionState}
                    </StatusBadge>
                  </div>

                  <div className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-accent-text)" }}>
                    Model: {details.modelName}
                  </div>

                  <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                    Output: <strong style={{ color: "var(--color-text-primary)" }}>{details.outputAvailability}</strong>
                  </div>

                  <div
                    className="infrascan-mono-metric"
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      flexWrap: "wrap",
                      gap: "var(--space-2)",
                      fontSize: "0.6875rem",
                      color: "var(--color-text-secondary)",
                    }}
                  >
                    <span>Duration: <strong>{details.durationText}</strong></span>
                    <span>Provider: {details.provider}</span>
                  </div>

                  {details.note && (
                    <div style={{ fontSize: "0.6875rem", color: "var(--color-status-warning-fg)" }}>
                      {details.note}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </CardBody>
    </Card>
  );
}

export default AIPipelineDiagnostics;
