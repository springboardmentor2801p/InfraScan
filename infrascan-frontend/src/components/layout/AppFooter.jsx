import React from "react";

export function AppFooter({
  pipelineVersion = "v4.4.0-roi-calibrated",
  suiteVersion = "Engineering Suite v4.2",
  computeDevice = "CPU / ONNX",
}) {
  return (
    <footer
      style={{
        marginTop: "auto",
        backgroundColor: "var(--color-bg-surface)",
        borderTop: "var(--border-default)",
        color: "var(--color-text-secondary)",
      }}
    >
      <div
        style={{
          maxWidth: "90rem",
          margin: "0 auto",
          padding: "var(--space-5) var(--space-4) var(--space-4)",
        }}
      >
        <div
          className="infrascan-footer-grid"
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(13.5rem, 1fr))",
            gap: "var(--space-5)",
            paddingBottom: "var(--space-4)",
            borderBottom: "var(--border-subtle)",
          }}
        >
          {/* Column 1: Platform Identity */}
          <div>
            <h2
              style={{
                margin: "0 0 var(--space-1) 0",
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                fontWeight: "var(--font-bold)",
                letterSpacing: "0.05em",
                textTransform: "uppercase",
                color: "var(--color-text-primary)",
              }}
            >
              INFRASCAN PLATFORM
            </h2>
            <p
              style={{
                margin: 0,
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                lineHeight: "var(--leading-relaxed)",
                color: "var(--color-text-secondary)",
              }}
            >
              Automated civil infrastructure damage detection and structural asset lifecycle intelligence.
            </p>
          </div>

          {/* Column 2: Engineering Standards & Spec */}
          <div>
            <h2
              style={{
                margin: "0 0 var(--space-1) 0",
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                fontWeight: "var(--font-bold)",
                letterSpacing: "0.05em",
                textTransform: "uppercase",
                color: "var(--color-text-primary)",
              }}
            >
              STANDARDS &amp; SPEC
            </h2>
            <ul
              style={{
                listStyle: "none",
                margin: 0,
                padding: 0,
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                lineHeight: "var(--leading-relaxed)",
              }}
            >
              <li>IRC:SP:84 Highway Code</li>
              <li>ASTM D6433 Pavement Condition Index</li>
              <li>Eurocode 2 Structural Concrete</li>
              <li>PostGIS Spatial 3.4</li>
            </ul>
          </div>

          {/* Column 3: Security & Access */}
          <div>
            <h2
              style={{
                margin: "0 0 var(--space-1) 0",
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                fontWeight: "var(--font-bold)",
                letterSpacing: "0.05em",
                textTransform: "uppercase",
                color: "var(--color-text-primary)",
              }}
            >
              SECURITY &amp; ACCESS
            </h2>
            <ul
              style={{
                listStyle: "none",
                margin: 0,
                padding: 0,
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                lineHeight: "var(--leading-relaxed)",
              }}
            >
              <li>Google OAuth 2.0 OpenID Connect</li>
              <li>Role-Based Access Control</li>
              <li>JWT Bearer Authorization</li>
            </ul>
          </div>

          {/* Column 4: System Telemetry */}
          <div>
            <h2
              style={{
                margin: "0 0 var(--space-1) 0",
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                fontWeight: "var(--font-bold)",
                letterSpacing: "0.05em",
                textTransform: "uppercase",
                color: "var(--color-text-primary)",
              }}
            >
              SYSTEM TELEMETRY
            </h2>
            <ul
              className="infrascan-tabular"
              style={{
                listStyle: "none",
                margin: 0,
                padding: 0,
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                lineHeight: "var(--leading-relaxed)",
              }}
            >
              <li>Engine: FastAPI Python 3.11</li>
              <li>Database: PostgreSQL 16 (PostGIS)</li>
              <li>CV Pipeline: {pipelineVersion} ({computeDevice})</li>
            </ul>
          </div>
        </div>

        {/* Bottom Legal & Build Bar */}
        <div
          style={{
            paddingTop: "var(--space-3)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "var(--space-3)",
            flexWrap: "wrap",
            fontFamily: "var(--font-sans)",
            fontSize: "var(--text-xs)",
            color: "var(--color-text-secondary)",
          }}
        >
          <span>© 2026 INFRASCAN Civil Technologies Inc. All Rights Reserved.</span>
          <span className="infrascan-mono-metric">{suiteVersion}</span>
        </div>
      </div>
    </footer>
  );
}

export default AppFooter;