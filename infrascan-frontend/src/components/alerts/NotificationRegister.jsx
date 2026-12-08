import React from "react";
import { Button, Card, StatusBadge } from "../ui";

function getSeverityBadgeVariant(severity) {
  const s = String(severity || "").toLowerCase();
  if (s === "critical") return "critical";
  if (s === "severe" || s === "warning") return "warning";
  if (s === "moderate") return "poor";
  if (s === "success") return "success";
  if (s === "system") return "neutral";
  return "information";
}

export function NotificationRegister({
  alerts = [],
  totalAlerts = 0,
  selectedAlertId = null,
  onSelectAlert,
  searchQuery = "",
  onChangeSearch,
  severityFilter = "all",
  onChangeSeverityFilter,
  readFilter = "all",
  onChangeReadFilter,
  categoryFilter = "all",
  onChangeCategoryFilter,
  availableCategories = [],
  sortOrder = "newest",
  onChangeSortOrder,
  onClearFilters,
  canAcknowledge = false,
  acknowledgingId = null,
  onAcknowledgeAlert,
}) {
  const hasActiveFilters =
    searchQuery.trim() !== "" ||
    severityFilter !== "all" ||
    readFilter !== "all" ||
    categoryFilter !== "all";

  return (
    <Card
      title="Notification & Hazard Register"
      subtitle="Select any notification row to inspect engineering context, associated asset evidence, and acknowledgment audit"
      actions={
        <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)" }}>
          <span className="infrascan-tabular" style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
            Showing <strong>{alerts.length}</strong> of {totalAlerts}
          </span>
          {hasActiveFilters && (
            <Button variant="ghost" size="sm" onClick={onClearFilters}>
              Clear Filters
            </Button>
          )}
        </div>
      }
    >
      {/* Search, Filter & Sort Controls */}
      <div
        style={{
          padding: "var(--space-3) var(--space-4)",
          backgroundColor: "var(--color-bg-elevated)",
          borderBottom: "var(--border-subtle)",
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(11rem, 1fr))",
          gap: "var(--space-2)",
        }}
      >
        <input
          type="search"
          value={searchQuery}
          onChange={(e) => onChangeSearch && onChangeSearch(e.target.value)}
          placeholder="Search title, message, or asset..."
          aria-label="Search notifications by title, description, or asset"
          style={{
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
          value={severityFilter}
          onChange={(e) => onChangeSeverityFilter && onChangeSeverityFilter(e.target.value)}
          aria-label="Filter notifications by severity"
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
          <option value="all">Severity: All</option>
          <option value="Critical">CRITICAL</option>
          <option value="Warning">WARNING (Severe / Moderate)</option>
          <option value="Info">INFO / Success</option>
          <option value="System">SYSTEM</option>
        </select>

        <select
          value={readFilter}
          onChange={(e) => onChangeReadFilter && onChangeReadFilter(e.target.value)}
          aria-label="Filter by read or unread status"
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
          <option value="unread">Unread Only</option>
          <option value="read">Acknowledged / Read</option>
        </select>

        <select
          value={categoryFilter}
          onChange={(e) => onChangeCategoryFilter && onChangeCategoryFilter(e.target.value)}
          aria-label="Filter by notification category"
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
              {String(cat).replace(/_/g, " ")}
            </option>
          ))}
        </select>

        <select
          value={sortOrder}
          onChange={(e) => onChangeSortOrder && onChangeSortOrder(e.target.value)}
          aria-label="Sort notifications"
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
          <option value="newest">Sort: Newest First</option>
          <option value="oldest">Sort: Oldest First</option>
        </select>
      </div>

      {/* Compact Notification Table */}
      <div style={{ overflowX: "auto", width: "100%", maxHeight: "42rem", overflowY: "auto" }}>
        {alerts.length === 0 ? (
          <div style={{ padding: "var(--space-8) var(--space-4)", textAlign: "center" }}>
            <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
              No Notifications Available
            </div>
            <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
              {totalAlerts === 0
                ? "No structural alerts or system notifications have been dispatched by the backend."
                : "No notifications match the active search or filter criteria."}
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
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Severity</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Notification</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Asset / Session</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Timestamp</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>State</th>
                <th style={{ padding: "var(--space-2) var(--space-3)" }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((item) => {
                const isSelected = item.alert_id === selectedAlertId;
                const isCritical = String(item.severity || "").toLowerCase() === "critical";

                return (
                  <tr
                    key={item.alert_id}
                    onClick={() => onSelectAlert && onSelectAlert(item.alert_id)}
                    style={{
                      borderBottom: "var(--border-subtle)",
                      borderLeft: isCritical
                        ? "4px solid var(--color-status-critical)"
                        : !item.is_read
                        ? "4px solid var(--color-accent-interactive)"
                        : "4px solid transparent",
                      backgroundColor: isSelected
                        ? "var(--color-accent-subtle)"
                        : !item.is_read
                        ? "var(--color-bg-surface)"
                        : "var(--color-bg-elevated)",
                      opacity: item.is_read && !isSelected ? 0.84 : 1,
                      cursor: "pointer",
                    }}
                  >
                    <td style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap" }}>
                      <StatusBadge status={getSeverityBadgeVariant(item.severity)}>
                        {String(item.severity || "INFO").toUpperCase()}
                      </StatusBadge>
                    </td>

                    <td style={{ padding: "var(--space-2) var(--space-3)", maxWidth: "22rem" }}>
                      <div style={{ fontWeight: !item.is_read ? "var(--font-bold)" : "var(--font-semibold)", color: "var(--color-text-primary)" }}>
                        {item.title}
                      </div>
                      <div
                        style={{
                          marginTop: "2px",
                          color: "var(--color-text-secondary)",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                        title={item.message}
                      >
                        {item.message}
                      </div>
                    </td>

                    <td style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap" }}>
                      <div style={{ fontWeight: "var(--font-semibold)" }}>
                        {item.asset_name || item.asset_code || "Fleet / System"}
                      </div>
                      {item.inspection_id && (
                        <div className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-accent-text)" }}>
                          Session #{String(item.inspection_id).slice(0, 8)}
                        </div>
                      )}
                    </td>

                    <td style={{ padding: "var(--space-2) var(--space-3)", fontFamily: "var(--font-mono)", color: "var(--color-text-secondary)", whiteSpace: "nowrap" }}>
                      {item.created_at || "N/A"}
                    </td>

                    <td style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap" }}>
                      <StatusBadge status={item.is_read ? "neutral" : "information"} showDot={!item.is_read}>
                        {item.is_read ? "Acknowledged" : "Unread"}
                      </StatusBadge>
                    </td>

                    <td
                      style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap" }}
                      onClick={(e) => e.stopPropagation()}
                    >
                      {!item.is_read && canAcknowledge ? (
                        <Button
                          variant="secondary"
                          size="sm"
                          loading={acknowledgingId === item.alert_id}
                          disabled={acknowledgingId === item.alert_id}
                          onClick={() => onAcknowledgeAlert && onAcknowledgeAlert(item.alert_id)}
                        >
                          ✓ Acknowledge
                        </Button>
                      ) : (
                        <span style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                          {item.is_read ? "Logged" : "View"}
                        </span>
                      )}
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

export default NotificationRegister;
