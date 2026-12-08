import React, { useState } from "react";

const MODULE_ICONS = {
  overview: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <rect x="3" y="3" width="7" height="7" rx="1" />
      <rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="14" y="14" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" />
    </svg>
  ),
  inspections: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z" />
      <circle cx="12" cy="13" r="3" />
    </svg>
  ),
  map: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21" />
      <line x1="9" y1="3" x2="9" y2="18" />
      <line x1="15" y1="6" x2="15" y2="21" />
    </svg>
  ),
  maintenance: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
    </svg>
  ),
};

export const DEFAULT_NAV_ITEMS = [
  { id: "overview", label: "Overview" },
  { id: "inspections", label: "Inspections & CV" },
  { id: "map", label: "Damage Map" },
  { id: "maintenance", label: "Maintenance" },
];

export function MainNavigation({
  items = DEFAULT_NAV_ITEMS,
  activeTab,
  onSelectTab,
  division = null,
  mobileMenuOpen = false,
  onCloseMobileMenu,
}) {
  const [hoveredId, setHoveredId] = useState(null);
  const [focusedId, setFocusedId] = useState(null);

  const visibleItems = items.filter((item) => item.visible !== false);

  const handleSelect = (id) => {
    onSelectTab(id);
    if (onCloseMobileMenu) {
      onCloseMobileMenu();
    }
  };

  return (
    <nav
      aria-label="Primary module navigation"
      style={{
        backgroundColor: "var(--color-bg-surface)",
        borderBottom: "var(--border-default)",
      }}
    >
      <div
        className="infrascan-nav-inner"
        style={{
          maxWidth: "90rem",
          margin: "0 auto",
          padding: "0 var(--space-4)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-4)",
          minHeight: "2.75rem",
        }}
      >
        {/* Desktop Horizontal Navigation */}
        <ul
          role="menubar"
          className="infrascan-desktop-nav"
          style={{
            display: "flex",
            alignItems: "stretch",
            gap: "var(--space-1)",
            listStyle: "none",
            margin: 0,
            padding: 0,
          }}
        >
          {visibleItems.map((item) => {
            const isActive = activeTab === item.id;
            const isHovered = hoveredId === item.id;
            const isFocused = focusedId === item.id;

            return (
              <li key={item.id} role="none" style={{ display: "flex" }}>
                <button
                  type="button"
                  role="menuitem"
                  aria-current={isActive ? "page" : undefined}
                  onClick={() => handleSelect(item.id)}
                  onMouseEnter={() => setHoveredId(item.id)}
                  onMouseLeave={() => setHoveredId(null)}
                  onFocus={() => setFocusedId(item.id)}
                  onBlur={() => setFocusedId(null)}
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "var(--space-2)",
                    padding: "var(--space-2) var(--space-3)",
                    fontFamily: "var(--font-sans)",
                    fontSize: "var(--text-sm)",
                    fontWeight: isActive ? "var(--font-semibold)" : "var(--font-medium)",
                    color: isActive
                      ? "var(--color-accent-text)"
                      : isHovered
                      ? "var(--color-text-primary)"
                      : "var(--color-text-secondary)",
                    backgroundColor: isActive
                      ? "var(--color-accent-subtle)"
                      : isHovered
                      ? "var(--color-bg-elevated)"
                      : "transparent",
                    borderTop: "2px solid transparent",
                    borderLeft: "none",
                    borderRight: "none",
                    borderBottomWidth: "2px",
                    borderBottomStyle: "solid",
                    borderBottomColor: isActive ? "var(--color-accent-interactive)" : "transparent",
                    boxShadow: isFocused ? "var(--focus-ring-shadow)" : "none",
                    cursor: "pointer",
                    outline: "none",
                    whiteSpace: "nowrap",
                    transition:
                      "color var(--transition-fast), background-color var(--transition-fast), border-color var(--transition-fast)",
                  }}
                >
                  <span style={{ display: "inline-flex", flexShrink: 0 }}>
                    {item.icon || MODULE_ICONS[item.id] || null}
                  </span>
                  <span>{item.label}</span>
                </button>
              </li>
            );
          })}
        </ul>

        {/* Organisational Division Context Indicator (Desktop) */}
        {division && (
          <div
            className="infrascan-division-pill"
            title={`Organisational Division: ${division}`}
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "var(--space-2)",
              padding: "3px var(--space-2)",
              backgroundColor: "var(--color-bg-elevated)",
              border: "var(--border-subtle)",
              borderRadius: "var(--radius-sm)",
              maxWidth: "22rem",
              minWidth: 0,
            }}
          >
            <span
              style={{
                fontFamily: "var(--font-sans)",
                fontSize: "0.6875rem",
                fontWeight: "var(--font-semibold)",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
                color: "var(--color-text-secondary)",
                flexShrink: 0,
              }}
            >
              Division
            </span>
            <span
              aria-hidden="true"
              style={{
                width: "1px",
                height: "0.75rem",
                backgroundColor: "var(--color-border)",
                flexShrink: 0,
              }}
            />
            <span
              style={{
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                fontWeight: "var(--font-medium)",
                color: "var(--color-text-primary)",
                whiteSpace: "nowrap",
                overflow: "hidden",
                textOverflow: "ellipsis",
              }}
            >
              {division}
            </span>
          </div>
        )}
      </div>

      {/* Collapsible Mobile / Tablet Navigation Drawer */}
      {mobileMenuOpen && (
        <div
          id="infrascan-mobile-nav"
          className="infrascan-mobile-nav-panel"
          style={{
            borderTop: "var(--border-subtle)",
            backgroundColor: "var(--color-bg-surface)",
            padding: "var(--space-2) var(--space-4) var(--space-3)",
          }}
        >
          <ul
            style={{
              listStyle: "none",
              margin: 0,
              padding: 0,
              display: "flex",
              flexDirection: "column",
              gap: "var(--space-1)",
            }}
          >
            {visibleItems.map((item) => {
              const isActive = activeTab === item.id;
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    aria-current={isActive ? "page" : undefined}
                    onClick={() => handleSelect(item.id)}
                    style={{
                      width: "100%",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: "var(--space-2)",
                      padding: "var(--space-2) var(--space-3)",
                      fontFamily: "var(--font-sans)",
                      fontSize: "var(--text-sm)",
                      fontWeight: isActive ? "var(--font-semibold)" : "var(--font-medium)",
                      color: isActive ? "var(--color-accent-text)" : "var(--color-text-primary)",
                      backgroundColor: isActive ? "var(--color-accent-subtle)" : "transparent",
                      border: isActive
                        ? "1px solid var(--color-accent-interactive)"
                        : "1px solid transparent",
                      borderRadius: "var(--radius-md)",
                      cursor: "pointer",
                      textAlign: "left",
                    }}
                  >
                    <span style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-2)" }}>
                      {item.icon || MODULE_ICONS[item.id] || null}
                      <span>{item.label}</span>
                    </span>
                    {isActive && (
                      <span
                        style={{
                          fontSize: "0.6875rem",
                          fontWeight: "var(--font-semibold)",
                          textTransform: "uppercase",
                          letterSpacing: "0.04em",
                        }}
                      >
                        Active
                      </span>
                    )}
                  </button>
                </li>
              );
            })}
          </ul>

          {division && (
            <div
              style={{
                marginTop: "var(--space-2)",
                padding: "var(--space-2) var(--space-3)",
                backgroundColor: "var(--color-bg-elevated)",
                border: "var(--border-subtle)",
                borderRadius: "var(--radius-md)",
                fontSize: "var(--text-xs)",
                color: "var(--color-text-secondary)",
              }}
            >
              <strong style={{ color: "var(--color-text-primary)" }}>Division:</strong> {division}
            </div>
          )}
        </div>
      )}
    </nav>
  );
}

export default MainNavigation;