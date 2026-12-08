import React, { useEffect, useRef, useState } from "react";
import "./landing.css";
import { PublicNavbar } from "./PublicNavbar";
import { HeroVisualization } from "./HeroVisualization";

const PROBLEM_PILLARS = [
  {
    code: "01 // FRAGMENTATION",
    title: "Disconnected Field & Office Records",
    before: "Site photographs, handwritten logs, spatial coordinates, and spreadsheets stay scattered across separate folders—",
    highlight: "preventing engineers from viewing complete asset history",
    after: " in one authoritative workspace.",
  },
  {
    code: "02 // SUBJECTIVITY",
    title: "Inconsistent Defect Assessment",
    before: "Manual visual surveys rely on subjective estimation without calibrated surface scales, making it difficult to ",
    highlight: "compare structural deterioration across inspection cycles",
    after: " with confidence.",
  },
  {
    code: "03 // PRIORITIZATION GAP",
    title: "Delayed Maintenance Allocation",
    before: "Without a unified link between physical distress measurements, condition ratings, and spatial networks, ",
    highlight: "authorities struggle to rank urgent interventions",
    after: " before minor defects escalate.",
  },
];

const PLATFORM_PILLARS = [
  {
    step: "01",
    title: "Field Inspection",
    before: "Structured ",
    highlight: "image & survey capture ingestion",
    after: " tied directly to registered infrastructure assets.",
  },
  {
    step: "02",
    title: "Visual Defect Intelligence",
    before: "Automated ",
    highlight: "identification and spatial localization",
    after: " of surface cracks, spalling, and structural distress.",
  },
  {
    step: "03",
    title: "Engineering Measurements",
    before: "Calibrated ",
    highlight: "pixel-level crack length and aperture width",
    after: " with explicit measurement scale transparency.",
  },
  {
    step: "04",
    title: "Condition Assessment",
    before: "Standardized ",
    highlight: "PCI and BCI structural scoring",
    after: " backed by mandatory certified engineer sign-off.",
  },
  {
    step: "05",
    title: "Geospatial Intelligence",
    before: "Interactive ",
    highlight: "spatial mapping of assets and condition tiers",
    after: " across regional transport and civic networks.",
  },
  {
    step: "06",
    title: "Maintenance Prioritization",
    before: "Condition-ranked ",
    highlight: "intervention prescriptions and budget planning",
    after: " grounded in verified inspection evidence.",
  },
  {
    step: "07",
    title: "Operational Alerting & Command Telemetry",
    before: "Real-time ",
    highlight: "severity-driven hazard notifications and auditable sign-off workflows",
    after: " connecting field findings directly to engineering action.",
    fullSpan: true,
  },
];

const WORKFLOW_STEPS = [
  {
    id: "field",
    index: "STAGE 01",
    label: "FIELD EVIDENCE",
    summary: "Inspectors capture still photography or corridor survey footage and associate it directly with a registered bridge, highway, tunnel, or civil structure.",
    output: "Verified capture media linked to asset metadata and spatial coordinates.",
  },
  {
    id: "visual",
    index: "STAGE 02",
    label: "VISUAL ANALYSIS",
    summary: "Computer vision evaluates surface quality and isolates structural regions of interest while filtering out background noise.",
    output: "Diagnostic visual layers including segmentation masks and attention overlays.",
  },
  {
    id: "defect",
    index: "STAGE 03",
    label: "DEFECT IDENTIFICATION",
    summary: "Automated detection localizes surface cracks, spalling, potholes, and structural distresses with confidence and severity indicators.",
    output: "Structured defect register synchronized with interactive image bounding regions.",
  },
  {
    id: "assessment",
    index: "STAGE 04",
    label: "ENGINEERING ASSESSMENT",
    summary: "Digital metrology derives calibrated crack geometry and computes standardized PCI or BCI condition ratings subject to certified engineer review.",
    output: "Auditable structural condition score, recommended action, and engineering PDF report.",
  },
  {
    id: "geospatial",
    index: "STAGE 05",
    label: "GEOSPATIAL CONTEXT",
    summary: "Assessment outcomes update the geospatial asset registry so authorities can inspect regional condition patterns and corridor vulnerabilities.",
    output: "Condition-coded spatial layers across bridges, highways, and tunnels.",
  },
  {
    id: "maintenance",
    index: "STAGE 06",
    label: "MAINTENANCE PRIORITIZATION",
    summary: "Assets are ranked by structural urgency, defect severity, and estimated rehabilitation expenditure to structure capital planning.",
    output: "Prioritized maintenance action matrix and work-order tracking.",
  },
  {
    id: "decisions",
    index: "STAGE 07",
    label: "INFORMED DECISIONS",
    summary: "Operational alerts notify engineers and managers of critical findings, ensuring human-in-the-loop accountability before field intervention.",
    output: "Transparent, defensible infrastructure governance.",
  },
];

const STAKEHOLDERS = [
  {
    role: "Infrastructure Inspectors",
    focus: "Structured Field Capture & Triage",
    before: "Submit image or video captures against registered assets, ",
    highlight: "verify capture quality immediately",
    after: ", and track engineering review status.",
  },
  {
    role: "Civil Engineers",
    focus: "Calibrated Metrology & Structural Sign-Off",
    before: "Examine crack aperture profiles, inspect diagnostic overlays, and ",
    highlight: "execute certified PCI/BCI engineering approvals",
    after: " with full audit traceability.",
  },
  {
    role: "Infrastructure Managers",
    focus: "Fleet Prioritization & Budget Planning",
    before: "Monitor fleet-wide structural health, ",
    highlight: "review ranked rehabilitation priorities",
    after: ", and coordinate maintenance work orders.",
  },
  {
    role: "Government Infrastructure Authorities",
    focus: "Transparent Asset Accountability",
    before: "Maintain a ",
    highlight: "centralized, auditable record of asset conditions",
    after: ", critical safety alerts, and engineering sign-offs.",
  },
  {
    role: "Public Works Departments",
    focus: "Corridor & Network Maintenance",
    before: "Connect geographical asset locations with localized defect registers to ",
    highlight: "dispatch crews where structural need is highest",
    after: ".",
  },
  {
    role: "Infrastructure Planning Organizations",
    focus: "Longitudinal Lifecycle Visibility",
    before: "Compare historical inspection sessions over time to ",
    highlight: "track structural deterioration trajectories",
    after: " and plan long-term rehabilitation.",
  },
];

const WORKFLOW_COMPARISON = [
  {
    dimension: "Inspection Evidence",
    traditional: "Unstructured photo folders separated from site notes and asset IDs.",
    infrascan: "Unified evidence workspace linking captures, overlays, masks, and asset history.",
  },
  {
    dimension: "Defect Measurement",
    traditional: "Visual estimation without repeatable physical scale calibration.",
    infrascan: "Calibrated pixel-level metrology with explicit scale transparency and aperture profiling.",
  },
  {
    dimension: "Condition Assessment",
    traditional: "Delayed manual spreadsheet scoring with limited auditability.",
    infrascan: "Structured PCI/BCI condition evaluation with mandatory certified engineer sign-off.",
  },
  {
    dimension: "Spatial Visibility",
    traditional: "Static maps disconnected from current inspection findings.",
    infrascan: "Live geospatial intelligence displaying condition tiers, defect counts, and coverage.",
  },
  {
    dimension: "Maintenance Planning",
    traditional: "Reactive repairs driven by fragmented reports.",
    infrascan: "Condition-ranked maintenance prioritization with transparent intervention prescriptions.",
  },
];

export function PublicLandingPage({ onSignIn, onRegister }) {
  const rootRef = useRef(null);
  const [activeWorkflowIdx, setActiveWorkflowIdx] = useState(0);

  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const elements = root.querySelectorAll(".pub-reveal");
    if (typeof IntersectionObserver === "undefined") {
      elements.forEach((el) => el.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );

    elements.forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, []);

  const selectedStage = WORKFLOW_STEPS[activeWorkflowIdx] || WORKFLOW_STEPS[0];

  return (
    <div id="top" ref={rootRef} className="infrascan-public-root">
      <PublicNavbar logoSrc="/logo.png" onSignIn={onSignIn} onRegister={onRegister} />

      {/* =====================================================================
          HERO SECTION — 3D INFRASTRUCTURE DIGITAL TWIN ENTRANCE
          ===================================================================== */}
      <section className="pub-grid-dark" style={{ borderBottom: "1px solid rgba(255,255,255,0.12)" }}>
        <div className="pub-container pub-hero-grid">
          <div>
            <div className="pub-eyebrow pub-eyebrow-dark">
              <span className="pub-eyebrow-dot" />
              INTELLIGENCE FOR THE INFRASTRUCTURE THAT MOVES A NATION
            </div>

            <h1 className="pub-hero-title">
              See Beyond the Surface.
              <br />
              <span style={{ color: "#2dd4bf" }}>Understand the Health of Infrastructure.</span>
            </h1>

            <p
              style={{
                margin: "22px 0 0 0",
                fontSize: "1.04rem",
                lineHeight: 1.68,
                color: "#cbd5e1",
                maxWidth: "36rem",
              }}
            >
              INFRA SCAN unites{" "}
              <mark className="pub-hl-dark">
                computer vision, precision metrology, and geospatial intelligence
              </mark>{" "}
              to help authorities evaluate structural conditions and make defensible maintenance decisions.
            </p>

            <div style={{ marginTop: "30px", display: "flex", alignItems: "center", gap: "14px", flexWrap: "wrap" }}>
              <a href="#platform" className="pub-btn-primary">
                Explore the Platform &rarr;
              </a>
              <button type="button" onClick={onSignIn} className="pub-btn-secondary-dark">
                Access Your Workspace
              </button>
            </div>

            {/* Symmetrical Floating Scope Pills */}
            <div
              className="pub-mono"
              style={{
                marginTop: "34px",
                display: "grid",
                gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
                gap: "12px",
                fontSize: "0.68rem",
                color: "#94a3b8",
              }}
            >
              <div style={{ padding: "12px 14px", borderRadius: "14px", backgroundColor: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.1)" }}>
                <div style={{ color: "#2dd4bf", fontWeight: 700 }}>ASSET DOMAINS</div>
                <div style={{ marginTop: "4px", color: "#e2e8f0" }}>Bridges • Roads • Tunnels</div>
              </div>
              <div style={{ padding: "12px 14px", borderRadius: "14px", backgroundColor: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.1)" }}>
                <div style={{ color: "#2dd4bf", fontWeight: 700 }}>CONDITION BASIS</div>
                <div style={{ marginTop: "4px", color: "#e2e8f0" }}>PCI &amp; BCI Standards</div>
              </div>
              <div style={{ padding: "12px 14px", borderRadius: "14px", backgroundColor: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.1)" }}>
                <div style={{ color: "#2dd4bf", fontWeight: 700 }}>GOVERNANCE</div>
                <div style={{ marginTop: "4px", color: "#e2e8f0" }}>Certified Engineer Sign-Off</div>
              </div>
            </div>
          </div>

          <HeroVisualization />
        </div>
      </section>

      {/* =====================================================================
          SECTION A — THE PROBLEM (SYMMETRICAL 3-COLUMN FLOATING CARDS)
          ===================================================================== */}
      <section id="problem" className="pub-grid-ivory" style={{ padding: "88px 0", borderBottom: "1px solid var(--pub-ivory-300)" }}>
        <div className="pub-container pub-reveal">
          <div style={{ maxWidth: "46rem" }}>
            <div className="pub-eyebrow">
              <span className="pub-eyebrow-dot" />
              SECTION A // THE INFRASTRUCTURE CHALLENGE
            </div>
            <h2
              style={{
                margin: "14px 0 0 0",
                fontSize: "clamp(1.75rem, 3vw, 2.5rem)",
                fontWeight: 700,
                lineHeight: 1.15,
                letterSpacing: "-0.02em",
                color: "var(--pub-ink-900)",
              }}
            >
              Infrastructure is everywhere. But is its condition truly understood?
            </h2>
            <p style={{ margin: "16px 0 0 0", fontSize: "1rem", color: "var(--pub-ink-700)" }}>
              Public bridges, roadways, and tunnels age continuously under heavy service loads—yet{" "}
              <mark className="pub-hl-light">critical condition evidence remains trapped in disconnected workflows</mark>.
            </p>
          </div>

          <div className="pub-grid-3col" style={{ marginTop: "42px" }}>
            {PROBLEM_PILLARS.map((item) => (
              <div
                key={item.code}
                className="pub-card-light"
                style={{
                  borderTop: "4px solid var(--pub-ink-900)",
                  padding: "28px 26px",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                }}
              >
                <div>
                  <div className="pub-mono" style={{ fontSize: "0.7rem", fontWeight: 700, color: "var(--pub-teal-700)" }}>
                    {item.code}
                  </div>
                  <h3 style={{ margin: "10px 0 10px 0", fontSize: "1.14rem", fontWeight: 700 }}>
                    {item.title}
                  </h3>
                  <p style={{ margin: 0, fontSize: "0.9rem", color: "var(--pub-ink-700)" }}>
                    {item.before}
                    <mark className="pub-hl-light">{item.highlight}</mark>
                    {item.after}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* =====================================================================
          SECTION B — WHAT IS INFRA SCAN? (100%-FILLED 3+3+1 SYMMETRICAL MATRIX)
          ===================================================================== */}
      <section id="platform" style={{ backgroundColor: "var(--pub-graphite-900)", color: "#f8fafc", padding: "88px 0", borderBottom: "1px solid rgba(255,255,255,0.1)" }}>
        <div className="pub-container pub-reveal">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: "24px", flexWrap: "wrap" }}>
            <div style={{ maxWidth: "44rem" }}>
              <div className="pub-eyebrow pub-eyebrow-dark">
                <span className="pub-eyebrow-dot" />
                SECTION B // INTEGRATED SYSTEM ARCHITECTURE
              </div>
              <h2 style={{ margin: "14px 0 0 0", fontSize: "clamp(1.75rem, 3vw, 2.5rem)", fontWeight: 700, lineHeight: 1.15 }}>
                One intelligence platform. A complete infrastructure perspective.
              </h2>
            </div>
            <p style={{ margin: 0, maxWidth: "28rem", fontSize: "0.92rem", color: "#cbd5e1" }}>
              Every operational module is connected—unifying{" "}
              <mark className="pub-hl-dark">field capture, calibrated metrology, and spatial triage</mark>{" "}
              into a single institutional record.
            </p>
          </div>

          {/* Symmetrical 3-Column Grid (Row 1: Nodes 01-03, Row 2: Nodes 04-06, Row 3: Full-Width Node 07) */}
          <div className="pub-grid-3col" style={{ marginTop: "42px" }}>
            {PLATFORM_PILLARS.map((node) => (
              <div
                key={node.step}
                className={`pub-card-dark ${node.fullSpan ? "pub-arch-node-full" : ""}`}
                style={{
                  padding: node.fullSpan ? "26px 30px" : "26px 24px",
                  display: "flex",
                  flexDirection: node.fullSpan ? "row" : "column",
                  alignItems: node.fullSpan ? "center" : "stretch",
                  justifyContent: "space-between",
                  flexWrap: "wrap",
                  gap: "16px",
                }}
              >
                <div style={{ flex: "1 1 20rem" }}>
                  <div className="pub-mono" style={{ fontSize: "0.72rem", fontWeight: 700, color: "#2dd4bf" }}>
                    NODE {node.step}
                  </div>
                  <h3 style={{ margin: "8px 0 8px 0", fontSize: "1.08rem", fontWeight: 700, color: "#f8fafc" }}>
                    {node.title}
                  </h3>
                  <p style={{ margin: 0, fontSize: "0.88rem", color: "#cbd5e1" }}>
                    {node.before}
                    <mark className="pub-hl-dark">{node.highlight}</mark>
                    {node.after}
                  </p>
                </div>

                <div
                  className="pub-mono"
                  style={{
                    fontSize: "0.68rem",
                    color: "#2dd4bf",
                    padding: "5px 12px",
                    borderRadius: "9999px",
                    backgroundColor: "rgba(45, 212, 191, 0.08)",
                    border: "1px solid rgba(45, 212, 191, 0.25)",
                    alignSelf: node.fullSpan ? "center" : "flex-start",
                  }}
                >
                  CONNECTED TELEMETRY &rarr;
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* =====================================================================
          SECTION C — CORE CAPABILITIES (ROUNDED FLOATING TIERS + HIGHLIGHTS)
          ===================================================================== */}
      <section id="capabilities" className="pub-grid-ivory" style={{ padding: "88px 0", borderBottom: "1px solid var(--pub-ivory-300)" }}>
        <div className="pub-container pub-reveal">
          <div style={{ maxWidth: "46rem" }}>
            <div className="pub-eyebrow">
              <span className="pub-eyebrow-dot" />
              SECTION C // CORE PLATFORM CAPABILITIES
            </div>
            <h2 style={{ margin: "14px 0 0 0", fontSize: "clamp(1.75rem, 3vw, 2.5rem)", fontWeight: 700, lineHeight: 1.15 }}>
              Engineered for every layer of structural assessment.
            </h2>
          </div>

          {/* Band 1: 2 Symmetrical Rounded Feature Panels */}
          <div className="pub-grid-2col" style={{ marginTop: "40px" }}>
            <div className="pub-card-dark" style={{ padding: "32px", borderLeft: "5px solid #2dd4bf" }}>
              <div className="pub-mono" style={{ fontSize: "0.72rem", color: "#2dd4bf", fontWeight: 700 }}>
                01 // INTELLIGENT INSPECTIONS
              </div>
              <h3 style={{ margin: "10px 0 12px 0", fontSize: "1.32rem", fontWeight: 700, color: "#f8fafc" }}>
                Automated Visual Defect Detection &amp; Evidence Management
              </h3>
              <p style={{ margin: "0 0 18px 0", fontSize: "0.9rem", color: "#cbd5e1" }}>
                Ingest still captures and corridor video surveys directly against registered assets with{" "}
                <mark className="pub-hl-dark">automated distress localization and session history</mark>.
              </p>
              <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "0.86rem", color: "#e2e8f0", display: "flex", flexDirection: "column", gap: "6px" }}>
                <li>Image and video inspection evidence ingestion</li>
                <li>Automated visual defect identification and bounding localization</li>
                <li>Longitudinal inspection history and baseline comparison</li>
              </ul>
            </div>

            <div className="pub-card-light" style={{ padding: "32px", borderLeft: "5px solid var(--pub-teal-700)" }}>
              <div className="pub-mono" style={{ fontSize: "0.72rem", color: "var(--pub-teal-700)", fontWeight: 700 }}>
                02 // ENGINEERING ASSESSMENT
              </div>
              <h3 style={{ margin: "10px 0 12px 0", fontSize: "1.32rem", fontWeight: 700 }}>
                Standardized Condition Scoring &amp; Certified Sign-Off
              </h3>
              <p style={{ margin: "0 0 18px 0", fontSize: "0.9rem", color: "var(--pub-ink-700)" }}>
                Translate detected surface distress into{" "}
                <mark className="pub-hl-light">standardized PCI and BCI condition assessments</mark>{" "}
                backed by mandatory engineering review safeguards.
              </p>
              <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "0.86rem", color: "var(--pub-ink-900)", display: "flex", flexDirection: "column", gap: "6px" }}>
                <li>Structural condition indicators with PCI and BCI classification</li>
                <li>Defect severity analysis and intervention recommendations</li>
                <li>Role-gated engineering review, sign-off, and audit reports</li>
              </ul>
            </div>
          </div>

          {/* Band 2: 2 Symmetrical Technical Cards */}
          <div className="pub-grid-2col" style={{ marginTop: "22px" }}>
            <div className="pub-card-light" style={{ padding: "28px" }}>
              <div className="pub-mono" style={{ fontSize: "0.72rem", color: "var(--pub-teal-700)", fontWeight: 700 }}>
                03 // PRECISION METROLOGY
              </div>
              <h3 style={{ margin: "8px 0 10px 0", fontSize: "1.18rem", fontWeight: 700 }}>
                Calibrated Crack-Width &amp; Geometry Analysis
              </h3>
              <p style={{ margin: "0 0 14px 0", fontSize: "0.88rem", color: "var(--pub-ink-700)" }}>
                Measure pixel-level spans,{" "}
                <mark className="pub-hl-light">calibrated millimetre crack widths and aperture profiles</mark>, centerline lengths, and orientation angles with explicit scale transparency.
              </p>
              <div className="pub-mono" style={{ fontSize: "0.7rem", color: "var(--pub-ink-500)" }}>
                PIXEL RULER • APERTURE PROFILING • CALIBRATION STATUS
              </div>
            </div>

            <div className="pub-card-light" style={{ padding: "28px" }}>
              <div className="pub-mono" style={{ fontSize: "0.72rem", color: "var(--pub-teal-700)", fontWeight: 700 }}>
                04 // VISUAL EXPLAINABILITY
              </div>
              <h3 style={{ margin: "8px 0 10px 0", fontSize: "1.18rem", fontWeight: 700 }}>
                Diagnostic Overlays &amp; Transparent Attention Maps
              </h3>
              <p style={{ margin: "0 0 14px 0", fontSize: "0.88rem", color: "var(--pub-ink-700)" }}>
                Switch seamlessly between raw capture, defect overlays,{" "}
                <mark className="pub-hl-light">segmentation masks, and visual attention heatmaps</mark>{" "}
                to verify how structural findings were derived.
              </p>
              <div className="pub-mono" style={{ fontSize: "0.7rem", color: "var(--pub-ink-500)" }}>
                SEGMENTATION MASKS • SALIENCY OVERLAYS • DIAGNOSTICS
              </div>
            </div>
          </div>

          {/* Band 3: 3 Symmetrical Operational Command Cards */}
          <div className="pub-grid-3col" style={{ marginTop: "22px" }}>
            <div className="pub-card-ivory-soft" style={{ padding: "26px" }}>
              <div className="pub-mono" style={{ fontSize: "0.72rem", color: "var(--pub-teal-700)", fontWeight: 700 }}>
                05 // GEOSPATIAL INTELLIGENCE
              </div>
              <h3 style={{ margin: "8px 0 8px 0", fontSize: "1.1rem", fontWeight: 700 }}>
                Spatial Asset &amp; Condition Mapping
              </h3>
              <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--pub-ink-700)" }}>
                Visualize registered assets geographically,{" "}
                <mark className="pub-hl-light">filter by condition rating or coverage</mark>, and jump directly from map markers into engineering assessment.
              </p>
            </div>

            <div className="pub-card-ivory-soft" style={{ padding: "26px" }}>
              <div className="pub-mono" style={{ fontSize: "0.72rem", color: "var(--pub-teal-700)", fontWeight: 700 }}>
                06 // MAINTENANCE INTELLIGENCE
              </div>
              <h3 style={{ margin: "8px 0 8px 0", fontSize: "1.1rem", fontWeight: 700 }}>
                Prioritized Rehabilitation Planning
              </h3>
              <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--pub-ink-700)" }}>
                Rank assets by structural urgency,{" "}
                <mark className="pub-hl-light">review intervention prescriptions and expenditure</mark>, and manage engineering work orders.
              </p>
            </div>

            <div className="pub-card-ivory-soft" style={{ padding: "26px" }}>
              <div className="pub-mono" style={{ fontSize: "0.72rem", color: "var(--pub-teal-700)", fontWeight: 700 }}>
                07 // OPERATIONAL ALERTING
              </div>
              <h3 style={{ margin: "8px 0 8px 0", fontSize: "1.1rem", fontWeight: 700 }}>
                Severity-Based Hazard Notifications
              </h3>
              <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--pub-ink-700)" }}>
                Track critical structural alerts and review warnings with{" "}
                <mark className="pub-hl-light">auditable acknowledgment workflows</mark>{" "}
                and direct asset navigation.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* =====================================================================
          SECTION D — HOW IT WORKS (ROUNDED INTERACTIVE 7-STAGE PIPELINE)
          ===================================================================== */}
      <section id="workflow" style={{ backgroundColor: "var(--pub-graphite-950)", color: "#f8fafc", padding: "88px 0", borderBottom: "1px solid rgba(255,255,255,0.1)" }}>
        <div className="pub-container pub-reveal">
          <div style={{ maxWidth: "46rem" }}>
            <div className="pub-eyebrow pub-eyebrow-dark">
              <span className="pub-eyebrow-dot" />
              SECTION D // END-TO-END OPERATIONAL WORKFLOW
            </div>
            <h2 style={{ margin: "14px 0 0 0", fontSize: "clamp(1.75rem, 3vw, 2.5rem)", fontWeight: 700, lineHeight: 1.15 }}>
              From field capture to defensible maintenance decisions.
            </h2>
            <p style={{ margin: "14px 0 0 0", fontSize: "0.95rem", color: "#94a3b8" }}>
              Select any stage in the INFRA SCAN workflow to inspect how raw visual observations become{" "}
              <mark className="pub-hl-dark">structured engineering intelligence</mark>.
            </p>
          </div>

          <div
            style={{
              marginTop: "40px",
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(290px, 1fr))",
              gap: "28px",
              alignItems: "start",
            }}
          >
            <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
              {WORKFLOW_STEPS.map((step, idx) => {
                const isActive = idx === activeWorkflowIdx;
                return (
                  <button
                    key={step.id}
                    type="button"
                    onClick={() => setActiveWorkflowIdx(idx)}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: "12px",
                      padding: "13px 18px",
                      borderRadius: "14px",
                      backgroundColor: isActive ? "#161f2c" : "rgba(255,255,255,0.03)",
                      border: isActive ? "1px solid #2dd4bf" : "1px solid rgba(255,255,255,0.1)",
                      borderLeftWidth: isActive ? "5px" : "1px",
                      color: isActive ? "#ffffff" : "#94a3b8",
                      textAlign: "left",
                      cursor: "pointer",
                      transition: "all 160ms ease",
                    }}
                  >
                    <span className="pub-mono" style={{ fontSize: "0.78rem", fontWeight: 700, letterSpacing: "0.06em" }}>
                      {step.label}
                    </span>
                    <span className="pub-mono" style={{ fontSize: "0.68rem", color: isActive ? "#2dd4bf" : "#64748b" }}>
                      {step.index}
                    </span>
                  </button>
                );
              })}
            </div>

            <div
              className="pub-card-dark"
              style={{
                padding: "32px",
                display: "flex",
                flexDirection: "column",
                gap: "18px",
              }}
            >
              <div className="pub-mono" style={{ fontSize: "0.74rem", fontWeight: 700, color: "#2dd4bf" }}>
                {selectedStage.index} // {selectedStage.label}
              </div>

              <h3 style={{ margin: 0, fontSize: "1.45rem", fontWeight: 700, color: "#f8fafc" }}>
                {selectedStage.label}
              </h3>

              <p style={{ margin: 0, fontSize: "0.96rem", lineHeight: 1.65, color: "#cbd5e1" }}>
                {selectedStage.summary}
              </p>

              <div
                style={{
                  padding: "16px 18px",
                  borderRadius: "14px",
                  backgroundColor: "#0b1017",
                  border: "1px solid rgba(45, 212, 191, 0.22)",
                  borderLeft: "4px solid #2dd4bf",
                  fontSize: "0.86rem",
                  color: "#e2e8f0",
                }}
              >
                <div className="pub-mono" style={{ fontSize: "0.68rem", color: "#2dd4bf", marginBottom: "4px" }}>
                  VERIFIED WORKFLOW OUTPUT
                </div>
                {selectedStage.output}
              </div>

              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingTop: "8px", gap: "10px" }}>
                <button
                  type="button"
                  disabled={activeWorkflowIdx === 0}
                  onClick={() => setActiveWorkflowIdx((i) => Math.max(0, i - 1))}
                  className="pub-btn-secondary-dark"
                  style={{ padding: "9px 16px", fontSize: "0.78rem", opacity: activeWorkflowIdx === 0 ? 0.45 : 1 }}
                >
                  &larr; Previous Stage
                </button>
                <button
                  type="button"
                  disabled={activeWorkflowIdx === WORKFLOW_STEPS.length - 1}
                  onClick={() => setActiveWorkflowIdx((i) => Math.min(WORKFLOW_STEPS.length - 1, i + 1))}
                  className="pub-btn-primary"
                  style={{ padding: "9px 16px", fontSize: "0.78rem", opacity: activeWorkflowIdx === WORKFLOW_STEPS.length - 1 ? 0.45 : 1 }}
                >
                  Next Stage &rarr;
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* =====================================================================
          SECTION E — WHO IT SERVES (SYMMETRICAL 3×2 FLOATING MATRIX — ZERO GAPS)
          ===================================================================== */}
      <section id="stakeholders" style={{ backgroundColor: "var(--pub-ivory-100)", padding: "88px 0", borderBottom: "1px solid var(--pub-ivory-300)" }}>
        <div className="pub-container pub-reveal">
          <div style={{ maxWidth: "46rem" }}>
            <div className="pub-eyebrow">
              <span className="pub-eyebrow-dot" />
              SECTION E // STAKEHOLDER ROLES &amp; INSTITUTIONS
            </div>
            <h2 style={{ margin: "14px 0 0 0", fontSize: "clamp(1.75rem, 3vw, 2.5rem)", fontWeight: 700, lineHeight: 1.15 }}>
              Built for the professionals accountable for public infrastructure.
            </h2>
          </div>

          <div className="pub-grid-3col" style={{ marginTop: "42px" }}>
            {STAKEHOLDERS.map((s) => (
              <div
                key={s.role}
                className="pub-card-light"
                style={{
                  padding: "26px 24px",
                  display: "flex",
                  flexDirection: "column",
                  gap: "10px",
                }}
              >
                <div className="pub-mono" style={{ fontSize: "0.68rem", fontWeight: 700, color: "var(--pub-teal-700)", textTransform: "uppercase" }}>
                  {s.focus}
                </div>
                <h3 style={{ margin: 0, fontSize: "1.12rem", fontWeight: 700, color: "var(--pub-ink-900)" }}>
                  {s.role}
                </h3>
                <p style={{ margin: 0, fontSize: "0.88rem", color: "var(--pub-ink-700)" }}>
                  {s.before}
                  <mark className="pub-hl-light">{s.highlight}</mark>
                  {s.after}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* =====================================================================
          SECTION F — WHY INFRA SCAN? (ROUNDED COMPARISON CONTAINER)
          ===================================================================== */}
      <section id="differentiators" style={{ backgroundColor: "var(--pub-ivory-200)", padding: "88px 0", borderBottom: "1px solid var(--pub-ivory-300)" }}>
        <div className="pub-container pub-reveal">
          <div style={{ maxWidth: "46rem" }}>
            <div className="pub-eyebrow">
              <span className="pub-eyebrow-dot" />
              SECTION F // PLATFORM DIFFERENTIATION
            </div>
            <h2 style={{ margin: "14px 0 0 0", fontSize: "clamp(1.75rem, 3vw, 2.5rem)", fontWeight: 700, lineHeight: 1.15 }}>
              Replacing disconnected inspection workflows with unified structural intelligence.
            </h2>
          </div>

          <div
            style={{
              marginTop: "38px",
              overflowX: "auto",
              borderRadius: "18px",
              border: "1px solid var(--pub-ivory-300)",
              backgroundColor: "#ffffff",
              boxShadow: "0 12px 30px rgba(17, 22, 29, 0.06)",
            }}
          >
            <table style={{ width: "100%", borderCollapse: "collapse", textAlign: "left", fontSize: "0.88rem" }}>
              <thead>
                <tr style={{ backgroundColor: "var(--pub-graphite-900)", color: "#f8fafc" }}>
                  <th style={{ padding: "16px 20px", width: "22%" }}>Operational Dimension</th>
                  <th style={{ padding: "16px 20px", width: "39%", color: "#94a3b8" }}>Fragmented Traditional Workflow</th>
                  <th style={{ padding: "16px 20px", width: "39%", color: "#2dd4bf" }}>INFRA SCAN Integrated Platform</th>
                </tr>
              </thead>
              <tbody>
                {WORKFLOW_COMPARISON.map((row) => (
                  <tr key={row.dimension} style={{ borderBottom: "1px solid var(--pub-ivory-300)" }}>
                    <td style={{ padding: "16px 20px", fontWeight: 700, color: "var(--pub-ink-900)" }}>
                      {row.dimension}
                    </td>
                    <td style={{ padding: "16px 20px", color: "var(--pub-ink-500)" }}>
                      {row.traditional}
                    </td>
                    <td style={{ padding: "16px 20px", fontWeight: 600, color: "var(--pub-ink-900)", backgroundColor: "rgba(15, 118, 110, 0.05)" }}>
                      {row.infrascan}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* =====================================================================
          SECTION G — THE BIGGER PURPOSE
          ===================================================================== */}
      <section style={{ backgroundColor: "var(--pub-graphite-900)", color: "#f8fafc", padding: "88px 0", borderBottom: "1px solid rgba(255,255,255,0.1)" }}>
        <div className="pub-container pub-reveal" style={{ maxWidth: "54rem", textAlign: "center" }}>
          <div className="pub-eyebrow pub-eyebrow-dark" style={{ justifyContent: "center" }}>
            <span className="pub-eyebrow-dot" />
            SECTION G // INSTITUTIONAL STEWARDSHIP
          </div>
          <h2 style={{ margin: "16px 0 0 0", fontSize: "clamp(1.85rem, 3.2vw, 2.75rem)", fontWeight: 700, lineHeight: 1.15 }}>
            Better infrastructure decisions begin with better infrastructure intelligence.
          </h2>
          <p style={{ margin: "20px auto 0 auto", fontSize: "1.02rem", lineHeight: 1.72, color: "#cbd5e1", maxWidth: "44rem" }}>
            Public safety and economic resilience depend on reliable bridges, highways, tunnels, and civic structures. By uniting systematic visual inspection,{" "}
            <mark className="pub-hl-dark">calibrated metrology, geospatial visibility, and accountable engineering review</mark>, INFRA SCAN helps authorities steward critical assets with clarity and rigor.
          </p>
        </div>
      </section>

      {/* =====================================================================
          SECTION H — FINAL CALL TO ACTION (ROUNDED FLOATING PANEL)
          ===================================================================== */}
      <section className="pub-grid-ivory" style={{ padding: "88px 0", borderBottom: "1px solid var(--pub-ivory-300)" }}>
        <div className="pub-container pub-reveal">
          <div
            style={{
              backgroundColor: "var(--pub-graphite-950)",
              color: "#f8fafc",
              padding: "52px 42px",
              borderRadius: "22px",
              border: "1px solid rgba(45, 212, 191, 0.34)",
              boxShadow: "0 24px 54px rgba(9, 13, 18, 0.24)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: "28px",
              flexWrap: "wrap",
            }}
          >
            <div style={{ maxWidth: "40rem" }}>
              <div className="pub-eyebrow pub-eyebrow-dark">
                <span className="pub-eyebrow-dot" />
                WORKSTATION ACCESS
              </div>
              <h2 style={{ margin: "12px 0 0 0", fontSize: "clamp(1.65rem, 2.8vw, 2.3rem)", fontWeight: 700, lineHeight: 1.15 }}>
                The infrastructure of tomorrow deserves the intelligence of tomorrow.
              </h2>
              <p style={{ margin: "12px 0 0 0", fontSize: "0.94rem", color: "#94a3b8" }}>
                Sign in to your operational workstation or register an institutional engineering role to begin.
              </p>
            </div>

            <div style={{ display: "flex", gap: "12px", flexWrap: "wrap" }}>
              <button type="button" onClick={onSignIn} className="pub-btn-primary">
                Access INFRA SCAN &rarr;
              </button>
              <button type="button" onClick={onRegister} className="pub-btn-secondary-dark">
                Create an Account
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* =====================================================================
          SECTION I — INSTITUTIONAL FOOTER
          ===================================================================== */}
      <footer style={{ backgroundColor: "var(--pub-graphite-950)", color: "#94a3b8", padding: "54px 0 36px" }}>
        <div className="pub-container">
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
              gap: "32px",
              paddingBottom: "36px",
              borderBottom: "1px solid rgba(255,255,255,0.1)",
            }}
          >
            <div>
              <div style={{ fontSize: "1.05rem", fontWeight: 800, letterSpacing: "0.08em", color: "#f8fafc" }}>
                INFRA<span style={{ color: "#2dd4bf" }}>SCAN</span>
              </div>
              <p style={{ margin: "10px 0 0 0", fontSize: "0.84rem", lineHeight: 1.6 }}>
                Civil infrastructure inspection, structural condition assessment, digital metrology, and geospatial maintenance intelligence platform.
              </p>
            </div>

            <div>
              <div className="pub-mono" style={{ fontSize: "0.72rem", fontWeight: 700, color: "#f8fafc", marginBottom: "10px" }}>
                PLATFORM NAVIGATION
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "6px", fontSize: "0.84rem" }}>
                <a href="#problem" className="pub-nav-link">The Problem</a>
                <a href="#platform" className="pub-nav-link">Platform Overview</a>
                <a href="#capabilities" className="pub-nav-link">Core Capabilities</a>
                <a href="#workflow" className="pub-nav-link">How It Works</a>
                <a href="#stakeholders" className="pub-nav-link">Who It Serves</a>
              </div>
            </div>

            <div>
              <div className="pub-mono" style={{ fontSize: "0.72rem", fontWeight: 700, color: "#f8fafc", marginBottom: "10px" }}>
                CORE CAPABILITIES
              </div>
              <ul style={{ margin: 0, paddingLeft: "16px", fontSize: "0.84rem", display: "flex", flexDirection: "column", gap: "6px" }}>
                <li>Intelligent Visual Inspection</li>
                <li>PCI &amp; BCI Structural Assessment</li>
                <li>Calibrated Crack Metrology</li>
                <li>Geospatial Asset Intelligence</li>
                <li>Maintenance Prioritization</li>
              </ul>
            </div>

            <div>
              <div className="pub-mono" style={{ fontSize: "0.72rem", fontWeight: 700, color: "#f8fafc", marginBottom: "10px" }}>
                WORKSPACE ACCESS
              </div>
              <p style={{ margin: "0 0 12px 0", fontSize: "0.84rem" }}>
                Authorized access for Field Inspectors, Civil Engineers, Infrastructure Managers, and Administrators.
              </p>
              <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                <button type="button" onClick={onSignIn} className="pub-btn-secondary-dark" style={{ padding: "8px 14px", fontSize: "0.76rem", borderRadius: "10px" }}>
                  Sign In
                </button>
                <button type="button" onClick={onRegister} className="pub-btn-primary" style={{ padding: "8px 14px", fontSize: "0.76rem", borderRadius: "10px" }}>
                  Register
                </button>
              </div>
            </div>
          </div>

          <div
            style={{
              paddingTop: "22px",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: "12px",
              flexWrap: "wrap",
              fontSize: "0.78rem",
            }}
          >
            <span>&copy; 2026 INFRA SCAN. All Rights Reserved.</span>
            <span className="pub-mono" style={{ fontSize: "0.72rem" }}>
              CIVIL INFRASTRUCTURE INTELLIGENCE PLATFORM
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default PublicLandingPage;
