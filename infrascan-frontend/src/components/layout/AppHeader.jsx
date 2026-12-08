import React, { useState } from "react";
import { Button } from "../ui";
import { UserIdentity } from "./UserIdentity";

export function AppHeader({
  logoSrc = "/infrascan-logo.png",
  user = null,
  alerts = [],
  unreadAlertsCount = null,
  showAlertsButton = true,
  onOpenAlerts,
  darkMode = false,
  onToggleTheme,
  onSignIn,
  onRegister,
  onLogout,
  mobileMenuOpen = false,
  onToggleMobileMenu,
}) {
  const [logoFailed, setLogoFailed] = useState(false);

  const computedUnread =
    typeof unreadAlertsCount === "number"
      ? unreadAlertsCount
      : Array.isArray(alerts)
      ? alerts.filter((a) => !a.is_read && !a.acknowledged).length
      : 0;

  const hasCriticalUnread = Array.isArray(alerts)
    ? alerts.some(
        (a) =>
          (!a.is_read && !a.acknowledged) &&
          (String(a.severity || "").toLowerCase() === "critical" ||
            String(a.priority || "").toLowerCase() === "high")
      )
    : false;

  return (
    <header
      style={{
        position: "sticky",
        top: 0,
        zIndex: "var(--z-sticky)",
        backgroundColor: "var(--color-bg-surface)",
        borderBottom: "var(--border-subtle)",
        boxShadow: "var(--shadow-xs)",
      }}
    >
      <div
        style={{
          maxWidth: "90rem",
          margin: "0 auto",
          padding: "var(--space-2) var(--space-4)",
          minHeight: "3.5rem",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-3)",
        }}
      >
        {/* LEFT SECTION: Mobile Menu Trigger + Existing Project Logo + Institutional Title */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-3)",
            minWidth: 0,
          }}
        >
          <button
            type="button"
            className="infrascan-mobile-menu-btn"
            aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={mobileMenuOpen}
            aria-controls="infrascan-mobile-nav"
            onClick={onToggleMobileMenu}
            style={{
              display: "none",
              alignItems: "center",
              justifyContent: "center",
              width: "2rem",
              height: "2rem",
              padding: 0,
              backgroundColor: "var(--color-bg-elevated)",
              color: "var(--color-text-primary)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-md)",
              cursor: "pointer",
              flexShrink: 0,
            }}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              {mobileMenuOpen ? (
                <path d="M18 6L6 18M6 6l12 12" strokeLinecap="round" />
              ) : (
                <path d="M4 6h16M4 12h16M4 18h16" strokeLinecap="round" />
              )}
            </svg>
          </button>

          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "var(--space-3)",
              minWidth: 0,
            }}
          >
            {!logoFailed && logoSrc ? (
              <img
                src={logoSrc}
                alt="INFRA SCAN institutional emblem"
                onError={() => setLogoFailed(true)}
                style={{
                  width: "2.125rem",
                  height: "2.125rem",
                  objectFit: "contain",
                  borderRadius: "var(--radius-sm)",
                  flexShrink: 0,
                }}
              />
            ) : (
              <div
                aria-hidden="true"
                style={{
                  width: "2.125rem",
                  height: "2.125rem",
                  borderRadius: "var(--radius-md)",
                  backgroundColor: "var(--color-brand-primary)",
                  color: "#ffffff",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontFamily: "var(--font-mono)",
                  fontSize: "var(--text-xs)",
                  fontWeight: "var(--font-bold)",
                  flexShrink: 0,
                }}
              >
                IS
              </div>
            )}

            <div style={{ minWidth: 0 }}>
              <div
                style={{
                  display: "flex",
                  alignItems: "baseline",
                  gap: "var(--space-2)",
                }}
              >
                <span
                  style={{
                    fontFamily: "var(--font-sans)",
                    fontSize: "var(--text-base)",
                    fontWeight: "var(--font-bold)",
                    letterSpacing: "0.03em",
                    lineHeight: "var(--leading-tight)",
                    color: "var(--color-text-primary)",
                    whiteSpace: "nowrap",
                  }}
                >
                  INFRA<span style={{ color: "var(--color-accent-interactive)" }}>SCAN</span>
                </span>
              </div>
              <p
                className="infrascan-brand-subtitle"
                style={{
                  margin: "1px 0 0 0",
                  fontFamily: "var(--font-sans)",
                  fontSize: "0.6875rem",
                  fontWeight: "var(--font-medium)",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                  lineHeight: "var(--leading-tight)",
                  color: "var(--color-text-secondary)",
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                }}
              >
                Civil Infrastructure Intelligence Suite
              </p>
            </div>
          </div>
        </div>

        {/* RIGHT SECTION: Alerts Entry + Theme Control + Authenticated Identity / Auth Actions */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-2)",
            minWidth: 0,
            flexShrink: 0,
          }}
        >
          {showAlertsButton && typeof onOpenAlerts === "function" && (
            <Button
              variant="secondary"
              size="sm"
              onClick={onOpenAlerts}
              aria-label={`Open Alert Center (${computedUnread} unread alerts)`}
              style={{
                borderColor: hasCriticalUnread
                  ? "var(--color-status-critical-border)"
                  : computedUnread > 0
                  ? "var(--color-status-warning-border)"
                  : "var(--color-border)",
                backgroundColor: hasCriticalUnread
                  ? "var(--color-status-critical-bg)"
                  : "var(--color-bg-surface)",
              }}
              leftIcon={
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                  <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
                  <path d="M13.73 21a2 2 0 0 1-3.46 0" />
                </svg>
              }
            >
              <span className="infrascan-hide-mobile">Alerts</span>
              <span
                className="infrascan-tabular"
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  minWidth: "1.25rem",
                  height: "1.125rem",
                  padding: "0 5px",
                  borderRadius: "var(--radius-full)",
                  fontSize: "0.6875rem",
                  fontWeight: "var(--font-bold)",
                  backgroundColor: hasCriticalUnread
                    ? "var(--color-status-critical)"
                    : computedUnread > 0
                    ? "var(--color-status-warning)"
                    : "var(--color-bg-elevated)",
                  color:
                    hasCriticalUnread || computedUnread > 0
                      ? "#ffffff"
                      : "var(--color-text-secondary)",
                }}
              >
                {computedUnread}
              </span>
            </Button>
          )}

          {typeof onToggleTheme === "function" && (
            <Button
              variant="secondary"
              size="sm"
              onClick={onToggleTheme}
              aria-pressed={darkMode}
              aria-label={darkMode ? "Switch to light theme" : "Switch to dark theme"}
              leftIcon={
                darkMode ? (
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                    <circle cx="12" cy="12" r="5" />
                    <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
                  </svg>
                ) : (
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                    <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
                  </svg>
                )
              }
            >
              <span className="infrascan-hide-mobile">{darkMode ? "Light" : "Dark"}</span>
            </Button>
          )}

          <UserIdentity
            user={user}
            onSignIn={onSignIn}
            onRegister={onRegister}
            onLogout={onLogout}
          />
        </div>
      </div>
    </header>
  );
}

export default AppHeader;