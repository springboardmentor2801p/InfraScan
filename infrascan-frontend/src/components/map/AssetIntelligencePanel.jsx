import React from "react";
import { Button, StatusBadge } from "../ui";

function getConditionVariant(tier) {
  if (tier === "Critical") return "critical";
  if (tier === "Poor") return "poor";
  if (tier === "Fair") return "warning";
  if (tier === "Good") return "success";
  return "neutral";
}

export function AssetIntelligencePanel({
  asset = null,
  currentUser = null,
  onViewInspectionDetails,
  onOpenEngineeringAssessment,
  onViewMaintenanceRecommendations,
  onViewAssetHistory,
}) {
  if (!asset) {
    return (
      <aside
        aria-label="Contextual Asset Intelligence Panel"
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
          No Infrastructure Asset Selected
        </div>
        <p style={{ margin: "var(--space-2) 0 0 0", fontSize: "var(--text-xs)", lineHeight: "var(--leading-relaxed)", color: "var(--color-text-secondary)" }}>
          Select an asset marker on the map or choose an entry from the Asset Explorer to inspect its structural health rating, defect telemetry, inspection history, and maintenance prescription.
        </p>
      </aside>
    );
  }

  const indexName = String(asset.asset_type || "") === "Bridge" ? "BCI" : "PCI";
  const role = String(currentUser?.role || "");

  return (
    <aside
      aria-label="Contextual Asset Intelligence Panel"
      style={{
        backgroundColor: "var(--color-bg-surface)",
        border: "var(--border-default)",
        borderRadius: "var(--radius-lg)",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        minWidth: 0,
        maxHeight: "46rem",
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
            {asset.asset_code}
          </div>
          <h2
            style={{
              margin: "2px 0 0 0",
              fontFamily: "var(--font-sans)",
              fontSize: "var(--text-base)",
              fontWeight: "var(--font-bold)",
              color: "var(--color-text-primary)",
            }}
          >
            {asset.name}
          </h2>
        </div>

        <StatusBadge status={getConditionVariant(asset.conditionTier)}>
          {asset.isAssessed ? asset.conditionTier : "Not assessed"}
        </StatusBadge>
      </div>

      {/* Scrollable Intelligence Sections */}
      <div
        className="infrascan-tabular"
        style={{
          padding: "var(--space-3) var(--space-4)",
          overflowY: "auto",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-3)",
          flex: "1 1 auto",
          fontSize: "var(--text-xs)",
        }}
      >
        {/* 1. Asset Identity */}
        <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            Asset Identity
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px" }}>
            <div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Category</div>
              <strong>{String(asset.asset_type || "Infrastructure").replace(/_/g, " ")}</strong>
            </div>
            <div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Asset ID</div>
              <strong className="infrascan-mono-metric">{String(asset.asset_id).slice(0, 8)}</strong>
            </div>
            <div style={{ gridColumn: "1 / -1" }}>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>WGS84 Coordinates</div>
              <strong className="infrascan-mono-metric">
                {asset.hasValidCoords
                  ? `${Number(asset.latitude).toFixed(5)}° N, ${Number(asset.longitude).toFixed(5)}° E`
                  : "Coordinates unavailable"}
              </strong>
            </div>
            <div style={{ gridColumn: "1 / -1" }}>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Location / Division</div>
              <strong>{asset.address_text || currentUser?.department || "Not specified"}</strong>
            </div>
          </div>
        </div>

        {/* 2. Structural Health */}
        <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            Structural Health ({indexName})
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px" }}>
            <div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Latest {indexName} Score</div>
              <strong className="infrascan-mono-metric" style={{ fontSize: "var(--text-sm)" }}>
                {asset.isAssessed && typeof asset.conditionScore === "number"
                  ? `${asset.conditionScore} / 100`
                  : "Not assessed"}
              </strong>
            </div>
            <div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Condition Rating</div>
              <strong>{asset.isAssessed ? asset.rating || asset.conditionTier : "Not assessed"}</strong>
            </div>
            <div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Detected Defects</div>
              <strong className="infrascan-mono-metric">
                {asset.isAssessed ? asset.defectsCount ?? 0 : "Unavailable"}
              </strong>
            </div>
            <div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>Assessment Date</div>
              <strong className="infrascan-mono-metric">
                {asset.latestInspectionDate || "Not recorded"}
              </strong>
            </div>
          </div>
        </div>

        {/* 3. Inspection Intelligence */}
        <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            Inspection Intelligence
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <div>
              <span style={{ color: "var(--color-text-secondary)" }}>Latest Audit Status:</span>{" "}
              <strong>
                {asset.latestInspectionStatus
                  ? asset.latestInspectionStatus.replace(/_/g, " ")
                  : asset.isAssessed
                  ? "Assessed"
                  : "No inspections recorded"}
              </strong>
            </div>
            <div>
              <span style={{ color: "var(--color-text-secondary)" }}>Recorded Sessions:</span>{" "}
              <strong className="infrascan-mono-metric">{asset.inspectionCount ?? 0}</strong>
            </div>
            <div>
              <span style={{ color: "var(--color-text-secondary)" }}>AI Assessment:</span>{" "}
              <strong>{asset.isAssessed ? "Available" : "Pending capture"}</strong>
            </div>
          </div>
        </div>

        {/* 4. Maintenance Intelligence */}
        <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
          <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-bold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)", marginBottom: "6px" }}>
            Maintenance Intelligence
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <div>
              <span style={{ color: "var(--color-text-secondary)" }}>Priority Rank:</span>{" "}
              <strong>
                {asset.priorityRank ? `#${asset.priorityRank} — ${asset.priorityLabel}` : "Unranked"}
              </strong>
            </div>
            <div>
              <span style={{ color: "var(--color-text-secondary)" }}>Recommended Action:</span>{" "}
              <strong>{asset.recommendedAction || "Baseline inspection required"}</strong>
            </div>
            <div>
              <span style={{ color: "var(--color-text-secondary)" }}>Est. Rehabilitation Cost:</span>{" "}
              <strong className="infrascan-mono-metric" style={{ color: "var(--color-accent-text)" }}>
                {typeof asset.estimatedRepairCost === "number"
                  ? `₹ ${asset.estimatedRepairCost.toLocaleString("en-IN")}`
                  : "Unavailable"}
              </strong>
            </div>
          </div>
        </div>

        {/* Role-Contextual Operational Cue */}
        {role && (
          <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
            Active Role: <strong style={{ color: "var(--color-text-primary)" }}>{role.replace(/_/g, " ")}</strong>
          </div>
        )}
      </div>

      {/* Navigation Actions Footer */}
      <div
        style={{
          padding: "var(--space-3) var(--space-4)",
          borderTop: "var(--border-subtle)",
          backgroundColor: "var(--color-bg-elevated)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-2)",
        }}
      >
        <Button
          variant="primary"
          size="sm"
          fullWidth
          onClick={() => onOpenEngineeringAssessment && onOpenEngineeringAssessment(asset.asset_id)}
        >
          Open Engineering Assessment
        </Button>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-2)" }}>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => onViewInspectionDetails && onViewInspectionDetails(asset.asset_id)}
          >
            Inspection Details
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => onViewAssetHistory && onViewAssetHistory(asset.asset_id)}
          >
            Asset History
          </Button>
        </div>

        <Button
          variant="secondary"
          size="sm"
          fullWidth
          onClick={() => onViewMaintenanceRecommendations && onViewMaintenanceRecommendations(asset.asset_id)}
        >
          View Maintenance Recommendations
        </Button>
      </div>
    </aside>
  );
}

export default AssetIntelligencePanel;
