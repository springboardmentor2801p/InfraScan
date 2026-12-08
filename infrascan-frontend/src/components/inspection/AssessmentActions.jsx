import React, { useEffect, useState } from "react";
import { Button } from "../ui";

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

export function AssessmentActions({
  currentUser = null,
  inspectionId = null,
  requiresCriticalPciSignOff = false,
  requiresWideCrackSignOff = false,
  auditStatus = "Awaiting Review",
  onApproveAssessment,
  onAssignWorkOrder,
  onDownloadPdfReport,
}) {
  const [pciSafeguardChecked, setPciSafeguardChecked] = useState(false);
  const [crackWidthSafeguardChecked, setCrackWidthSafeguardChecked] = useState(false);
  const [reviewNotes, setReviewNotes] = useState("");
  const [isSubmittingAction, setIsSubmittingAction] = useState(false);
  const [actionFeedback, setActionFeedback] = useState(null);

  useEffect(() => {
    setPciSafeguardChecked(false);
    setCrackWidthSafeguardChecked(false);
    setReviewNotes("");
    setActionFeedback(null);
  }, [inspectionId]);

  const role = String(currentUser?.role || "");
  const canUseWorkflow = Boolean(currentUser) && GENERAL_WORKFLOW_ROLES.includes(role);
  const isCertifiedEngineer = Boolean(currentUser) && CERTIFIED_ENGINEER_ROLES.includes(role);

  const hasMandatorySafeguard = requiresCriticalPciSignOff || requiresWideCrackSignOff;
  const isAlreadyApproved = String(auditStatus || "").toLowerCase().includes("approved");

  // Infrastructure Inspectors & Managers cannot bypass Civil Engineer approval when critical safeguards trigger
  const blockedByRoleSafeguard =
    canUseWorkflow && hasMandatorySafeguard && !isCertifiedEngineer;

  const missingSafeguardCheckboxes =
    (requiresCriticalPciSignOff && !pciSafeguardChecked) ||
    (requiresWideCrackSignOff && !crackWidthSafeguardChecked);

  const handleApproveClick = async () => {
    if (!inspectionId || !canUseWorkflow || isSubmittingAction) return;

    if (blockedByRoleSafeguard) {
      setActionFeedback({
        type: "error",
        text: "Approval restricted: assessments with PCI/BCI < 40 or crack width > 6.0 mm require certified Civil Engineer sign-off.",
      });
      return;
    }

    if (missingSafeguardCheckboxes && !isAlreadyApproved) {
      setActionFeedback({
        type: "error",
        text: "Complete all mandatory structural sign-off confirmations before approving.",
      });
      return;
    }

    const confirmed = window.confirm(
      `Confirm formal engineering approval for inspection session ${String(inspectionId).slice(0, 8)}?`
    );
    if (!confirmed) return;

    setIsSubmittingAction(true);
    setActionFeedback(null);
    try {
      if (onApproveAssessment) {
        await onApproveAssessment(reviewNotes.trim() || undefined);
      }
      setActionFeedback({
        type: "success",
        text: "Assessment approval submitted.",
      });
    } catch (err) {
      setActionFeedback({
        type: "error",
        text: err?.message || "Failed to approve assessment.",
      });
    } finally {
      setIsSubmittingAction(false);
    }
  };

  const handleWorkOrderClick = async () => {
    if (!inspectionId || !canUseWorkflow || isSubmittingAction) return;
    setIsSubmittingAction(true);
    setActionFeedback(null);
    try {
      if (onAssignWorkOrder) {
        await onAssignWorkOrder(reviewNotes.trim() || undefined);
      }
      setActionFeedback({
        type: "success",
        text: "Maintenance work-order assignment submitted.",
      });
    } catch (err) {
      setActionFeedback({
        type: "error",
        text: err?.message || "Failed to assign work order.",
      });
    } finally {
      setIsSubmittingAction(false);
    }
  };

  return (
    <div
      style={{
        marginTop: "auto",
        paddingTop: "var(--space-3)",
        borderTop: "var(--border-subtle)",
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-2)",
      }}
    >
      {currentUser && (
        <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
          Operator: <strong style={{ color: "var(--color-text-primary)" }}>{currentUser.full_name}</strong> — {role.replace(/_/g, " ")}
        </div>
      )}

      {/* Role-Based Restriction Notice when Critical Safeguards Apply */}
      {inspectionId && blockedByRoleSafeguard && (
        <div
          role="alert"
          style={{
            padding: "var(--space-2) var(--space-3)",
            backgroundColor: "var(--color-status-warning-bg)",
            border: "1px solid var(--color-status-warning-border)",
            borderRadius: "var(--radius-md)",
            fontSize: "0.6875rem",
            color: "var(--color-status-warning-fg)",
          }}
        >
          <strong>Approval Restricted — {role.replace(/_/g, " ")}:</strong> Human-in-the-loop policy requires a certified{" "}
          <strong>Civil Engineer</strong> to approve assessments with PCI/BCI &lt; 40 or crack aperture &gt; 6.0 mm. You may still assign a maintenance work order or export the PDF report.
        </div>
      )}

      {/* Independent Safeguard 1: PCI/BCI < 40 */}
      {inspectionId && isCertifiedEngineer && requiresCriticalPciSignOff && !isAlreadyApproved && (
        <label
          style={{
            display: "flex",
            alignItems: "flex-start",
            gap: "var(--space-2)",
            padding: "var(--space-2) var(--space-3)",
            backgroundColor: "var(--color-status-critical-bg)",
            border: "1px solid var(--color-status-critical-border)",
            borderRadius: "var(--radius-md)",
            fontSize: "0.6875rem",
            color: "var(--color-status-critical-fg)",
            cursor: "pointer",
          }}
        >
          <input
            type="checkbox"
            checked={pciSafeguardChecked}
            onChange={(e) => {
              setPciSafeguardChecked(e.target.checked);
              if (e.target.checked) setActionFeedback(null);
            }}
            style={{ marginTop: "2px", flexShrink: 0 }}
          />
          <span>
            <strong>Safeguard 1 (PCI/BCI &lt; 40):</strong> I confirm certified Civil Engineer review of critical structural condition rating.
          </span>
        </label>
      )}

      {/* Independent Safeguard 2: Crack Width > 6.0 mm */}
      {inspectionId && isCertifiedEngineer && requiresWideCrackSignOff && !isAlreadyApproved && (
        <label
          style={{
            display: "flex",
            alignItems: "flex-start",
            gap: "var(--space-2)",
            padding: "var(--space-2) var(--space-3)",
            backgroundColor: "var(--color-status-critical-bg)",
            border: "1px solid var(--color-status-critical-border)",
            borderRadius: "var(--radius-md)",
            fontSize: "0.6875rem",
            color: "var(--color-status-critical-fg)",
            cursor: "pointer",
          }}
        >
          <input
            type="checkbox"
            checked={crackWidthSafeguardChecked}
            onChange={(e) => {
              setCrackWidthSafeguardChecked(e.target.checked);
              if (e.target.checked) setActionFeedback(null);
            }}
            style={{ marginTop: "2px", flexShrink: 0 }}
          />
          <span>
            <strong>Safeguard 2 (Aperture &gt; 6.0 mm):</strong> I confirm physical/calibrated verification of severe crack width exceeding 6.0 mm.
          </span>
        </label>
      )}

      {/* Optional Engineer Review Notes */}
      {canUseWorkflow && inspectionId && (
        <input
          type="text"
          value={reviewNotes}
          disabled={isSubmittingAction}
          onChange={(e) => setReviewNotes(e.target.value)}
          placeholder="Optional engineering sign-off notes..."
          aria-label="Engineering review notes"
          style={{
            width: "100%",
            padding: "6px var(--space-3)",
            fontFamily: "var(--font-sans)",
            fontSize: "var(--text-xs)",
            color: "var(--color-text-primary)",
            backgroundColor: "var(--color-bg-input)",
            border: "var(--border-default)",
            borderRadius: "var(--radius-sm)",
          }}
        />
      )}

      {canUseWorkflow ? (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-2)" }}>
          <Button
            variant="primary"
            size="sm"
            loading={isSubmittingAction}
            disabled={
              !inspectionId ||
              isSubmittingAction ||
              blockedByRoleSafeguard ||
              (missingSafeguardCheckboxes && !isAlreadyApproved)
            }
            onClick={handleApproveClick}
          >
            Approve Assessment
          </Button>
          <Button
            variant="secondary"
            size="sm"
            loading={isSubmittingAction}
            disabled={!inspectionId || isSubmittingAction}
            onClick={handleWorkOrderClick}
          >
            Assign Work Order
          </Button>
        </div>
      ) : (
        <div
          style={{
            padding: "var(--space-2) var(--space-3)",
            backgroundColor: "var(--color-bg-elevated)",
            border: "var(--border-subtle)",
            borderRadius: "var(--radius-sm)",
            fontSize: "0.6875rem",
            color: "var(--color-text-secondary)",
          }}
        >
          Sign in with an authorized engineering or field operations account to approve assessments or issue work orders.
        </div>
      )}

      <Button
        variant="secondary"
        size="sm"
        fullWidth
        disabled={!inspectionId}
        onClick={onDownloadPdfReport}
      >
        Download Engineering PDF Report
      </Button>

      {actionFeedback && (
        <div
          role="status"
          style={{
            padding: "var(--space-2) var(--space-3)",
            borderRadius: "var(--radius-sm)",
            fontSize: "0.6875rem",
            backgroundColor:
              actionFeedback.type === "error"
                ? "var(--color-status-critical-bg)"
                : "var(--color-status-success-bg)",
            border:
              actionFeedback.type === "error"
                ? "1px solid var(--color-status-critical-border)"
                : "1px solid var(--color-status-success-border)",
            color:
              actionFeedback.type === "error"
                ? "var(--color-status-critical-fg)"
                : "var(--color-status-success-fg)",
          }}
        >
          {actionFeedback.text}
        </div>
      )}
    </div>
  );
}

export default AssessmentActions;


