import React from "react";
import { Card, CardBody } from "../ui";

export function MaintenanceAnalyticsSection({
  records = [],
  defectDistribution = null,
}) {
  const conditionBuckets = [
    { label: "Critical (< 40)", count: records.filter((r) => typeof r.condition_score === "number" && r.condition_score < 40).length, color: "#ef4444" },
    { label: "Poor (40–54)", count: records.filter((r) => typeof r.condition_score === "number" && r.condition_score >= 40 && r.condition_score < 55).length, color: "#f97316" },
    { label: "Fair (55–69)", count: records.filter((r) => typeof r.condition_score === "number" && r.condition_score >= 55 && r.condition_score < 70).length, color: "#f59e0b" },
    { label: "Good / Sound (70–100)", count: records.filter((r) => typeof r.condition_score === "number" && r.condition_score >= 70).length, color: "#10b981" },
  ];

  const statusBuckets = [
    { label: "AI Recommendation", count: records.filter((r) => r.maintenanceStatus === "AI Recommendation").length, color: "#38bdf8" },
    { label: "Pending Review", count: records.filter((r) => r.maintenanceStatus === "Pending Review").length, color: "#f59e0b" },
    { label: "Approved Intervention", count: records.filter((r) => r.maintenanceStatus === "Approved Intervention").length, color: "#10b981" },
    { label: "Scheduled Intervention", count: records.filter((r) => r.maintenanceStatus === "Scheduled Intervention").length, color: "#0d9488" },
    { label: "Completed Intervention", count: records.filter((r) => r.maintenanceStatus === "Completed Intervention").length, color: "#64748b" },
  ];

  const topCostAssets = [...records]
    .filter((r) => typeof r.estimated_repair_cost === "number" && r.estimated_repair_cost > 0)
    .sort((a, b) => b.estimated_repair_cost - a.estimated_repair_cost)
    .slice(0, 5);

  const maxCost = topCostAssets.length > 0 ? topCostAssets[0].estimated_repair_cost : 1;

  const taxonomyEntries =
    defectDistribution && typeof defectDistribution === "object"
      ? Object.entries(defectDistribution)
      : [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
      <style>{`
        .infrascan-maint-analytics-grid {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: var(--space-3);
        }
        @media (max-width: 1120px) {
          .infrascan-maint-analytics-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      <div className="infrascan-maint-analytics-grid">
        {/* 1. Structural Condition Distribution */}
        <Card compact title="Structural Condition Distribution" subtitle="ASTM D6433 / BCI-PCI fleet breakdown">
          <CardBody compact>
            {records.length === 0 ? (
              <div style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                No condition assessment telemetry available.
              </div>
            ) : (
              <div className="infrascan-tabular" style={{ display: "flex", flexDirection: "column", gap: "8px", fontSize: "var(--text-xs)" }}>
                {conditionBuckets.map((b) => {
                  const pct = records.length > 0 ? (b.count / records.length) * 100 : 0;
                  return (
                    <div key={b.label} style={{ display: "flex", flexDirection: "column", gap: "3px" }}>
                      <div style={{ display: "flex", justifyContent: "space-between" }}>
                        <span>{b.label}</span>
                        <strong className="infrascan-mono-metric">
                          {b.count} ({pct.toFixed(0)}%)
                        </strong>
                      </div>
                      <div style={{ height: "6px", backgroundColor: "var(--color-bg-elevated)", borderRadius: "var(--radius-sm)", overflow: "hidden" }}>
                        <div style={{ width: `${pct}%`, height: "100%", backgroundColor: b.color }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </CardBody>
        </Card>

        {/* 2. Rehabilitation Expenditure Distribution */}
        <Card compact title="Rehabilitation Expenditure Ranking" subtitle="Top estimated asset M&R allocations (INR)">
          <CardBody compact>
            {topCostAssets.length === 0 ? (
              <div style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                No positive rehabilitation expenditure estimates available.
              </div>
            ) : (
              <div className="infrascan-tabular" style={{ display: "flex", flexDirection: "column", gap: "8px", fontSize: "var(--text-xs)" }}>
                {topCostAssets.map((item) => {
                  const pct = (item.estimated_repair_cost / maxCost) * 100;
                  return (
                    <div key={item.asset_id} style={{ display: "flex", flexDirection: "column", gap: "3px" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", gap: "8px" }}>
                        <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {item.asset_name}
                        </span>
                        <strong className="infrascan-mono-metric" style={{ color: "var(--color-accent-text)", whiteSpace: "nowrap" }}>
                          ₹ {item.estimated_repair_cost.toLocaleString("en-IN")}
                        </strong>
                      </div>
                      <div style={{ height: "6px", backgroundColor: "var(--color-bg-elevated)", borderRadius: "var(--radius-sm)", overflow: "hidden" }}>
                        <div style={{ width: `${pct}%`, height: "100%", backgroundColor: "var(--color-accent-interactive)" }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </CardBody>
        </Card>

        {/* 3. Maintenance Workflow Status Distribution */}
        <Card compact title="Maintenance Workflow Status" subtitle="AI prescription vs. engineer sign-off state">
          <CardBody compact>
            {records.length === 0 ? (
              <div style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
                No workflow status telemetry available.
              </div>
            ) : (
              <div className="infrascan-tabular" style={{ display: "flex", flexDirection: "column", gap: "8px", fontSize: "var(--text-xs)" }}>
                {statusBuckets.map((b) => {
                  const pct = records.length > 0 ? (b.count / records.length) * 100 : 0;
                  return (
                    <div key={b.label} style={{ display: "flex", flexDirection: "column", gap: "3px" }}>
                      <div style={{ display: "flex", justifyContent: "space-between" }}>
                        <span>{b.label}</span>
                        <strong className="infrascan-mono-metric">{b.count}</strong>
                      </div>
                      <div style={{ height: "6px", backgroundColor: "var(--color-bg-elevated)", borderRadius: "var(--radius-sm)", overflow: "hidden" }}>
                        <div style={{ width: `${pct}%`, height: "100%", backgroundColor: b.color }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </CardBody>
        </Card>
      </div>

      {/* Fleet Defect Taxonomy Distribution (when returned by backend) */}
      {taxonomyEntries.length > 0 && (
        <Card compact title="Fleet Distress Taxonomy Breakdown" subtitle="Aggregated CV defect detections across monitored assets">
          <CardBody compact>
            <div
              className="infrascan-tabular"
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(10.5rem, 1fr))",
                gap: "var(--space-2)",
              }}
            >
              {taxonomyEntries.map(([dType, count]) => (
                <div
                  key={dType}
                  style={{
                    padding: "var(--space-2) var(--space-3)",
                    backgroundColor: "var(--color-bg-elevated)",
                    border: "var(--border-subtle)",
                    borderRadius: "var(--radius-md)",
                  }}
                >
                  <div style={{ fontSize: "0.6875rem", color: "var(--color-text-secondary)", textTransform: "uppercase" }}>
                    {dType.replace(/_/g, " ")}
                  </div>
                  <div className="infrascan-mono-metric" style={{ marginTop: "2px", fontSize: "var(--text-base)", fontWeight: "var(--font-bold)" }}>
                    {count}
                  </div>
                </div>
              ))}
            </div>
          </CardBody>
        </Card>
      )}
    </div>
  );
}

export default MaintenanceAnalyticsSection;
