import React, { useRef, useState } from "react";
import { Button, Card, CardBody, StatusBadge } from "../ui";

const ACCEPTED_EXTENSIONS = /\.(jpg|jpeg|png|webp|bmp|tif|tiff|mp4|mov|avi|mkv)$/i;

export function FieldCapturePanel({
  currentUser = null,
  assets = [],
  selectedAsset = "",
  onSelectAsset,
  selectedFile = null,
  onSelectFile,
  isUploading = false,
  uploadError = null,
  hasCompletedResult = false,
  onSubmitCapture,
  onOpenSignIn,
  onOpenRegister,
}) {
  const fileInputRef = useRef(null);
  const [validationError, setValidationError] = useState("");

  // Explicit 7-state capture lifecycle indicator
  let captureState = { label: "No file selected", status: "neutral" };
  if (validationError) {
    captureState = { label: "File validation failed", status: "critical" };
  } else if (isUploading) {
    captureState = { label: "Upload & AI analysis in progress", status: "information" };
  } else if (uploadError) {
    captureState = { label: "Analysis failed", status: "critical" };
  } else if (selectedFile && hasCompletedResult) {
    captureState = { label: "Analysis completed", status: "success" };
  } else if (selectedFile) {
    captureState = { label: "File selected", status: "warning" };
  }

  const handleFileChange = (e) => {
    const file = e.target.files && e.target.files[0] ? e.target.files[0] : null;
    if (!file) {
      setValidationError("");
      onSelectFile(null);
      return;
    }

    const isMimeValid =
      file.type.startsWith("image/") || file.type.startsWith("video/");
    const isExtValid = ACCEPTED_EXTENSIONS.test(file.name);

    if (!isMimeValid && !isExtValid) {
      setValidationError(
        `Unsupported media format "${file.name}". Select JPG, PNG, TIFF, MP4, MOV, AVI, or MKV.`
      );
      onSelectFile(null);
      return;
    }

    setValidationError("");
    onSelectFile(file);
  };

  const formatFileSize = (bytes) => {
    if (!bytes || typeof bytes !== "number") return "";
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <Card
      title="Field Capture Ingestion"
      subtitle="Select target PostGIS asset and upload still photography or drone/dashcam survey video"
      actions={
        <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)" }}>
          <StatusBadge status={captureState.status}>{captureState.label}</StatusBadge>
          <span
            className="infrascan-tabular"
            style={{
              fontSize: "var(--text-xs)",
              color: "var(--color-text-secondary)",
            }}
          >
            {assets.length} Asset{assets.length === 1 ? "" : "s"}
          </span>
        </div>
      }
    >
      <CardBody>
        <style>{`
          .infrascan-capture-form-grid {
            display: grid;
            grid-template-columns: minmax(14rem, 1.15fr) minmax(16rem, 1.55fr) auto;
            gap: var(--space-4);
            align-items: end;
          }
          @media (max-width: 960px) {
            .infrascan-capture-form-grid {
              grid-template-columns: 1fr;
              align-items: stretch;
            }
          }
        `}</style>

        {!currentUser ? (
          <div
            style={{
              padding: "var(--space-4)",
              backgroundColor: "var(--color-bg-elevated)",
              border: "var(--border-subtle)",
              borderRadius: "var(--radius-md)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: "var(--space-4)",
              flexWrap: "wrap",
            }}
          >
            <div>
              <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
                Authentication Required for Field Capture Execution
              </div>
              <p style={{ margin: "2px 0 0 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                Sign in with an authorized Field Inspector, Civil Engineer, Infrastructure Manager, or Administrator account.
              </p>
            </div>
            <div style={{ display: "flex", gap: "var(--space-2)", flexShrink: 0 }}>
              <Button variant="secondary" size="sm" onClick={onOpenSignIn}>
                Sign In
              </Button>
              <Button variant="primary" size="sm" onClick={onOpenRegister}>
                Register
              </Button>
            </div>
          </div>
        ) : (
          <form onSubmit={onSubmitCapture} noValidate>
            <div className="infrascan-capture-form-grid">
              {/* 1. Infrastructure Asset Selector */}
              <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-1)", minWidth: 0 }}>
                <label
                  htmlFor="infrascan-inspection-asset-select"
                  style={{
                    fontSize: "var(--text-xs)",
                    fontWeight: "var(--font-semibold)",
                    color: "var(--color-text-primary)",
                  }}
                >
                  Target Infrastructure Asset
                </label>
                <select
                  id="infrascan-inspection-asset-select"
                  value={selectedAsset}
                  disabled={isUploading || assets.length === 0}
                  onChange={(e) => onSelectAsset(e.target.value)}
                  style={{
                    width: "100%",
                    minHeight: "2.5rem",
                    padding: "0 var(--space-3)",
                    fontFamily: "var(--font-sans)",
                    fontSize: "var(--text-sm)",
                    color: "var(--color-text-primary)",
                    backgroundColor: "var(--color-bg-input)",
                    border: "var(--border-default)",
                    borderRadius: "var(--radius-md)",
                  }}
                >
                  {assets.length === 0 ? (
                    <option value="">No registered assets available</option>
                  ) : (
                    assets.map((a) => (
                      <option key={a.asset_id} value={a.asset_id}>
                        [{a.asset_type}] {a.name} ({a.asset_code})
                      </option>
                    ))
                  )}
                </select>
              </div>

              {/* 2. Field Capture Upload Control */}
              <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-1)", minWidth: 0 }}>
                <label
                  htmlFor="infrascan-inspection-file-input"
                  style={{
                    fontSize: "var(--text-xs)",
                    fontWeight: "var(--font-semibold)",
                    color: "var(--color-text-primary)",
                  }}
                >
                  Field Capture Media (Image / Drone / Dashcam Video)
                </label>

                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: "var(--space-3)",
                    minHeight: "2.5rem",
                    padding: "var(--space-1) var(--space-3)",
                    backgroundColor: "var(--color-bg-input)",
                    borderWidth: "1px",
                    borderStyle: "dashed",
                    borderColor:
                      validationError || uploadError
                        ? "var(--color-status-critical)"
                        : selectedFile
                        ? "var(--color-accent-interactive)"
                        : "var(--color-border-strong)",
                    borderRadius: "var(--radius-md)",
                  }}
                >
                  <input
                    ref={fileInputRef}
                    id="infrascan-inspection-file-input"
                    type="file"
                    accept="image/*,video/*"
                    disabled={isUploading}
                    onChange={handleFileChange}
                    style={{
                      position: "absolute",
                      width: "1px",
                      height: "1px",
                      overflow: "hidden",
                      clip: "rect(0, 0, 0, 0)",
                    }}
                  />

                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    disabled={isUploading}
                    onClick={() => fileInputRef.current?.click()}
                  >
                    {selectedFile ? "Replace File" : "Choose Capture"}
                  </Button>

                  <div
                    style={{
                      flex: "1 1 auto",
                      minWidth: 0,
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                      fontSize: "var(--text-xs)",
                      fontFamily: selectedFile ? "var(--font-mono)" : "var(--font-sans)",
                      color: selectedFile
                        ? "var(--color-text-primary)"
                        : "var(--color-text-secondary)",
                    }}
                    title={selectedFile ? selectedFile.name : "Supported: JPG, PNG, TIFF, MP4, MOV, AVI"}
                  >
                    {selectedFile
                      ? `${selectedFile.name} (${formatFileSize(selectedFile.size)})`
                      : "Supported: JPG, PNG, TIFF, MP4, MOV, AVI"}
                  </div>
                </div>
              </div>

              {/* 3. Execute Analysis Button */}
              <Button
                type="submit"
                variant="primary"
                size="md"
                loading={isUploading}
                disabled={isUploading || !selectedFile || !selectedAsset || Boolean(validationError)}
                style={{ minHeight: "2.5rem", whiteSpace: "nowrap" }}
              >
                {isUploading ? "Processing Pipeline..." : "Execute Analysis"}
              </Button>
            </div>

            {/* Validation or API Execution Feedback */}
            {(validationError || uploadError) && (
              <div
                role="alert"
                style={{
                  marginTop: "var(--space-3)",
                  padding: "var(--space-2) var(--space-3)",
                  backgroundColor: "var(--color-status-critical-bg)",
                  border: "1px solid var(--color-status-critical-border)",
                  borderRadius: "var(--radius-md)",
                  fontSize: "var(--text-xs)",
                  color: "var(--color-status-critical-fg)",
                  fontWeight: "var(--font-medium)",
                }}
              >
                {validationError || uploadError}
              </div>
            )}
          </form>
        )}
      </CardBody>
    </Card>
  );
}

export default FieldCapturePanel;