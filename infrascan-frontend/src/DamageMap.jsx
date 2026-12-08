import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// Fix default Leaflet icon paths in Vite bundling
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png",
  iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png",
  shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png",
});

export default function DamageMap({ onSelectAsset, onSelectMaintenance }) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersLayerRef = useRef(null);
  const rawFeaturesRef = useRef([]);

  const [activeFilter, setActiveFilter] = useState("all");
  const [assetCount, setAssetCount] = useState(0);

  const renderMarkers = (features, filter) => {
    if (!markersLayerRef.current || !mapInstanceRef.current) return;
    markersLayerRef.current.clearLayers();

    const bounds = [];

    features.forEach((feature) => {
      const [lng, lat] = feature.geometry.coordinates;
      const prop = feature.properties;

      if (filter === "critical" && prop.condition_score >= 40) return;
      if (filter === "fair" && (prop.condition_score < 40 || prop.condition_score >= 70)) return;
      if (filter === "sound" && prop.condition_score < 70) return;

      bounds.push([lat, lng]);

      const customIcon = L.divIcon({
        className: "custom-gis-pin",
        html: `
          <div style="
            background: ${prop.pin_color};
            width: 32px;
            height: 32px;
            border-radius: 50% 50% 50% 0;
            transform: rotate(-45deg);
            display: flex;
            align-items: center;
            justify-content: center;
            border: 2px solid #ffffff;
            box-shadow: 0 6px 16px rgba(0, 0, 0, 0.45);
            cursor: pointer;
            transition: transform 0.15s ease;
          ">
            <span style="
              transform: rotate(45deg);
              font-size: 11px;
              font-weight: 900;
              color: #ffffff;
              font-family: 'Inter', sans-serif;
            ">${Math.round(prop.condition_score)}</span>
          </div>
        `,
        iconSize: [32, 32],
        iconAnchor: [16, 32],
        popupAnchor: [0, -34],
      });

      const marker = L.marker([lat, lng], { icon: customIcon });

      const popupHtml = `
        <div style="font-family: 'Inter', sans-serif; min-width: 250px; color: #f8fafc; background: #0f172a; padding: 16px; border-radius: 14px; border: 1px solid #273553; box-shadow: 0 10px 25px rgba(0,0,0,0.5);">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px;">
            <h3 style="margin: 0; font-size: 14.5px; font-weight: 800; color: #f8fafc;">
              ${prop.name}
            </h3>
            <span style="background: rgba(13, 148, 136, 0.2); color: #14b8a6; border: 1px solid rgba(13, 148, 136, 0.4); font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 999px;">
              ${prop.asset_type}
            </span>
          </div>

          <div style="font-size: 11px; color: #94a3b8; margin-bottom: 12px;">
            Asset Code: <strong style="color: #cbd5e1;">${prop.asset_code}</strong>
          </div>

          <div style="background: #1e293b; padding: 12px; border-radius: 10px; margin-bottom: 12px; border: 1px solid #334155;">
            <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px;">
              <span style="font-size: 11px; color: #94a3b8; text-transform: uppercase; font-weight: 700;">Condition Index:</span>
              <strong style="color: ${prop.pin_color}; font-size: 16px; font-weight: 900;">${prop.condition_score} / 100</strong>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 11.5px; color: #cbd5e1; margin-bottom: 4px;">
              <span>Rating:</span>
              <strong style="color: ${prop.pin_color};">${prop.rating}</strong>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 11.5px; color: #cbd5e1; margin-bottom: 4px;">
              <span>Logged Distress:</span>
              <strong>${prop.total_defects_logged} defects</strong>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 11.5px; color: #cbd5e1;">
              <span>Worst Severity:</span>
              <strong style="color: ${prop.worst_severity === 'Critical' ? '#ef4444' : '#f59e0b'};">${prop.worst_severity}</strong>
            </div>
          </div>

          <div style="font-size: 11px; color: #64748b; margin-bottom: 14px;">
            📍 ${prop.address || "Geo-referenced WGS84"}
          </div>

          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
            <button
              id="btn-inspect-${prop.asset_id}"
              style="
                background: #0d9488;
                color: #ffffff;
                border: none;
                padding: 8px 12px;
                border-radius: 8px;
                cursor: pointer;
                font-weight: 700;
                font-size: 11.5px;
                font-family: 'Inter', sans-serif;
                transition: background 0.15s;
              "
            >
              Inspect &rarr;
            </button>
            <button
              id="btn-maint-${prop.asset_id}"
              style="
                background: #1e293b;
                color: #f8fafc;
                border: 1px solid #475569;
                padding: 8px 12px;
                border-radius: 8px;
                cursor: pointer;
                font-weight: 700;
                font-size: 11.5px;
                font-family: 'Inter', sans-serif;
                transition: background 0.15s;
              "
            >
              Maintenance
            </button>
          </div>
        </div>
      `;

      marker.bindPopup(popupHtml, { className: "custom-leaflet-popup" });

      marker.on("popupopen", () => {
        const btnInspect = document.getElementById(`btn-inspect-${prop.asset_id}`);
        if (btnInspect && onSelectAsset) {
          btnInspect.onclick = () => onSelectAsset(prop.asset_id);
        }
        const btnMaint = document.getElementById(`btn-maint-${prop.asset_id}`);
        if (btnMaint && onSelectMaintenance) {
          btnMaint.onclick = () => onSelectMaintenance(prop.asset_id);
        }
      });

      markersLayerRef.current.addLayer(marker);
    });

    if (bounds.length > 0 && mapInstanceRef.current) {
      mapInstanceRef.current.fitBounds(bounds, { padding: [50, 50], maxZoom: 12 });
    }
  };

  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        zoomControl: true,
        attributionControl: false
      }).setView([20.5937, 78.9629], 5);

      // OpenStreetMap open raster tiles (no API key required)
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
      }).addTo(map);

      markersLayerRef.current = L.layerGroup().addTo(map);
      mapInstanceRef.current = map;
    }

    fetch(`${(import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/+$/, "")}/api/gis/infrastructure-map`)
      .then((res) => res.json())
      .then((geoData) => {
        rawFeaturesRef.current = geoData.features || [];
        setAssetCount(rawFeaturesRef.current.length);
        renderMarkers(rawFeaturesRef.current, activeFilter);

        setTimeout(() => {
          if (mapInstanceRef.current) {
            mapInstanceRef.current.invalidateSize();
          }
        }, 200);
      })
      .catch((err) => console.error("Failed to load GIS damage map data:", err));
  }, []);

  const handleFilterChange = (filter) => {
    setActiveFilter(filter);
    renderMarkers(rawFeaturesRef.current, filter);
  };

  return (
    <div style={{ position: "relative", width: "100%", height: "580px", borderRadius: "18px", overflow: "hidden", border: "1px solid var(--border-card)", boxShadow: "var(--card-shadow)" }}>
      {/* Interactive Filter Strip with Rounded Corners */}
      <div style={{
        position: "absolute",
        top: "16px",
        left: "16px",
        zIndex: 1000,
        background: "rgba(11, 19, 37, 0.92)",
        backdropFilter: "blur(10px)",
        WebkitBackdropFilter: "blur(10px)",
        padding: "8px 12px",
        borderRadius: "14px",
        border: "1px solid var(--border-card)",
        display: "flex",
        gap: "6px",
        alignItems: "center",
        boxShadow: "0 6px 18px rgba(0,0,0,0.3)"
      }}>
        <span style={{ fontSize: "11px", fontWeight: "700", color: "var(--text-dim)", textTransform: "uppercase", marginRight: "4px" }}>
          Filter:
        </span>
        <button
          className={`layer-btn ${activeFilter === "all" ? "active" : ""}`}
          style={{ padding: "5px 12px", fontSize: "11.5px", borderRadius: "8px" }}
          onClick={() => handleFilterChange("all")}
        >
          All ({assetCount})
        </button>
        <button
          className={`layer-btn ${activeFilter === "critical" ? "active" : ""}`}
          style={{ padding: "5px 12px", fontSize: "11.5px", borderRadius: "8px", borderColor: "var(--status-critical)", color: activeFilter === "critical" ? "#ffffff" : "var(--status-critical)" }}
          onClick={() => handleFilterChange("critical")}
        >
          Critical (&lt;40)
        </button>
        <button
          className={`layer-btn ${activeFilter === "fair" ? "active" : ""}`}
          style={{ padding: "5px 12px", fontSize: "11.5px", borderRadius: "8px", borderColor: "var(--status-fair)", color: activeFilter === "fair" ? "#ffffff" : "var(--status-fair)" }}
          onClick={() => handleFilterChange("fair")}
        >
          Fair/Poor (40-69)
        </button>
        <button
          className={`layer-btn ${activeFilter === "sound" ? "active" : ""}`}
          style={{ padding: "5px 12px", fontSize: "11.5px", borderRadius: "8px", borderColor: "var(--status-good)", color: activeFilter === "sound" ? "#ffffff" : "var(--status-good)" }}
          onClick={() => handleFilterChange("sound")}
        >
          Sound (70+)
        </button>
      </div>

      {/* Leaflet Map DOM Element */}
      <div ref={mapContainerRef} style={{ width: "100%", height: "100%" }} />

      {/* ASTM Legend Bar with Rounded Corners */}
      <div style={{
        position: "absolute",
        bottom: "16px",
        left: "16px",
        zIndex: 1000,
        background: "rgba(11, 19, 37, 0.92)",
        backdropFilter: "blur(10px)",
        WebkitBackdropFilter: "blur(10px)",
        padding: "12px 16px",
        borderRadius: "14px",
        border: "1px solid var(--border-card)",
        color: "#ffffff",
        fontSize: "11px",
        display: "flex",
        flexDirection: "column",
        gap: "4px",
        boxShadow: "0 6px 18px rgba(0,0,0,0.3)"
      }}>
        <strong style={{ fontSize: "10.5px", marginBottom: "2px", color: "var(--accent-teal-bright)", textTransform: "uppercase" }}>
          ASTM D6433 CONDITION INDEX
        </strong>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <span style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#10b981" }} />
          85–100: Good / Sound
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <span style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#38bdf8" }} />
          70–84: Satisfactory
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <span style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#f59e0b" }} />
          55–69: Fair
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <span style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#f97316" }} />
          40–54: Poor
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <span style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#ef4444" }} />
          &lt; 40: Critical Hazard
        </div>
      </div>
    </div>
  );
}