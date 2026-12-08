import React from "react";
import { Card, CardBody } from "../ui";

const PRIORITY_BUCKETS = [
  { key: "Critical", label: "Critical", color: "#ef4444" },
  { key: "High", label: "High", color: "#f97316" },
  { key: "Medium", label: "Medium", color: "#f59e0b" },
  { key: "Low", label: "Low", color: "#10b981" },
  { key: "Unclassified", label: "Unclassified", color: "#64748b" },
];

export function PriorityDistributionBar({
  counts = { Critical: 0, High: 0, Medium: 0, Low: 0, Unclassified: 0 },
  totalAssets = 0,
  selectedPriority = "all",
  onSelectPriority,
}) {
  return (
    <Card
      compact
      title="Priority Distribution & Quick Filter"
      subtitle="Select a priority tier to filter the engineering intervention register"
      actions={
        selectedPriority !== "all" ? (
          <button
            type="button"
            onClick={() => onSelectPriority && onSelectPriority("all")}
            style={{
              background: "transparent",
              border: "none",
              padding: 0,
              fontSize: "var(--text-xs)",
              fontWeight: "var(--font-semibold)",
              color: "var(--color-accent-text)",
              cursor: "pointer",
            }}
          >
            Show All ({totalAssets})
          </button>
        ) : (
          <span className="infrascan-mono-metric" style={{ fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>
            Total Ranked: {totalAssets}
          </span>
        )
      }
    >
      <CardBody compact style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
        {/* Stacked Horizontal Priority Bar */}
        {totalAssets > 0 && (
          <div
            role="img"
            aria-label="Stacked bar showing distribution of maintenance priorities"
            style={{
              display: "flex",
              width: "100%",
              height: "0.75rem",
              backgroundColor: "var(--color-bg-elevated)",
              borderRadius: "var(--radius-sm)",
              overflow: "hidden",
              border: "var(--border-subtle)",
            }}
          >
            {PRIORITY_BUCKETS.filter((b) => (counts[b.key] || 0) > 0).map((b) => {
              const pct = ((counts[b.key] || 0) / totalAssets) * 100;
              return (
                <div
                  key={b.key}
                  title={`${b.label}: ${counts[b.key]} asset(s) (${pct.toFixed(1)}%)`}
                  style={{
                    width: `${pct}%`,
                    backgroundColor: b.color,
                    minWidth: "6px",
                  }}
                />
              );
            })}
          </div>
        )}

        {/* Clickable Priority Filter Chips */}
        <div
          className="infrascan-tabular"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-2)",
            flexWrap: "wrap",
          }}
        >
          <button
            type="button"
            onClick={() => onSelectPriority && onSelectPriority("all")}
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              padding: "4px var(--space-3)",
              fontSize: "var(--text-xs)",
              fontWeight: selectedPriority === "all" ? "var(--font-bold)" : "var(--font-medium)",
              color: selectedPriority === "all" ? "#ffffff" : "var(--color-text-primary)",
              backgroundColor: selectedPriority === "all" ? "var(--color-accent-primary)" : "var(--color-bg-elevated)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-md)",
              cursor: "pointer",
            }}
          >
            <span>All Tiers</span>
            <strong className="infrascan-mono-metric">({totalAssets})</strong>
          </button>

          {PRIORITY_BUCKETS.map((b) => {
            const count = counts[b.key] || 0;
            const isSelected = selectedPriority === b.key;
            return (
              <button
                key={b.key}
                type="button"
                aria-pressed={isSelected}
                onClick={() => onSelectPriority && onSelectPriority(isSelected ? "all" : b.key)}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "6px",
                  padding: "4px var(--space-3)",
                  fontSize: "var(--text-xs)",
                  fontWeight: isSelected ? "var(--font-bold)" : "var(--font-medium)",
                  color: isSelected ? "#ffffff" : "var(--color-text-primary)",
                  backgroundColor: isSelected ? "var(--color-brand-primary)" : "var(--color-bg-elevated)",
                  borderWidth: "1px",
                  borderStyle: "solid",
                  borderColor: isSelected ? b.color : "var(--color-border)",
                  borderRadius: "var(--radius-md)",
                  cursor: "pointer",
                }}
              >
                <span
                  aria-hidden="true"
                  style={{
                    width: "8px",
                    height: "8px",
                    borderRadius: "9999px",
                    backgroundColor: b.color,
                  }}
                />
                <span>{b.label}</span>
                <strong className="infrascan-mono-metric">({count})</strong>
              </button>
            );
          })}
        </div>
      </CardBody>
    </Card>
  );
}

export default PriorityDistributionBar;
