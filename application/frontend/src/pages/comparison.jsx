import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AppSidebar from "../components/AppSidebar";
import { Activity, ArrowDownRight, ArrowLeftRight, ArrowUpRight, CalendarDays, Download, History, RefreshCw } from "lucide-react";
import api, { mlApi } from "../api/api";
import { hasPermission } from "../auth/permissions";
import "../index.css";

function timeValue(record) {
  const value = new Date(record?.uploaded_at || "").getTime();
  return Number.isFinite(value) ? value : 0;
}

function formatDate(value) {
  if (!value) return "Date unavailable";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Date unavailable" : date.toLocaleString("en-IN");
}

function formatNumber(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return "Not available";
  return Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

function InspectionPreview({ imageId, filename }) {
  const [preview, setPreview] = useState(null);

  useEffect(() => {
    let objectUrl;
    let active = true;
    api.get(`/images/${imageId}/annotated`, { responseType: "blob" })
      .catch(() => api.get(`/images/${imageId}/preview`, { responseType: "blob" }))
      .then((response) => {
        if (!active || !response.data?.size) return;
        objectUrl = URL.createObjectURL(response.data);
        setPreview({ imageId, src: objectUrl });
      })
      .catch(() => {});
    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [imageId]);

  return preview?.imageId === imageId ? (
    <img className="comparison-image" src={preview.src} alt={`Inspection image: ${filename || "infrastructure"}`} />
  ) : (
    <div className="comparison-image-placeholder">Inspection preview unavailable</div>
  );
}

function Trend({ metric }) {
  if (metric.trend === "increased") {
    return <span className="comparison-trend trend-up"><ArrowUpRight size={14} /> Increased</span>;
  }
  if (metric.trend === "decreased") {
    return <span className="comparison-trend trend-down"><ArrowDownRight size={14} /> Decreased</span>;
  }
  if (metric.trend === "unchanged") return <span className="comparison-trend trend-same">Unchanged</span>;
  if (metric.comparability === "partial") {
    return <span className="comparison-trend trend-na">{metric.older_value === null ? "Latest value only" : "Previous value only"}</span>;
  }
  if (metric.comparability === "not_comparable") {
    return <span className="comparison-trend trend-na">{metric.unit === "mm" ? "Scale unavailable" : "Not directly comparable"}</span>;
  }
  return <span className="comparison-trend trend-na">Not available</span>;
}

function AnnotatedPreview({ imageId, title }) {
  const [src, setSrc] = useState("");
  useEffect(() => {
    let objectUrl;
    let active = true;
    api.get(`/images/${imageId}/annotated`, { responseType: "blob" }).then((response) => {
      if (active && response.data?.size) { objectUrl = URL.createObjectURL(response.data); setSrc(objectUrl); }
    }).catch(() => {});
    return () => { active = false; if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [imageId]);
  return src ? <figure><img className="comparison-image" src={src} alt={`${title} YOLO overlay`} /><figcaption>{title} YOLO overlay</figcaption></figure> : null;
}

export default function InspectionComparison() {
  const navigate = useNavigate();
  const [assets, setAssets] = useState([]);
  const [records, setRecords] = useState([]);
  const [assetId, setAssetId] = useState("");
  const [olderId, setOlderId] = useState("");
  const [newerId, setNewerId] = useState("");
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(true);
  const [comparing, setComparing] = useState(false);
  const [detectionUpdating, setDetectionUpdating] = useState("");
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function loadRecords() {
      setLoading(true);
      setError("");
      try {
        const [assetResponse, historyResponse] = await Promise.all([
          api.get("/assets"),
          api.get("/images/history"),
        ]);
        if (!active) return;
        const assetData = Array.isArray(assetResponse.data) ? assetResponse.data : [];
        const historyData = Array.isArray(historyResponse.data) ? historyResponse.data : [];
        setAssets(assetData);
        setRecords(historyData);
        const counts = new Map();
        historyData.filter((item) => item.inspection_completed)
          .forEach((item) => counts.set(String(item.asset_id), (counts.get(String(item.asset_id)) || 0) + 1));
        const requestedAssetId = new URLSearchParams(window.location.search).get("asset_id");
        const defaultAsset = assetData.find((item) => String(item.id) === requestedAssetId)
          || assetData.find((item) => (counts.get(String(item.id)) || 0) >= 2)
          || assetData[0];
        if (defaultAsset) {
          const options = historyData.filter((item) => String(item.asset_id) === String(defaultAsset.id) && item.inspection_completed)
            .sort((a, b) => timeValue(a) - timeValue(b));
          setAssetId(String(defaultAsset.id));
          if (options.length >= 2) {
            setOlderId(options[0].image_id);
            setNewerId(options[options.length - 1].image_id);
          }
        }
      } catch (err) {
        if (active) setError(err.response?.data?.detail || "Unable to load assets and inspection history.");
      } finally {
        if (active) setLoading(false);
      }
    }
    loadRecords();
    return () => { active = false; };
  }, []);

  const selectedAsset = assets.find((asset) => String(asset.id) === assetId);
  const assetInspections = useMemo(() => records
    .filter((record) => String(record.asset_id) === assetId && record.inspection_completed)
    .sort((a, b) => timeValue(a) - timeValue(b)), [records, assetId]);
  const olderRecord = assetInspections.find((record) => record.image_id === olderId);
  const newerRecord = assetInspections.find((record) => record.image_id === newerId);
  const olderOptions = assetInspections.filter((record) => !newerRecord || timeValue(record) < timeValue(newerRecord));
  const newerOptions = assetInspections.filter((record) => !olderRecord || timeValue(record) > timeValue(olderRecord));
  const canCompare = Boolean(
    selectedAsset && olderRecord && newerRecord && olderRecord.image_id !== newerRecord.image_id &&
    timeValue(olderRecord) < timeValue(newerRecord)
  );

  function changeAsset(value) {
    setAssetId(value);
    setComparison(null);
    setError("");
    const choices = records.filter((record) => String(record.asset_id) === value && record.inspection_completed)
      .sort((a, b) => timeValue(a) - timeValue(b));
    setOlderId(choices.length >= 2 ? choices[0].image_id : "");
    setNewerId(choices.length >= 2 ? choices[choices.length - 1].image_id : "");
  }

  async function compareInspections(event) {
    event.preventDefault();
    if (!canCompare) return;
    setComparing(true);
    setError("");
    try {
      const response = await api.get(`/assets/${assetId}/inspections/compare`, {
        params: { older_image_id: olderRecord.image_id, newer_image_id: newerRecord.image_id },
      });
      setComparison(response.data);
    } catch (err) {
      setComparison(null);
      setError(err.response?.data?.detail || "Unable to compare these inspections.");
    } finally {
      setComparing(false);
    }
  }

  async function refreshDetection(imageId) {
    setDetectionUpdating(imageId);
    setError("");
    try {
      await mlApi.post(`/images/${imageId}/detect`);
      const response = await api.get(`/assets/${assetId}/inspections/compare`, {
        params: { older_image_id: olderId, newer_image_id: newerId },
      });
      setComparison(response.data);
      setRecords((current) => current.map((record) => record.image_id === imageId
        ? { ...record, detection_status: "available" }
        : record));
    } catch (err) {
      setError(err.response?.status === 404
        ? "The running FastAPI server does not have the YOLO refresh route loaded. Restart it with this project's updated backend/main.py, then retry. The saved comparison results were not changed."
        : err.response?.data?.detail || "Unable to update YOLO detection for this inspection.");
    } finally {
      setDetectionUpdating("");
    }
  }

  async function downloadReport() {
    if (!comparison) return;
    setDownloading(true);
    setError("");
    try {
      const response = await api.get(`/assets/${assetId}/inspections/compare/report.pdf`, {
        params: { older_image_id: olderId, newer_image_id: newerId }, responseType: "blob",
      });
      const url = URL.createObjectURL(response.data);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `infrascan-${assetId}-inspection-comparison.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      let message = err.response?.data?.detail;
      if (!message && err.response?.data instanceof Blob) {
        try { message = JSON.parse(await err.response.data.text()).detail; } catch { /* response was not a JSON error */ }
      }
      setError(message || (err.response?.status === 503 ? "PDF export is not installed in the backend environment yet. Install backend/requirements-ml.txt and restart the API." : "Unable to download the comparison report."));
    } finally {
      setDownloading(false);
    }
  }

  function logout() {
    localStorage.removeItem("infrascan_token");
    localStorage.removeItem("infrascan_role");
    localStorage.removeItem("infrascan_permissions");
    navigate("/login", { replace: true });
  }

  return (
    <div className="dashboard-layout history-page">
      <AppSidebar onLogout={logout} />

      <main className="dashboard-main history-main">
        <div className="page-container history-container comparison-page">
          <header className="page-header">
            <div>
              <p className="page-eyebrow">ASSET CONDITION OVER TIME</p>
              <h1>Compare Inspections</h1>
              <p className="page-description">Compare saved inspection results for two dates on the same infrastructure asset.</p>
            </div>
            <Link to="/history" className="secondary-button"><History size={16} /> Inspection history</Link>
          </header>

          <section className="content-panel comparison-selector">
            <div className="section-heading">
              <div><h2>Select two inspections</h2><p className="muted small">Only saved analyses for the selected asset are available.</p></div>
            </div>
            {loading ? <p className="history-message">Loading inspection records…</p> : (
              <form onSubmit={compareInspections}>
                <div className="comparison-form-grid">
                  <label className="comparison-field">
                    <span>Infrastructure asset</span>
                    <select value={assetId} onChange={(event) => changeAsset(event.target.value)}>
                      <option value="">Select an asset</option>
                      {assets.map((asset) => <option key={asset.id} value={String(asset.id)}>{asset.name} · {asset.location}</option>)}
                    </select>
                  </label>
                  <label className="comparison-field">
                    <span>Older inspection</span>
                    <select value={olderRecord?.image_id || ""} onChange={(event) => { setOlderId(event.target.value); setComparison(null); }} disabled={!assetInspections.length}>
                      <option value="">Select the earlier inspection</option>
                      {olderOptions.map((record) => <option key={record.image_id} value={record.image_id}>{formatDate(record.uploaded_at)} · {record.original_filename}</option>)}
                    </select>
                  </label>
                  <label className="comparison-field">
                    <span>Newer inspection</span>
                    <select value={newerRecord?.image_id || ""} onChange={(event) => { setNewerId(event.target.value); setComparison(null); }} disabled={!assetInspections.length}>
                      <option value="">Select the later inspection</option>
                      {newerOptions.map((record) => <option key={record.image_id} value={record.image_id}>{formatDate(record.uploaded_at)} · {record.original_filename}</option>)}
                    </select>
                  </label>
                </div>
                {selectedAsset && assetInspections.length < 2 && <p className="comparison-empty-note">This asset needs two completed inspections before comparison is available.</p>}
                {error && <p className="comparison-error" role="alert">{error}</p>}
                <button type="submit" className="primary-button" disabled={!canCompare || comparing}>
                  <ArrowLeftRight size={16} /> {comparing ? "Comparing…" : "Compare results"}
                </button>
              </form>
            )}
          </section>

          {comparison && (
            <>
              <section className="comparison-inspections" aria-label="Selected inspections">
                {[comparison.older, comparison.newer].map((inspection, index) => (
                  <article className="content-panel comparison-inspection-card" key={inspection.image_id}>
                    <div className="comparison-card-heading">
                      <div><span className="comparison-period">{index === 0 ? "OLDER INSPECTION" : "NEWER INSPECTION"}</span><h2>{inspection.filename || "Inspection image"}</h2></div>
                      <span className="comparison-status">{inspection.inspection_status || "Saved"}</span>
                    </div>
                    <InspectionPreview imageId={inspection.image_id} filename={inspection.filename} />
                    <div className="comparison-meta">
                      <span><CalendarDays size={15} />{formatDate(inspection.uploaded_at)}</span>
                      <span>{inspection.width || "—"} × {inspection.height || "—"} px</span>
                    </div>
                    <dl className="comparison-observations">
                      <div><dt>Classification</dt><dd>{inspection.classification || "Not available"}{inspection.classification_confidence !== null ? ` · ${(inspection.classification_confidence * 100).toFixed(1)}% confidence` : ""}</dd></div>
                      <div><dt>Preliminary severity</dt><dd>{inspection.severity_category || "Not available"}</dd></div>
                      <div><dt>Segmentation</dt><dd>{inspection.segmentation_status || "Not available"}</dd></div>
                      <div><dt>YOLO detection</dt><dd>{inspection.detection_status === "available" ? `${inspection.detection_count ?? 0} instance${inspection.detection_count === 1 ? "" : "s"}${inspection.detection_categories && Object.keys(inspection.detection_categories).length ? ` · ${Object.entries(inspection.detection_categories).map(([label, count]) => `${label}: ${count}`).join(", ")}` : ""}` : "Needs update"}</dd></div>
                      <div><dt>Scale</dt><dd>{inspection.calibration_status || "Uncalibrated"}</dd></div>
                    </dl>
                    {inspection.detection_status === "available" && inspection.detections?.length > 0 && <div className="comparison-detections"><strong>Saved YOLO detections</strong><ul>{inspection.detections.map((item, index) => <li key={`${item.class_id}-${index}`}><b>{item.class_name || `Class ${item.class_id}`}</b> · {Number.isFinite(item.confidence) ? `${(item.confidence * 100).toFixed(1)}% confidence` : "confidence unavailable"}{Array.isArray(item.bbox) && item.bbox.length === 4 ? <small>Box: {item.bbox.map((value) => Math.round(value)).join(", ")} px</small> : null}</li>)}</ul></div>}
                    {inspection.detection_status !== "available" && hasPermission("analysis.run") && (
                      <button type="button" className="secondary-button comparison-refresh-button" onClick={() => refreshDetection(inspection.image_id)} disabled={Boolean(detectionUpdating)}>
                        <RefreshCw size={15} className={detectionUpdating === inspection.image_id ? "spin" : undefined} />
                        {detectionUpdating === inspection.image_id ? "Updating YOLO…" : "Update YOLO detection"}
                      </button>
                    )}
                    {inspection.detection_status !== "available" && /pending authoritative RDD class metadata/i.test(inspection.detection_reason || "") && (
                      <p className="comparison-empty-note">This saved result predates the current YOLO model. Update detection to add current results to this comparison.</p>
                    )}
                  </article>
                ))}
              </section>

              <section className="content-panel comparison-results">
                <div className="section-heading">
                  <div><p className="page-eyebrow">{comparison.asset.name} · {comparison.asset.location}</p><h2>Inspection comparison</h2></div>
                  <span className="comparison-asset-type">{comparison.asset.type}</span>
                </div>
                <div className="comparison-section-heading"><h3>Crack geometry measurements</h3>{hasPermission("reports.generate") && <button type="button" className="secondary-button" onClick={downloadReport} disabled={downloading}><Download size={16} />{downloading ? "Preparing PDF…" : "Download Comparison Report (PDF)"}</button>}</div>
                <div className="comparison-limitations"><p><strong>Pixel measurements:</strong> {comparison.geometry_comparison?.reason}</p><p><strong>Physical measurements:</strong> {comparison.geometry_comparison?.physical_reason}</p></div>
                <div className="comparison-geometry-grid">{comparison.metrics.filter((metric) => metric.key !== "detection_count" && !metric.key.startsWith("detection_category_")).map((metric) => <article className="comparison-geometry-card" key={metric.key}><h4>{metric.label} <span>{metric.unit}</span></h4><div className="comparison-geometry-values"><div><small>Previous</small><strong>{formatNumber(metric.older_value)}</strong></div><div><small>Latest</small><strong>{formatNumber(metric.newer_value)}</strong></div></div><div className="comparison-geometry-change"><Trend metric={metric} />{metric.trend !== "unavailable" && metric.change !== null && <small>{metric.change > 0 ? "+" : ""}{formatNumber(metric.change)} {metric.unit}{metric.percent_change !== null ? ` · ${metric.percent_change > 0 ? "+" : ""}${formatNumber(metric.percent_change)}%` : ""}</small>}</div></article>)}</div>
                {comparison.yolo_comparison && <section className="comparison-yolo-panel" aria-label="YOLO detection comparison">
                  <h3>YOLO damage detection</h3>
                  <p>{comparison.yolo_comparison.note}</p>
                  <p><strong>Count change:</strong> {comparison.yolo_comparison.change === "detection_count_increased" ? `Increased by ${comparison.yolo_comparison.count_change}` : comparison.yolo_comparison.change === "detection_count_decreased" ? `Decreased by ${Math.abs(comparison.yolo_comparison.count_change)}` : comparison.yolo_comparison.change === "unchanged" ? "Unchanged" : "Incomparable because both detector runs are not available."}</p>
                  <div className="comparison-yolo-grid">
                    {[["Previous inspection", comparison.yolo_comparison.previous_status, comparison.yolo_comparison.previous_count, comparison.yolo_comparison.previous_confidence_mean], ["Latest inspection", comparison.yolo_comparison.latest_status, comparison.yolo_comparison.latest_count, comparison.yolo_comparison.latest_confidence_mean]].map(([label, state, count, confidence]) => <div key={label}><span>{label}</span><strong>{state === "completed_zero_detections" ? "Completed · 0 instances" : state === "completed_with_detections" ? `Completed · ${count} instance${count === 1 ? "" : "s"}` : state === "failed" ? "Detection failed" : state === "unavailable" ? "Model unavailable" : "Not processed"}</strong><small>{confidence !== null && confidence !== undefined ? `Mean confidence ${(confidence * 100).toFixed(1)}%` : "Confidence unavailable"}</small></div>)}
                  </div>
                  {comparison.yolo_comparison.class_wise_counts && <div className="table-wrap"><table className="comparison-table"><thead><tr><th>Damage class</th><th>Previous</th><th>Latest</th></tr></thead><tbody>{Object.entries(comparison.yolo_comparison.class_wise_counts).map(([name, counts]) => <tr key={name}><th scope="row">{name}</th><td>{counts.previous}</td><td>{counts.latest}</td></tr>)}</tbody></table></div>}
                  {comparison.yolo_comparison.class_wise_counts && Object.keys(comparison.yolo_comparison.class_wise_counts).length === 0 && <p className="comparison-empty-note">Both YOLO runs completed with zero detections.</p>}
                  {comparison.yolo_comparison.newly_detected_classes?.length > 0 && <p><strong>Newly detected:</strong> {comparison.yolo_comparison.newly_detected_classes.join(", ")}</p>}
                  {comparison.yolo_comparison.no_longer_detected_classes?.length > 0 && <p><strong>No longer detected:</strong> {comparison.yolo_comparison.no_longer_detected_classes.join(", ")}. This is a change in model observation only.</p>}
                  {(comparison.yolo_comparison.previous_annotated_url || comparison.yolo_comparison.latest_annotated_url) && <div className="comparison-annotated-previews">{comparison.yolo_comparison.previous_annotated_url && <AnnotatedPreview imageId={comparison.older.image_id} title="Previous" />}{comparison.yolo_comparison.latest_annotated_url && <AnnotatedPreview imageId={comparison.newer.image_id} title="Latest" />}</div>}
                </section>}
                <section className="comparison-maintenance"><h3>Maintenance priority</h3><p>Previous: <strong>{comparison.maintenance_comparison?.previous_priority || "Not available"}</strong> · Latest: <strong>{comparison.maintenance_comparison?.latest_priority || "Not available"}</strong></p>{comparison.maintenance_comparison?.latest_recommendation && <p>Suggested action: {comparison.maintenance_comparison.latest_recommendation}</p>}{comparison.maintenance_comparison?.latest_reasons?.length > 0 && <ul>{comparison.maintenance_comparison.latest_reasons.map((reason, index) => <li key={index}>{reason}</li>)}</ul>}<small>Priorities are provisional triage guidance and require engineering review.</small></section>
                {comparison.metrics.every((metric) => metric.trend === "unavailable") && <p className="comparison-empty-note">These saved inspections do not share numeric measurements to compare. Review the inspection status and available fields above.</p>}
                <p className="comparison-note"><Activity size={15} />{comparison.comparison_note}</p>
              </section>
            </>
          )}
        </div>
      </main>
    </div>
  );
}
