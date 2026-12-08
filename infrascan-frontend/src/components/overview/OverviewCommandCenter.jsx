import React, { useMemo, useState } from "react";
import { Button, Card, CardBody, StatusBadge } from "../ui";

const ASTM_BUCKETS = [
  {
    key: "good",
    label: "Good / Sound",
    rangeLabel: "PCI 85–100",
    color: "var(--color-status-success)",
    badgeStatus: "success",
  },
  {
    key: "satisfactory",
    label: "Satisfactory",
    rangeLabel: "PCI 70–84",
    color: "var(--color-status-info)",
    badgeStatus: "information",
  },
  {
    key: "fair",
    label: "Fair",
    rangeLabel: "PCI 55–69",
    color: "var(--color-status-warning)",
    badgeStatus: "warning",
  },
  {
    key: "poor",
    label: "Poor",
    rangeLabel: "PCI 40–54",
    color: "var(--color-status-poor)",
    badgeStatus: "poor",
  },
  {
    key: "critical",
    label: "Critical Hazard",
    rangeLabel: "PCI < 40",
    color: "var(--color-status-critical)",
    badgeStatus: "critical",
  },
];

function classifyAssetCondition(item) {
  const rating = String(item?.rating || "").toLowerCase();
  const score = typeof item?.condition_score === "number" ? item.condition_score : null;

  if (rating.includes("critical") || rating.includes("very poor") || (score !== null && score < 40)) {
    return "critical";
  }
  if (rating === "poor" || (score !== null && score >= 40 && score < 55)) {
    return "poor";
  }
  if (rating === "fair" || (score !== null && score >= 55 && score < 70)) {
    return "fair";
  }
  if (rating === "satisfactory" || (score !== null && score >= 70 && score < 85)) {
    return "satisfactory";
  }
  return "good";
}

function getConditionBadgeStatus(score, rating) {
  const bucket = classifyAssetCondition({ condition_score: score, rating });
  const match = ASTM_BUCKETS.find((b) => b.key === bucket);
  return match ? match.badgeStatus : "neutral";
}

function getRoleOperationalFocus(role) {
  const normalized = String(role || "").replace(/_/g, " ");
  if (normalized === "Infrastructure Inspector" || normalized === "Field Inspector") {
    return {
      designation: "Field Inspector Focus",
      summary: "Prioritizing recent field capture submissions, image quality checks, and pending engineering reviews.",
    };
  }
  if (normalized === "Civil Engineer") {
    return {
      designation: "Lead Civil Engineer Focus",
      summary: "Prioritizing structural condition assessments, calibrated crack metrology, and ASTM D6433 sign-offs.",
    };
  }
  if (normalized === "Infrastructure Manager") {
    return {
      designation: "Infrastructure Manager Focus",
      summary: "Prioritizing fleet intervention rankings, rehabilitation budget allocation, and work-order dispatch.",
    };
  }
  if (normalized === "Administrator") {
    return {
      designation: "System Administrator Focus",
      summary: "Monitoring fleet-wide telemetry, multi-tier ONNX inference health, and PostGIS spatial registry status.",
    };
  }
  return {
    designation: "Operations Command View",
    summary: "Consolidated fleet condition telemetry, AI inspection readiness, and ASTM D6433 maintenance priorities.",
  };
}

export function OverviewCommandCenter({
  currentUser = null,
  systemStats = {},
  maintenanceData = null,
  isLoadingAnalytics = false,
  aiModelsStatus = null,
  notificationsData = { total_alerts: 0, unread_count: 0, critical_unread_count: 0, alerts: [] },
  assets = [],
  recentInspections = [],
  isLoadingInspections = false,
  lastRefreshedAt = null,
  onRefreshAll,
  onNewInspection,
  onExportFleetPdf,
  onOpenAlerts,
  onNavigateTab,
  onInspectAsset,
  onOpenAssetHistory,
}) {
  const [aiDetailsExpanded, setAiDetailsExpanded] = useState(false);

  const fleetSummary = maintenanceData?.fleet_summary || null;
  const prioritizedAssets = Array.isArray(maintenanceData?.prioritized_assets)
    ? maintenanceData.prioritized_assets
    : [];

  const latestInspectionByAsset = useMemo(() => {
    const map = {};
    for (const rec of recentInspections) {
      if (rec.asset_id && !map[rec.asset_id]) {
        map[rec.asset_id] = rec;
      }
    }
    return map;
  }, [recentInspections]);

  const distributionStats = useMemo(() => {
    const counts = { good: 0, satisfactory: 0, fair: 0, poor: 0, critical: 0 };
    for (const item of prioritizedAssets) {
      const bucket = classifyAssetCondition(item);
      counts[bucket] += 1;
    }
    const total = prioritizedAssets.length;
    return {
      total,
      buckets: ASTM_BUCKETS.map((b) => ({
        ...b,
        count: counts[b.key],
        percentage: total > 0 ? Math.round((counts[b.key] / total) * 1000) / 10 : 0,
      })),
    };
  }, [prioritizedAssets]);

  const geospatialSummary = useMemo(() => {
    const conditionLookup = {};
    for (const item of prioritizedAssets) {
      conditionLookup[item.asset_id] = item;
    }

    const validAssets = [];
    const missingCoordsAssets = [];

    for (const asset of assets) {
      const lat = Number(asset.latitude);
      const lng = Number(asset.longitude);
      const hasValidCoords =
        asset.latitude !== null &&
        asset.latitude !== undefined &&
        asset.longitude !== null &&
        asset.longitude !== undefined &&
        !Number.isNaN(lat) &&
        !Number.isNaN(lng) &&
        Math.abs(lat) <= 90 &&
        Math.abs(lng) <= 180 &&
        !(lat === 0 && lng === 0);

      const enriched = {
        ...asset,
        condition: conditionLookup[asset.asset_id] || null,
      };

      if (hasValidCoords) {
        validAssets.push(enriched);
      } else {
        missingCoordsAssets.push(enriched);
      }
    }

    return { validAssets, missingCoordsAssets };
  }, [assets, prioritizedAssets]);

  const aiSummary = useMemo(() => {
    const models = Array.isArray(aiModelsStatus?.models) ? aiModelsStatus.models : [];
    const configuredCount = models.length;
    const activeCount = models.filter(
      (m) => String(m.status || "").toLowerCase() === "active"
    ).length;
    const availableCount = models.filter((m) =>
      ["active", "available", "ready", "configured"].includes(String(m.status || "").toLowerCase())
    ).length;

    let pipelineState = "Unknown";
    let pipelineBadge = "neutral";
    if (!aiModelsStatus) {
      pipelineState = systemStats.db === "connected" || systemStats.db === "Connected" ? "Telemetry Unavailable" : "Offline";
      pipelineBadge = "warning";
    } else if (configuredCount > 0 && activeCount === configuredCount) {
      pipelineState = "Operational";
      pipelineBadge = "success";
    } else if (activeCount > 0) {
      pipelineState = "Partial / Degraded";
      pipelineBadge = "warning";
    } else {
      pipelineState = "Inactive / Failed";
      pipelineBadge = "critical";
    }

    return {
      models,
      configuredCount,
      activeCount,
      availableCount,
      pipelineState,
      pipelineBadge,
      providers: Array.isArray(aiModelsStatus?.execution_providers)
        ? aiModelsStatus.execution_providers.join(", ")
        : systemStats.computeDevice || "Unknown",
      version: aiModelsStatus?.pipeline_version || "Unavailable",
    };
  }, [aiModelsStatus, systemStats]);

  const roleFocus = getRoleOperationalFocus(currentUser?.role);

  const pendingReviewsCount = recentInspections.filter(
    (r) => String(r.status || "").toLowerCase() !== "approved_&_verified"
  ).length;

  const severeUnreadCount = (notificationsData.alerts || []).filter(
    (a) => !a.is_read && String(a.severity || "").toLowerCase() === "severe"
  ).length;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-5)" }}>
      <style>{`
        .infrascan-overview-kpi-grid {
          display: grid;
          grid-template-columns: repeat(4, minmax(0, 1fr));
          gap: var(--space-4);
        }
        .infrascan-overview-split-grid {
          display: grid;
          grid-template-columns: 1.35fr 1fr;
          gap: var(--space-4);
        }
        .infrascan-overview-bottom-grid {
          display: grid;
          grid-template-columns: 1.15fr 1fr;
          gap: var(--space-4);
        }
        @media (max-width: 1120px) {
          .infrascan-overview-kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }
          .infrascan-overview-split-grid,
          .infrascan-overview-bottom-grid {
            grid-template-columns: 1fr;
          }
        }
        @media (max-width: 560px) {
          .infrascan-overview-kpi-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      {/* SECTION A — OPERATIONAL PAGE HEADER */}
      <section
        aria-label="Operational Command Header"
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
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "var(--space-2)",
              flexWrap: "wrap",
              marginBottom: "var(--space-1)",
            }}
          >
            <StatusBadge status={aiSummary.pipelineBadge} tabular>
              {aiSummary.activeCount > 0
                ? `${aiSummary.activeCount}/${aiSummary.configuredCount} AI Engines Active`
                : "Telemetry Synced"}
            </StatusBadge>
            <span
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "0.6875rem",
                color: "var(--color-text-secondary)",
              }}
            >
              ASTM D6433 / IRC:SP:84
            </span>
            {lastRefreshedAt && (
              <span
                className="infrascan-tabular"
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "0.6875rem",
                  color: "var(--color-text-secondary)",
                }}
              >
                • Last refreshed: {lastRefreshedAt}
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
              letterSpacing: "-0.01em",
            }}
          >
            Infrastructure Operations &amp; Health Command
          </h1>

          <p
            style={{
              margin: "var(--space-1) 0 0 0",
              fontFamily: "var(--font-sans)",
              fontSize: "var(--text-sm)",
              lineHeight: "var(--leading-normal)",
              color: "var(--color-text-secondary)",
            }}
          >
            A consolidated view of infrastructure condition, inspection intelligence and maintenance priorities.
          </p>
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-2)",
            flexWrap: "wrap",
            flexShrink: 0,
          }}
        >
          <Button
            variant="secondary"
            size="sm"
            loading={isLoadingAnalytics || isLoadingInspections}
            onClick={onRefreshAll}
            aria-label="Refresh fleet and inspection telemetry"
          >
            ↻ Refresh Telemetry
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={onExportFleetPdf}
          >
            Export Fleet Audit PDF
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={onNewInspection}
          >
            + New Inspection Capture
          </Button>
        </div>
      </section>

      {/* OPERATIONAL QUEUE & ROLE CONTEXT BAR */}
      <section
        aria-label="Operational Triage and Alert Summary"
        style={{
          backgroundColor: "var(--color-bg-surface)",
          border: "var(--border-default)",
          borderLeft: "4px solid var(--color-accent-primary)",
          borderRadius: "var(--radius-md)",
          padding: "var(--space-3) var(--space-4)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-4)",
          flexWrap: "wrap",
        }}
      >
        <div style={{ minWidth: 0, flex: "1 1 24rem" }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "var(--space-2)",
              flexWrap: "wrap",
            }}
          >
            <span
              style={{
                fontFamily: "var(--font-sans)",
                fontSize: "0.6875rem",
                fontWeight: "var(--font-bold)",
                textTransform: "uppercase",
                letterSpacing: "0.05em",
                color: "var(--color-accent-text)",
              }}
            >
              {roleFocus.designation}
            </span>
            {currentUser?.full_name && (
              <span style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                — {currentUser.full_name}
              </span>
            )}
          </div>
          <p
            style={{
              margin: "2px 0 0 0",
              fontSize: "var(--text-xs)",
              color: "var(--color-text-secondary)",
            }}
          >
            {roleFocus.summary}
          </p>
        </div>

        <div
          className="infrascan-tabular"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-2)",
            flexWrap: "wrap",
          }}
        >
          <Button
            variant="secondary"
            size="sm"
            onClick={onOpenAlerts}
            style={{
              borderColor:
                (notificationsData.critical_unread_count || 0) > 0
                  ? "var(--color-status-critical-border)"
                  : undefined,
            }}
          >
            Critical Unread Alerts: <strong>{notificationsData.critical_unread_count || 0}</strong>
          </Button>
          <Button variant="secondary" size="sm" onClick={onOpenAlerts}>
            Severe Unread: <strong>{severeUnreadCount}</strong>
          </Button>
          <Button variant="secondary" size="sm" onClick={() => onNavigateTab("inspection")}>
            Pending Reviews: <strong>{pendingReviewsCount}</strong>
          </Button>
          <Button variant="secondary" size="sm" onClick={() => onNavigateTab("maintenance")}>
            Maintenance Queue: <strong>{prioritizedAssets.filter((a) => (a.defects_count || 0) > 0 || (a.condition_score ?? 100) < 70).length}</strong>
          </Button>
        </div>
      </section>

      {/* SECTION B — FLEET CONDITION SUMMARY (4 KPI CARDS) */}
      <section aria-label="Fleet Condition Summary">
        <div className="infrascan-overview-kpi-grid">
          <Card compact style={{ borderTop: "3px solid var(--color-accent-primary)" }}>
            <CardBody compact>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "var(--space-2)" }}>
                <span style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)" }}>
                  Monitored Assets
                </span>
                <StatusBadge status="information" showDot={false}>PostGIS</StatusBadge>
              </div>
              <div
                className="infrascan-tabular"
                style={{
                  marginTop: "var(--space-2)",
                  fontSize: "var(--text-2xl)",
                  fontWeight: "var(--font-bold)",
                  lineHeight: "var(--leading-tight)",
                  color: "var(--color-text-primary)",
                }}
              >
                {fleetSummary
                  ? fleetSummary.total_assets
                  : assets.length > 0
                  ? assets.length
                  : typeof systemStats.assets === "number"
                  ? systemStats.assets
                  : "Unavailable"}
              </div>
              <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                Registered bridges, highways, tunnels &amp; structures
              </p>
            </CardBody>
          </Card>

          <Card compact style={{ borderTop: "3px solid var(--color-status-critical)" }}>
            <CardBody compact>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "var(--space-2)" }}>
                <span style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)" }}>
                  Critical Findings
                </span>
                <StatusBadge
                  status={
                    !fleetSummary
                      ? "neutral"
                      : (fleetSummary.critical_hazard_count || 0) > 0
                      ? "critical"
                      : "success"
                  }
                  showDot={false}
                >
                  {!fleetSummary
                    ? "Unavailable"
                    : (fleetSummary.critical_hazard_count || 0) > 0
                    ? "Action Req."
                    : "Nominal"}
                </StatusBadge>
              </div>
              <div
                className="infrascan-tabular"
                style={{
                  marginTop: "var(--space-2)",
                  fontSize: "var(--text-2xl)",
                  fontWeight: "var(--font-bold)",
                  lineHeight: "var(--leading-tight)",
                  color:
                    fleetSummary && (fleetSummary.critical_hazard_count || 0) > 0
                      ? "var(--color-status-critical-fg)"
                      : "var(--color-text-primary)",
                }}
              >
                {fleetSummary ? fleetSummary.critical_hazard_count ?? 0 : "Unavailable"}
              </div>
              <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                Assets rated Critical / PCI &lt; 40 by assessment engine
              </p>
            </CardBody>
          </Card>

          <Card compact style={{ borderTop: "3px solid var(--color-status-warning)" }}>
            <CardBody compact>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "var(--space-2)" }}>
                <span style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)" }}>
                  Distress Hotspots
                </span>
                <StatusBadge status={fleetSummary ? "warning" : "neutral"} showDot={false}>
                  CV Localized
                </StatusBadge>
              </div>
              <div
                className="infrascan-tabular"
                style={{
                  marginTop: "var(--space-2)",
                  fontSize: "var(--text-2xl)",
                  fontWeight: "var(--font-bold)",
                  lineHeight: "var(--leading-tight)",
                  color: "var(--color-text-primary)",
                }}
              >
                {fleetSummary ? fleetSummary.total_fleet_defects ?? 0 : "Unavailable"}
              </div>
              <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                Verified cracks, spalling &amp; surface distresses logged
              </p>
            </CardBody>
          </Card>

          <Card compact style={{ borderTop: "3px solid var(--color-status-success)" }}>
            <CardBody compact>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "var(--space-2)" }}>
                <span style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--color-text-secondary)" }}>
                  Est. Fleet M&amp;R Budget
                </span>
                <StatusBadge status={fleetSummary ? "neutral" : "warning"} showDot={false}>
                  INR (₹)
                </StatusBadge>
              </div>
              <div
                className="infrascan-tabular"
                style={{
                  marginTop: "var(--space-2)",
                  fontSize: "var(--text-2xl)",
                  fontWeight: "var(--font-bold)",
                  lineHeight: "var(--leading-tight)",
                  color: "var(--color-accent-text)",
                }}
              >
                {fleetSummary && typeof fleetSummary.total_estimated_budget === "number"
                  ? `₹ ${fleetSummary.total_estimated_budget.toLocaleString("en-IN")}`
                  : "Unavailable"}
              </div>
              <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                Projected rehabilitation cost across prioritized fleet
              </p>
            </CardBody>
          </Card>
        </div>
      </section>

      {/* SECTION C (FLEET DISTRIBUTION) + SECTION G (AI SYSTEM HEALTH) */}
      <div className="infrascan-overview-split-grid">
        <Card
          title="Fleet Structural Health Distribution"
          subtitle="Registered asset classification across ASTM D6433 condition tiers"
          actions={
            <span className="infrascan-tabular" style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", color: "var(--color-text-secondary)" }}>
              {distributionStats.total} Rated Asset{distributionStats.total === 1 ? "" : "s"}
            </span>
          }
        >
          <CardBody>
            {isLoadingAnalytics && distributionStats.total === 0 ? (
              <div style={{ padding: "var(--space-6) 0", textAlign: "center", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                Loading ASTM D6433 fleet condition distribution...
              </div>
            ) : distributionStats.total === 0 ? (
              <div
                style={{
                  padding: "var(--space-6) var(--space-4)",
                  textAlign: "center",
                  backgroundColor: "var(--color-bg-elevated)",
                  border: "var(--border-subtle)",
                  borderRadius: "var(--radius-md)",
                }}
              >
                <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
                  No Condition Assessment Data Available
                </div>
                <p style={{ margin: "var(--space-1) 0 var(--space-3) 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                  Submit an inspection capture or verify backend telemetry to populate fleet condition ratings.
                </p>
                <Button variant="primary" size="sm" onClick={onNewInspection}>
                  + Submit Inspection Capture
                </Button>
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-4)" }}>
                <div
                  role="img"
                  aria-label="Horizontal stacked bar chart showing fleet structural health distribution"
                  style={{
                    display: "flex",
                    width: "100%",
                    height: "1.125rem",
                    backgroundColor: "var(--color-bg-elevated)",
                    borderRadius: "var(--radius-sm)",
                    overflow: "hidden",
                    border: "var(--border-subtle)",
                  }}
                >
                  {distributionStats.buckets
                    .filter((b) => b.count > 0)
                    .map((b) => (
                      <div
                        key={b.key}
                        title={`${b.label} (${b.rangeLabel}): ${b.count} asset(s) — ${b.percentage}%`}
                        style={{
                          width: `${b.percentage}%`,
                          backgroundColor: b.color,
                          minWidth: "6px",
                          transition: "width var(--transition-base)",
                        }}
                      />
                    ))}
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-2)" }}>
                  {distributionStats.buckets.map((b) => (
                    <div
                      key={b.key}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: "var(--space-3)",
                        padding: "var(--space-1) var(--space-2)",
                        borderRadius: "var(--radius-sm)",
                        backgroundColor: b.count > 0 ? "var(--color-bg-elevated)" : "transparent",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)", minWidth: 0 }}>
                        <span
                          aria-hidden="true"
                          style={{
                            width: "0.625rem",
                            height: "0.625rem",
                            borderRadius: "2px",
                            backgroundColor: b.color,
                            flexShrink: 0,
                          }}
                        />
                        <span style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
                          {b.label}
                        </span>
                        <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                          ({b.rangeLabel})
                        </span>
                      </div>

                      <div
                        className="infrascan-tabular"
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "var(--space-3)",
                          fontSize: "var(--text-xs)",
                          flexShrink: 0,
                        }}
                      >
                        <strong style={{ color: "var(--color-text-primary)" }}>{b.count}</strong>
                        <span style={{ width: "3.25rem", textAlign: "right", color: "var(--color-text-secondary)", fontFamily: "var(--font-mono)" }}>
                          {b.percentage.toFixed(1)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardBody>
        </Card>

        <Card
          title="AI Inspection Infrastructure"
          subtitle="Multi-tier computer vision & calibrated metrology runtime"
          actions={
            <StatusBadge status={aiSummary.pipelineBadge}>
              {aiSummary.pipelineState}
            </StatusBadge>
          }
        >
          <CardBody style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
            <div
              className="infrascan-tabular"
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
                gap: "var(--space-2)",
              }}
            >
              <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
                <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)", textTransform: "uppercase", fontWeight: "var(--font-semibold)" }}>
                  Active / Available Engines
                </div>
                <div style={{ marginTop: "2px", fontSize: "var(--text-base)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
                  {aiSummary.configuredCount > 0
                    ? `${aiSummary.activeCount} Active / ${aiSummary.availableCount} Available`
                    : "Telemetry Unavailable"}
                </div>
              </div>

              <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
                <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)", textTransform: "uppercase", fontWeight: "var(--font-semibold)" }}>
                  Pipeline Version
                </div>
                <div style={{ marginTop: "2px", fontSize: "var(--text-sm)", fontFamily: "var(--font-mono)", fontWeight: "var(--font-semibold)", color: "var(--color-accent-text)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {aiSummary.version}
                </div>
              </div>

              <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
                <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)", textTransform: "uppercase", fontWeight: "var(--font-semibold)" }}>
                  Execution Provider
                </div>
                <div style={{ marginTop: "2px", fontSize: "var(--text-xs)", fontFamily: "var(--font-mono)", fontWeight: "var(--font-medium)", color: "var(--color-text-primary)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {aiSummary.providers}
                </div>
              </div>

              <div style={{ padding: "var(--space-2) var(--space-3)", backgroundColor: "var(--color-bg-elevated)", border: "var(--border-subtle)", borderRadius: "var(--radius-md)" }}>
                <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)", textTransform: "uppercase", fontWeight: "var(--font-semibold)" }}>
                  Stored Captures
                </div>
                <div style={{ marginTop: "2px", fontSize: "var(--text-base)", fontWeight: "var(--font-bold)", color: "var(--color-text-primary)" }}>
                  {typeof systemStats.images === "number" ? systemStats.images : "Unknown"}
                </div>
              </div>
            </div>

            <div style={{ borderTop: "var(--border-subtle)", paddingTop: "var(--space-2)" }}>
              <button
                type="button"
                aria-expanded={aiDetailsExpanded}
                aria-controls="infrascan-ai-technical-stack"
                onClick={() => setAiDetailsExpanded((prev) => !prev)}
                style={{
                  width: "100%",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  padding: "var(--space-2) var(--space-3)",
                  backgroundColor: "var(--color-bg-elevated)",
                  border: "var(--border-subtle)",
                  borderRadius: "var(--radius-md)",
                  fontFamily: "var(--font-sans)",
                  fontSize: "var(--text-xs)",
                  fontWeight: "var(--font-semibold)",
                  color: "var(--color-text-primary)",
                  cursor: "pointer",
                }}
              >
                <span>Technical Stack Details ({aiSummary.configuredCount || 6} Pipeline Tiers)</span>
                <span aria-hidden="true" style={{ fontFamily: "var(--font-mono)" }}>
                  {aiDetailsExpanded ? "▲ Hide" : "▼ Inspect"}
                </span>
              </button>

              {aiDetailsExpanded && (
                <div
                  id="infrascan-ai-technical-stack"
                  style={{
                    marginTop: "var(--space-2)",
                    display: "flex",
                    flexDirection: "column",
                    gap: "var(--space-2)",
                  }}
                >
                  {aiSummary.models.length > 0 ? (
                    aiSummary.models.map((m, idx) => {
                      const rawStatus = String(m.status || "Unknown");
                      const lower = rawStatus.toLowerCase();
                      const statusType =
                        lower === "active"
                          ? "success"
                          : lower === "available" || lower === "configured"
                          ? "information"
                          : lower === "failed"
                          ? "critical"
                          : "neutral";

                      return (
                        <div
                          key={idx}
                          style={{
                            padding: "var(--space-2) var(--space-3)",
                            backgroundColor: "var(--color-bg-surface)",
                            border: "var(--border-subtle)",
                            borderRadius: "var(--radius-sm)",
                            display: "flex",
                            alignItems: "flex-start",
                            justifyContent: "space-between",
                            gap: "var(--space-2)",
                          }}
                        >
                          <div style={{ minWidth: 0 }}>
                            <div style={{ fontSize: "0.6875rem", fontFamily: "var(--font-mono)", fontWeight: "var(--font-bold)", color: "var(--color-accent-text)" }}>
                              {m.tier}
                            </div>
                            <div style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
                              {m.name}
                            </div>
                            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                              {m.role}
                            </div>
                          </div>
                          <StatusBadge status={statusType}>{rawStatus}</StatusBadge>
                        </div>
                      );
                    })
                  ) : (
                    <div style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)", padding: "var(--space-2)" }}>
                      Live model registry details are currently unavailable from <code>/api/ai/models-status</code>.
                    </div>
                  )}
                </div>
              )}
            </div>
          </CardBody>
        </Card>
      </div>

      {/* SECTION D — PRIORITY ENGINEERING INTERVENTIONS */}
      <Card
        title="High-Priority Structural Interventions"
        subtitle="Ranked by the ASTM D6433 maintenance prioritization engine"
        actions={
          <Button
            variant="secondary"
            size="sm"
            onClick={() => onNavigateTab("maintenance")}
          >
            Full Maintenance Matrix &rarr;
          </Button>
        }
      >
        <div style={{ overflowX: "auto", width: "100%" }}>
          {isLoadingAnalytics ? (
            <div style={{ padding: "var(--space-8)", textAlign: "center", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
              Computing ASTM D6433 structural intervention rankings...
            </div>
          ) : prioritizedAssets.length === 0 ? (
            <div style={{ padding: "var(--space-8) var(--space-4)", textAlign: "center" }}>
              <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
                No Structural Intervention Records Available
              </div>
              <p style={{ margin: "var(--space-1) 0 0 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                All registered assets are awaiting baseline inspection or telemetry sync.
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
                  <th style={{ padding: "var(--space-2) var(--space-3)" }}>Priority</th>
                  <th style={{ padding: "var(--space-2) var(--space-3)" }}>Asset ID</th>
                  <th style={{ padding: "var(--space-2) var(--space-3)" }}>Asset Name</th>
                  <th style={{ padding: "var(--space-2) var(--space-3)" }}>Type</th>
                  <th style={{ padding: "var(--space-2) var(--space-3)" }}>Condition Index</th>
                  <th style={{ padding: "var(--space-2) var(--space-3)" }}>Critical Finding</th>
                  <th style={{ padding: "var(--space-2) var(--space-3)" }}>Recommended Action</th>
                  <th style={{ padding: "var(--space-2) var(--space-3)" }}>Assessment Date</th>
                  <th style={{ padding: "var(--space-2) var(--space-3)" }}>Review Status</th>
                </tr>
              </thead>
              <tbody>
                {prioritizedAssets.slice(0, 6).map((item, idx) => {
                  const latestAudit = latestInspectionByAsset[item.asset_id] || null;
                  const condStatus = getConditionBadgeStatus(item.condition_score, item.rating);
                  const priorityBadgeStatus =
                    String(item.priority_label || "").toLowerCase().includes("critical") ||
                    String(item.priority_label || "").toLowerCase().includes("immediate")
                      ? "critical"
                      : String(item.priority_label || "").toLowerCase().includes("high")
                      ? "poor"
                      : String(item.priority_label || "").toLowerCase().includes("moderate")
                      ? "warning"
                      : "neutral";

                  return (
                    <tr
                      key={item.asset_id}
                      style={{
                        borderBottom: "var(--border-subtle)",
                        backgroundColor: "var(--color-bg-surface)",
                      }}
                    >
                      <td style={{ padding: "var(--space-3)", whiteSpace: "nowrap" }}>
                        <StatusBadge status={priorityBadgeStatus} tabular>
                          #{idx + 1} {item.priority_label || "Ranked"}
                        </StatusBadge>
                      </td>
                      <td style={{ padding: "var(--space-3)", fontFamily: "var(--font-mono)", fontWeight: "var(--font-semibold)", whiteSpace: "nowrap" }}>
                        {item.asset_code || item.asset_id?.slice(0, 8)}
                      </td>
                      <td style={{ padding: "var(--space-3)" }}>
                        <button
                          type="button"
                          onClick={() => onInspectAsset(item.asset_id)}
                          style={{
                            padding: 0,
                            background: "transparent",
                            border: "none",
                            color: "var(--color-accent-text)",
                            fontWeight: "var(--font-semibold)",
                            fontSize: "var(--text-xs)",
                            textAlign: "left",
                            cursor: "pointer",
                            textDecoration: "underline",
                          }}
                        >
                          {item.asset_name}
                        </button>
                      </td>
                      <td style={{ padding: "var(--space-3)", whiteSpace: "nowrap", color: "var(--color-text-secondary)" }}>
                        {item.asset_type}
                      </td>
                      <td style={{ padding: "var(--space-3)", whiteSpace: "nowrap", fontWeight: "var(--font-bold)" }}>
                        {typeof item.condition_score === "number" ? `${item.condition_score} / 100` : "N/A"}
                      </td>
                      <td style={{ padding: "var(--space-3)", whiteSpace: "nowrap" }}>
                        <StatusBadge status={condStatus}>
                          {item.rating || "Unrated"} ({item.defects_count ?? 0} defect{item.defects_count === 1 ? "" : "s"})
                        </StatusBadge>
                      </td>
                      <td style={{ padding: "var(--space-3)", maxWidth: "18rem", color: "var(--color-text-primary)" }}>
                        {item.recommended_action || "Routine Monitoring"}
                      </td>
                      <td style={{ padding: "var(--space-3)", whiteSpace: "nowrap", fontFamily: "var(--font-mono)", color: "var(--color-text-secondary)" }}>
                        {latestAudit?.scheduled_date || "Not recorded"}
                      </td>
                      <td style={{ padding: "var(--space-3)", whiteSpace: "nowrap" }}>
                        <StatusBadge
                          status={
                            latestAudit?.status === "Approved_&_Verified"
                              ? "success"
                              : latestAudit?.status === "Maintenance_Scheduled"
                              ? "information"
                              : "warning"
                          }
                          showDot={false}
                        >
                          {latestAudit?.status ? latestAudit.status.replace(/_/g, " ") : "Awaiting Review"}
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

      {/* SECTION E (RECENT INSPECTION ACTIVITY) + SECTION F (GEOSPATIAL FLEET) */}
      <div className="infrascan-overview-bottom-grid">
        <Card
          title="Recent Inspection Activity"
          subtitle="Latest recorded structural assessment sessions across registered assets"
          actions={
            <Button
              variant="secondary"
              size="sm"
              onClick={() => onNavigateTab("inspection")}
            >
              View All Inspections &rarr;
            </Button>
          }
        >
          <CardBody style={{ padding: 0 }}>
            {isLoadingInspections ? (
              <div style={{ padding: "var(--space-6)", textAlign: "center", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                Loading inspection session history...
              </div>
            ) : recentInspections.length === 0 ? (
              <div style={{ padding: "var(--space-6) var(--space-4)", textAlign: "center" }}>
                <div style={{ fontSize: "var(--text-sm)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>
                  No Inspection Sessions Recorded Yet
                </div>
                <p style={{ margin: "var(--space-1) 0 var(--space-3) 0", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                  Upload a field image or video survey under Inspections &amp; CV to log an assessment.
                </p>
                <Button variant="primary" size="sm" onClick={onNewInspection}>
                  + New Inspection Capture
                </Button>
              </div>
            ) : (
              <div style={{ overflowX: "auto" }}>
                <table
                  className="infrascan-tabular"
                  style={{
                    width: "100%",
                    borderCollapse: "collapse",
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
                        fontSize: "0.6875rem",
                        textTransform: "uppercase",
                      }}
                    >
                      <th style={{ padding: "var(--space-2) var(--space-3)" }}>Inspection</th>
                      <th style={{ padding: "var(--space-2) var(--space-3)" }}>Asset</th>
                      <th style={{ padding: "var(--space-2) var(--space-3)" }}>Date</th>
                      <th style={{ padding: "var(--space-2) var(--space-3)" }}>Defects</th>
                      <th style={{ padding: "var(--space-2) var(--space-3)" }}>Index</th>
                      <th style={{ padding: "var(--space-2) var(--space-3)" }}>Status</th>
                      <th style={{ padding: "var(--space-2) var(--space-3)" }}>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {recentInspections.slice(0, 6).map((insp) => (
                      <tr key={insp.inspection_id} style={{ borderBottom: "var(--border-subtle)" }}>
                        <td style={{ padding: "var(--space-2) var(--space-3)", fontFamily: "var(--font-mono)", fontWeight: "var(--font-semibold)" }}>
                          {String(insp.inspection_id).slice(0, 8)}
                        </td>
                        <td style={{ padding: "var(--space-2) var(--space-3)", fontWeight: "var(--font-medium)" }}>
                          {insp.asset_name}
                          {insp.inspector_name && (
                            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                              By {insp.inspector_name}
                            </div>
                          )}
                        </td>
                        <td style={{ padding: "var(--space-2) var(--space-3)", fontFamily: "var(--font-mono)", color: "var(--color-text-secondary)", whiteSpace: "nowrap" }}>
                          {insp.scheduled_date || "N/A"}
                        </td>
                        <td style={{ padding: "var(--space-2) var(--space-3)", fontWeight: "var(--font-semibold)" }}>
                          {insp.total_defects ?? 0}
                        </td>
                        <td style={{ padding: "var(--space-2) var(--space-3)", fontWeight: "var(--font-bold)", whiteSpace: "nowrap" }}>
                          {typeof insp.condition_score === "number" ? `${insp.condition_score}/100` : "N/A"}
                        </td>
                        <td style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap" }}>
                          <StatusBadge
                            status={
                              insp.status === "Approved_&_Verified"
                                ? "success"
                                : insp.status === "Maintenance_Scheduled"
                                ? "information"
                                : "warning"
                            }
                            showDot={false}
                          >
                            {insp.status ? insp.status.replace(/_/g, " ") : "Recorded"}
                          </StatusBadge>
                        </td>
                        <td style={{ padding: "var(--space-2) var(--space-3)", whiteSpace: "nowrap" }}>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() =>
                              onOpenAssetHistory
                                ? onOpenAssetHistory(insp.asset_id)
                                : onInspectAsset(insp.asset_id)
                            }
                          >
                            View Inspection
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardBody>
        </Card>

        <Card
          title="Infrastructure Fleet Distribution"
          subtitle="PostGIS WGS84 spatial registry & condition status"
          actions={
            <Button
              variant="primary"
              size="sm"
              onClick={() => onNavigateTab("map")}
            >
              Open Damage Map &rarr;
            </Button>
          }
        >
          <CardBody style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
            <div
              className="infrascan-tabular"
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: "var(--space-3)",
                padding: "var(--space-2) var(--space-3)",
                backgroundColor: "var(--color-bg-elevated)",
                border: "var(--border-subtle)",
                borderRadius: "var(--radius-md)",
                fontSize: "var(--text-xs)",
              }}
            >
              <span>
                Geo-Referenced Assets: <strong>{geospatialSummary.validAssets.length}</strong>
              </span>
              {geospatialSummary.missingCoordsAssets.length > 0 && (
                <StatusBadge status="warning" showDot={false}>
                  {geospatialSummary.missingCoordsAssets.length} Missing Coordinates
                </StatusBadge>
              )}
            </div>

            {geospatialSummary.validAssets.length === 0 ? (
              <div
                style={{
                  padding: "var(--space-5)",
                  textAlign: "center",
                  backgroundColor: "var(--color-bg-elevated)",
                  border: "var(--border-subtle)",
                  borderRadius: "var(--radius-md)",
                  fontSize: "var(--text-xs)",
                  color: "var(--color-text-secondary)",
                }}
              >
                No assets with valid WGS84 coordinates found in PostGIS.
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-2)" }}>
                {geospatialSummary.validAssets.slice(0, 5).map((asset) => {
                  const cond = asset.condition;
                  const statusType = cond
                    ? getConditionBadgeStatus(cond.condition_score, cond.rating)
                    : "neutral";

                  return (
                    <div
                      key={asset.asset_id}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: "var(--space-2)",
                        padding: "var(--space-2) var(--space-3)",
                        border: "var(--border-subtle)",
                        borderRadius: "var(--radius-md)",
                        backgroundColor: "var(--color-bg-surface)",
                      }}
                    >
                      <div style={{ minWidth: 0 }}>
                        <div style={{ fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {asset.name} <span style={{ fontFamily: "var(--font-mono)", color: "var(--color-text-secondary)" }}>({asset.asset_code})</span>
                        </div>
                        <div className="infrascan-mono-metric" style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                          {Number(asset.latitude).toFixed(4)}° N, {Number(asset.longitude).toFixed(4)}° E • {asset.asset_type}
                        </div>
                      </div>

                      <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)", flexShrink: 0 }}>
                        <StatusBadge status={statusType} tabular>
                          {cond ? `${cond.rating} (${cond.condition_score})` : "Uninspected"}
                        </StatusBadge>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => onInspectAsset(asset.asset_id)}
                        >
                          Triage
                        </Button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {geospatialSummary.missingCoordsAssets.length > 0 && (
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)" }}>
                Assets without valid spatial coordinates:{" "}
                {geospatialSummary.missingCoordsAssets.map((a) => a.asset_code || a.name).join(", ")}
              </div>
            )}
          </CardBody>
        </Card>
      </div>
    </div>
  );
}

export default OverviewCommandCenter;
