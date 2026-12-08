import React from "react";
import { Button, Card, CardBody, StatusBadge } from "../ui";

export function MaintenanceOverviewStrip({
  hasData = false,
  metrics = {},
  isLoading = false,
  onRefresh,
  onExportFleetPdf,
}) {
  const cards = [
    {
      label: "Assets Requiring Maintenance",
      value: hasData ? metrics.requiringMaintenanceCount : "Unavailable",
      meta: "Defects logged or PCI/BCI < 85",
      accent: "var(--color-accent-primary)",
      badge: hasData ? "Active Queue" : "Unavailable",
      badgeStatus: hasData ? "information" : "neutral",
    },
    {
      label: "Critical-Priority Assets",
      value: hasData ? metrics.criticalCount : "Unavailable",
      meta: "Immediate structural intervention",
      accent: "var(--color-status-critical)",
      badge: hasData && metrics.criticalCount > 0 ? "Critical" : hasData ? "Nominal" : "Unavailable",
      badgeStatus: hasData && metrics.criticalCount > 0 ? "critical" : hasData ? "success" : "neutral",
      highlightColor: hasData && metrics.criticalCount > 0 ? "var(--color-status-critical-fg)" : undefined,
    },
    {
      label: "High-Priority Assets",
      value: hasData ? metrics.highCount : "Unavailable",
      meta: "Urgent rehabilitation tier",
      accent: "var(--color-status-poor)",
      badge: hasData ? "High Urgency" : "Unavailable",
      badgeStatus: hasData && metrics.highCount > 0 ? "poor" : "neutral",
    },
    {
      label: "Scheduled Interventions",
      value: hasData ? metrics.scheduledCount : "Unavailable",
      meta: "Work orders persisted in PostgreSQL",
      accent: "var(--color-status-info)",
      badge: hasData ? "Scheduled" : "Unavailable",
      badgeStatus: hasData ? "information" : "neutral",
    },
    {
      label: "Pending Approvals",
      value: hasData ? metrics.pendingApprovalCount : "Unavailable",
      meta: "Awaiting certified engineer sign-off",
      accent: "var(--color-status-warning)",
      badge: hasData ? "In Review" : "Unavailable",
      badgeStatus: hasData && metrics.pendingApprovalCount > 0 ? "warning" : "neutral",
    },
    {
      label: "Est. Rehabilitation Budget",
      value:
        hasData && typeof metrics.totalBudget === "number"
          ? `₹ ${metrics.totalBudget.toLocaleString("en-IN")}`
          : "Unavailable",
      meta: "Aggregate M&R estimate (INR)",
      accent: "var(--color-status-success)",
      badge: hasData ? "INR (₹)" : "Unavailable",
      badgeStatus: hasData ? "neutral" : "warning",
      highlightColor: hasData ? "var(--color-accent-text)" : undefined,
    },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
      <style>{`
        .infrascan-maint-kpi-grid {
          display: grid;
          grid-template-columns: repeat(6, minmax(0, 1fr));
          gap: var(--space-3);
        }
        @media (max-width: 1360px) {
          .infrascan-maint-kpi-grid {
            grid-template-columns: repeat(3, minmax(0, 1fr));
          }
        }
        @media (max-width: 680px) {
          .infrascan-maint-kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }
        }
        @media (max-width: 440px) {
          .infrascan-maint-kpi-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      {/* Workstation Action Header */}
      <section
        aria-label="Maintenance Prioritization Header"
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
          <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)", marginBottom: "var(--space-1)" }}>
            <StatusBadge status={hasData ? "success" : "warning"}>
              {hasData ? "ASTM D6433 Prioritization Active" : "Telemetry Offline"}
            </StatusBadge>
            <span className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
              IRC:SP:84 / Eurocode 2
            </span>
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
            Maintenance Intelligence &amp; Prioritization Workstation
          </h1>
          <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-sm)", color: "var(--color-text-secondary)" }}>
            Fleet rehabilitation ranking, expenditure triage, and auditable engineering work-order sign-off.
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)", flexWrap: "wrap", flexShrink: 0 }}>
          <Button
            variant="secondary"
            size="sm"
            loading={isLoading}
            onClick={onRefresh}
          >
            ↻ Refresh Matrix
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={onExportFleetPdf}
          >
            Export Priority &amp; Budget PDF
          </Button>
        </div>
      </section>

      {/* 6 Non-Overlapping Maintenance Overview Indicators */}
      <div className="infrascan-maint-kpi-grid">
        {cards.map((c) => (
          <Card key={c.label} compact style={{ borderTop: `3px solid ${c.accent}` }}>
            <CardBody compact>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "4px" }}>
                <span style={{ fontSize: "0.6875rem", fontWeight: "var(--font-semibold)", textTransform: "uppercase", letterSpacing: "0.03em", color: "var(--color-text-secondary)" }}>
                  {c.label}
                </span>
              </div>
              <div
                className="infrascan-tabular"
                style={{
                  marginTop: "var(--space-2)",
                  fontSize: "var(--text-xl)",
                  fontWeight: "var(--font-bold)",
                  lineHeight: "var(--leading-tight)",
                  color: c.highlightColor || "var(--color-text-primary)",
                }}
              >
                {c.value}
              </div>
              <div style={{ marginTop: "var(--space-1)", display: "flex", alignItems: "center", justifyContent: "space-between", gap: "4px" }}>
                <span style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>{c.meta}</span>
              </div>
            </CardBody>
          </Card>
        ))}
      </div>
    </div>
  );
}

export default MaintenanceOverviewStrip;
