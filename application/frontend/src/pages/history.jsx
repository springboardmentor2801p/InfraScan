
import { useEffect, useEffectEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AppSidebar from "../components/AppSidebar";
import { Search, History as HistoryIcon, Image as ImageIcon, MapPin, CalendarDays, RefreshCw, Building2, Upload, Clock3, Activity, X, Layers, Sparkles, CheckCircle2, AlertCircle } from "lucide-react";

import api, { getApiErrorMessage, mlApi } from "../api/api";
import { hasPermission } from "../auth/permissions";
import "../index.css";

const IMAGE_ID_PATTERN = /^(?:[a-f\d]{32}|[a-f\d]{8}(?:-[a-f\d]{4}){3}-[a-f\d]{12})$/i;

export default function History() {
  const navigate = useNavigate();
  const [records, setRecords] = useState([]);
  const [assets, setAssets] = useState([]);
  const [search, setSearch] = useState("");
  const [assetFilter, setAssetFilter] = useState("all");
  const [previews, setPreviews] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [analysisData, setAnalysisData] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [detectionUpdating, setDetectionUpdating] = useState(false);
  const [detectionRefreshError, setDetectionRefreshError] = useState("");
  const [modalError, setModalError] = useState("");
  const [activeTab, setActiveTab] = useState("annotated");
  const [annotatedUrl, setAnnotatedUrl] = useState(null);
  const [maskUrl, setMaskUrl] = useState(null);
  const [explanationOriginalUrl, setExplanationOriginalUrl] = useState(null);
  const [gradcamHeatmapUrl, setGradcamHeatmapUrl] = useState(null);
  const [gradcamOverlayUrl, setGradcamOverlayUrl] = useState(null);
  const [gradcamPpHeatmapUrl, setGradcamPpHeatmapUrl] = useState(null);
  const [gradcamPpOverlayUrl, setGradcamPpOverlayUrl] = useState(null);
  const [saliencyHeatmapUrl, setSaliencyHeatmapUrl] = useState(null);
  const [saliencyOverlayUrl, setSaliencyOverlayUrl] = useState(null);
  const openInspectionFromEffect = useEffectEvent((record) => openInspection(record));

  async function downloadExport(path, filename) {
    try {
      const params = {};
      if (assetFilter !== "all") params.asset_id = Number(assetFilter);
      if (search.trim()) params.search_query = search.trim();
      const response = await api.get(path, { params, responseType: "blob" });
      const url = URL.createObjectURL(response.data);
      const anchor = document.createElement("a"); anchor.href = url; anchor.download = filename; anchor.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) { setError(getApiErrorMessage(err, "Could not download the export.")); }
  }

  async function downloadInspectionReport(record) {
    try {
      const response = await api.get(`/images/${record.image_id}/report.pdf`, { responseType: "blob" });
      const url = URL.createObjectURL(response.data); const anchor = document.createElement("a");
      anchor.href = url; anchor.download = `infrascan-inspection-${record.id}.pdf`; anchor.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) { setModalError(getApiErrorMessage(err, "Could not generate the report.")); }
  }

  function logout() {
    localStorage.removeItem("infrascan_token");
    localStorage.removeItem("infrascan_role");
    localStorage.removeItem("infrascan_permissions");
    navigate("/login", { replace: true });
  }

  useEffect(() => {
    let active = true;
    const objectUrls = [];

    async function loadHistory() {
      setLoading(true);
      setError("");

      try {
        const [historyResponse, assetsResponse] = await Promise.all([
          api.get("/images/history"),
          api.get("/assets"),
        ]);

        if (!active) return;

        const history = Array.isArray(historyResponse.data)
          ? historyResponse.data
          : [];

        const assetData = Array.isArray(assetsResponse.data)
          ? assetsResponse.data
          : assetsResponse.data?.assets || [];

        setRecords(history);
        setAssets(assetData);

        const requestedImageId = new URLSearchParams(window.location.search).get("image_id");
        const requestedRecord = requestedImageId && history.find((record) => record.image_id === requestedImageId);
        if (requestedRecord) openInspectionFromEffect(requestedRecord);

        const previewResults = await Promise.all(
          history.map(async (record) => {
            try {
              if (!record.image_id || !IMAGE_ID_PATTERN.test(record.image_id)) {
                return [record.image_id, null];
              }

              const response = await api.get(
                `/images/${record.image_id}/preview`,
                { responseType: "blob" }
              );

              const blob = response.data;

              if (
                !(blob instanceof Blob) ||
                blob.size === 0 ||
                !blob.type.startsWith("image/")
              ) {
                return [record.image_id, null];
              }

              const objectUrl = URL.createObjectURL(blob);
              objectUrls.push(objectUrl);

              return [record.image_id, objectUrl];
            } catch {
              return [record.image_id, null];
            }
          })
        );

        if (active) {
          setPreviews(Object.fromEntries(previewResults));
        }
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "Unable to load inspection history. Please sign in again if needed."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadHistory();

    return () => {
      active = false;
      objectUrls.forEach((url) => URL.revokeObjectURL(url));
    };
  }, []);

  const filteredRecords = records.filter((record) => {
    const query = search.trim().toLowerCase();

    const matchesSearch =
      !query ||
      record.asset_name?.toLowerCase().includes(query) ||
      record.asset_location?.toLowerCase().includes(query) ||
      record.original_filename?.toLowerCase().includes(query) ||
      String(record.image_id || "").toLowerCase().includes(query);

    const matchesAsset =
      assetFilter === "all" ||
      String(record.asset_id) === assetFilter;

    return matchesSearch && matchesAsset;
  });
  const geometryAvailable = analysisData?.segmentation?.status === "available" && analysisData?.geometry?.status === "available";

  function formatDate(value) {
    if (!value) return "Date unavailable";
    const date = new Date(value);
    return Number.isNaN(date.getTime())
      ? "Date unavailable"
      : date.toLocaleString("en-IN");
  }

  async function openInspection(record) {
    [annotatedUrl, maskUrl, explanationOriginalUrl, gradcamHeatmapUrl, gradcamOverlayUrl, gradcamPpHeatmapUrl, gradcamPpOverlayUrl, saliencyHeatmapUrl, saliencyOverlayUrl].forEach((url) => { if (url) URL.revokeObjectURL(url); });
    setSelectedRecord(record);
    setModalOpen(true);
    setAnalysisData(null);
    setModalError("");
    setDetectionRefreshError("");
    setAnnotatedUrl(null);
    setMaskUrl(null);
    setExplanationOriginalUrl(null);
    setGradcamHeatmapUrl(null);
    setGradcamOverlayUrl(null);
    setGradcamPpHeatmapUrl(null); setGradcamPpOverlayUrl(null); setSaliencyHeatmapUrl(null); setSaliencyOverlayUrl(null);
    setActiveTab("annotated");

    try {
      const res = await api.get(`/images/${record.image_id}/analysis`);
      if (res.data?.analyzed) {
        setAnalysisData(res.data);
        loadOverlayImages(record.image_id);
      }
    } catch {
      // No prior analysis — that's expected; user will see the "Run inspection" prompt
    }
  }

  async function loadOverlayImages(imageId) {
    try {
      const [annRes, maskRes, originalRes, heatmapRes, overlayRes, ppHeatmapRes, ppOverlayRes, saliencyHeatmapRes, saliencyOverlayRes] = await Promise.allSettled([
        api.get(`/images/${imageId}/annotated`, { responseType: "blob" }),
        api.get(`/images/${imageId}/mask`, { responseType: "blob" }),
        api.get(`/images/${imageId}/original`, { responseType: "blob" }),
        api.get(`/images/${imageId}/gradcam/heatmap`, { responseType: "blob" }),
        api.get(`/images/${imageId}/gradcam/overlay`, { responseType: "blob" }),
        api.get(`/images/${imageId}/explanation/gradcampp-heatmap`, { responseType: "blob" }),
        api.get(`/images/${imageId}/explanation/gradcampp-overlay`, { responseType: "blob" }),
        api.get(`/images/${imageId}/explanation/saliency-heatmap`, { responseType: "blob" }),
        api.get(`/images/${imageId}/explanation/saliency-overlay`, { responseType: "blob" }),
      ]);
      if (annRes.status === "fulfilled" && annRes.value.data.size > 0) {
        setAnnotatedUrl(URL.createObjectURL(annRes.value.data));
      }
      if (maskRes.status === "fulfilled" && maskRes.value.data.size > 0) {
        setMaskUrl(URL.createObjectURL(maskRes.value.data));
      }
      if (originalRes.status === "fulfilled" && originalRes.value.data.size > 0) {
        setExplanationOriginalUrl(URL.createObjectURL(originalRes.value.data));
      }
      if (heatmapRes.status === "fulfilled" && heatmapRes.value.data.size > 0) {
        setGradcamHeatmapUrl(URL.createObjectURL(heatmapRes.value.data));
      }
      if (overlayRes.status === "fulfilled" && overlayRes.value.data.size > 0) {
        setGradcamOverlayUrl(URL.createObjectURL(overlayRes.value.data));
      }
      if (ppHeatmapRes.status === "fulfilled" && ppHeatmapRes.value.data.size > 0) setGradcamPpHeatmapUrl(URL.createObjectURL(ppHeatmapRes.value.data));
      if (ppOverlayRes.status === "fulfilled" && ppOverlayRes.value.data.size > 0) setGradcamPpOverlayUrl(URL.createObjectURL(ppOverlayRes.value.data));
      if (saliencyHeatmapRes.status === "fulfilled" && saliencyHeatmapRes.value.data.size > 0) setSaliencyHeatmapUrl(URL.createObjectURL(saliencyHeatmapRes.value.data));
      if (saliencyOverlayRes.status === "fulfilled" && saliencyOverlayRes.value.data.size > 0) setSaliencyOverlayUrl(URL.createObjectURL(saliencyOverlayRes.value.data));
    } catch {
      // Overlay images not available yet — silently ignore
    }
  }

  async function triggerAnalysis(record) {
    setAnalyzing(true);
    setModalError("");
    try {
      // Use the long-timeout ML client — CPU inference can take 60–120 s
      const previousCalibration = analysisData?.geometry?.calibration;
      const calibration = previousCalibration?.status === "calibrated" && Number.isFinite(previousCalibration.mm_per_pixel)
        ? { method: "pixel_to_mm", mm_per_pixel: previousCalibration.mm_per_pixel }
        : null;
      const res = await mlApi.post(`/images/${record.image_id}/inspect`, calibration);
      setAnalysisData(res.data);
      const detection = res.data?.detection || {};
      const detections = Array.isArray(detection.detections) ? detection.detections : [];
      const categories = detections.reduce((counts, item) => {
        if (item?.class_name) counts[item.class_name] = (counts[item.class_name] || 0) + 1;
        return counts;
      }, {});
      const confidenceValues = detections.map((item) => item?.confidence).filter((value) => Number.isFinite(value));
      setRecords((current) => current.map((item) => item.image_id === record.image_id ? {
        ...item, inspection_completed: true, inspection_status: res.data.inspection_status,
        detection_status: detection.status || "unavailable", detection_result_state: detection.status === "available" ? ((detection.count ?? detections.length) > 0 ? "completed_with_detections" : "completed_zero_detections") : detection.status === "failed" ? "failed" : "unavailable", detection_count: detection.status === "available" ? (detection.count ?? detections.length) : null,
        detection_categories: detection.status === "available" ? categories : {},
        detection_confidence_mean: confidenceValues.length ? confidenceValues.reduce((sum, value) => sum + value, 0) / confidenceValues.length : null,
        classification: res.data.classification?.prediction, classification_confidence: res.data.classification?.confidence,
        severity: res.data.severity_assessment?.category, segmentation_status: res.data.segmentation?.status,
      } : item));
      loadOverlayImages(record.image_id);
    } catch (err) {
      setModalError(
        err.response?.data?.detail ||
          "AI damage inspection failed. The ML pipeline may not be loaded."
      );
    } finally {
      setAnalyzing(false);
    }
  }

  async function refreshDetection(record) {
    setDetectionUpdating(true);
    setDetectionRefreshError("");
    setModalError("");
    try {
      const response = await mlApi.post(`/images/${record.image_id}/detect`);
      const refreshed = response.data;
      setAnalysisData(refreshed);
      const detection = refreshed.detection || {};
      const categories = (detection.detections || []).reduce((counts, item) => {
        if (item?.class_name) counts[item.class_name] = (counts[item.class_name] || 0) + 1;
        return counts;
      }, {});
      setRecords((current) => current.map((item) => item.image_id === record.image_id
        ? { ...item, inspection_status: refreshed.inspection_status, detection_status: detection.status, detection_count: detection.count, detection_categories: categories, detection_reason: detection.reason }
        : item));
      setSelectedRecord((current) => current?.image_id === record.image_id
        ? { ...current, inspection_status: refreshed.inspection_status, detection_status: detection.status, detection_count: detection.count, detection_categories: categories, detection_reason: detection.reason }
        : current);
      if (annotatedUrl) URL.revokeObjectURL(annotatedUrl);
      setAnnotatedUrl(null);
      await loadOverlayImages(record.image_id);
    } catch (err) {
      const message = err.response?.status === 404
        ? "The running FastAPI server does not have the YOLO refresh route loaded. Restart it with this project's updated backend/main.py, then retry. This saved result was not changed."
        : getApiErrorMessage(err, "Could not refresh YOLO detection for this inspection.");
      setDetectionRefreshError(message);
    } finally {
      setDetectionUpdating(false);
    }
  }

  function closeModal() {
    setModalOpen(false);
    setSelectedRecord(null);
    setAnalysisData(null);
    setModalError("");
    setDetectionRefreshError("");
    if (annotatedUrl) URL.revokeObjectURL(annotatedUrl);
    if (maskUrl) URL.revokeObjectURL(maskUrl);
    if (explanationOriginalUrl) URL.revokeObjectURL(explanationOriginalUrl);
    if (gradcamHeatmapUrl) URL.revokeObjectURL(gradcamHeatmapUrl);
    if (gradcamOverlayUrl) URL.revokeObjectURL(gradcamOverlayUrl);
    [gradcamPpHeatmapUrl, gradcamPpOverlayUrl, saliencyHeatmapUrl, saliencyOverlayUrl].forEach((url) => { if (url) URL.revokeObjectURL(url); });
    setAnnotatedUrl(null);
    setMaskUrl(null);
    setExplanationOriginalUrl(null);
    setGradcamHeatmapUrl(null);
    setGradcamOverlayUrl(null);
    setGradcamPpHeatmapUrl(null); setGradcamPpOverlayUrl(null); setSaliencyHeatmapUrl(null); setSaliencyOverlayUrl(null);
  }

  return (
    <div className="dashboard-layout history-page">
      {/* Sidebar — consistent with dashboard and upload pages */}
      <AppSidebar onLogout={logout} />

      <main className="dashboard-main history-main">
        <div className="page-container history-container">
          <header className="page-header">
            <div>
              <p className="page-eyebrow">INSPECTION MANAGEMENT</p>
              <h1>Inspection History</h1>
              <p className="page-description">
                View, search, and re-inspect previously uploaded infrastructure images.
              </p>
            </div>

            {hasPermission("reports.generate") && <div className="button-row"><button type="button" className="secondary-button" onClick={() => downloadExport("/exports/inspections.csv", "infrascan-inspections.csv")}>Export CSV</button><button type="button" className="secondary-button" onClick={() => downloadExport("/exports/inspections.xlsx", "infrascan-inspections.xlsx")}>Export Excel</button></div>}
            <button
              type="button"
              className="secondary-button"
              onClick={() => window.location.reload()}
            >
              <RefreshCw size={16} />
              Refresh
            </button>
          </header>

          <section className="summary-grid history-summary">
            <article className="summary-card">
              <div className="summary-icon">
                <ImageIcon size={20} />
              </div>
              <p>Total uploads</p>
              <h2>{records.length}</h2>
            </article>

            <article className="summary-card">
              <div className="summary-icon">
                <Building2 size={20} />
              </div>
              <p>Assets with uploads</p>
              <h2>
                {new Set(records.map((record) => record.asset_id)).size}
              </h2>
            </article>

            <article className="summary-card">
              <div className="summary-icon">
                <HistoryIcon size={20} />
              </div>
              <p>Showing records</p>
              <h2>{filteredRecords.length}</h2>
            </article>
          </section>

          <section className="content-panel history-panel">
            <div className="section-heading">
              <div>
                <h2>Uploaded Images</h2>
                <p className="muted small">
                  Click &ldquo;AI Damage Inspection&rdquo; on any record to run
                  or view the ML analysis results.
                </p>
              </div>
            </div>

            <div className="history-toolbar">
              <label className="search-field">
                <Search size={18} />
                <input
                  type="search"
                  placeholder="Search asset, location or filename..."
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  aria-label="Search inspection history"
                />
              </label>

              <select
                className="history-filter"
                value={assetFilter}
                onChange={(event) => setAssetFilter(event.target.value)}
                aria-label="Filter by asset"
              >
                <option value="all">All assets</option>

                {assets.map((asset) => (
                  <option key={asset.id} value={String(asset.id)}>
                    {asset.name}
                  </option>
                ))}
              </select>
            </div>

            {loading && (
              <div className="history-message">
                Loading inspection history...
              </div>
            )}

            {!loading && error && (
              <div className="history-error">{error}</div>
            )}

            {!loading && !error && filteredRecords.length === 0 && (
              <div className="history-empty">
                <HistoryIcon size={36} />
                <h3>No inspection records found</h3>
                <p>
                  Upload an image or change your search and filter settings.
                </p>

                <Link to="/image-upload" className="primary-button">
                  <Upload size={16} />
                  Upload Image
                </Link>
              </div>
            )}

            {!loading && !error && filteredRecords.length > 0 && (
              <div className="history-list">
                {filteredRecords.map((record) => (
                  <article
                    className="history-card"
                    key={record.image_id || record.id}
                  >
                    <div className="history-preview">
                      {previews[record.image_id] ? (
                        <img
                          src={previews[record.image_id]}
                          alt={`Infrastructure image: ${
                            record.original_filename || "Uploaded image"
                          }`}
                        />
                      ) : (
                        <div className="preview-placeholder">
                          <ImageIcon size={30} />
                          <span>
                            {loading
                              ? "Loading preview..."
                              : "Preview unavailable"}
                          </span>
                        </div>
                      )}
                    </div>

                    <div className="history-card-content">
                      <div className="history-card-heading">
                        <div className="history-record-title">
                          <h3>
                            {record.asset_name || "Infrastructure asset"}
                          </h3>
                          <p>
                            {record.original_filename || "Unnamed image"}
                          </p>
                        </div>

                        <span className="history-tag">Uploaded</span>
                      </div>

                      <div className="history-details">
                        <span>
                          <Building2 size={15} />
                          {record.asset_type || "—"}
                        </span>

                        <span>
                          <MapPin size={15} />
                          {record.asset_location || "—"}
                        </span>

                        <span>
                          <CalendarDays size={15} />
                          {formatDate(record.uploaded_at)}
                        </span>

                        <span>
                          <ImageIcon size={15} />
                          {record.processed_width ?? "—"} ×{" "}
                          {record.processed_height ?? "—"} px
                        </span>

                        <span>
                          <Clock3 size={15} />
                          {record.original_format || "—"} →{" "}
                          {record.processed_format || "—"}
                        </span>

                        <span className={`history-yolo-status status-${record.detection_status || "pending"}`}>
                          <Layers size={15} />
                          YOLO: {record.detection_result_state === "completed_zero_detections"
                            ? "Complete · 0 detections"
                            : record.detection_status === "available"
                              ? `${record.detection_count ?? 0} detection${record.detection_count === 1 ? "" : "s"}`
                              : record.detection_result_state === "failed" ? "Inference failed" : record.detection_result_state === "not_processed" ? "Not run" : "Unavailable"}
                        </span>
                      </div>

                      <div className="history-details history-analysis-summary">
                        <span>Classification: {record.classification ? `${record.classification}${Number.isFinite(record.classification_confidence) ? ` · ${(record.classification_confidence * 100).toFixed(1)}%` : ""}` : "Not available"}</span>
                        <span>Severity: {record.severity || "Not available"}</span>
                        <span>Segmentation: {record.segmentation_status || "Not processed"}</span>
                        {record.detection_status === "available" && <span>Mean YOLO confidence: {Number.isFinite(record.detection_confidence_mean) ? `${(record.detection_confidence_mean * 100).toFixed(1)}%` : "Not available"}</span>}
                      </div>

                      <p className="history-id">
                        Image ID: {record.image_id || record.id || "—"}
                      </p>

                      <button
                        type="button"
                        className="primary-button small-button inspect-button"
                        onClick={() => openInspection(record)}
                      >
                        <Activity size={15} />
                        AI Damage Inspection
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        </div>
      </main>

      {/* AI Damage Inspection Modal */}
      {modalOpen && selectedRecord && (
        <div className="modal-backdrop" onClick={closeModal}>
          <div className="inspection-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <p className="eyebrow" style={{ margin: 0 }}>AI DAMAGE INSPECTION</p>
                <h3>{selectedRecord.asset_name} — {selectedRecord.original_filename}</h3>
              </div>
              {hasPermission("reports.generate") && analysisData?.analyzed !== false && <button type="button" className="secondary-button" onClick={() => downloadInspectionReport(selectedRecord)}>Download PDF report</button>}
              <button
                type="button"
                className="icon-button"
                onClick={closeModal}
                aria-label="Close inspection results"
              >
                <X size={20} />
              </button>
            </div>

            <div className="modal-body">
              {/* Inline error from analysis */}
              {modalError && (
                <div
                  className="error-message"
                  role="alert"
                  style={{ display: "flex", alignItems: "center", gap: "10px" }}
                >
                  <AlertCircle size={18} style={{ flexShrink: 0 }} />
                  <span>{modalError}</span>
                </div>
              )}

              {/* Not yet analyzed */}
              {!analysisData && !analyzing && !modalError && (
                <div style={{ textAlign: "center", padding: "40px 20px" }}>
                  <Activity size={48} color="#2458a6" style={{ marginBottom: "12px" }} />
                  <h3>Image Not Yet Inspected by AI</h3>
                  <p className="muted small" style={{ maxWidth: "480px", margin: "0 auto 20px" }}>
                    Run the multi-stage Milestone 2 pipeline: Quality Assessment,
                    Concrete Crack Classification (MobileNetV2), YOLO Road Damage Detection,
                    U-Net Crack Segmentation, and Geometry Extraction.
                    <br />
                    <em style={{ fontSize: "0.78rem", color: "#94a3b8" }}>
                      Note: CPU inference may take 30–120 seconds. Please wait.
                    </em>
                  </p>
                  <button
                    type="button"
                    className="primary-button"
                    onClick={() => triggerAnalysis(selectedRecord)}
                  >
                    <Activity size={18} />
                    Run AI Damage Inspection Now
                  </button>
                </div>
              )}

              {/* Not analyzed + error — show retry */}
              {!analysisData && !analyzing && modalError && (
                <div style={{ textAlign: "center" }}>
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => triggerAnalysis(selectedRecord)}
                    style={{ margin: "0 auto" }}
                  >
                    <RefreshCw size={16} />
                    Retry Inspection
                  </button>
                </div>
              )}

              {/* Analyzing progress */}
              {analyzing && (
                <div style={{ textAlign: "center", padding: "50px 20px" }}>
                  <RefreshCw size={36} className="spin" color="#2458a6" style={{ marginBottom: "14px" }} />
                  <h3>Executing Milestone 2 ML Pipeline…</h3>
                  <p className="muted small">
                    Assessing quality · Classifying crack presence · Detecting damage ·
                    Segmenting crack pixels · Computing geometry.
                    <br />
                    <em style={{ fontSize: "0.78rem", color: "#94a3b8" }}>
                      CPU inference can take 30–120 seconds. This page will update automatically.
                    </em>
                  </p>
                </div>
              )}

              {/* Full Analysis Display */}
              {analysisData && !analyzing && (
                <>
                  {/* View Tabs */}
                  <div className="modal-view-tabs">
                    <button
                      type="button"
                      className={`modal-tab-btn ${activeTab === "annotated" ? "active" : ""}`}
                      onClick={() => setActiveTab("annotated")}
                    >
                      AI Visual Overlay
                    </button>
                    <button
                      type="button"
                      className={`modal-tab-btn ${activeTab === "mask" ? "active" : ""}`}
                      onClick={() => setActiveTab("mask")}
                    >
                      Crack Segmentation Mask
                    </button>
                    <button
                      type="button"
                      className={`modal-tab-btn ${activeTab === "original" ? "active" : ""}`}
                      onClick={() => setActiveTab("original")}
                    >
                      Processed model input
                    </button>
                  </div>

                  {/* Image Display */}
                  <div className="modal-preview-display">
                    {activeTab === "annotated" && (
                      annotatedUrl ? (
                        <img src={annotatedUrl} alt="Annotated detection and crack overlay" />
                      ) : (
                        <span style={{ color: "#94a3b8" }}>Overlay preview not available</span>
                      )
                    )}
                    {activeTab === "mask" && (
                      maskUrl ? (
                        <img src={maskUrl} alt="Binary segmentation mask" />
                      ) : (
                        <span style={{ color: "#94a3b8" }}>Segmentation mask not available</span>
                      )
                    )}
                    {activeTab === "original" && (
                      previews[selectedRecord.image_id] ? (
                        <img src={previews[selectedRecord.image_id]} alt="Original preprocessed" />
                      ) : (
                        <span style={{ color: "#94a3b8" }}>Original image preview not loaded</span>
                      )
                    )}
                  </div>
                  {activeTab === "mask" && (
                    <small className="metric-helper" style={{ margin: "6px 0 14px" }}>
                      Highlights the image regions identified as cracks by the segmentation model.
                    </small>
                  )}

                  {analysisData?.explainability && (
                    <section style={{ margin: "10px 0 18px" }}>
                      <h4 style={{ margin: "0 0 6px" }}>Explainable AI</h4>
                      <p className="muted small" style={{ margin: "0 0 10px" }}>{analysisData.explainability.explanation}</p>
                      {analysisData.explainability.status === "available" ? (
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: "10px" }}>
                          {[["Original uploaded image", explanationOriginalUrl], ["Grad-CAM heatmap", gradcamHeatmapUrl], ["Grad-CAM overlay", gradcamOverlayUrl], ["Grad-CAM++ heatmap", gradcamPpHeatmapUrl], ["Grad-CAM++ overlay", gradcamPpOverlayUrl], ["Input-gradient saliency", saliencyHeatmapUrl], ["Saliency overlay", saliencyOverlayUrl]].map(([label, src]) => (
                            <div className="qa-metric" key={label}><span>{label}</span>{src ? <><img src={src} alt={label} style={{ width: "100%", height: "auto", borderRadius: "6px", marginTop: "6px" }} /><a href={src} download={`${label.toLowerCase().replaceAll(" ", "-")}.${label.includes("heatmap") ? "png" : "jpg"}`}>Download image</a></> : <small className="metric-helper">Image unavailable.</small>}</div>
                          ))}
                        </div>
                      ) : <small className="metric-helper">Grad-CAM is unavailable for this result.</small>}
                      {analysisData.explainability.status === "available" && <p className="metric-helper">Grad-CAM and Grad-CAM++ explain the MobileNetV2 classification; saliency uses input gradients. These visualizations highlight model sensitivity and are not ground-truth damage masks. Attention maps are unsupported for this CNN. Model-to-model comparison is not shown because only the saved MobileNetV2 classification is available for this inspection.</p>}
                    </section>
                  )}

                  {/* Inspection Metric Panels */}
                  <div className="modal-grid">
                    {/* Panel 1: Quality & Classification */}
                    <div className="modal-panel-card">
                      <h4>
                        <CheckCircle2 size={16} color="#059669" />
                        Stage 1: Quality &amp; Classification
                      </h4>
                      <div className="qa-metrics-grid">
                        <div className="qa-metric">
                          <span>Quality Status</span>
                          <strong style={{
                            color: analysisData.quality_assessment?.status === "PASSED"
                              ? "#16a34a" : "#d97706"
                          }}>
                            {analysisData.quality_assessment?.status || "PASSED"}
                          </strong>
                        </div>
                        <div className="qa-metric">
                          <span>Quality Note</span>
                          <strong style={{ fontSize: "0.78rem" }}>
                            {analysisData.quality_assessment?.reason || "—"}
                          </strong>
                        </div>
                        <div className="qa-metric">
                          <span>Sharpness Score</span>
                          <strong>{analysisData.quality_assessment?.sharpness ?? "—"}</strong>
                          <small className="metric-helper">Indicates how clear and detailed the image is. Higher values generally mean a sharper image.</small>
                        </div>
                        <div className="qa-metric">
                          <span>{analysisData.classification?.task_label || "Crack presence classification"}</span>
                          <strong style={{
                            color: analysisData.classification?.status === "unavailable"
                              ? "#b45309"
                              : analysisData.classification?.class_id === 1 ? "#dc2626" : "#16a34a"
                          }}>
                            {analysisData.classification?.status === "unavailable"
                              ? "Model unavailable"
                              : analysisData.classification?.prediction || "Unknown"}
                          </strong>
                          {analysisData.classification?.status === "unavailable" ? (
                            <small className="metric-helper">The required model could not be loaded. This result is not available.</small>
                          ) : analysisData.classification?.prediction === "Cracked" ? (
                            <small className="metric-helper">The model identified signs of cracking in the uploaded image.</small>
                          ) : analysisData.classification?.prediction === "Uncracked" ? (
                            <small className="metric-helper">The model did not identify significant cracks in the uploaded image.</small>
                          ) : null}
                        </div>
                        <div className="qa-metric">
                          <span>Confidence Score</span>
                          <strong>
                            {analysisData.classification?.status === "unavailable"
                              ? "—"
                              : Number.isFinite(analysisData.classification?.confidence)
                                ? `${(analysisData.classification.confidence * 100).toFixed(1)}%`
                                : "—"}
                          </strong>
                          <small className="metric-helper">{analysisData.classification?.status === "unavailable"
                            ? "The required model could not be loaded. This result is not available."
                            : Number.isFinite(analysisData.classification?.confidence)
                              ? "Indicates how strongly the model supports its predicted class. It is not a guarantee of accuracy."
                              : "Confidence score is not available."}</small>
                        </div>
                        <div className="qa-metric">
                          <span>Both classes</span>
                          <strong style={{ fontSize: "0.76rem" }}>
                            {analysisData.classification?.status === "unavailable"
                              ? "Unavailable"
                              : Number.isFinite(analysisData.classification?.probabilities?.Cracked) && Number.isFinite(analysisData.classification?.probabilities?.Uncracked)
                                ? `Cracked: ${(analysisData.classification.probabilities.Cracked * 100).toFixed(1)}% / Uncracked: ${(analysisData.classification.probabilities.Uncracked * 100).toFixed(1)}%`
                                : "Class probabilities unavailable"}
                          </strong>
                        </div>
                      </div>
                    </div>

                    {/* Panel 2: Damage Detection */}
                    <div className="modal-panel-card">
                      <h4>
                        <Layers size={16} color="#2563eb" />
                        Stage 2: YOLO Damage Detection
                      </h4>
                      <p className="small" style={{ margin: "0 0 8px 0" }}>
                        {analysisData.detection?.status === "unavailable"
                          ? /pending authoritative RDD class metadata/i.test(analysisData.detection?.reason || "")
                            ? "This result was saved before the current YOLO model was enabled. Update detection to analyze this inspection with the current model."
                            : analysisData.detection?.reason || "Detection model unavailable."
                          : <>Found <strong>{analysisData.detection?.count ?? 0}</strong> distress bounding box(es) at conf ≥ 0.20:</>}
                      </p>
                      {analysisData.detection?.status === "unavailable" && (
                        <small className="metric-helper">
                          The detector could not run for this inspection. This result is unavailable, not a zero-detection result.
                        </small>
                      )}
                      {analysisData.detection?.detections?.length > 0 ? (
                        <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "0.82rem" }}>
                          {analysisData.detection.detections.map((det, i) => (
                            <li key={i} style={{ marginBottom: "4px" }}>
                              <strong>{det.class_name}</strong>: {(det.confidence * 100).toFixed(1)}% conf
                              <span className="muted"> [x:{det.bbox[0]}, y:{det.bbox[1]},
                              w:{det.bbox[2] - det.bbox[0]}, h:{det.bbox[3] - det.bbox[1]}]</span>
                            </li>
                          ))}
                        </ul>
                      ) : analysisData.detection?.status === "unavailable" ? null : (
                        <p className="muted small" style={{ margin: 0 }}>
                          No road damage bounding boxes detected at this confidence threshold.
                        </p>
                      )}
                      <p className="muted" style={{ fontSize: "0.74rem", marginTop: "10px" }}>
                        Saved YOLO result status: {analysisData.detection?.status || "not reported"}.
                      </p>
                      {detectionRefreshError && <p className="error-message" role="alert">YOLO refresh failed: {detectionRefreshError}</p>}
                      {analysisData.detection?.status !== "available" && hasPermission("analysis.run") && (
                        <button type="button" className="secondary-button" onClick={() => refreshDetection(selectedRecord)} disabled={detectionUpdating || analyzing}>
                          <RefreshCw size={15} className={detectionUpdating ? "spin" : undefined} />
                          {detectionUpdating ? "Updating YOLO…" : "Update YOLO detection"}
                        </button>
                      )}
                      {analysisData.detection?.updated_at && (
                        <small className="metric-helper">YOLO refreshed {formatDate(analysisData.detection.updated_at)}. Other saved analysis results were preserved.</small>
                      )}
                    </div>

                    {/* Panel 3: Segmentation Coverage */}
                    <div className="modal-panel-card">
                      <h4>
                        <Sparkles size={16} color="#7c3aed" />
                        Stage 3: Crack Segmentation
                      </h4>
                      <div className="qa-metrics-grid">
                        {analysisData.segmentation?.status === "unavailable" ? (
                          <div className="qa-metric">
                            <span>Crack Segmentation</span>
                            <strong>Model unavailable</strong>
                            <small className="metric-helper">The required model could not be loaded. This result is not available.</small>
                          </div>
                        ) : Number.isFinite(analysisData.segmentation?.crack_pixel_count) ? (
                          <div className="qa-metric">
                            <span>Crack Area</span>
                            <strong>{analysisData.segmentation.crack_pixel_count.toLocaleString()} px</strong>
                            <small className="metric-helper">Estimated area covered by the crack in pixels.</small>
                          </div>
                        ) : null}
                        {Number.isFinite(analysisData.segmentation?.crack_coverage_percent) && (
                          <div className="qa-metric">
                            <span>Crack Coverage</span>
                            <strong>{analysisData.segmentation.crack_coverage_percent}% of pixels</strong>
                          </div>
                        )}
                      </div>
                      <p className="muted" style={{ fontSize: "0.74rem", marginTop: "8px" }}>
                        Segmentation model status: {analysisData.segmentation?.status || "not reported"}.
                        {analysisData.segmentation?.reason ? ` ${analysisData.segmentation.reason}` : ""}
                      </p>
                    </div>

                    {/* Panel 4: Crack Geometry & Severity */}
                    <div className="modal-panel-card" style={{ gridColumn: "1 / -1" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                        <h4 style={{ margin: 0 }}>
                          <Sparkles size={16} color="#7c3aed" />
                          Stage 4: Crack Geometry &amp; Preliminary Visual Severity
                        </h4>
                        <span className={`severity-chip ${analysisData.severity_assessment?.status === "review_required" ? "sev-review-required" : `sev-${(analysisData.severity_assessment?.category || "none").toLowerCase()}`}`}>
                          {analysisData.severity_assessment?.status === "review_required"
                            ? analysisData.severity_assessment.status_label || "Review Required – Model Disagreement"
                            : analysisData.severity_assessment?.status === "insufficient_data"
                              ? "Severity: Insufficient data"
                              : `Severity: ${analysisData.severity_assessment?.category || "Unavailable"}`}
                        </span>
                      </div>
                      {!analysisData.severity_assessment ? (
                        <div className="severity-legacy-notice">
                          <p className="muted small" style={{ margin: "0 0 8px" }}>This saved inspection has no severity assessment. Re-run the inspection to calculate one; the stored model results are preserved.</p>
                          <button type="button" className="secondary-button" onClick={() => triggerAnalysis(selectedRecord)}>
                            <RefreshCw size={15} /> Re-run inspection
                          </button>
                        </div>
                      ) : (
                        <>
                      <p className="muted small" style={{ margin: "0 0 8px" }}>{analysisData.severity_assessment.explanation || "Severity could not be assessed."}</p>
                      {analysisData.severity_assessment.detection_context && <small className="metric-helper">YOLO context: {analysisData.severity_assessment.detection_context.status === "available" ? `${analysisData.severity_assessment.detection_context.detected_instances ?? 0} detected instances${analysisData.severity_assessment.detection_context.damage_categories?.length ? ` · ${analysisData.severity_assessment.detection_context.damage_categories.join(", ")}` : ""}` : "unavailable"}. {analysisData.severity_assessment.detection_context.note}</small>}
                      {(analysisData.severity_assessment.score_breakdown || []).map((item) => (
                        <small className="metric-helper" key={item.key}>{item.name}: {item.value}{item.unit ? ` ${item.unit}` : ""} · {item.score_contribution.toFixed(1)} / {item.maximum_contribution.toFixed(0)} points</small>
                      ))}
                      {!analysisData.severity_assessment.score_breakdown?.length && (analysisData.severity_assessment.contributing_factors || []).map((factor, index) => (
                        <small className="metric-helper" key={index}>{factor.name}: {factor.value}{factor.unit ? ` ${factor.unit}` : ""}{Number.isFinite(factor.maximum_contribution) && factor.maximum_contribution > 0 ? ` · ${factor.score_contribution} / ${factor.maximum_contribution} points` : Number.isFinite(factor.score_contribution) ? ` · ${factor.score_contribution} points` : ""}</small>
                      ))}
                      {(analysisData.severity_assessment.missing_information || []).map((item, index) => (
                        <small className="metric-helper" key={`missing-${index}`}>{item}</small>
                      ))}
                      <div className="qa-metrics-grid">
                        <div className="qa-metric"><span>{analysisData.severity_assessment.status === "review_required" ? "Provisional geometry score (review only)" : "Visual severity score"}</span><strong>{Number.isFinite(analysisData.severity_assessment.score) ? `${analysisData.severity_assessment.score}/100` : "Unavailable"}</strong></div>
                        <div className="qa-metric"><span>Assessment confidence</span><strong>{analysisData.severity_assessment?.assessment_confidence || "Unavailable"}</strong></div>
                        <div className="qa-metric"><span>Scale calibration</span><strong>{analysisData.geometry?.calibration?.status === "calibrated" ? `${analysisData.geometry.calibration.method}: ${analysisData.geometry.calibration.mm_per_pixel} mm/px` : analysisData.geometry?.calibration?.status || "uncalibrated"}</strong></div>
                        {analysisData.geometry?.status === "unavailable" && (
                          <small className="metric-helper" style={{ gridColumn: "1 / -1" }}>The required model could not be loaded. This result is not available.</small>
                        )}
                        {!geometryAvailable && (
                          <small className="metric-helper" style={{ gridColumn: "1 / -1" }}>Geometry measurements are hidden because this saved inspection does not have a verified segmentation result.</small>
                        )}
                        {geometryAvailable && Number.isFinite(analysisData.geometry?.crack_pixel_area) && (
                          <div className="qa-metric">
                            <span>Crack Area</span>
                            <strong>{analysisData.geometry.crack_pixel_area.toLocaleString()} px{Number.isFinite(analysisData.geometry.area_percentage) ? ` (${analysisData.geometry.area_percentage}%)` : ""}</strong>
                            <small className="metric-helper">Estimated area covered by the crack in pixels.</small>
                          </div>
                        )}
                        {geometryAvailable && Number.isFinite(analysisData.geometry?.skeleton_length_px) && (
                          <div className="qa-metric">
                            <span>Crack Length</span>
                            <strong>{analysisData.geometry.skeleton_length_px} px</strong>
                            <small className="metric-helper">Estimated length of the identified crack region.</small>
                            {Number.isFinite(analysisData.geometry.crack_length_mm) && <small className="metric-helper">{analysisData.geometry.crack_length_mm} mm (calibrated)</small>}
                          </div>
                        )}
                        {geometryAvailable && Number.isFinite(analysisData.geometry?.mean_width_px) && (
                          <div className="qa-metric">
                            <span>Mean Crack Width</span>
                            <strong>{analysisData.geometry.mean_width_px} px</strong>
                            <small className="metric-helper">Estimated width of the identified crack region.</small>
                            {Number.isFinite(analysisData.geometry.mean_width_mm) && <small className="metric-helper">{analysisData.geometry.mean_width_mm} mm (calibrated)</small>}
                          </div>
                        )}
                        {geometryAvailable && Number.isFinite(analysisData.geometry?.min_width_px) && (
                          <div className="geometry-metric">
                            <span>Minimum estimated width</span>
                            <strong>{analysisData.geometry.min_width_px} px</strong>
                          </div>
                        )}
                        {geometryAvailable && Number.isFinite(analysisData.geometry?.max_width_px) && (
                          <div className="qa-metric">
                            <span>Max Crack Width</span>
                            <strong>{analysisData.geometry.max_width_px} px</strong>
                            <small className="metric-helper">Estimated width of the identified crack region.</small>
                            {Number.isFinite(analysisData.geometry.max_width_mm) && <small className="metric-helper">{analysisData.geometry.max_width_mm} mm (calibrated)</small>}
                          </div>
                        )}
                        {geometryAvailable && Number.isFinite(analysisData.geometry?.num_branches) && (
                          <div className="qa-metric">
                            <span>Crack Branches</span>
                            <strong>{analysisData.geometry.num_branches} component(s)</strong>
                          </div>
                        )}
                        {geometryAvailable && Number.isFinite(analysisData.geometry?.orientation_deg) && (
                          <div className="qa-metric">
                            <span>Principal Orientation</span>
                            <strong>{analysisData.geometry.orientation_deg}°</strong>
                          </div>
                        )}
                      </div>
                      <p className="muted small" style={{ marginTop: "10px", marginBottom: 0, fontStyle: "italic" }}>
                        * Measurements are in pixels unless a valid calibration is supplied. Severity is preliminary and is not a structural safety assessment.
                      </p>
                        </>
                      )}
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
