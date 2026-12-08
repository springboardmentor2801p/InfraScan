import React from "react";
import { Button, Card, StatusBadge } from "../ui";

function getPriorityVariant(bucket) {
  if (bucket === "Critical") return "critical";
  if (bucket === "High") return "poor";
  if (bucket === "Medium") return "warning";
  if (bucket === "Low") return "success";
  return "neutral";
}

function getConditionVariant(rating, score) {
  const r = String(rating || "").toLowerCase();
  if (r.includes("critical") || r.includes("very poor") || (typeof score === "number" && score < 40)) {
    return "critical";
  }
  if (r === "poor" || (typeof score === "number" && score < 55)) return "poor";
  if (r === "fair" || (typeof score === "number" && score < 70)) return "warning";
  if (typeof score === "number") return "success";
  return "neutral";
}

function getMaintenanceStatusVariant(status) {
  const s = String(status || "").toLowerCase();
  if (s.includes("completed")) return "success";
  if (s.includes("scheduled")) return "information";
  if (s.includes("approved")) return "success";
  if (s.includes("review") || s.includes("progress")) return "warning";
  return "neutral";
}

export function MaintenanceRegisterTable({
  records = [],
  totalRecords = 0,
  isLoading = false,
  selectedAssetId = null,
  onSelectAsset,
  searchQuery = "",
  onChangeSearch,
  priorityFilter = "all",
  onChangePriorityFilter,
  categoryFilter = "all",
  onChangeCategoryFilter,
  availableCategories = [],
  statusFilter = "all",
  onChangeStatusFilter,
  conditionFilter = "all",
  onChangeConditionFilter,
  sortBy = "priority",
  onChangeSortBy,
  sortDir = "asc",
  onToggleSortDir,
  onClearFilters,
}) {
  const hasFilters =
    searchQuery.trim() !== "" ||
    priorityFilter !== "all" ||
    categoryFilter !== "all" ||
    statusFilter !== "all" ||
    conditionFilter !== "all";

  return (
    <Card
      title="Engineering Maintenance Intervention Register"
      subtitle="Click any row to inspect structural evidence, financial intelligence, and intervention sign-off"
      actions={
        <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)" }}>
          <span className="infrascan-tabular" style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
            Showing <strong>{records.length}</strong> of {totalRecords}
          </span>
          {hasFilters && (
            <Button variant="ghost" size="sm" onClick={onClearFilters}>
              Clear Filters
            </Button>
          )}
        </div>
      }
    >
      {/* Filter & Sort Controls Bar */}
      <div
        style={{
          padding: "var(--space-3) var(--space-4)",
          backgroundColor: "var(--color-bg-elevated)",
          borderBottom: "var(--border-subtle)",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-2)",
        }}
      >
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(11rem, 1fr))",
            gap: "var(--space-2)",
          }}
        >
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => onChangeSearch && onChangeSearch(e.target.value)}
            placeholder="Search asset name or ID..."
            aria-label="Search maintenance register by asset name or ID"
            style={{
              width: "100%",
              minHeight: "2rem",
              padding: "0 var(--space-2)",
              fontSize: "var(--text-xs)",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-input)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
            }}
          />

          <select
            value={priorityFilter}
            onChange={(e) => onChangePriorityFilter && onChangePriorityFilter(e.target.value)}
            aria-label="Filter by maintenance priority"
            style={{
              minHeight: "2rem",
              padding: "0 6px",
              fontSize: "var(--text-xs)",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-input)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <option value="all">Priority: All</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
            <option value="Unclassified">Unclassified</option>
          </select>

          <select
            value={categoryFilter}
            onChange={(e) => onChangeCategoryFilter && onChangeCategoryFilter(e.target.value)}
            aria-label="Filter by asset category"
            style={{
              minHeight: "2rem",
              padding: "0 6px",
              fontSize: "var(--text-xs)",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-input)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <option value="all">Category: All</option>
            {availableCategories.map((cat) => (
              <option key={cat} value={cat}>
                {cat.replace(/_/g, " ")}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => onChangeStatusFilter && onChangeStatusFilter(e.target.value)}
            aria-label="Filter by maintenance status"
            style={{
              minHeight: "2rem",
              padding: "0 6px",
              fontSize: "var(--text-xs)",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-input)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <option value="all">Status: All</option>
            <option value="AI Recommendation">AI Recommendation</option>
            <option value="Pending Review">Pending Review</option>
            <option value="Approved Intervention">Approved Intervention</option>
            <option value="Scheduled Intervention">Scheduled Intervention</option>
            <option value="Completed Intervention">Completed Intervention</option>
          </select>

          <select
            value={conditionFilter}
            onChange={(e) => onChangeConditionFilter && onChangeConditionFilter(e.target.value)}
            aria-label="Filter by structural condition"
            style={{
              minHeight: "2rem",
              padding: "0 6px",
              fontSize: "var(--text-xs)",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-input)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <option value="all">Condition: All</option>
            <option value="Critical">Critical (&lt; 40)</option>
            <option value="Poor">Poor (40–54)</option>
            <option value="Fair">Fair (55–69)</option>
            <option value="Good">Good / Sound</option>
          </select>

          <div style={{ display: "flex", gap: "4px" }}>
            <select
              value={sortBy}
              onChange={(e) => onChangeSortBy && onChangeSortBy(e.target.value)}
              aria-label="Sort maintenance register"
              style={{
                flex: 1,
                minHeight: "2rem",
                padding: "0 6px",
                fontSize: "var(--text-xs)",
                color: "var(--color-text-primary)",
                backgroundColor: "var(--color-bg-input)",
                border: "var(--border-default)",
                borderRadius: "var(--radius-sm)",
              }}
            >
              <option value="priority">Sort: Priority Rank</option>
              <option value="condition">Sort: PCI/BCI Score</option>
              <option value="cost">Sort: Est. Expenditure</option>
              <option value="date">Sort: Scheduled Date</option>
            </select>

            <Button
              variant="secondary"
              size="sm"
              onClick={onToggleSortDir}
              title={sortDir === "asc" ? "Ascending order" : "Descending order"}
              style={{ minHeight: "2rem", padding: "0 8px" }}
            >
              {sortDir === "asc" ? "↑" : "↓"}
            </Button>
          </div>
        </div>
      </div>

      {/* Scrollable Data Table */}
      <div style={{ overflowX: "auto", width: "100%" }}>
        {isLoading ? (
          <div style={{ padding: "var(--space-8)", textAlign: "center", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
            Loading ASTM D6433 maintenance prioritization matrix...
          </div>
        ) : records.length === 0 ? (
          <div style={{ padding: "var(--space-8) var(--space-4)", textAlign: "center" }}>
            <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
              No Maintenance Intervention Records Available
            </div>
            <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
              {totalRecords === 0
                ? "Connect backend telemetry or complete an inspection capture to populate prioritized maintenance records."
                : "No assets match the selected filter criteria."}
            </p>
          </div>
        ) : (
          <table
            className="infrascan-tabular"
            style={{
              width: "100%",
              borderCollapse: "collapse",
              fontFamily: "var(--font-sans)",
              fontSize: "var(--text-xs)",
              textAlign: "left",
            }}
          >
            <thead>
              <tr
                style={{
                  backgroundColor: "var(--color-bg-elevated)",
                  borderBottom: "var(--border-default)",
                  color: "var(--color-text-secondary)",
                  textTransform: "uppercase",
                  letterSpacing: "0.04em",
                  fontSize: "0.6875rem",
                }}
              >
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Asset ID</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Asset Name</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Category</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Condition</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>PCI/BCI</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Defects</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Max Crack</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Priority</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Recommended Intervention</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Est. Expenditure</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Date</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Status</th>
              </tr>
            </thead>
            <tbody>
              {records.map((row) => {
                const isSelected = row.asset_id === selectedAssetId;
                return (
                  <tr
                    key={row.asset_id}
                    onClick={() => onSelectAsset && onSelectAsset(row.asset_id)}
                    style={{
                      borderBottom: "var(--border-subtle)",
                      backgroundColor: isSelected ? "var(--color-accent-subtle)" : "var(--color-bg-surface)",
                      cursor: "pointer",
                    }}
                  >
                    <td style={{ padding: "var(--space-2) var(--space-3)", fontFamily: "var(--font-mono)", fontWeight: "var(--font-semibold)", whiteSpace: "nowrap" }}>
                      {row.asset_code || String(row.asset_id).slice(0, 8)}
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", fontWeight: "var(--font-bold)", color: isSelected ? "var(--color-accent-text)" : "var(--color-text-primary)" }}>
                      {row.asset_name}
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap", color: "var(--color-text-secondary)" }}>
                      {String(row.asset_type || "").replace(/_/g, " ")}
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap" }}>
                      <StatusBadge status={getConditionVariant(row.rating, row.condition_score)} showDot={false}>
                        {row.rating || "Unrated"}
                      </StatusBadge>
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", fontFamily: "var(--font-mono)", fontWeight: "var(--font-bold)", whiteSpace: "nowrap" }}>
                      {typeof row.condition_score === "number" ? `${row.condition_score}/100` : "N/A"}
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", fontFamily: "var(--font-mono)", fontWeight: "var(--font-semibold)" }}>
                      {row.defects_count ?? 0}
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", fontFamily: "var(--font-mono)", whiteSpace: "nowrap", color: "var(--color-text-secondary)" }}>
                      {typeof row.max_crack_width_mm === "number" ? `${row.max_crack_width_mm} mm` : "Unavailable"}
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap" }}>
                      <StatusBadge status={getPriorityVariant(row.priorityBucket)} tabular>
                        #{row.rank} {row.priority_label || row.priorityBucket}
                      </StatusBadge>
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", maxWidth: "16rem" }}>
                      {row.recommended_action || "Routine Monitoring"}
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", fontFamily: "var(--font-mono)", fontWeight: "var(--font-bold)", color: "var(--color-accent-text)", whiteSpace: "nowrap" }}>
                      {typeof row.estimated_repair_cost === "number"
                        ? `₹ ${row.estimated_repair_cost.toLocaleString("en-IN")}`
                        : "Unavailable"}
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", fontFamily: "var(--font-mono)", color: "var(--color-text-secondary)", whiteSpace: "nowrap" }}>
                      {row.scheduled_date || "Unscheduled"}
                    </td>
                    <td style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap" }}>
                      <StatusBadge status={getMaintenanceStatusVariant(row.maintenanceStatus)} showDot={false}>
                        {row.maintenanceStatus}
                      </StatusBadge>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </Card>
  );
}

export default MaintenanceRegisterTable;
