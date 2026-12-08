import React, { useEffect, useState } from "react";
import { Button, StatusBadge } from "../ui";

const GENERAL_WORKFLOW_ROLES = [
  "Infrastructure_Inspector",
  "Civil_Engineer",
  "Administrator",
  "Infrastructure_Manager",
];

const CERTIFIED_ENGINEER_ROLES = [
  "Civil_Engineer",
  "Administrator",
];

export function AssetMaintenancePanel({
  record = null,
  currentUser = null,
  onPersistInspectionStatus,
  onNavigateInspection,
  onNavigateMap,
  onOpenAssetHistory,
  onExportInspectionPdf,
}) {
  const [techExplanationExpanded, setTechExplanationExpanded] = useState(false);
  const [decisionStatus, setDecisionStatus] = useState("Maintenance_Scheduled");
  const [decisionNotes, setDecisionNotes] = useState("");
  const [criticalConfirmed, setCriticalConfirmed] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);

  useEffect(() => {
    setCriticalConfirmed(false);
    setDecisionNotes("");
    setFeedback(null);
    setDecisionStatus("Maintenance_Scheduled");
  }, [record?.asset_id, record?.latest_inspection_id]);

  if (!record) {
    return (
      <aside
        aria-label="Asset Maintenance Intelligence Panel"
        style={{
          backgroundColor: "var(--color-bg-surface)",
          border: "var(--border-default)",
          borderRadius: "var(--radius-lg)",
          padding: "var(--space-5) var(--space-4)",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          textAlign: "center",
          minWidth: 0,
        }}
      >
        <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
          Select an Asset from the Register
        </div>
        <p style={{ margin: "var(--space-2) 0 0 0", fontSize: "var(--text-xs)", lineHeight: "var(--leading-relaxed)", color: "var(--color-text-secondary)" }}>
          Click any infrastructure row in the Engineering Maintenance Register to inspect its structural health basis, AI intervention prescription, rehabilitation expenditure, and work-order planning controls.
        </p>
      </aside>
    );
  }

  const indexName = String(record.asset_type || "") === "Bridge" ? "BCI" : "PCI";
  const role = String(currentUser?.role || "");
  const canUseWorkflow = Boolean(currentUser) && GENERAL_WORKFLOW_ROLES.includes(role);
  const isCertifiedEngineer = Boolean(currentUser) && CERTIFIED_ENGINEER_ROLES.includes(role);

  const hasCriticalCondition =
    (typeof record.condition_score === "number" && record.condition_score < 40) ||
    String(record.rating || "").toLowerCase().includes("critical") ||
    (typeof record.max_crack_width_mm === "number" && record.max_crack_width_mm > 6.0);

  const isApprovalAction = decisionStatus === "Approved_&_Verified";
  const blockedByCriticalRoleRule =
    canUseWorkflow && isApprovalAction && hasCriticalCondition && !isCertifiedEngineer;

  const handleDecisionSubmit = async (e) => {
    e.preventDefault();
    if (!record.latest_inspection_id || !canUseWorkflow || isSubmitting) return;

    if (blockedByCriticalRoleRule) {
      setFeedback({
        type: "error",
        text: "Role restriction: Critical assessments (PCI/BCI < 40 or crack > 6.0 mm) require a certified Civil Engineer for formal approval.",
      });
      return;
    }

    if (isApprovalAction && hasCriticalCondition && !criticalConfirmed) {
      setFeedback({
        type: "error",
        text: "Confirm the critical structural sign-off safeguard before submitting approval.",
      });
      return;
    }

    setIsSubmitting(true);
    setFeedback(null);
    try {
      if (onPersistInspectionStatus) {
        await onPersistInspectionStatus(
          record.latest_inspection_id,
          decisionStatus,
          decisionNotes.trim() || `Maintenance decision (${decisionStatus.replace(/_/g, " ")}) recorded`
        );
      }
      setFeedback({
        type: "success",
        text: `Persisted status "${decisionStatus.replace(/_/g, " ")}" to PostgreSQL.`,
      });
    } catch (err) {
      setFeedback({
        type: "error",
        text: err?.message || "Failed to persist maintenance status update.",
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <aside
      aria-label="Asset Maintenance Intelligence Panel"
      style={{
        backgroundColor: "var(--color-bg-surface)",
        border: "var(--border-default)",
        borderRadius: "var(--radius-lg)",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        minWidth: 0,
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: "var(--space-3) var(--space-4)",
          borderBottom: "var(--border-subtle)",
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: "var(--space-2)",
        }}
      >
        <div style={{ minWidth: 0 }}>
          <div className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-accent-text)", fontWeight: "var(--font-bold)" }}>
            Rank #{record.rank} • {record.asset_code}
          </div>
          <h2 style={{ margin: "2px 0 0 0", fontSize: "var(--text-base)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
            {record.asset_name}
          </h2>
        </div>

        <StatusBadge status={record.priorityBucket === "Critical" ? "critical" : record.priorityBucket === "High" ? "poor" : "warning"}>
          {record.priority_label || record.priorityBucket}
        </StatusBadge>
      </div>

      {/* Body */}
      <div
        className="infrascan-tabular"
        style={{
          padding: "var(--space-3) var(--space-4)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-3)",
          fontSize: "var(--text-xs)",
        }}
      >
        {/* A. STRUCTURAL CONDITION */}
        <div style={{ padding: "var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            A. Structural Condition ({indexName})
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px" }}>
            <div>
              <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>{indexName} Score</div>
              <strong className="infrascan-mono-metric" style={{ fontSize: "var(--text-sm)" }}>
                {typeof record.condition_score === "number" ? `${record.condition_score} / 100` : "Unavailable"}
              </strong>
            </div>
            <div>
              <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Structural Rating</div>
              <strong>{record.rating || "Unavailable"}</strong>
            </div>
            <div>
              <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Detected Defects</div>
              <strong className="infrascan-mono-metric">{record.defects_count ?? 0}</strong>
            </div>
            <div>
              <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Assessment Date</div>
              <strong className="infrascan-mono-metric">{record.scheduled_date || "Not recorded"}</strong>
            </div>
            <div style={{ gridColumn: "1 / -1" }}>
              <div style={{ color: "var(--color-text-secondary)", fontSize: "0.6875rem" }}>Crack Geometry / Max Width</div>
              <strong className="infrascan-mono-metric">
                {typeof record.max_crack_width_mm === "number"
                  ? `${record.max_crack_width_mm} mm`
                  : "Available in Inspection Workspace"}
              </strong>
            </div>
          </div>
        </div>

        {/* B. AI RECOMMENDATIONS (Distinct from Engineer-Approved Status) */}
        <div style={{ padding: "var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "var(--space-2)", marginBottom: "6px" }}>
            <span style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)" }}>
              B. AI Maintenance Prescription
            </span>
            <StatusBadge status="information" showDot={false}>
              AI-Generated
            </StatusBadge>
          </div>

          <div style={{ fontWeight: "var(--font-bold)", color: "var(--color-text-primary)", marginBottom: "4px" }}>
            {record.recommended_action || "Routine Structural Monitoring"}
          </div>

          <div style={{ color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            Workflow State: <strong style={{ color: "var(--color-text-primary)" }}>{record.maintenanceStatus}</strong>
          </div>

          <button
            type="button"
            aria-expanded={techExplanationExpanded}
            onClick={() => setTechExplanationExpanded((prev) => !prev)}
            style={{
              background: "transparent",
              border: "none",
              padding: 0,
              fontSize: "0.6875rem",
              fontWeight: "var(--font-semibold)",
              color: "var(--color-accent-text)",
              cursor: "pointer",
            }}
          >
            {techExplanationExpanded ? "Hide Prioritization Basis ▲" : "Inspect Prioritization Basis ▼"}
          </button>

          {techExplanationExpanded && (
            <div
              style={{
                marginTop: "6px",
                padding: "var(--space-2)",
                backgroundColor: "var(--color-bg-surface)",
                border: "var(--border-subtle)",
                borderRadius: "var(--radius-sm)",
                color: "var(--color-text-secondary)",
                lineHeight: "var(--leading-normal)",
              }}
            >
              Ranked #{record.rank} by the ASTM D6433 maintenance prioritization engine based on {indexName} condition score ({record.condition_score ?? "N/A"}/100), structural rating ({record.rating || "N/A"}), and {record.defects_count ?? 0} localized distress record(s). AI recommendations require authorized engineering sign-off before field execution.
            </div>
          )}
        </div>

        {/* C. FINANCIAL INTELLIGENCE */}
        <div style={{ padding: "var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            C. Financial Intelligence
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: "var(--space-2)" }}>
            <span style={{ color: "var(--color-text-secondary)" }}>Estimated Rehabilitation Cost:</span>
            <strong className="infrascan-mono-metric" style={{ fontSize: "var(--text-sm)", color: "var(--color-accent-text)" }}>
              {typeof record.estimated_repair_cost === "number"
                ? `₹ ${record.estimated_repair_cost.toLocaleString("en-IN")} INR`
                : "Unavailable"}
            </strong>
          </div>
          <div style={{ marginTop: "4px", fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
            Itemized BOQ breakdown is not exposed by the analytics endpoint; displaying aggregate backend rehabilitation estimate.
          </div>
        </div>

        {/* D. INTERVENTION PLANNING & STATUS PERSISTENCE */}
        <div style={{ padding: "var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            D. Intervention Planning &amp; Sign-Off
          </div>

          {!record.latest_inspection_id ? (
            <div style={{ color: "var(--color-text-secondary)" }}>
              Read-only: No persisted inspection session ID is linked to this asset yet. Run an inspection capture first to schedule work orders or record engineering approval.
            </div>
          ) : !canUseWorkflow ? (
            <div style={{ color: "var(--color-text-secondary)" }}>
              Read-only: Sign in as a Civil Engineer, Infrastructure Manager, Field Inspector, or Administrator to submit intervention decisions.
            </div>
          ) : (
            <form onSubmit={handleDecisionSubmit} style={{ display: "flex", flexDirection: "column", gap: "var(--space-2)" }}>
              <div className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                Target Audit Session: <strong>#{String(record.latest_inspection_id).slice(0, 8)}</strong> • Date: {record.scheduled_date || "Recorded"} (read-only)
              </div>

              <select
                value={decisionStatus}
                onChange={(e) => {
                  setDecisionStatus(e.target.value);
                  setFeedback(null);
                }}
                aria-label="Select intervention workflow status"
                style={{
                  minHeight: "2rem",
                  padding: "0 8px",
                  fontSize: "var(--text-xs)",
                  color: "var(--color-text-primary)",
                  backgroundColor: "var(--color-bg-input)",
                  border: "var(--border-default)",
                  borderRadius: "var(--radius-sm)",
                }}
              >
                <option value="Maintenance_Scheduled">Schedule Maintenance Intervention</option>
                <option value="Approved_&_Verified">Approve Engineering Assessment</option>
                <option value="In_Progress">Mark In Progress / Pending Review</option>
                <option value="Completed">Mark Intervention Completed</option>
              </select>

              {blockedByCriticalRoleRule && (
                <div
                  role="alert"
                  style={{
                    padding: "6px 8px",
                    backgroundColor: "var(--color-status-warning-bg)",
                    border: "1px solid var(--color-status-warning-border)",
                    borderRadius: "var(--radius-sm)",
                    color: "var(--color-status-warning-fg)",
                  }}
                >
                  Critical safeguard: Only a certified <strong>Civil Engineer</strong> can approve assessments with PCI/BCI &lt; 40 or crack aperture &gt; 6.0 mm.
                </div>
              )}

              {isCertifiedEngineer && isApprovalAction && hasCriticalCondition && (
                <label
                  style={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: "6px",
                    padding: "6px 8px",
                    backgroundColor: "var(--color-status-critical-bg)",
                    border: "1px solid var(--color-status-critical-border)",
                    borderRadius: "var(--radius-sm)",
                    color: "var(--color-status-critical-fg)",
                    cursor: "pointer",
                  }}
                >
                  <input
                    type="checkbox"
                    checked={criticalConfirmed}
                    onChange={(e) => setCriticalConfirmed(e.target.checked)}
                    style={{ marginTop: "2px" }}
                  />
                  <span>I confirm certified Civil Engineer review of critical structural findings.</span>
                </label>
              )}

              <input
                type="text"
                value={decisionNotes}
                onChange={(e) => setDecisionNotes(e.target.value)}
                placeholder="Engineering directive or work-order note..."
                aria-label="Engineering directive notes"
                style={{
                  minHeight: "1.95rem",
                  padding: "0 8px",
                  fontSize: "var(--text-xs)",
                  color: "var(--color-text-primary)",
                  backgroundColor: "var(--color-bg-input)",
                  border: "var(--border-default)",
                  borderRadius: "var(--radius-sm)",
                }}
              />

              <Button
                type="submit"
                variant="primary"
                size="sm"
                fullWidth
                loading={isSubmitting}
                disabled={isSubmitting || blockedByCriticalRoleRule}
              >
                Commit Intervention Decision
              </Button>

              {feedback && (
                <div
                  role="status"
                  style={{
                    padding: "6px 8px",
                    borderRadius: "var(--radius-sm)",
                    backgroundColor:
                      feedback.type === "error"
                        ? "var(--color-status-critical-bg)"
                        : "var(--color-status-success-bg)",
                    color:
                      feedback.type === "error"
                        ? "var(--color-status-critical-fg)"
                        : "var(--color-status-success-fg)",
                  }}
                >
                  {feedback.text}
                </div>
              )}
            </form>
          )}
        </div>

        {/* E. EVIDENCE & REPORT NAVIGATION LINKS */}
        <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-2)" }}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-2)" }}>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => onNavigateInspection && onNavigateInspection(record.asset_id)}
            >
              Inspection Workspace
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => onNavigateMap && onNavigateMap(record.asset_id)}
            >
              Damage Map
            </Button>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-2)" }}>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => onOpenAssetHistory && onOpenAssetHistory(record.asset_id)}
            >
              Asset History
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled={!record.latest_inspection_id}
              onClick={() =>
                record.latest_inspection_id &&
                onExportInspectionPdf &&
                onExportInspectionPdf(record.latest_inspection_id)
              }
            >
              Asset Audit PDF
            </Button>
          </div>
        </div>
      </div>
    </aside>
  );
}

export default AssetMaintenancePanel;
