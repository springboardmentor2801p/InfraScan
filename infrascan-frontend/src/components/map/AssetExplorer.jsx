import React from "react";
import { Button, StatusBadge } from "../ui";

function getConditionBadgeVariant(conditionTier) {
  if (conditionTier === "Critical") return "critical";
  if (conditionTier === "Poor") return "poor";
  if (conditionTier === "Fair") return "warning";
  if (conditionTier === "Good") return "success";
  return "neutral";
}

export function AssetExplorer({
  assets = [],
  totalCount = 0,
  selectedAssetId = null,
  onSelectAsset,
  searchQuery = "",
  onChangeSearch,
  categoryFilter = "all",
  onChangeCategory,
  availableCategories = [],
  conditionFilter = "all",
  onChangeCondition,
  inspectionStatusFilter = "all",
  onChangeInspectionStatus,
  priorityFilter = "all",
  onChangePriority,
  availablePriorities = [],
  onClearFilters,
}) {
  const hasActiveFilters =
    searchQuery.trim() !== "" ||
    categoryFilter !== "all" ||
    conditionFilter !== "all" ||
    inspectionStatusFilter !== "all" ||
    priorityFilter !== "all";

  return (
    <aside
      aria-label="Spatial Asset Explorer"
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
      {/* Explorer Header */}
      <div
        style={{
          padding: "var(--space-3)",
          borderBottom: "var(--border-subtle)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
        }}
      >
        <div>
          <h2
            style={{
              margin: 0,
              fontFamily: "var(--font-sans)",
              fontSize: "var(--text-sm)",
              fontWeight: "var(--font-bold)",
              color: "var(--color-text-primary)",
            }}
          >
            Asset Explorer
          </h2>
          <div className="infrascan-tabular" style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
            Showing <strong>{assets.length}</strong> of {totalCount} assets
          </div>
        </div>

        {hasActiveFilters && (
          <Button variant="ghost" size="sm" onClick={onClearFilters}>
            Clear All
          </Button>
        )}
      </div>

      {/* Search & Multi-Facet Filter Controls */}
      <div
        style={{
          padding: "var(--space-3)",
          borderBottom: "var(--border-subtle)",
          backgroundColor: "var(--color-bg-elevated)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-2)",
        }}
      >
        <input
          type="search"
          value={searchQuery}
          onChange={(e) => onChangeSearch && onChangeSearch(e.target.value)}
          placeholder="Search asset name or code..."
          aria-label="Search infrastructure assets by name or identifier"
          style={{
            width: "100%",
            minHeight: "2rem",
            padding: "0 var(--space-2)",
            fontFamily: "var(--font-sans)",
            fontSize: "var(--text-xs)",
            color: "var(--color-text-primary)",
            backgroundColor: "var(--color-bg-input)",
            border: "var(--border-default)",
            borderRadius: "var(--radius-sm)",
          }}
        />

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-2)" }}>
          <select
            value={categoryFilter}
            onChange={(e) => onChangeCategory && onChangeCategory(e.target.value)}
            aria-label="Filter by asset category"
            style={{
              width: "100%",
              minHeight: "1.875rem",
              padding: "0 6px",
              fontSize: "0.6875rem",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-input)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <option value="all">All Categories</option>
            {availableCategories.map((cat) => (
              <option key={cat} value={cat}>
                {cat.replace(/_/g, " ")}
              </option>
            ))}
          </select>

          <select
            value={conditionFilter}
            onChange={(e) => onChangeCondition && onChangeCondition(e.target.value)}
            aria-label="Filter by condition rating"
            style={{
              width: "100%",
              minHeight: "1.875rem",
              padding: "0 6px",
              fontSize: "0.6875rem",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-input)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <option value="all">All Conditions</option>
            <option value="Critical">Critical (&lt; 40)</option>
            <option value="Poor">Poor (40–54)</option>
            <option value="Fair">Fair (55–69)</option>
            <option value="Good">Good / Satisfactory</option>
            <option value="Not assessed">Not Assessed</option>
          </select>

          <select
            value={inspectionStatusFilter}
            onChange={(e) => onChangeInspectionStatus && onChangeInspectionStatus(e.target.value)}
            aria-label="Filter by inspection status"
            style={{
              width: "100%",
              minHeight: "1.875rem",
              padding: "0 6px",
              fontSize: "0.6875rem",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-input)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <option value="all">All Inspection States</option>
            <option value="assessed">Assessed</option>
            <option value="unassessed">Not Assessed</option>
          </select>

          <select
            value={priorityFilter}
            onChange={(e) => onChangePriority && onChangePriority(e.target.value)}
            aria-label="Filter by maintenance priority"
            style={{
              width: "100%",
              minHeight: "1.875rem",
              padding: "0 6px",
              fontSize: "0.6875rem",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-input)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <option value="all">All Priorities</option>
            {availablePriorities.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Scrollable Synchronized Asset List */}
      <div
        style={{
          flex: "1 1 auto",
          overflowY: "auto",
          padding: "var(--space-2)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-2)",
        }}
      >
        {assets.length === 0 ? (
          <div style={{ padding: "var(--space-6) var(--space-3)", textAlign: "center", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
            No infrastructure assets match the active filter criteria.
          </div>
        ) : (
          assets.map((asset) => {
            const isSelected = asset.asset_id === selectedAssetId;
            return (
              <button
                key={asset.asset_id}
                type="button"
                onClick={() => onSelectAsset && onSelectAsset(asset.asset_id)}
                className="infrascan-tabular"
                style={{
                  width: "100%",
                  textAlign: "left",
                  padding: "var(--space-2) var(--space-3)",
                  backgroundColor: isSelected ? "var(--color-accent-subtle)" : "var(--color-bg-surface)",
                  borderWidth: "1px",
                  borderStyle: "solid",
                  borderColor: isSelected ? "var(--color-accent-interactive)" : "var(--color-border-subtle)",
                  borderRadius: "var(--radius-md)",
                  cursor: "pointer",
                  display: "flex",
                  flexDirection: "column",
                  gap: "4px",
                }}
              >
                <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: "var(--space-2)" }}>
                  <span style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
                    {asset.name}
                  </span>
                  <StatusBadge status={getConditionBadgeVariant(asset.conditionTier)} showDot={false}>
                    {asset.isAssessed && typeof asset.conditionScore === "number"
                      ? `${asset.conditionTier} (${asset.conditionScore})`
                      : "Not assessed"}
                  </StatusBadge>
                </div>

                <div className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                  {asset.asset_code} • {String(asset.asset_type || "").replace(/_/g, " ")}
                  {!asset.hasValidCoords && " • No WGS84"}
                </div>

                {asset.address_text && (
                  <div
                    style={{
                      fontSize: "0.6875rem",
                      color: "var(--color-text-secondary)",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {asset.address_text}
                  </div>
                )}

                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "var(--space-2)", fontSize: "0.6875rem" }}>
                  <span style={{ color: "var(--color-text-secondary)" }}>
                    {asset.latestInspectionStatus
                      ? `Audit: ${asset.latestInspectionStatus.replace(/_/g, " ")}`
                      : asset.isAssessed
                      ? "Assessed"
                      : "Uninspected"}
                  </span>

                  {asset.priorityLabel && (
                    <span
                      style={{
                        fontWeight: "var(--font-semibold)",
                        color:
                          asset.conditionTier === "Critical"
                            ? "var(--color-status-critical-fg)"
                            : "var(--color-accent-text)",
                      }}
                    >
                      {asset.priorityLabel}
                    </span>
                  )}
                </div>
              </button>
            );
          })
        )}
      </div>
    </aside>
  );
}

export default AssetExplorer;
