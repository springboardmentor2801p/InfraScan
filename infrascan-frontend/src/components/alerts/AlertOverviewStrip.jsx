import React from "react";
import { Button, Card, CardBody, StatusBadge } from "../ui";

export function AlertOverviewStrip({
  hasData = false,
  counts = {},
  lastSyncedAt = null,
  isRefreshing = false,
  canAcknowledgeAll = false,
  isAcknowledgingAll = false,
  onRefresh,
  onAcknowledgeAll,
  selectedSeverityFilter = "all",
  onSelectSeverityFilter,
}) {
  const kpiCards = [
    {
      key: "all",
      label: "Total Notifications",
      value: hasData ? counts.total : "Unavailable",
      meta: "Active operations feed",
      accent: "var(--color-accent-primary)",
    },
    {
      key: "Critical",
      label: "Critical Alerts",
      value: hasData ? counts.critical : "Unavailable",
      meta: "Immediate structural hazards",
      accent: "var(--color-status-critical)",
      highlightColor: hasData && counts.critical > 0 ? "var(--color-status-critical-fg)" : undefined,
    },
    {
      key: "Warning",
      label: "Warning Alerts",
      value: hasData ? counts.warning : "Unavailable",
      meta: "Severe / Moderate / PCI warnings",
      accent: "var(--color-status-warning)",
    },
    {
      key: "Info",
      label: "Informational",
      value: hasData ? counts.info : "Unavailable",
      meta: "Reviews & workflow updates",
      accent: "var(--color-status-info)",
    },
    {
      key: "System",
      label: "System Alerts",
      value: hasData ? counts.system : "Unavailable",
      meta: "AI engine & backend telemetry",
      accent: "var(--color-status-neutral)",
    },
    {
      key: "unread",
      label: "Unread Notifications",
      value: hasData ? counts.unread : "Unavailable",
      meta: "Awaiting operator acknowledgment",
      accent: "var(--color-status-poor)",
    },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
      <style>{`
        .infrascan-alerts-kpi-grid {
          display: grid;
          grid-template-columns: repeat(6, minmax(0, 1fr));
          gap: var(--space-3);
        }
        @media (max-width: 1360px) {
          .infrascan-alerts-kpi-grid {
            grid-template-columns: repeat(3, minmax(0, 1fr));
          }
        }
        @media (max-width: 680px) {
          .infrascan-alerts-kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }
        }
        @media (max-width: 440px) {
          .infrascan-alerts-kpi-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      {/* Alert Center Operational Header */}
      <section
        aria-label="Alert Center Header"
        style={{
          backgroundColor: "var(--color-bg-surface)",
          border: "var(--border-default)",
          borderRadius: "var(--radius-lg)",
          padding: "var(--space-4) var(--space-5)",
          boxShadow: "var(--shadow-xs)",
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: "var(--space-4)",
          flexWrap: "wrap",
        }}
      >
        <div style={{ minWidth: 0, flex: "1 1 22rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)", flexWrap: "wrap", marginBottom: "var(--space-1)" }}>
            <StatusBadge status={hasData && counts.criticalUnread > 0 ? "critical" : hasData ? "success" : "warning"}>
              {hasData && counts.criticalUnread > 0
                ? `${counts.criticalUnread} Critical Unread`
                : hasData
                ? "Polling Active (20s)"
                : "Feed Unavailable"}
            </StatusBadge>
            {lastSyncedAt && (
              <span className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                Last synchronized: {lastSyncedAt}
              </span>
            )}
          </div>

          <h1
            style={{
              margin: 0,
              fontFamily: "var(--font-sans)",
              fontSize: "var(--text-xl)",
              fontWeight: "var(--font-bold)",
              lineHeight: "var(--leading-tight)",
              color: "var(--color-text-primary)",
            }}
          >
            Alert Center &amp; Notification Intelligence
          </h1>
          <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-sm)", color: "var(--color-text-secondary)" }}>
            Structural safety hazard monitoring, engineering sign-off alerts, and operational telemetry feed.
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)", flexWrap: "wrap", flexShrink: 0 }}>
          <Button
            variant="secondary"
            size="sm"
            loading={isRefreshing}
            onClick={onRefresh}
          >
            ↻ Sync Feed
          </Button>
          {canAcknowledgeAll && (
            <Button
              variant="primary"
              size="sm"
              loading={isAcknowledgingAll}
              disabled={isAcknowledgingAll}
              onClick={onAcknowledgeAll}
            >
              ✓ Acknowledge All Unread ({counts.unread || 0})
            </Button>
          )}
        </div>
      </section>

      {/* 6 Severity & Status Overview Cards (Clickable Quick Filters) */}
      <div className="infrascan-alerts-kpi-grid">
        {kpiCards.map((card) => {
          const isSelected = selectedSeverityFilter === card.key;
          return (
            <button
              key={card.key}
              type="button"
              onClick={() =>
                onSelectSeverityFilter &&
                onSelectSeverityFilter(isSelected && card.key !== "all" ? "all" : card.key)
              }
              style={{
                padding: 0,
                background: "transparent",
                border: "none",
                textAlign: "left",
                cursor: "pointer",
              }}
            >
              <Card
                compact
                style={{
                  borderTop: `3px solid ${card.accent}`,
                  borderColor: isSelected ? "var(--color-accent-interactive)" : undefined,
                  backgroundColor: isSelected ? "var(--color-accent-subtle)" : undefined,
                }}
              >
                <CardBody compact>
                  <div style={{ fontSize: "0.6875rem", fontWeight: "var(--font-semibold)", textTransform: "uppercase", letterSpacing: "0.03em", color: "var(--color-text-secondary)" }}>
                    {card.label}
                  </div>
                  <div
                    className="infrascan-tabular"
                    style={{
                      marginTop: "var(--space-2)",
                      fontSize: "var(--text-xl)",
                      fontWeight: "var(--font-bold)",
                      lineHeight: "var(--leading-tight)",
                      color: card.highlightColor || "var(--color-text-primary)",
                    }}
                  >
                    {card.value}
                  </div>
                  <div style={{ marginTop: "var(--space-1)", fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                    {card.meta}
                  </div>
                </CardBody>
              </Card>
            </button>
          );
        })}
      </div>
    </div>
  );
}

export default AlertOverviewStrip;
