import React, { useState } from "react";

const INSPECTION_NODES = [
  {
    id: "deck",
    code: "ZONE 01 // 3D DECK PRISM",
    title: "Wearing Surface & Joint Metrology",
    finding: "Isometric surface mapping with calibrated crack-width aperture profiling.",
    indexTag: "PCI Condition Rating",
    cx: 245,
    cy: 215,
  },
  {
    id: "pylon",
    code: "ZONE 02 // 3D TOWER PYLON",
    title: "Vertical Pier & Concrete Cover",
    finding: "Multi-face spalling localization and structural distress severity classification.",
    indexTag: "BCI Structural Rating",
    cx: 355,
    cy: 118,
  },
  {
    id: "abutment",
    code: "ZONE 03 // 3D SUBSTRUCTURE",
    title: "Bearings & Foundation Caissons",
    finding: "Geospatial asset indexing linked directly to ranked rehabilitation actions.",
    indexTag: "Maintenance Triage",
    cx: 465,
    cy: 194,
  },
];

export function HeroVisualization() {
  const [activeNodeId, setActiveNodeId] = useState("deck");
  const activeNode =
    INSPECTION_NODES.find((n) => n.id === activeNodeId) || INSPECTION_NODES[0];

  return (
    <div className="pub-3d-stage-wrap">
      <div
        className="pub-3d-card-shell"
        style={{
          background: "linear-gradient(165deg, #131b26 0%, #0b1017 100%)",
          border: "1px solid rgba(45, 212, 191, 0.32)",
          boxShadow: "0 28px 65px rgba(0, 0, 0, 0.62)",
          overflow: "hidden",
        }}
      >
        {/* Symmetrical Floating Pill Header Bar */}
        <div
          className="pub-mono"
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
            flexWrap: "wrap",
            padding: "12px 18px",
            backgroundColor: "rgba(21, 28, 38, 0.9)",
            borderBottom: "1px solid rgba(255, 255, 255, 0.09)",
            fontSize: "0.68rem",
          }}
        >
          <span
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              padding: "4px 12px",
              borderRadius: "9999px",
              backgroundColor: "rgba(45, 212, 191, 0.14)",
              border: "1px solid rgba(45, 212, 191, 0.35)",
              color: "#2dd4bf",
              fontWeight: 700,
            }}
          >
            ● 3D STRUCTURAL DIGITAL TWIN
          </span>

          <span
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              padding: "4px 12px",
              borderRadius: "9999px",
              backgroundColor: "rgba(251, 191, 36, 0.14)",
              border: "1px solid rgba(251, 191, 36, 0.38)",
              color: "#fde68a",
              fontWeight: 700,
            }}
          >
            WGS84 • METROLOGY CALIBRATED
          </span>
        </div>

        {/* Interactive 3D Isometric Infrastructure Model */}
        <div style={{ position: "relative", padding: "10px 14px 4px 14px" }}>
          <svg
            viewBox="0 0 660 330"
            role="img"
            aria-label="3D isometric cable-stayed bridge structural twin with calibrated digital inspection overlays"
            style={{ width: "100%", height: "auto", display: "block" }}
          >
            <defs>
              <linearGradient id="isoDeckTop" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor="#1e293b" />
                <stop offset="100%" stopColor="#0f172a" />
              </linearGradient>
              <linearGradient id="isoPylonLight" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#334155" />
                <stop offset="100%" stopColor="#1e293b" />
              </linearGradient>
              <linearGradient id="isoPylonShadow" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#1e293b" />
                <stop offset="100%" stopColor="#090d12" />
              </linearGradient>
              <linearGradient id="isoScanPlane" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#2dd4bf" stopOpacity="0.02" />
                <stop offset="80%" stopColor="#2dd4bf" stopOpacity="0.22" />
                <stop offset="100%" stopColor="#2dd4bf" stopOpacity="0.72" />
              </linearGradient>
            </defs>

            {/* 3D Isometric Ground Reference Grid */}
            <g stroke="rgba(45, 212, 191, 0.11)" strokeWidth="1">
              <line x1="70" y1="265" x2="430" y2="85" />
              <line x1="120" y1="290" x2="480" y2="110" />
              <line x1="170" y1="315" x2="530" y2="135" />
              <line x1="220" y1="340" x2="580" y2="160" />

              <line x1="110" y1="245" x2="290" y2="335" />
              <line x1="210" y1="195" x2="390" y2="285" />
              <line x1="310" y1="145" x2="490" y2="235" />
              <line x1="410" y1="95" x2="590" y2="185" />
            </g>

            {/* 3D Substructure Foundation Caissons & Piers */}
            {[
              { x: 225, y: 235 },
              { x: 355, y: 170 },
              { x: 485, y: 105 },
            ].map((pier, idx) => (
              <g key={`caisson-${idx}`}>
                {/* 3D Caisson Base */}
                <polygon
                  points={`${pier.x - 28},${pier.y + 42} ${pier.x},${pier.y + 28} ${pier.x + 28},${pier.y + 42} ${pier.x},${pier.y + 56}`}
                  fill="#151c26"
                  stroke="#475569"
                  strokeWidth="1.2"
                />
                {/* 3D Pier Column Left Face */}
                <polygon
                  points={`${pier.x - 12},${pier.y} ${pier.x},${pier.y + 6} ${pier.x},${pier.y + 42} ${pier.x - 12},${pier.y + 36}`}
                  fill="url(#isoPylonLight)"
                  stroke="#64748b"
                  strokeWidth="1.2"
                />
                {/* 3D Pier Column Right Face */}
                <polygon
                  points={`${pier.x},${pier.y + 6} ${pier.x + 12},${pier.y} ${pier.x + 12},${pier.y + 36} ${pier.x},${pier.y + 42}`}
                  fill="url(#isoPylonShadow)"
                  stroke="#475569"
                  strokeWidth="1.2"
                />
              </g>
            ))}

            {/* 3D Extruded Bridge Deck Prism (Top Roadway + Side Girder Face) */}
            {/* Top Deck Surface */}
            <polygon
              points="76,266 534,37 578,59 120,288"
              fill="url(#isoDeckTop)"
              stroke="#cbd5e1"
              strokeWidth="1.5"
            />
            {/* Front Girder Depth Face */}
            <polygon
              points="76,266 120,288 120,302 76,280"
              fill="#0f172a"
              stroke="#64748b"
              strokeWidth="1.2"
            />
            {/* Side Girder Extrusion */}
            <polygon
              points="120,288 578,59 578,73 120,302"
              fill="#151c26"
              stroke="#94a3b8"
              strokeWidth="1.4"
            />
            {/* Centerline Deck Metrology Axis */}
            <line
              x1="98"
              y1="277"
              x2="556"
              y2="48"
              stroke="#2dd4bf"
              strokeWidth="1.4"
              strokeDasharray="6 4"
            />

            {/* 3D Twin-Face Tapered Pylon Tower 1 */}
            <g>
              <polygon
                points="214,218 223,82 228,85 225,223"
                fill="url(#isoPylonLight)"
                stroke="#cbd5e1"
                strokeWidth="1.4"
              />
              <polygon
                points="228,85 233,82 238,216 225,223"
                fill="url(#isoPylonShadow)"
                stroke="#94a3b8"
                strokeWidth="1.3"
              />
              {/* Stay Cables Tower 1 */}
              {[
                { dx: 135, dy: 258 },
                { dx: 165, dy: 243 },
                { dx: 195, dy: 228 },
                { dx: 260, dy: 196 },
                { dx: 290, dy: 181 },
              ].map((pt, i) => (
                <line
                  key={`t1c-${i}`}
                  x1="227"
                  y1={96 + (i % 3) * 10}
                  x2={pt.dx}
                  y2={pt.dy}
                  stroke="rgba(45, 212, 191, 0.45)"
                  strokeWidth="1.1"
                />
              ))}
            </g>

            {/* 3D Twin-Face Tapered Pylon Tower 2 */}
            <g>
              <polygon
                points="344,153 353,16 359,19 356,158"
                fill="url(#isoPylonLight)"
                stroke="#f8fafc"
                strokeWidth="1.5"
              />
              <polygon
                points="359,19 365,16 370,151 356,158"
                fill="url(#isoPylonShadow)"
                stroke="#cbd5e1"
                strokeWidth="1.4"
              />
              {/* Stay Cables Tower 2 */}
              {[
                { dx: 270, dy: 191 },
                { dx: 300, dy: 176 },
                { dx: 330, dy: 161 },
                { dx: 392, dy: 130 },
                { dx: 422, dy: 115 },
                { dx: 452, dy: 100 },
              ].map((pt, i) => (
                <line
                  key={`t2c-${i}`}
                  x1="358"
                  y1={28 + (i % 3) * 11}
                  x2={pt.dx}
                  y2={pt.dy}
                  stroke="rgba(45, 212, 191, 0.5)"
                  strokeWidth="1.15"
                />
              ))}
            </g>

            {/* Volumetric 3D Optical Scan Plane */}
            <g className="pub-iso-beam">
              <polygon
                points="115,235 165,210 215,235 165,260"
                fill="url(#isoScanPlane)"
                stroke="#2dd4bf"
                strokeWidth="1.5"
              />
              <line x1="165" y1="140" x2="165" y2="260" stroke="#2dd4bf" strokeWidth="1.2" strokeDasharray="3 3" />
            </g>

            {/* Floating 3D Callout Annotation */}
            <g transform="translate(22, 24)">
              <rect
                x="0"
                y="0"
                width="178"
                height="48"
                rx="12"
                fill="rgba(15, 23, 42, 0.9)"
                stroke="rgba(251, 191, 36, 0.45)"
                strokeWidth="1.2"
              />
              <text x="12" y="19" fill="#fde68a" fontSize="9.5" fontWeight="700" fontFamily="monospace">
                ISOMETRIC 3D MODEL
              </text>
              <text x="12" y="35" fill="#cbd5e1" fontSize="8.8" fontFamily="monospace">
                DECK + PYLON + SUBSTRUCTURE
              </text>
            </g>

            {/* Interactive 3D Inspection Target Nodes */}
            {INSPECTION_NODES.map((node) => {
              const isSelected = node.id === activeNodeId;
              return (
                <g
                  key={node.id}
                  onClick={() => setActiveNodeId(node.id)}
                  style={{ cursor: "pointer" }}
                >
                  <circle
                    cx={node.cx}
                    cy={node.cy}
                    r={isSelected ? "15" : "10"}
                    fill={isSelected ? "rgba(45, 212, 191, 0.25)" : "rgba(15, 20, 28, 0.85)"}
                    stroke={isSelected ? "#2dd4bf" : "#94a3b8"}
                    strokeWidth="1.6"
                  />
                  <circle
                    cx={node.cx}
                    cy={node.cy}
                    r="4.5"
                    fill={isSelected ? "#2dd4bf" : "#f8fafc"}
                  />
                </g>
              );
            })}
          </svg>
        </div>

        {/* Rounded Interactive Node Selector & Readout Footer */}
        <div
          style={{
            backgroundColor: "#151c26",
            borderTop: "1px solid rgba(255, 255, 255, 0.1)",
            padding: "16px 18px",
            display: "flex",
            flexDirection: "column",
            gap: "12px",
          }}
        >
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: "8px" }}>
            {INSPECTION_NODES.map((n) => {
              const active = n.id === activeNodeId;
              return (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => setActiveNodeId(n.id)}
                  className="pub-mono"
                  style={{
                    padding: "7px 10px",
                    borderRadius: "10px",
                    fontSize: "0.66rem",
                    fontWeight: 700,
                    color: active ? "#090d12" : "#cbd5e1",
                    backgroundColor: active ? "#2dd4bf" : "#0f141c",
                    border: active ? "1px solid #2dd4bf" : "1px solid rgba(255,255,255,0.14)",
                    cursor: "pointer",
                    textAlign: "center",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                  }}
                >
                  {n.code}
                </button>
              );
            })}
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "12px", flexWrap: "wrap" }}>
            <div>
              <div style={{ fontSize: "0.9rem", fontWeight: 700, color: "#f8fafc" }}>
                {activeNode.title}
              </div>
              <div style={{ fontSize: "0.8rem", color: "#cbd5e1", marginTop: "2px" }}>
                {activeNode.finding}
              </div>
            </div>
            <span
              className="pub-mono"
              style={{
                fontSize: "0.68rem",
                padding: "5px 12px",
                borderRadius: "9999px",
                backgroundColor: "rgba(45, 212, 191, 0.14)",
                border: "1px solid rgba(45, 212, 191, 0.35)",
                color: "#2dd4bf",
                whiteSpace: "nowrap",
              }}
            >
              {activeNode.indexTag}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default HeroVisualization;
