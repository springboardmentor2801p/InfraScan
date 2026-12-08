import React, { useState } from "react";

const NAV_LINKS = [
  { href: "#problem", label: "The Challenge" },
  { href: "#platform", label: "Platform" },
  { href: "#capabilities", label: "Capabilities" },
  { href: "#workflow", label: "How It Works" },
  { href: "#stakeholders", label: "Who It Serves" },
  { href: "#differentiators", label: "Why INFRA SCAN" },
];

export function PublicNavbar({ logoSrc = "/logo.png", onSignIn, onRegister }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <header className="pub-nav">
      <div className="pub-container pub-nav-inner">
        <a
          href="#top"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "12px",
            textDecoration: "none",
            color: "#f8fafc",
            flexShrink: 0,
          }}
        >
          <img
            src={logoSrc}
            alt="INFRA SCAN Emblem"
            style={{ width: "36px", height: "36px", objectFit: "contain", borderRadius: "10px" }}
            onError={(e) => {
              e.currentTarget.style.display = "none";
            }}
          />
          <div>
            <div style={{ fontSize: "1.05rem", fontWeight: 800, letterSpacing: "0.08em", lineHeight: 1.1 }}>
              INFRA<span style={{ color: "#2dd4bf" }}>SCAN</span>
            </div>
            <div className="pub-mono" style={{ fontSize: "0.62rem", color: "#94a3b8", letterSpacing: "0.1em", textTransform: "uppercase" }}>
              Infrastructure Intelligence
            </div>
          </div>
        </a>

        <nav className="pub-nav-links" aria-label="Public website navigation">
          {NAV_LINKS.map((item) => (
            <a key={item.href} href={item.href} className="pub-nav-link">
              {item.label}
            </a>
          ))}
        </nav>

        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <button
            type="button"
            onClick={onSignIn}
            className="pub-btn-secondary-dark"
            style={{ padding: "8px 16px", fontSize: "0.78rem", borderRadius: "10px" }}
          >
            Access Your Workspace
          </button>
          <button
            type="button"
            onClick={onRegister}
            className="pub-btn-primary"
            style={{ padding: "8px 16px", fontSize: "0.78rem", borderRadius: "10px" }}
          >
            Create an Account
          </button>
          <button
            type="button"
            aria-label="Toggle navigation menu"
            aria-expanded={mobileMenuOpen}
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            style={{
              display: "none",
              padding: "8px 11px",
              borderRadius: "10px",
              background: "rgba(255,255,255,0.05)",
              border: "1px solid rgba(255,255,255,0.22)",
              color: "#f8fafc",
              cursor: "pointer",
            }}
            className="pub-mobile-toggle"
          >
            {mobileMenuOpen ? "✕" : "☰"}
          </button>
        </div>
      </div>

      <style>{`
        @media (max-width: 1120px) {
          .pub-mobile-toggle { display: inline-flex !important; }
        }
        @media (max-width: 600px) {
          .pub-nav-inner .pub-btn-secondary-dark { display: none; }
        }
      `}</style>

      {mobileMenuOpen && (
        <div
          style={{
            backgroundColor: "#0f141c",
            borderTop: "1px solid rgba(255,255,255,0.1)",
            padding: "16px 20px",
            display: "flex",
            flexDirection: "column",
            gap: "12px",
          }}
        >
          {NAV_LINKS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="pub-nav-link"
              onClick={() => setMobileMenuOpen(false)}
              style={{ padding: "4px 0" }}
            >
              {item.label}
            </a>
          ))}
          <div style={{ display: "flex", gap: "10px", paddingTop: "8px", borderTop: "1px solid rgba(255,255,255,0.1)" }}>
            <button
              type="button"
              onClick={() => {
                setMobileMenuOpen(false);
                if (onSignIn) onSignIn();
              }}
              className="pub-btn-secondary-dark"
              style={{ flex: 1, padding: "9px 12px", fontSize: "0.78rem" }}
            >
              Access Your Workspace
            </button>
            <button
              type="button"
              onClick={() => {
                setMobileMenuOpen(false);
                if (onRegister) onRegister();
              }}
              className="pub-btn-primary"
              style={{ flex: 1, padding: "9px 12px", fontSize: "0.78rem" }}
            >
              Create an Account
            </button>
          </div>
        </div>
      )}
    </header>
  );
}

export default PublicNavbar;
