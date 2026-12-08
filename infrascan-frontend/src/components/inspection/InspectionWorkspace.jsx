import React, { useEffect, useState } from "react";
import { InspectionWorkspaceHeader } from "./InspectionWorkspaceHeader";
import { FieldCapturePanel } from "./FieldCapturePanel";
import { EvidenceViewer } from "./EvidenceViewer";
import { EngineeringAssessmentPanel } from "./EngineeringAssessmentPanel";
import { AIPipelineDiagnostics } from "./AIPipelineDiagnostics";

export function InspectionWorkspace({
  apiBase = "http://127.0.0.1:8000",
  currentUser = null,
  assets = [],
  selectedAsset = "",
  onSelectAsset,
  selectedFile = null,
  onSelectFile,
  isUploading = false,
  uploadError = null,
  onSubmitCapture,
  inspectionResult = null,
  assetHistory = null,
  activeCanvasLayer = "overlay",
  onSelectCanvasLayer,
  selectedDefectIndex = null,
  onSelectDefectIndex,
  onSelectKeyframe,
  inspectionAuditStatus = "Awaiting Review",
  aiModelsStatus = null,
  onOpenHistory,
  onApproveAssessment,
  onAssignWorkOrder,
  onDownloadPdfReport,
  onOpenSignIn,
  onOpenRegister,
}) {
  const [hiddenDefectIndices, setHiddenDefectIndices] = useState([]);
  const [highlightedProfileCoord, setHighlightedProfileCoord] = useState(null);

  useEffect(() => {
    setHiddenDefectIndices([]);
    setHighlightedProfileCoord(null);
    if (
      Array.isArray(inspectionResult?.detections) &&
      inspectionResult.detections.length > 0 &&
      selectedDefectIndex === null &&
      typeof onSelectDefectIndex === "function"
    ) {
      onSelectDefectIndex(0);
    }
  }, [inspectionResult?.inspection_id]);

  const handleToggleDefectVisibility = (idx) => {
    setHiddenDefectIndices((prev) =>
      prev.includes(idx) ? prev.filter((item) => item !== idx) : [...prev, idx]
    );
  };

  const selectedAssetObj =
    assets.find((a) => a.asset_id === selectedAsset) || null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-5)" }}>
      <style>{`
        .infrascan-inspection-two-col {
          display: grid;
          grid-template-columns: minmax(0, 1.72fr) minmax(22rem, 1fr);
          gap: var(--space-4);
          align-items: start;
        }
        @media (max-width: 1024px) {
          .infrascan-inspection-two-col {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      <InspectionWorkspaceHeader
        asset={selectedAssetObj}
        inspectionResult={inspectionResult}
        auditStatus={inspectionAuditStatus}
        isUploading={isUploading}
        onOpenHistory={onOpenHistory}
      />

      <FieldCapturePanel
        currentUser={currentUser}
        assets={assets}
        selectedAsset={selectedAsset}
        onSelectAsset={onSelectAsset}
        selectedFile={selectedFile}
        onSelectFile={onSelectFile}
        isUploading={isUploading}
        uploadError={uploadError}
        hasCompletedResult={Boolean(inspectionResult)}
        onSubmitCapture={onSubmitCapture}
        onOpenSignIn={onOpenSignIn}
        onOpenRegister={onOpenRegister}
      />

      <div className="infrascan-inspection-two-col">
        <EvidenceViewer
          apiBase={apiBase}
          inspectionResult={inspectionResult}
          isUploading={isUploading}
          activeCanvasLayer={activeCanvasLayer}
          onSelectCanvasLayer={onSelectCanvasLayer}
          selectedDefectIndex={selectedDefectIndex}
          onSelectDefectIndex={onSelectDefectIndex}
          hiddenDefectIndices={hiddenDefectIndices}
          onShowAllDefects={() => setHiddenDefectIndices([])}
          highlightedProfileCoord={highlightedProfileCoord}
          onSelectKeyframe={(kf) => {
            setHiddenDefectIndices([]);
            setHighlightedProfileCoord(null);
            if (onSelectKeyframe) onSelectKeyframe(kf);
          }}
        />

        <EngineeringAssessmentPanel
          currentUser={currentUser}
          selectedAssetObj={selectedAssetObj}
          inspectionResult={inspectionResult}
          assetHistory={assetHistory}
          isUploading={isUploading}
          auditStatus={inspectionAuditStatus}
          selectedDefectIndex={selectedDefectIndex}
          onSelectDefectIndex={onSelectDefectIndex}
          onSelectCanvasLayer={onSelectCanvasLayer}
          onHoverProfileSample={setHighlightedProfileCoord}
          hiddenDefectIndices={hiddenDefectIndices}
          onToggleDefectVisibility={handleToggleDefectVisibility}
          onApproveAssessment={onApproveAssessment}
          onAssignWorkOrder={onAssignWorkOrder}
          onDownloadPdfReport={onDownloadPdfReport}
        />
      </div>

      <AIPipelineDiagnostics
        aiModelsStatus={aiModelsStatus}
        pipelineTelemetry={inspectionResult?.pipeline_telemetry || null}
        segmentationInfo={inspectionResult?.segmentation || null}
        xaiTelemetry={inspectionResult?.xai_telemetry || null}
        urls={inspectionResult?.urls || {}}
        isUploading={isUploading}
      />
    </div>
  );
}

export default InspectionWorkspace;
