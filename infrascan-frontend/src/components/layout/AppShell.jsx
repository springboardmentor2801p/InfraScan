import React, { useEffect, useState } from "react";
import { AppHeader } from "./AppHeader";
import { MainNavigation, DEFAULT_NAV_ITEMS } from "./MainNavigation";
import { AppFooter } from "./AppFooter";

const CONTENT_WIDTH_MAP = {
  standard: "90rem",
  wide: "104rem",
  full: "100%",
};

export function AppShell({
  logoSrc,
  user = null,
  activeTab,
  onSelectTab,
  navItems = DEFAULT_NAV_ITEMS,
  alerts = [],
  unreadAlertsCount = null,
  showAlertsButton = true,
  onOpenAlerts,
  darkMode = false,
  onToggleTheme,
  onSignIn,
  onRegister,
  onLogout,
  pipelineVersion,
  suiteVersion,
  computeDevice,
  children,
}) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // Sync theme attribute & class onto root <html> without resetting user storage
  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) {
      root.classList.add("dark");
      root.setAttribute("data-theme", "dark");
    } else {
      root.classList.remove("dark");
      root.setAttribute("data-theme", "light");
    }
  }, [darkMode]);

  // Close mobile drawer when switching modules
  useEffect(() => {
    setMobileMenuOpen(false);
  }, [activeTab]);

  // Wide layout for Damage Map & Inspections workspace; standard for Overview & Maintenance
  const widthMode =
    activeTab === "map" || activeTab === "inspections" ? "wide" : "standard";
  const maxContentWidth = CONTENT_WIDTH_MAP[widthMode] || CONTENT_WIDTH_MAP.standard;

  const division = user?.division || null;

  return (
    <div
      data-theme={darkMode ? "dark" : "light"}
      className={darkMode ? "dark" : ""}
      style={{
        minHeight: "100vh",
        display: "flex",
        flexDirection: "column",
        backgroundColor: "var(--color-bg-app)",
        color: "var(--color-text-primary)",
        transition: "background-color var(--transition-base), color var(--transition-base)",
      }}
    >
      {/* Responsive Shell Rules (Desktop Horizontal vs Tablet/Mobile Collapsible Nav) */}
      <style>{`
        @media (max-width: 820px) {
          .infrascan-desktop-nav {
            display: none !important;
          }
          .infrascan-division-pill {
            display: none !important;
          }
          .infrascan-mobile-menu-btn {
            display: inline-flex !important;
          }
          .infrascan-nav-inner {
            min-height: 0 !important;
            padding-top: 0 !important;
            padding-bottom: 0 !important;
          }
        }
        @media (min-width: 821px) {
          .infrascan-mobile-nav-panel {
            display: none !important;
          }
        }
        @media (max-width: 560px) {
          .infrascan-brand-subtitle {
            display: none !important;
          }
          .infrascan-hide-mobile {
            display: none !important;
          }
        }
      `}</style>

      <AppHeader
        logoSrc={logoSrc}
        user={user}
        alerts={alerts}
        unreadAlertsCount={unreadAlertsCount}
        showAlertsButton={showAlertsButton}
        onOpenAlerts={onOpenAlerts}
        darkMode={darkMode}
        onToggleTheme={onToggleTheme}
        onSignIn={onSignIn}
        onRegister={onRegister}
        onLogout={onLogout}
        mobileMenuOpen={mobileMenuOpen}
        onToggleMobileMenu={() => setMobileMenuOpen((prev) => !prev)}
      />

      <MainNavigation
        items={navItems}
        activeTab={activeTab}
        onSelectTab={onSelectTab}
        division={division}
        mobileMenuOpen={mobileMenuOpen}
        onCloseMobileMenu={() => setMobileMenuOpen(false)}
      />

      <main
        id="infrascan-workspace"
        style={{
          flex: "1 1 auto",
          width: "100%",
          maxWidth: maxContentWidth,
          margin: "0 auto",
          padding: "var(--space-5) var(--space-4) var(--space-8)",
          minWidth: 0,
        }}
      >
        {children}
      </main>

      <AppFooter
        pipelineVersion={pipelineVersion}
        suiteVersion={suiteVersion}
        computeDevice={computeDevice}
      />
    </div>
  );
}

export default AppShell;