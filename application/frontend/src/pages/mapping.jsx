import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from "react-leaflet";
import AppSidebar from "../components/AppSidebar";
import { MapPin, RefreshCw } from "lucide-react";
import api from "../api/api";
import "leaflet/dist/leaflet.css";
import "../index.css";

const statusColors = {
  Critical: "#b42332",
  High: "#e55335",
  Medium: "#d79211",
  Low: "#23865b",
  "Review Required": "#7555bd",
  "No recorded damage": "#427b67",
  "No inspection available": "#7a8798",
};

function FitMarkers({ markers }) {
  const map = useMap();
  useEffect(() => {
    if (!markers.length) return;
    const bounds = markers.map((marker) => [marker.latitude, marker.longitude]);
    if (bounds.length === 1) map.setView(bounds[0], 13);
    else map.fitBounds(bounds, { padding: [32, 32], maxZoom: 13 });
  }, [markers, map]);
  return null;
}

function formatDate(value) {
  if (!value) return "No inspection date";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "No inspection date" : date.toLocaleString("en-IN");
}

function MapInspectionPreview({ imageId }) {
  const [src, setSrc] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    let objectUrl;
    api.get(`/images/${imageId}/annotated`, { responseType: "blob", signal: controller.signal })
      .catch((err) => { if (controller.signal.aborted) throw err; return api.get(`/images/${imageId}/preview`, { responseType: "blob", signal: controller.signal }); })
      .then((response) => {
        if (controller.signal.aborted || !response.data?.size) return;
        objectUrl = URL.createObjectURL(response.data);
        setSrc(objectUrl);
      })
      .catch(() => { if (!controller.signal.aborted) setSrc(""); });
    return () => { controller.abort(); if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [imageId]);
  return src ? <img className="map-popup-preview" src={src} alt="Latest saved inspection, annotated when available" /> : null;
}

export default function DamageMap() {
  const navigate = useNavigate();
  const [data, setData] = useState({ markers: [], without_coordinates: [], filter_options: { assets: [], classifications: [], severities: [], inspection_statuses: [] }, counts: {} });
  const [filters, setFilters] = useState({ asset_id: "", classification: "", severity: "", inspection_status: "", start_date: "", end_date: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [tileError, setTileError] = useState(false);
  const onTileError = useCallback(() => setTileError(true), []);
  const onTileLoad = useCallback(() => setTileError(false), []);

  const loadMap = useCallback(async (values, signal) => {
    const params = Object.fromEntries(Object.entries(values).filter(([, value]) => value !== ""));
    try {
      const response = await api.get("/mapping/overview", { params, signal });
      if (!signal?.aborted) { setData(response.data); setError(""); }
    } catch (err) {
      if (!signal?.aborted) setError(err.response?.data?.detail || "Unable to load the infrastructure map.");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => loadMap({}, controller.signal), 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [loadMap]);

  function refreshMap(values) {
    setLoading(true);
    setError("");
    loadMap(values);
  }

  function updateFilter(key, value) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  function logout() {
    localStorage.removeItem("infrascan_token");
    localStorage.removeItem("infrascan_role");
    localStorage.removeItem("infrascan_permissions");
    navigate("/login", { replace: true });
  }

  const mapKey = data.markers.map((marker) => `${marker.asset_id}:${marker.latitude}:${marker.longitude}`).join("|");

  return (
    <div className="dashboard-layout history-page">
      <AppSidebar onLogout={logout} />

      <main className="dashboard-main history-main">
        <div className="page-container history-container feature-page">
            <header className="page-header">
              <div><p className="page-eyebrow">TASK 17 · GEOGRAPHIC VIEW</p><h1>Infrastructure Damage Map</h1><p className="page-description">Asset markers use only GPS coordinates saved on the asset record. No locations are inferred.</p></div>
              <button className="secondary-button" onClick={() => refreshMap(filters)} disabled={loading}><RefreshCw size={16} /> Refresh</button>
          </header>

          <section className="content-panel">
            <div className="feature-filter-grid">
              <label>Asset<select value={filters.asset_id} onChange={(event) => updateFilter("asset_id", event.target.value)}><option value="">All assets</option>{data.filter_options.assets.map((asset) => <option key={asset.id} value={asset.id}>{asset.name}</option>)}</select></label>
              <label>Classification<select value={filters.classification} onChange={(event) => updateFilter("classification", event.target.value)}><option value="">All recorded classifications</option>{data.filter_options.classifications.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
              <label>Severity<select value={filters.severity} onChange={(event) => updateFilter("severity", event.target.value)}><option value="">All recorded severity states</option>{data.filter_options.severities.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
              <label>Inspection status<select value={filters.inspection_status} onChange={(event) => updateFilter("inspection_status", event.target.value)}><option value="">All inspection states</option>{data.filter_options.inspection_statuses.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
              <label>From date<input type="date" value={filters.start_date} onChange={(event) => updateFilter("start_date", event.target.value)} /></label>
              <label>To date<input type="date" value={filters.end_date} onChange={(event) => updateFilter("end_date", event.target.value)} /></label>
            </div>
            <div className="button-row feature-filter-actions">
              <button type="button" className="primary-button" onClick={() => refreshMap(filters)} disabled={loading}>Apply filters</button>
              <button type="button" className="secondary-button" onClick={() => { const reset = { asset_id: "", classification: "", severity: "", inspection_status: "", start_date: "", end_date: "" }; setFilters(reset); refreshMap(reset); }}>Clear filters</button>
            </div>
            {error && <p className="error-message" role="alert">{error}</p>}
          </section>

          <section className="summary-grid feature-summary-grid">
            <article className="summary-card"><p>Mapped assets</p><h2>{data.counts.mapped_assets ?? "—"}</h2></article>
            <article className="summary-card"><p>Assets without valid GPS</p><h2>{data.counts.assets_without_coordinates ?? "—"}</h2></article>
            <article className="summary-card"><p>Status markers</p><div className="map-legend">{Object.entries(statusColors).map(([label, color]) => <span key={label}><i style={{ background: color }} />{label}</span>)}</div></article>
          </section>

          <section className="content-panel damage-map-panel">
            <div className="section-heading"><div><h2>Asset locations</h2><p className="muted small">Click a marker for its latest matching saved inspection and available actions.</p></div></div>
            {tileError && <p className="comparison-empty-note" role="status">Map tiles are not loading. Saved asset markers and the asset list remain available; check your network connection or retry the map.</p>}
            {loading ? <p className="history-message">Loading map records…</p> : data.markers.length ? (
              <MapContainer key={mapKey} className="damage-map" center={[data.markers[0].latitude, data.markers[0].longitude]} zoom={6} scrollWheelZoom>
                <TileLayer eventHandlers={{ tileerror: onTileError, tileload: onTileLoad }} attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                <FitMarkers markers={data.markers} />
                {data.markers.map((marker) => {
                  const inspection = marker.inspection;
                  const color = statusColors[inspection?.severity] || statusColors["No inspection available"];
                  return <CircleMarker key={marker.asset_id} center={[marker.latitude, marker.longitude]} radius={10} pathOptions={{ color, fillColor: color, fillOpacity: 0.88, weight: 2 }}>
                    <Popup>
                      <div className="map-popup"><strong>{marker.asset_name}</strong><span>Asset ID: {marker.asset_id}</span><span>{marker.asset_type} · {marker.location}</span><span className="map-popup-status" style={{ color }}>{inspection?.severity || "No inspection available"}</span>
                        {inspection?.image_id && <>
                          <span>Inspection: {inspection.inspection_status || "Pending"} · {formatDate(inspection.uploaded_at)}</span>
                          <span>Classification: {inspection.classification || "Unavailable"}{Number.isFinite(inspection.classification_confidence) ? ` · ${(inspection.classification_confidence * 100).toFixed(1)}%` : ""}</span>
                          <span>YOLO: {inspection.detection_result_state === "completed_zero_detections" ? "Complete · 0 detections" : inspection.detection_status === "available" ? `${inspection.detection_count ?? 0} detection${inspection.detection_count === 1 ? "" : "s"}${inspection.detection_categories && Object.keys(inspection.detection_categories).length ? ` · ${Object.entries(inspection.detection_categories).map(([label, count]) => `${label}: ${count}`).join(", ")}` : ""}` : inspection.detection_result_state === "failed" ? "Inference failed" : inspection.detection_result_state === "not_processed" ? "Not processed" : "Unavailable"}</span>
                          {Number.isFinite(inspection.detection_confidence_mean) && <span>Mean YOLO confidence: {(inspection.detection_confidence_mean * 100).toFixed(1)}%</span>}
                          {inspection.detection_status === "available" && inspection.detections?.length > 0 && <ul className="map-popup-detections">{inspection.detections.slice(0, 5).map((item, index) => <li key={`${item.class_id}-${index}`}>{item.class_name || `Class ${item.class_id}`} · {Number.isFinite(item.confidence) ? `${(item.confidence * 100).toFixed(1)}%` : "confidence unavailable"}{Array.isArray(item.bbox) && item.bbox.length === 4 ? ` · box ${item.bbox.map((value) => Math.round(value)).join(", ")}` : ""}</li>)}</ul>}
                          {inspection.geometry_available && <span>Crack geometry: {Number.isFinite(inspection.geometry?.crack_pixel_area) ? `${inspection.geometry.crack_pixel_area.toLocaleString()} px² area` : "Area unavailable"} · {Number.isFinite(inspection.geometry?.skeleton_length_px) ? `${inspection.geometry.skeleton_length_px} px length` : "Length unavailable"}{inspection.geometry?.calibration?.status !== "calibrated" ? " · uncalibrated" : ""}</span>}
                          <span>Maintenance: {marker.maintenance_priority?.priority || "Unavailable"}</span>
                          {inspection.annotated_url && <MapInspectionPreview imageId={inspection.image_id} />}
                          <Link to={inspection.detail_url}>Open inspection details</Link>{inspection.comparison_available && <Link to={`/comparison?asset_id=${marker.asset_id}`}>Compare inspections</Link>}
                        </>}
                        {!inspection?.image_id && <Link to="/assets">Add or review asset details</Link>}
                      </div>
                    </Popup>
                  </CircleMarker>;
                })}
              </MapContainer>
            ) : <div className="feature-empty"><MapPin size={30} /><h3>No mappable assets match these filters</h3><p>Assets without valid coordinates remain listed below.</p></div>}
          </section>

          <section className="content-panel">
            <div className="section-heading"><div><h2>Assets without valid coordinates</h2><p className="muted small">These assets are retained here and are not placed at guessed locations.</p></div><Link to="/assets" className="secondary-button">Manage asset GPS</Link></div>
            {loading ? <p className="history-message">Loading asset list…</p> : data.without_coordinates.length ? <div className="table-wrap"><table><thead><tr><th>Asset</th><th>Location</th><th>Latest status</th><th>Inspection date</th><th>Action</th></tr></thead><tbody>{data.without_coordinates.map((item) => <tr key={item.asset_id}><td>{item.asset_name}</td><td>{item.location}</td><td>{item.inspection?.severity || "No inspection available"}</td><td>{formatDate(item.inspection?.uploaded_at)}</td><td><Link to="/assets" className="secondary-button">Add GPS coordinates</Link></td></tr>)}</tbody></table></div> : <p className="feature-empty compact-empty">All assets in this result have valid coordinates.</p>}
          </section>
        </div>
      </main>
    </div>
  );
}
