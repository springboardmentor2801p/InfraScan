import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AppSidebar from "../components/AppSidebar";
import { RefreshCw } from "lucide-react";
import api from "../api/api";
import { hasPermission } from "../auth/permissions";
import "../index.css";

const PALETTE = ["#315b99", "#27a078", "#e29a31", "#a767c6", "#d85f52", "#5aa2c8", "#73839b"];

function downloadCsv(filename, rows) {
  if (!rows?.length) return;
  const columns = [...new Set(rows.flatMap((row) => Object.keys(row)))];
  const escape = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;
  const body = [columns.map(escape).join(","), ...rows.map((row) => columns.map((key) => escape(Array.isArray(row[key]) || typeof row[key] === "object" ? JSON.stringify(row[key]) : row[key])).join(","))].join("\r\n");
  const blob = new Blob([body], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url; anchor.download = filename; anchor.click();
  URL.revokeObjectURL(url);
}

function Distribution({ title, values = {}, emptyLabel = "No saved values" }) {
  const entries = Object.entries(values).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, value]) => Number(value) || 0));
  return <article className="content-panel analytics-chart-card">
    <h2>{title}</h2>
    {entries.length ? <div className="distribution-list">{entries.map(([label, value], index) => <div className="distribution-row" key={label}>
      <div className="distribution-label"><span>{label}</span><strong>{value}</strong></div>
      <div className="distribution-track"><span style={{ width: `${Math.max(value > 0 ? 2 : 0, (Number(value) / max) * 100)}%`, background: PALETTE[index % PALETTE.length] }} /></div>
    </div>)}</div> : <p className="feature-empty compact-empty">{emptyLabel}</p>}
  </article>;
}

function DateLineChart({ rows = [] }) {
  if (!rows.length) return <div className="feature-empty compact-empty">No inspections in this date range.</div>;
  const width = 720; const height = 220; const pad = 30;
  const max = Math.max(1, ...rows.map((row) => row.inspections));
  const points = rows.map((row, index) => ({
    ...row,
    x: rows.length === 1 ? width / 2 : pad + index * ((width - pad * 2) / (rows.length - 1)),
    y: height - pad - (row.inspections / max) * (height - pad * 2),
  }));
  const pointString = points.map((point) => `${point.x},${point.y}`).join(" ");
  return <div className="analytics-line-wrap"><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Inspections by date line chart" className="analytics-line-chart">
    <line x1={pad} y1={height - pad} x2={width - pad} y2={height - pad} stroke="#d7e0eb" />
    <polyline points={pointString} fill="none" stroke="#315b99" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
    {points.map((point) => <g key={point.date}><circle cx={point.x} cy={point.y} r="5" fill="#315b99" /><title>{point.date}: {point.inspections} inspections</title></g>)}
  </svg><div className="analytics-line-labels"><span>{rows[0].date}</span><span>{rows[rows.length - 1].date}</span></div></div>;
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : date.toLocaleDateString("en-IN");
}

export default function DamageAnalytics() {
  const navigate = useNavigate();
  const [filters, setFilters] = useState({ start_date: "", end_date: "", asset_id: "", classification: "", severity: "", inspection_status: "" });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAnalytics = useCallback(async (values, signal) => {
    const params = Object.fromEntries(Object.entries(values).filter(([, value]) => value !== ""));
    try {
      const response = await api.get("/analytics/damage", { params, signal });
      if (!signal?.aborted) { setData(response.data); setError(""); }
    } catch (err) {
      if (!signal?.aborted) setError(err.response?.data?.detail || "Unable to load damage analytics.");
    } finally { if (!signal?.aborted) setLoading(false); }
  }, []);

  useEffect(() => { const controller = new AbortController(); const timer = window.setTimeout(() => loadAnalytics({}, controller.signal), 0); return () => { window.clearTimeout(timer); controller.abort(); }; }, [loadAnalytics]);
  function refreshAnalytics(values) { setLoading(true); setError(""); loadAnalytics(values); }
  const classRows = useMemo(() => Object.entries(data?.classification_distribution || {}).map(([classification, inspections]) => ({ classification, inspections })), [data]);
  const assetRows = data?.asset_statistics || [];
  const trendCsvRows = (data?.historical_trends || []).flatMap((trend) => trend.changes.map((change) => ({ asset: trend.asset_name, older_date: formatDate(trend.older_date), newer_date: formatDate(trend.newer_date), metric: change.metric, older: change.older, newer: change.newer, change: change.delta, unit: change.unit })));

  function update(key, value) { setFilters((current) => ({ ...current, [key]: value })); }
  function clearFilters() { const reset = { start_date: "", end_date: "", asset_id: "", classification: "", severity: "", inspection_status: "" }; setFilters(reset); refreshAnalytics(reset); }
  function logout() { localStorage.removeItem("infrascan_token"); localStorage.removeItem("infrascan_role"); localStorage.removeItem("infrascan_permissions"); navigate("/login", { replace: true }); }

  return (
    <div className="dashboard-layout history-page">
      <AppSidebar onLogout={logout} />
      <main className="dashboard-main history-main">
        <div className="page-container history-container feature-page">
          <header className="page-header"><div><p className="page-eyebrow">TASK 21 · STORED INSPECTION DATA</p><h1>Damage Analytics</h1><p className="page-description">Explore saved classifications, YOLO damage categories, severity, geometry, and same-asset inspection trends.</p></div><button className="secondary-button" onClick={() => refreshAnalytics(filters)} disabled={loading}><RefreshCw size={16} /> Refresh</button></header>
          <section className="content-panel">
            <div className="feature-filter-grid">
              <label>From date<input type="date" value={filters.start_date} onChange={(event) => update("start_date", event.target.value)} /></label>
              <label>To date<input type="date" value={filters.end_date} onChange={(event) => update("end_date", event.target.value)} /></label>
              <label>Asset<select value={filters.asset_id} onChange={(event) => update("asset_id", event.target.value)}><option value="">All assets</option>{(data?.filter_options?.assets || []).map((asset) => <option key={asset.id} value={asset.id}>{asset.name}</option>)}</select></label>
              <label>Classification<select value={filters.classification} onChange={(event) => update("classification", event.target.value)}><option value="">All recorded</option>{(data?.filter_options?.classifications || []).map((value) => <option key={value}>{value}</option>)}</select></label>
              <label>Severity<select value={filters.severity} onChange={(event) => update("severity", event.target.value)}><option value="">All recorded</option>{(data?.filter_options?.severities || []).map((value) => <option key={value}>{value}</option>)}</select></label>
              <label>Inspection status<select value={filters.inspection_status} onChange={(event) => update("inspection_status", event.target.value)}><option value="">All recorded</option>{["complete", "partial", "pending"].filter((value) => data?.inspection_status_distribution?.[value] !== undefined).map((value) => <option key={value}>{value}</option>)}</select></label>
            </div>
            <div className="button-row feature-filter-actions"><button className="primary-button" onClick={() => refreshAnalytics(filters)} disabled={loading}>Apply filters</button><button className="secondary-button" onClick={clearFilters}>Clear filters</button></div>
            {error && <p className="error-message" role="alert">{error}</p>}
          </section>
          {loading ? <section className="content-panel"><p className="history-message">Loading analytics…</p></section> : data && <>
            <section className="summary-grid feature-summary-grid analytics-summary-grid">
              <article className="summary-card"><p>Saved inspections</p><h2>{data.totals.inspections}</h2></article>
              <article className="summary-card"><p>Cracked</p><h2>{data.totals.cracked}</h2></article>
              <article className="summary-card"><p>Uncracked</p><h2>{data.totals.uncracked}</h2></article>
              <article className="summary-card"><p>Review required</p><h2>{data.totals.review_required}</h2></article>
              <article className="summary-card"><p>Classification unavailable</p><h2>{data.totals.unavailable_classification}</h2></article>
              <article className="summary-card"><p>YOLO detections</p><h2>{data.totals.detected_damage_instances ?? 0}</h2><small>Across {data.totals.available_detector_inspections ?? 0} inspections with detector results</small></article>
            </section>
            <div className="analytics-chart-grid">
              <Distribution title="Classification distribution" values={data.classification_distribution} />
              <Distribution title="YOLO detected damage categories" values={data.detection_category_distribution} emptyLabel="No saved YOLO detections" />
              <Distribution title="Severity distribution" values={data.severity_distribution} />
              <Distribution title="Infrastructure type · inspections" values={data.infrastructure_type_distribution} />
              <Distribution title="Provisional maintenance priority · assets" values={data.maintenance_priority_distribution} emptyLabel="No analyzed assets for these filters" />
              <Distribution title="Inspection status" values={data.inspection_status_distribution} />
              <article className="content-panel analytics-chart-card"><h2>Inspection activity by date</h2><DateLineChart rows={data.damage_by_date} /></article>
            </div>
            <section className="content-panel">
              <div className="section-heading"><div><h2>Detected damage by inspection date</h2><p className="muted small">Counts come from persisted, available YOLO detections; these counts do not track individual defects across inspections.</p></div>{hasPermission("reports.generate") && data.detection_by_date?.length > 0 && <button className="secondary-button" onClick={() => downloadCsv("infrascan_yolo_damage_by_date.csv", data.detection_by_date.flatMap((row) => Object.entries(row.categories).map(([category, count]) => ({ date: row.date, category, detections: count }))))}>Export YOLO trend</button>}</div>
              {data.detection_by_date?.length ? <div className="table-wrap"><table><thead><tr><th>Date</th><th>Damage category</th><th>Detected instances</th></tr></thead><tbody>{data.detection_by_date.flatMap((row) => Object.entries(row.categories).map(([category, count]) => <tr key={`${row.date}-${category}`}><td>{row.date}</td><td>{category}</td><td>{count}</td></tr>))}</tbody></table></div> : <p className="feature-empty compact-empty">No saved YOLO detection results for these filters.</p>}
            </section>
            <section className="content-panel">
              <div className="section-heading"><div><h2>Crack geometry</h2><p className="muted small">Pixel and calibrated physical measurements remain in separate unit groups.</p></div></div>
              <p className="analytics-unit-note">{data.geometry.note}</p>
              <div className="geometry-summary-grid">
                <article><h3>Image-space measurements</h3>{Object.entries(data.geometry.image_space).length ? <dl>{Object.entries(data.geometry.image_space).map(([key, value]) => value.by_dimensions ? <div key={key}><dt>{key.replaceAll("_", " ")} · {value.unit}</dt>{Object.entries(value.by_dimensions).map(([dimensions, stats]) => <dd key={dimensions}>{dimensions} · n={stats.count} · mean {stats.mean} · range {stats.min}–{stats.max}</dd>)}</div> : <div key={key}><dt>{key.replaceAll("_", " ")} · {value.unit}</dt><dd>n={value.count} · mean {value.mean} · range {value.min}–{value.max}</dd></div>)}</dl> : <p className="muted small">No saved pixel measurements.</p>}</article>
                <article><h3>Calibrated physical measurements</h3>{Object.entries(data.geometry.calibrated_physical).length ? <dl>{Object.entries(data.geometry.calibrated_physical).map(([key, value]) => <div key={key}><dt>{key.replaceAll("_", " ")} · {value.unit}</dt><dd>n={value.count} · mean {value.mean} · range {value.min}–{value.max}</dd></div>)}</dl> : <p className="muted small">No valid calibrated millimetre measurements.</p>}</article>
              </div>
            </section>
            <section className="content-panel">
              <div className="section-heading"><div><h2>Asset-wise damage statistics</h2><p className="muted small">Repeated damage means damage was recorded in at least two saved inspections.</p></div>{hasPermission("reports.generate") && <button className="secondary-button" onClick={() => downloadCsv("infrascan_asset_damage.csv", assetRows)}>Export asset report</button>}</div>
              {assetRows.length ? <div className="table-wrap"><table><thead><tr><th>Asset</th><th>Inspections</th><th>Damage observations</th><th>Repeated damage</th><th>Mean coverage (%)</th><th>Latest severity</th><th>History</th></tr></thead><tbody>{assetRows.map((row) => <tr key={row.asset_id}><td>{row.asset_name}</td><td>{row.inspections}</td><td>{row.damage_observations}</td><td>{row.repeated_damage ? "Yes" : "No"}</td><td>{row.mean_coverage_percent ?? "Unavailable"}</td><td>{row.latest_severity || "Unavailable"}</td><td><Link to={`/comparison?asset_id=${row.asset_id}`}>Compare</Link></td></tr>)}</tbody></table></div> : <p className="feature-empty compact-empty">No saved asset statistics for these filters.</p>}
            </section>
            <section className="content-panel">
              <div className="section-heading"><div><h2>Historical damage changes</h2><p className="muted small">Pixel measures are compared only when processed dimensions match; millimetre measures require calibration on both inspections.</p></div>{hasPermission("reports.generate") && <button className="secondary-button" onClick={() => downloadCsv("infrascan_historical_damage_changes.csv", trendCsvRows)}>Export trends</button>}</div>
              {data.historical_trends.length ? <div className="table-wrap"><table><thead><tr><th>Asset</th><th>Older</th><th>Newer</th><th>Metric</th><th>Older value</th><th>Newer value</th><th>Change</th></tr></thead><tbody>{data.historical_trends.flatMap((trend) => trend.changes.map((change, index) => <tr key={`${trend.asset_id}-${trend.older_image_id}-${index}`}><td>{trend.asset_name}</td><td>{formatDate(trend.older_date)}</td><td>{formatDate(trend.newer_date)}</td><td>{change.metric} ({change.unit})</td><td>{change.older}</td><td>{change.newer}</td><td>{change.delta > 0 ? "+" : ""}{change.delta} {change.unit}</td></tr>))}</tbody></table></div> : <p className="feature-empty compact-empty">No adjacent inspections share comparable stored measurements.</p>}
              {hasPermission("reports.generate") && <button className="secondary-button analytics-export-button" onClick={() => downloadCsv("infrascan_inspection_statistics.csv", [...classRows.map((row) => ({ type: "classification", ...row })), ...Object.entries(data.detection_category_distribution || {}).map(([category, detections]) => ({ type: "YOLO damage category", category, detections })), ...Object.entries(data.severity_distribution).map(([category, inspections]) => ({ type: "severity", category, inspections }))])}>Export inspection statistics</button>}
            </section>
          </>}
        </div>
      </main>
    </div>
  );
}
