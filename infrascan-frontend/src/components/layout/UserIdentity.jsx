import React from "react";
import { Button, StatusBadge } from "../ui";

const ROLE_BADGE_STATUS = {
  Admin: "critical",
  "Civil Engineer": "information",
  Manager: "warning",
  Inspector: "success",
  "Field Inspector": "success",
};

export function UserIdentity({
  user = null,
  onSignIn,
  onRegister,
  onLogout,
}) {
  if (!user) {
    return (
      <div
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: "var(--space-2)",
          flexShrink: 0,
        }}
      >
        <Button variant="secondary" size="sm" onClick={onSignIn}>
          Sign In
        </Button>
        <Button variant="primary" size="sm" onClick={onRegister}>
          Register
        </Button>
      </div>
    );
  }

  const displayName =
    user.full_name || user.name || user.username || user.email || "Authenticated User";
  const roleLabel = user.role || "Operator";
  const badgeStatus = ROLE_BADGE_STATUS[roleLabel] || "neutral";

  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "var(--space-2)",
        padding: "3px var(--space-2) 3px var(--space-3)",
        backgroundColor: "var(--color-bg-elevated)",
        border: "var(--border-subtle)",
        borderRadius: "var(--radius-md)",
        maxWidth: "18.5rem",
        minWidth: 0,
        flexShrink: 1,
      }}
    >
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          minWidth: 0,
          flex: "1 1 auto",
        }}
      >
        <span
          title={displayName}
          style={{
            fontFamily: "var(--font-sans)",
            fontSize: "var(--text-xs)",
            fontWeight: "var(--font-semibold)",
            lineHeight: "var(--leading-tight)",
            color: "var(--color-text-primary)",
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
          }}
        >
          {displayName}
        </span>

        <div style={{ marginTop: "2px", display: "flex", alignItems: "center" }}>
          <StatusBadge
            status={badgeStatus}
            showDot={false}
            style={{
              padding: "0 var(--space-1)",
              fontSize: "0.6875rem",
              lineHeight: "1.3",
            }}
          >
            {roleLabel}
          </StatusBadge>
        </div>
      </div>

      <Button
        variant="ghost"
        size="sm"
        onClick={onLogout}
        aria-label={`Log out ${displayName}`}
        style={{
          color: "var(--color-status-critical-fg)",
          padding: "0 var(--space-2)",
          minHeight: "1.75rem",
          fontSize: "var(--text-xs)",
          flexShrink: 0,
        }}
      >
        Logout
      </Button>
    </div>
  );
}

export default UserIdentity;