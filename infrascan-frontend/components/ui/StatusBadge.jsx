import React from "react";

const STATUS_TOKENS = {
  success: {
    color: "var(--color-status-success-fg)",
    backgroundColor: "var(--color-status-success-bg)",
    borderColor: "var(--color-status-success-border)",
    dotColor: "var(--color-status-success)",
  },
  information: {
    color: "var(--color-status-info-fg)",
    backgroundColor: "var(--color-status-info-bg)",
    borderColor: "var(--color-status-info-border)",
    dotColor: "var(--color-status-info)",
  },
  info: {
    color: "var(--color-status-info-fg)",
    backgroundColor: "var(--color-status-info-bg)",
    borderColor: "var(--color-status-info-border)",
    dotColor: "var(--color-status-info)",
  },
  warning: {
    color: "var(--color-status-warning-fg)",
    backgroundColor: "var(--color-status-warning-bg)",
    borderColor: "var(--color-status-warning-border)",
    dotColor: "var(--color-status-warning)",
  },
  poor: {
    color: "var(--color-status-poor-fg)",
    backgroundColor: "var(--color-status-poor-bg)",
    borderColor: "var(--color-status-poor-border)",
    dotColor: "var(--color-status-poor)",
  },
  critical: {
    color: "var(--color-status-critical-fg)",
    backgroundColor: "var(--color-status-critical-bg)",
    borderColor: "var(--color-status-critical-border)",
    dotColor: "var(--color-status-critical)",
  },
  neutral: {
    color: "var(--color-status-neutral-fg)",
    backgroundColor: "var(--color-status-neutral-bg)",
    borderColor: "var(--color-status-neutral-border)",
    dotColor: "var(--color-status-neutral)",
  },
};

export function StatusBadge({
  children,
  status = "neutral",
  showDot = true,
  tabular = false,
  className = "",
  style = {},
  ...rest
}) {
  const token = STATUS_TOKENS[status] || STATUS_TOKENS.neutral;

  const badgeStyle = {
    display: "inline-flex",
    alignItems: "center",
    gap: "var(--space-1)",
    padding: "2px var(--space-2)",
    fontFamily: "var(--font-sans)",
    fontSize: "var(--text-xs)",
    fontWeight: "var(--font-semibold)",
    lineHeight: "var(--leading-snug)",
    letterSpacing: "0.02em",
    borderRadius: "var(--radius-sm)",
    borderWidth: "var(--border-width-thin)",
    borderStyle: "solid",
    whiteSpace: "nowrap",
    color: token.color,
    backgroundColor: token.backgroundColor,
    borderColor: token.borderColor,
    ...style,
  };

  return (
    <span
      className={`${tabular ? "infrascan-tabular" : ""} ${className}`.trim()}
      style={badgeStyle}
      {...rest}
    >
      {showDot && (
        <span
          aria-hidden="true"
          style={{
            width: "0.4375rem",
            height: "0.4375rem",
            borderRadius: "var(--radius-full)",
            backgroundColor: token.dotColor,
            flexShrink: 0,
          }}
        />
      )}
      <span>{children}</span>
    </span>
  );
}

export default StatusBadge;