import React from "react";
import { StatusBadge } from "../ui";
import { AssessmentBreakdown } from "./AssessmentBreakdown";
import { ExplainabilityPanel } from "./ExplainabilityPanel";
import { GeometryMetrics } from "./GeometryMetrics";
import { CrackWidthProfile } from "./CrackWidthProfile";
import { DefectRegister } from "./DefectRegister";
import { DistressAnalysis } from "./DistressAnalysis";
import { MeasurementComparison } from "./MeasurementComparison";
import { EngineeringReviewSummary } from "./EngineeringReviewSummary";
import { AssessmentActions } from "./AssessmentActions";
import { classifyCalibrationMetadata } from "./CalibrationPanel";

export function EngineeringAssessmentPanel({
  currentUser = null,
  selectedAssetObj = null,
  inspectionResult = null,
  assetHistory = null,
  isUploading = false,
  auditStatus = "Awaiting Review",
  selectedDefectIndex = null,
  onSelectDefectIndex,
  onSelectCanvasLayer,
  onHoverProfileSample,
  hiddenDefectIndices = [],
  onToggleDefectVisibility,
  onApproveAssessment,
  onAssignWorkOrder,
  onDownloadPdfReport,
}) {
  const cond = inspectionResult?.condition_assessment || null;
  const geom = inspectionResult?.crack_geometry || null;
  const detections = Array.isArray(inspectionResult?.detections)
    ? inspectionResult.detections
    : [];

  const hasValidScore =
    cond !== null &&
    typeof cond.condition_index === "number" &&
    !Number.isNaN(cond.condition_index);

  const selectedDefect =
    selectedDefectIndex !== null && detections[selectedDefectIndex]
      ? detections[selectedDefectIndex]
      : null;

  const criticalFindingsCount = detections.filter(
    (d) => String(d.severity || "").toLowerCase() === "critical"
  ).length;

  // Independent Human-in-the-Loop Safeguards
  const requiresCriticalPciSignOff =
    (hasValidScore && cond.condition_index < 40) ||
    String(cond?.structural_rating || "").toLowerCase().includes("critical");

  const requiresWideCrackSignOff =
    typeof geom?.max_width_mm === "number" && geom.max_width_mm > 6.0;

  const calInfo = classifyCalibrationMetadata(
    geom,
    inspectionResult?.dimensions || null
  );

  return (
    <aside
      data-theme="light"
      aria-label="Engineering Assessment & Decision Support Panel"
      style={{
        backgroundColor: "var(--color-bg-surface)",
        color: "var(--color-text-primary)",
        border: "var(--border-default)",
        borderRadius: "var(--radius-lg)",
        boxShadow: "var(--shadow-sm)",
        display: "flex",
        flexDirection: "column",
        minWidth: 0,
      }}
    >
      {/* A. ASSESSMENT HEADER */}
      <div
        style={{
          padding: "var(--space-4)",
          borderBottom: "var(--border-subtle)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-2)",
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
          <h2
            style={{
              margin: 0,
              fontFamily: "var(--font-sans)",
              fontSize: "var(--text-base)",
              fontWeight: "var(--font-bold)",
              color: "var(--color-text-primary)",
            }}
          >
            Engineering Assessment
          </h2>

          <StatusBadge
            status={
              isUploading
                ? "information"
                : !inspectionResult
                ? "neutral"
                : auditStatus.toLowerCase().includes("approved")
                ? "success"
                : auditStatus.toLowerCase().includes("maintenance")
                ? "information"
                : "warning"
            }
          >
            {isUploading ? "Processing" : inspectionResult ? auditStatus : "Awaiting Capture"}
          </StatusBadge>
        </div>

        <div
          className="infrascan-tabular"
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr",
            gap: "var(--space-2)",
            fontSize: "var(--text-xs)",
            padding: "var(--space-2) var(--space-3)",
            backgroundColor: "var(--color-bg-elevated)",
            border: "var(--border-subtle)",
            borderRadius: "var(--radius-md)",
          }}
        >
          <div style={{ minWidth: 0 }}>
            <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Asset Name</div>
            <div style={{ fontWeight: "var(--font-semibold)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              {inspectionResult?.asset_name || selectedAssetObj?.name || "Unselected"}
            </div>
          </div>

          <div style={{ minWidth: 0 }}>
            <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Asset Code</div>
            <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-semibold)" }}>
              {selectedAssetObj?.asset_code ||
                (inspectionResult?.asset_id ? String(inspectionResult.asset_id).slice(0, 8) : "Unavailable")}
            </div>
          </div>

          <div style={{ gridColumn: "1 / -1" }}>
            <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Inspection ID</div>
            <div className="infrascan-mono-metric" style={{ fontWeight: "var(--font-semibold)", color: "var(--color-accent-text)" }}>
              {inspectionResult?.inspection_id || "No active session"}
            </div>
          </div>
        </div>
      </div>

      {/* PANEL BODY */}
      <div
        style={{
          padding: "var(--space-4)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-4)",
          flex: "1 1 auto",
        }}
      >
        {/* B. ASTM D6433 / PCI-BCI CONDITION ASSESSMENT & EXPANDABLE BREAKDOWN */}
        <AssessmentBreakdown
          conditionAssessment={cond}
          selectedAssetObj={selectedAssetObj}
          inspectionResult={inspectionResult}
          detections={detections}
          isUploading={isUploading}
        />

        {/* C. CRACK WIDTH PROFILING CHART */}
        <CrackWidthProfile
          crackGeometry={geom}
          selectedDefect={selectedDefect}
          selectedDefectIndex={selectedDefectIndex}
          onHoverProfileSample={onHoverProfileSample}
        />

        {/* D. ADVANCED GEOMETRY & CALIBRATION TRANSPARENCY */}
        <GeometryMetrics
          crackGeometry={geom}
          segmentation={inspectionResult?.segmentation || null}
          dimensions={inspectionResult?.dimensions || null}
        />

        {/* E. LOCALIZED DEFECT REGISTER */}
        <DefectRegister
          hasInspection={Boolean(inspectionResult)}
          detections={detections}
          selectedDefectIndex={selectedDefectIndex}
          onSelectDefectIndex={onSelectDefectIndex}
          hiddenDefectIndices={hiddenDefectIndices}
          onToggleDefectVisibility={onToggleDefectVisibility}
        />

        {/* F. SYNCHRONIZED DISTRESS CLASSIFICATION BREAKDOWN */}
        <DistressAnalysis
          hasInspection={Boolean(inspectionResult)}
          detections={detections}
          selectedDefectIndex={selectedDefectIndex}
          onSelectDefectIndex={onSelectDefectIndex}
          crackGeometry={geom}
          segmentation={inspectionResult?.segmentation || null}
          urls={inspectionResult?.urls || {}}
        />

        {/* G. AI ATTENTION & GRAD-CAM EXPLAINABILITY ANALYSIS */}
        <ExplainabilityPanel
          hasInspection={Boolean(inspectionResult)}
          urls={inspectionResult?.urls || {}}
          xaiTelemetry={inspectionResult?.xai_telemetry || null}
          pipelineTelemetry={inspectionResult?.pipeline_telemetry || null}
          selectedDefect={selectedDefect}
          selectedDefectIndex={selectedDefectIndex}
          onSwitchToExplainabilityLayer={() =>
            onSelectCanvasLayer && onSelectCanvasLayer("xai")
          }
        />

        {/* H. LONGITUDINAL MEASUREMENT COMPARISON */}
        <MeasurementComparison
          assetHistory={assetHistory}
          currentInspectionResult={inspectionResult}
        />

        {/* I. STRUCTURED ENGINEERING REVIEW SUMMARY & SIGN-OFF ACTIONS */}
        <EngineeringReviewSummary
          selectedAssetObj={selectedAssetObj}
          inspectionResult={inspectionResult}
          auditStatus={auditStatus}
          criticalFindingsCount={criticalFindingsCount}
          calibrationTier={calInfo.tier}
          requiresCriticalPciSignOff={requiresCriticalPciSignOff}
          requiresWideCrackSignOff={requiresWideCrackSignOff}
        />

        <AssessmentActions
          currentUser={currentUser}
          inspectionId={inspectionResult?.inspection_id || null}
          requiresCriticalPciSignOff={requiresCriticalPciSignOff}
          requiresWideCrackSignOff={requiresWideCrackSignOff}
          auditStatus={auditStatus}
          onApproveAssessment={onApproveAssessment}
          onAssignWorkOrder={onAssignWorkOrder}
          onDownloadPdfReport={onDownloadPdfReport}
        />
      </div>
    </aside>
  );
}

export default EngineeringAssessmentPanel;
