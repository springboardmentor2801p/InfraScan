
// import { useEffect, useState } from "react";
// import { Link } from "react-router-dom";
// import {
//   LayoutDashboard,
//   Building2,
//   Upload,
//   History,
//   LogOut,
//   MapPin,
//   ArrowRight,
//   Image as ImageIcon,
// } from "lucide-react";
// import api from "../api/api";
// import "../index.css";

// export default function Dashboard() {
//   const [profile, setProfile] = useState(null);
//   const [assets, setAssets] = useState([]);
//   const [history, setHistory] = useState([]);
//   const [error, setError] = useState("");
//   const [loading, setLoading] = useState(true);

//   useEffect(() => {
//     async function loadDashboard() {
//       try {
//         const [
//           profileResponse,
//           assetsResponse,
//           historyResponse,
//         ] = await Promise.all([
//           api.get("/auth/me"),
//           api.get("/assets"),
//           api.get("/images/history"),
//         ]);

//         setProfile(profileResponse.data);
//         setAssets(assetsResponse.data);
//         setHistory(historyResponse.data);
//       } catch (err) {
//         setError(
//           err.response?.data?.detail ||
//             "Unable to load dashboard data."
//         );
//       } finally {
//         setLoading(false);
//       }
//     }

//     loadDashboard();
//   }, []);

//   function signOut() {
//     localStorage.removeItem("infrascan_token");
//     window.location.href = "/login";
//   }

//   function formatDate(value) {
//     if (!value) return "Date unavailable";

//     const date = new Date(value);

//     return Number.isNaN(date.getTime())
//       ? "Date unavailable"
//       : date.toLocaleString();
//   }

//   return (
//     <div className="dashboard-layout">
//       {/* Sidebar */}
//       <AppSidebar onLogout={logout} />

//       {/* Main Dashboard */}
//       <main className="dashboard-main">
//         <div className="page-container">

//           {/* Highlighted Welcome Banner */}
//           <section className="welcome-banner">
//             <div className="welcome-content">
//               <p className="welcome-eyebrow">
//                 <span className="welcome-dot"></span>
//                 INFRASTRUCTURE MANAGEMENT
//               </p>

//               <h1>
//                 Welcome back,{" "}
//                 <span>{profile?.name || "User"}</span>
//               </h1>

//               <p className="welcome-description">
//                 Monitor your infrastructure assets and keep track
//                 of your latest inspection images in one place.
//               </p>
//             </div>

//             <div className="welcome-icon">
//               <Building2 size={38} strokeWidth={1.5} />
//             </div>
//           </section>

//           {/* Error Message */}
//           {error && (
//             <div className="history-error">
//               {error}
//             </div>
//           )}

//           {/* Summary Cards */}
//           <div className="summary-grid">
//             <div className="summary-card">
//               <div className="summary-icon">
//                 <Building2 size={20} />
//               </div>

//               <p>Total infrastructure assets</p>

//               <h2>
//                 {loading ? "—" : assets.length}
//               </h2>
//             </div>

//             <div className="summary-card">
//               <div className="summary-icon">
//                 <ImageIcon size={20} />
//               </div>

//               <p>Total image uploads</p>

//               <h2>
//                 {loading ? "—" : history.length}
//               </h2>
//             </div>

//             <div className="summary-card">
//               <div className="summary-icon">
//                 <History size={20} />
//               </div>

//               <p>Assets with uploads</p>

//               <h2>
//                 {loading
//                   ? "—"
//                   : new Set(
//                       history.map((item) => item.asset_id)
//                     ).size}
//               </h2>
//             </div>
//           </div>

//           {/* Recent Image Uploads */}
//           <section className="content-panel">
//             <div className="page-header">
//               <div>
//                 <h2>Recent Image Uploads</h2>

//                 <p className="page-description">
//                   Latest images saved in your inspection history.
//                 </p>
//               </div>

//               <Link
//                 to="/history"
//                 className="secondary-button"
//               >
//                 View History
//                 <ArrowRight size={16} />
//               </Link>
//             </div>

//             {loading ? (
//               <div className="history-message">
//                 Loading dashboard...
//               </div>
//             ) : history.length === 0 ? (
//               <div className="history-empty">
//                 <ImageIcon size={32} />

//                 <h3>No images uploaded yet</h3>

//                 <p>
//                   Your uploaded infrastructure images will
//                   appear here.
//                 </p>
//               </div>
//             ) : (
//               <div className="history-list">
//                 {history.slice(0, 5).map((item) => (
//                   <article
//                     className="history-card"
//                     key={item.image_id}
//                   >
//                     <div className="history-preview">
//                       <ImagePreview
//                         imageId={item.image_id}
//                       />
//                     </div>

//                     <div className="history-card-content">
//                       <div className="history-card-heading">
//                         <div>
//                           <h3>{item.asset_name}</h3>
//                           <p>{item.original_filename}</p>
//                         </div>

//                         <span className="history-tag">
//                           Uploaded
//                         </span>
//                       </div>

//                       <div className="history-details">
//                         <span>
//                           <MapPin size={15} />
//                           {item.asset_location}
//                         </span>

//                         <span>
//                           {formatDate(item.uploaded_at)}
//                         </span>
//                       </div>
//                     </div>
//                   </article>
//                 ))}
//               </div>
//             )}
//           </section>
//         </div>
//       </main>
//     </div>
//   );
// }

// /* Image Preview */
// function ImagePreview({ imageId }) {
//   const [url, setUrl] = useState("");

//   useEffect(() => {
//     let objectUrl;

//     api
//       .get(`/images/${imageId}/preview`, {
//         responseType: "blob",
//       })
//       .then((response) => {
//         objectUrl = URL.createObjectURL(response.data);
//         setUrl(objectUrl);
//       })
//       .catch(() => {});

//     return () => {
//       if (objectUrl) {
//         URL.revokeObjectURL(objectUrl);
//       }
//     };
//   }, [imageId]);

//   return url ? (
//     <img
//       src={url}
//       alt="Processed infrastructure"
//     />
//   ) : (
//     <div className="preview-placeholder">
//       <ImageIcon size={28} />
//       <span>Image preview</span>
//     </div>
//   );
// }

import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AppSidebar from "../components/AppSidebar";
import { ShieldCheck, Building2, Upload, History, ArrowUpRight, ArrowLeftRight, BarChart2, MapPin, Wrench } from "lucide-react";
import api, { getApiErrorMessage } from "../api/api";
import { hasPermission } from "../auth/permissions";

function DashboardDistribution({ title, values = {} }) {
  const entries = Object.entries(values).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, count]) => Number(count) || 0));
  return <article className="content-panel dashboard-data-card">
    <h3>{title}</h3>
    {entries.length ? entries.map(([label, count], index) => <div className="dashboard-distribution-row" key={label}>
      <div><span>{label}</span><strong>{count}</strong></div>
      <span className="dashboard-distribution-track"><i style={{ width: `${Math.max(count ? 2 : 0, (count / max) * 100)}%`, background: ["#315b99", "#27a078", "#e29a31", "#a767c6", "#d85f52"][index % 5] }} /></span>
    </div>) : <p className="muted small">No saved values for this selection.</p>}
  </article>;
}

export default function Dashboard() {
  const navigate = useNavigate();
  const [overview, setOverview] = useState(null);
  const [overviewLoading, setOverviewLoading] = useState(true);
  const [overviewError, setOverviewError] = useState("");
  const [dashboardFilters, setDashboardFilters] = useState({ start_date: "", end_date: "", asset_id: "", classification: "", severity: "", maintenance_status: "" });
  const [appliedFilters, setAppliedFilters] = useState({ start_date: "", end_date: "", asset_id: "", classification: "", severity: "", maintenance_status: "" });
  const [mlSummary, setMlSummary] = useState(null);
  const [mlLoading, setMlLoading] = useState(() => hasPermission("models.view"));
  const [platformHealth, setPlatformHealth] = useState(null);
  const [healthError, setHealthError] = useState("");
  const [error, setError] = useState("");

  const roleName = localStorage.getItem("infrascan_role") || "Infrastructure Inspector";
  const role = roleName.toLocaleLowerCase();
  const roleResponsibilities = role.includes("civil") ? [
    "Analyze AI-generated damage results and review crack detection and segmentation.",
    "Analyze crack geometry and severity; validate damage assessments.",
    "Provide engineering and repair recommendations; generate engineering reports.",
  ] : role.includes("inspector") ? [
    "Register infrastructure assets and manage assigned inspections.",
    "Capture and upload infrastructure images; record GPS coordinates and inspection details.",
    "Check image quality, view AI analysis results, and submit inspection reports.",
  ] : role.includes("maintenance") ? [
    "Create and manage maintenance work orders; schedule and assign repair activities.",
    "Manage materials, equipment and costs; track maintenance progress.",
    "Upload repair photographs and verify repair completion.",
  ] : role.includes("manager") ? [
    "Monitor infrastructure assets and assign inspection tasks.",
    "View damage maps and analytics; review engineering assessments.",
    "Approve maintenance plans, monitor teams and maintenance activities, and generate management reports.",
  ] : [
    "Manage users and accounts; assign roles and permissions.",
    "Manage infrastructure data, AI models and versions.",
    "Monitor system health and API performance; manage notifications, security and system configurations.",
  ];
  const dashboardFocus = role.includes("civil") ? {
    title: "Engineering review workspace",
    description: "Compare saved AI findings, inspect geometry and severity, and review the available inspection evidence. AI results remain preliminary until an engineer records a review in a supported workflow.",
  } : role.includes("maintenance") ? {
    title: "Maintenance operations",
    description: "Track pending, scheduled, in-progress, deferred, and completed maintenance work, then review inspection evidence linked to each asset.",
  } : role.includes("manager") ? {
    title: "Infrastructure operations overview",
    description: "Monitor asset condition, inspection activity, damage trends, mapped locations, and maintenance progress across the available records.",
  } : role.includes("admin") ? {
    title: "Administration and platform activity",
    description: "Manage accounts and access roles, then review infrastructure records, model summaries, and audit activity.",
  } : {
    title: "Inspection workspace",
    description: "Register infrastructure assets, manage assigned inspections, review AI results, and submit inspection reports.",
  };
  const summaryCards = [
    ["Total infrastructure assets", overview?.summary?.total_assets],
    ["Saved inspections", overview?.summary?.total_inspections],
    ["Inspected assets", overview?.summary?.inspected_assets],
    ["Assets with recorded damage", overview?.summary?.assets_with_recorded_damage],
    ["Critical / high priority", overview?.summary?.critical_high_priority_assets],
    ["Review-required inspections", overview?.summary?.review_required_inspections],
    ...(hasPermission("maintenance.view") ? [
      ["Pending maintenance", overview?.summary?.pending_maintenance],
      ["Completed maintenance", overview?.summary?.completed_maintenance],
    ] : []),
  ];

  const loadOverview = useCallback(async (values, signal) => {
    try {
      const params = Object.fromEntries(Object.entries(values).filter(([, value]) => value !== ""));
      const response = await api.get("/dashboard/overview", { params, signal });
      if (!signal?.aborted) { setOverview(response.data); setOverviewError(""); }
    } catch (err) {
      if (!signal?.aborted) setOverviewError(getApiErrorMessage(err, "Unable to load inspection dashboard data."));
    } finally { if (!signal?.aborted) setOverviewLoading(false); }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => loadOverview(appliedFilters, controller.signal), 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [loadOverview, appliedFilters]);

  useEffect(() => {
    if (!hasPermission("models.view")) return undefined;
    const controller = new AbortController();
    api.get("/ml/reports/summary", { signal: controller.signal }).then((response) => { if (!controller.signal.aborted) setMlSummary(response.data); })
      .catch((err) => { if (!controller.signal.aborted) setError(getApiErrorMessage(err, "Saved model evaluation summary is unavailable.")); })
      .finally(() => { if (!controller.signal.aborted) setMlLoading(false); });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!hasPermission("system.health.view")) return undefined;
    const controller = new AbortController();
    api.get("/admin/system/health", { signal: controller.signal })
      .then(({ data }) => { if (!controller.signal.aborted) { setPlatformHealth(data); setHealthError(""); } })
      .catch((err) => { if (!controller.signal.aborted) setHealthError(getApiErrorMessage(err, "Platform health is unavailable.")); });
    return () => controller.abort();
  }, []);

  function updateDashboardFilter(field, value) {
    setDashboardFilters((current) => ({ ...current, [field]: value }));
  }

  function clearDashboardFilters() {
    const reset = {
      start_date: "",
      end_date: "",
      asset_id: "",
      classification: "",
      severity: "",
      maintenance_status: "",
    };
    setDashboardFilters(reset);
    setOverviewLoading(true);
    setAppliedFilters(reset);
  }

  function applyDashboardFilters() {
    setOverviewLoading(true);
    setAppliedFilters(dashboardFilters);
  }

  function refreshOverview() {
    setOverviewLoading(true);
    loadOverview(appliedFilters);
  }

  function logout() {
    localStorage.removeItem("infrascan_token");
    localStorage.removeItem("infrascan_role");
    localStorage.removeItem("infrascan_permissions");
    navigate("/login", { replace: true });
  }

  return (
    <div className="app-layout">
      <AppSidebar onLogout={logout} />

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">WORKSPACE OVERVIEW</p>
            <h1>{dashboardFocus.title}</h1>
            <p className="muted">{dashboardFocus.description}</p>
          </div>
          <span className="role-chip">{roleName}</span>
        </header>

        {error && <p className="error-message" role="alert">{error}</p>}
        {overviewError && <div className="error-message dashboard-load-error" role="alert"><span>{overviewError}</span><button className="secondary-button small-button" onClick={refreshOverview}>Try again</button></div>}

        <section className="welcome-panel">
          <div>
            <p className="eyebrow">INFRASTRUCTURE INTELLIGENCE</p>
            <h2>Welcome to InfraScan</h2>
            <p>
              Manage assets, upload infrastructure images, and review
              preprocessing records from one workspace.
            </p>
          </div>
          <ShieldCheck size={56} strokeWidth={1.4} />
        </section>

        <section className="content-panel" aria-labelledby="role-responsibilities-title">
          <div className="section-heading"><div><h2 id="role-responsibilities-title">Your role responsibilities</h2><p className="muted small">{roleName}</p></div></div>
          <ul>{roleResponsibilities.map((responsibility) => <li key={responsibility}>{responsibility}</li>)}</ul>
        </section>

        <section className="content-panel dashboard-filter-panel" aria-labelledby="dashboard-filters-title">
          <div className="section-heading">
            <div>
              <h2 id="dashboard-filters-title">Inspection dashboard filters</h2>
              <p className="muted small">Summary cards, distributions, and activity use this same filter selection.</p>
            </div>
          </div>
          <div className="dashboard-filter-grid">
            <label className="dashboard-filter-field">
              From date
              <input
                type="date"
                value={dashboardFilters.start_date}
                onChange={(event) => updateDashboardFilter("start_date", event.target.value)}
              />
            </label>
            <label className="dashboard-filter-field">
              To date
              <input
                type="date"
                value={dashboardFilters.end_date}
                onChange={(event) => updateDashboardFilter("end_date", event.target.value)}
              />
            </label>
            <label className="dashboard-filter-field">
              Asset
              <select
                value={dashboardFilters.asset_id}
                onChange={(event) => updateDashboardFilter("asset_id", event.target.value)}
              >
                <option value="">All assets</option>
                {(overview?.filter_options?.assets || []).map((asset) => (
                  <option key={asset.id} value={asset.id}>{asset.name}</option>
                ))}
              </select>
            </label>
            <label className="dashboard-filter-field">
              Classification
              <select
                value={dashboardFilters.classification}
                onChange={(event) => updateDashboardFilter("classification", event.target.value)}
              >
                <option value="">All recorded</option>
                {(overview?.filter_options?.classifications || []).map((value) => (
                  <option key={value} value={value}>{value}</option>
                ))}
              </select>
            </label>
            <label className="dashboard-filter-field">
              Severity
              <select
                value={dashboardFilters.severity}
                onChange={(event) => updateDashboardFilter("severity", event.target.value)}
              >
                <option value="">All recorded</option>
                {(overview?.filter_options?.severities || []).map((value) => (
                  <option key={value} value={value}>{value}</option>
                ))}
              </select>
            </label>
            {hasPermission("maintenance.view") && <label className="dashboard-filter-field">
              Maintenance status
              <select
                value={dashboardFilters.maintenance_status}
                onChange={(event) => updateDashboardFilter("maintenance_status", event.target.value)}
              >
                <option value="">All statuses</option>
                {["Pending", "Scheduled", "In Progress", "Completed", "Deferred"].map((value) => (
                  <option key={value} value={value}>{value}</option>
                ))}
              </select>
            </label>}
          </div>
          <div className="button-row dashboard-filter-actions">
            <button type="button" className="secondary-button" onClick={clearDashboardFilters}>Clear filters</button>
            <button type="button" className="primary-button" onClick={applyDashboardFilters}>Apply filters</button>
          </div>
        </section>

        <section className="stats-grid dashboard-overview-stats">
          {summaryCards.map(([label, value]) => <article className="stat-card" key={label}><span className="stat-icon"><BarChart2 size={21} /></span><p>{label}</p><h2>{overviewLoading ? "…" : value ?? "—"}</h2></article>)}
        </section>

        {hasPermission("system.health.view") && <section className="content-panel" aria-label="Platform health">
          <div className="section-heading"><div><p className="eyebrow">ADMINISTRATION</p><h2>Platform health</h2><p className="muted small">Live API and database status; ML module availability.</p></div><Link className="secondary-button" to="/admin/users">Users and audit activity</Link></div>
          {healthError ? <div className="history-error" role="alert">{healthError}</div> : platformHealth ? <><div className="stats-grid">{[["API", platformHealth.api], ["Database", platformHealth.database], ["ML modules", platformHealth.ml_pipeline_modules]].map(([label, value]) => <article className="stat-card" key={label}><p>{label}</p><h2>{value || "Unavailable"}</h2></article>)}</div><p className="muted small">Checkpoint availability and versions are shown in the model inventory below.</p></> : <p className="muted" role="status">Checking platform health…</p>}
        </section>}

        {overview && !overviewLoading && <>
          <div className="dashboard-overview-charts">
            <DashboardDistribution title="Classification distribution" values={overview.classification_distribution} />
            <DashboardDistribution title="YOLO detected damage categories" values={overview.detection_category_distribution} />
            <DashboardDistribution title="Severity distribution" values={overview.severity_distribution} />
            <DashboardDistribution title="Inspection status distribution" values={overview.inspection_status_distribution} />
          </div>
          <section className="content-panel">
            <div className="section-heading"><div><h2>Damage by infrastructure asset</h2></div>{hasPermission("analytics.view") && <Link className="secondary-button" to="/analytics">Open damage analytics</Link>}</div>
            {overview.damage_by_asset?.length ? <div className="table-wrap"><table><thead><tr><th>Asset</th><th>Inspections</th><th>Damage observations</th><th>Review required</th><th>History</th></tr></thead><tbody>{overview.damage_by_asset.map((item) => <tr key={item.asset_id}><td>{item.asset_name}</td><td>{item.inspections}</td><td>{item.damage_observations}</td><td>{item.review_required}</td><td><Link to={`/comparison?asset_id=${item.asset_id}`}>Compare</Link></td></tr>)}</tbody></table></div> : <div className="feature-empty compact-empty">No saved inspection data matches these filters.</div>}
          </section>
          <section className="content-panel">
            <div className="section-heading"><div><h2>Recent inspection activity</h2><p className="muted small">Review-required results remain visible and are routed for review.</p></div><Link className="secondary-button" to="/history">All inspections</Link></div>
            {overview.recent_inspections?.length ? <div className="table-wrap"><table><thead><tr><th>Date</th><th>Asset</th><th>Classification</th><th>Severity / state</th><th>Status</th><th>Details</th></tr></thead><tbody>{overview.recent_inspections.map((item) => <tr key={item.image_id}><td>{item.uploaded_at ? new Date(item.uploaded_at).toLocaleString("en-IN") : "—"}</td><td>{item.asset_name}</td><td>{item.classification || "Unavailable"}</td><td>{item.severity || "Unavailable"}</td><td>{item.inspection_status}</td><td><Link to={item.detail_url}>Open</Link></td></tr>)}</tbody></table></div> : <div className="feature-empty compact-empty">No recent inspection records.</div>}
          </section>
          <div className="dashboard-overview-charts">
            <section className="content-panel"><div className="section-heading"><div><h2>Recently updated assets</h2></div></div>{overview.recent_assets?.length ? <ul className="dashboard-activity-list">{overview.recent_assets.map((item) => <li key={item.asset_id}><Building2 size={16} /><span>{item.asset_name}</span><small>{item.updated_at ? new Date(item.updated_at).toLocaleDateString("en-IN") : "—"}</small></li>)}</ul> : <p className="muted small">No asset update timestamps are recorded yet.</p>}</section>
            {hasPermission("maintenance.view") && <section className="content-panel"><div className="section-heading"><div><h2>Latest maintenance activity</h2></div><Link to="/maintenance">Manage</Link></div>{overview.recent_maintenance?.length ? <ul className="dashboard-activity-list">{overview.recent_maintenance.map((item) => <li key={item.id}><Wrench size={16} /><span>{item.asset_name} · {item.status}</span><small>{item.priority}</small></li>)}</ul> : <p className="muted small">No maintenance records have been created.</p>}</section>}
          </div>
        </>}

        <section className="content-panel">
          <div className="section-heading">
            <div>
              <h2>Quick actions</h2>
              <p className="muted">Continue working on your inspections.</p>
            </div>
          </div>

          <div className="quick-actions">
            {hasPermission("assets.view") && <Link className="action-card" to="/assets">
              <Building2 size={23} />
              <h3>Manage assets</h3>
              <p>{hasPermission("assets.create") ? "Create and review infrastructure records." : "Review infrastructure records."}</p>
              <ArrowUpRight size={18} />
            </Link>}
            {hasPermission("images.upload") && <Link className="action-card" to="/image-upload">
              <Upload size={23} />
              <h3>Upload an image</h3>
              <p>Save an image and generate its processed version.</p>
              <ArrowUpRight size={18} />
            </Link>}
            {hasPermission("inspections.view") && <Link className="action-card" to="/history">
              <History size={23} />
              <h3>Inspection history</h3>
              <p>Review previous uploads and processing details.</p>
              <ArrowUpRight size={18} />
            </Link>}
            {hasPermission("inspections.view") && <Link className="action-card" to="/comparison">
              <ArrowLeftRight size={23} />
              <h3>Compare inspections</h3>
              <p>Review saved condition measurements across dates for an asset.</p>
              <ArrowUpRight size={18} />
            </Link>}
            {hasPermission("mapping.view") && <Link className="action-card" to="/mapping"><MapPin size={23} /><h3>Damage map</h3><p>View assets at recorded GPS coordinates.</p><ArrowUpRight size={18} /></Link>}
            {hasPermission("maintenance.view") && <Link className="action-card" to="/maintenance"><Wrench size={23} /><h3>{hasPermission("maintenance.update") ? "Maintenance workflow" : "Maintenance activity"}</h3><p>Review current priorities and work status.</p><ArrowUpRight size={18} /></Link>}
            {hasPermission("analytics.view") && <Link className="action-card" to="/analytics"><BarChart2 size={23} /><h3>Damage analytics</h3><p>Explore saved inspection distributions and trends.</p><ArrowUpRight size={18} /></Link>}
            {hasPermission("models.view") && <Link className="action-card" to="/history">
              <BarChart2 size={23} />
              <h3>Model evaluation</h3>
              <p>View Milestone 2 ML pipeline metrics and pilot evaluation results.</p>
              <ArrowUpRight size={18} />
            </Link>}
          </div>
        </section>

        {/* Milestone 2: Machine Learning Pipeline Evaluation */}
        {hasPermission("models.view") && <section className="content-panel ml-overview-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">MACHINE LEARNING PIPELINE</p>
              <h2>Milestone 2 Model Performance & Quantitative Evaluation</h2>
              <p className="muted small">
                Classification and segmentation show saved held-out results; YOLO shows India validation metrics. Each task uses its own dataset and evaluation metrics.
              </p>
            </div>
            <span className="badge-pill">Milestone 2 Active</span>
          </div>

          {mlLoading ? (
            <p className="muted small">Loading model evaluation metrics...</p>
          ) : !mlSummary ? (
            <p className="muted small">Model evaluation summary is currently unavailable.</p>
          ) : (
            <>
              <p className="muted small">
                {mlSummary.models?.classification?.test_provenance_available
                  ? `Classification results use ${mlSummary.models?.classification?.sample_size?.test ?? "N/A"} held-out test images from the saved experiment.`
                  : "Classification test provenance is not available."} Segmentation results use the saved held-out test. YOLO metrics are validation-only; checkpoint availability is checked independently at runtime.
              </p>
              <div className="ml-models-grid">
                {/* Classification Card */}
                <div className="ml-model-card">
                  <div className="ml-model-header">
                    <span className="ml-model-badge badge-cls">Classification</span>
                    <h4>{mlSummary.models?.classification?.model_name || "MobileNetV2"}</h4>
                  </div>
                  <p className="ml-model-desc">{mlSummary.models?.classification?.objective}</p>
                  <div className="ml-metrics-row">
                    <div className="ml-metric-item">
                      <span className="metric-label">Accuracy</span>
                      <strong className="metric-val">
                        {mlSummary.models?.classification?.metrics?.accuracy == null ? "N/A" : `${(mlSummary.models.classification.metrics.accuracy * 100).toFixed(1)}%`}
                      </strong>
                    </div>
                    <div className="ml-metric-item">
                      <span className="metric-label">F1-Score</span>
                      <strong className="metric-val">
                        {mlSummary.models?.classification?.metrics?.f1_score == null ? "N/A" : mlSummary.models.classification.metrics.f1_score.toFixed(4)}
                      </strong>
                    </div>
                    <div className="ml-metric-item">
                      <span className="metric-label">Precision</span>
                      <strong className="metric-val">
                        {mlSummary.models?.classification?.metrics?.precision == null ? "N/A" : mlSummary.models.classification.metrics.precision.toFixed(4)}
                      </strong>
                    </div>
                    <div className="ml-metric-item">
                      <span className="metric-label">Recall</span>
                      <strong className="metric-val">
                        {mlSummary.models?.classification?.metrics?.recall == null ? "N/A" : mlSummary.models.classification.metrics.recall.toFixed(4)}
                      </strong>
                    </div>
                  </div>
                  <div className="ml-dataset-note">
                    Dataset: {mlSummary.models?.classification?.dataset} (
                    {mlSummary.models?.classification?.sample_size?.total ?? "N/A"} total samples; test set: {mlSummary.models?.classification?.sample_size?.test ?? "N/A"} images, {mlSummary.models?.classification?.epochs ?? "N/A"} epochs)
                  </div>
                </div>

                {/* Detection Card */}
                <div className="ml-model-card">
                  <div className="ml-model-header">
                    <span className="ml-model-badge badge-det">YOLO Detection</span>
                    <h4>{mlSummary.models?.detection?.model_name || "YOLO11n India RDD"}</h4>
                  </div>
                  <p className="ml-model-desc">{mlSummary.models?.detection?.objective}</p>
                  <p className="ml-dataset-note">
                    Metrics scope: {mlSummary.models?.detection?.metrics_scope || "unavailable"}.
                    {mlSummary.models?.detection?.inference_available
                      ? " Installed checkpoint loaded and class order validated for inference."
                      : ` Inference unavailable until ${mlSummary.models?.detection?.checkpoint_expected_path || "the selected checkpoint"} is installed.`}
                  </p>
                  <div className="ml-metrics-row">
                    <div className="ml-metric-item">
                      <span className="metric-label">{mlSummary.models?.detection?.metrics_scope === "validation_only" ? "Validation mAP@50" : "mAP@50"}</span>
                      <strong className="metric-val">
                        {mlSummary.models?.detection?.metrics?.mAP50 == null ? "N/A" : mlSummary.models.detection.metrics.mAP50.toFixed(4)}
                      </strong>
                    </div>
                    <div className="ml-metric-item">
                      <span className="metric-label">{mlSummary.models?.detection?.metrics_scope === "validation_only" ? "Validation recall" : "Recall"}</span>
                      <strong className="metric-val">
                        {mlSummary.models?.detection?.metrics?.recall == null ? "N/A" : mlSummary.models.detection.metrics.recall.toFixed(4)}
                      </strong>
                    </div>
                    <div className="ml-metric-item">
                      <span className="metric-label">{mlSummary.models?.detection?.metrics_scope === "validation_only" ? "Validation precision" : "Precision"}</span>
                      <strong className="metric-val">
                        {mlSummary.models?.detection?.metrics?.precision == null ? "N/A" : mlSummary.models.detection.metrics.precision.toFixed(4)}
                      </strong>
                    </div>
                    <div className="ml-metric-item">
                      <span className="metric-label">{mlSummary.models?.detection?.metrics_scope === "validation_only" ? "Validation mAP@50–95" : "mAP@50–95"}</span>
                      <strong className="metric-val">
                        {mlSummary.models?.detection?.metrics?.mAP50_95 == null ? "N/A" : mlSummary.models.detection.metrics.mAP50_95.toFixed(4)}
                      </strong>
                    </div>
                  </div>
                  <div className="ml-dataset-note">
                    Dataset: {mlSummary.models?.detection?.dataset} (
                    {mlSummary.models?.detection?.sample_size?.total ?? "N/A"} samples, {mlSummary.models?.detection?.epochs ?? "N/A"} epochs)
                  </div>
                </div>

                {/* Segmentation Card */}
                <div className="ml-model-card">
                  <div className="ml-model-header">
                    <span className="ml-model-badge badge-seg">U-Net Segmentation</span>
                    <h4>{mlSummary.models?.segmentation?.model_name || "Lightweight U-Net"}</h4>
                  </div>
                  <p className="ml-model-desc">{mlSummary.models?.segmentation?.objective}</p>
                  <div className="ml-metrics-row">
                    <div className="ml-metric-item">
                      <span className="metric-label">Mean IoU</span>
                      <strong className="metric-val">
                        {mlSummary.models?.segmentation?.metrics?.mean_iou == null ? "N/A" : mlSummary.models.segmentation.metrics.mean_iou.toFixed(4)}
                      </strong>
                    </div>
                    <div className="ml-metric-item">
                      <span className="metric-label">Dice Score</span>
                      <strong className="metric-val">
                        {mlSummary.models?.segmentation?.metrics?.dice_score == null ? "N/A" : mlSummary.models.segmentation.metrics.dice_score.toFixed(4)}
                      </strong>
                    </div>
                    <div className="ml-metric-item">
                      <span className="metric-label">Pixel Acc</span>
                      <strong className="metric-val">
                        {mlSummary.models?.segmentation?.metrics?.pixel_accuracy == null ? "N/A" : `${(mlSummary.models.segmentation.metrics.pixel_accuracy * 100).toFixed(1)}%`}
                      </strong>
                    </div>
                  </div>
                  <div className="ml-dataset-note">
                    Dataset: {mlSummary.models?.segmentation?.dataset} (
                    {mlSummary.models?.segmentation?.sample_size?.total ?? "N/A"} pairs, {mlSummary.models?.segmentation?.epochs ?? "N/A"} epochs)
                  </div>
                </div>
              </div>

              {/* Quality Assessment & Geometry Details */}
              <div className="ml-pipeline-footer">
                <div className="pipeline-pill">
                  <strong>Task 1 Quality Assessment:</strong> {mlSummary.quality_assessment?.total_checked ?? "N/A"} checked ·{" "}
                  <span className="text-success">{mlSummary.quality_assessment?.passed ?? "N/A"} passed</span> ·{" "}
                  <span className="text-warning">{mlSummary.quality_assessment?.warning ?? "N/A"} warnings</span>
                </div>
                <div className="pipeline-pill">
                  <strong>Task 6 Geometry Extraction:</strong> Pixel area, skeleton length, mean/max width, severity rating
                </div>
              </div>
              <section className="model-version-inventory" aria-label="Active model checkpoint versions">
                <div className="section-heading">
                  <div>
                    <p className="eyebrow">MODEL MANAGEMENT</p>
                    <h3>Active checkpoint versions</h3>
                    <p className="muted small">Read-only inventory. Versions are SHA-256 fingerprints of the installed checkpoint files.</p>
                  </div>
                </div>
                <div className="ml-models-grid">
                  {(mlSummary.model_registry?.models || []).map((model) => (
                    <article className="ml-model-card" key={model.key}>
                      <div className="ml-model-header">
                        <span className={`ml-model-badge ${model.available ? "badge-cls" : "badge-det"}`}>{model.lifecycle}</span>
                        <h4>{model.name}</h4>
                      </div>
                      <p className="ml-model-desc">{model.task}</p>
                      <p className="ml-dataset-note">{model.checkpoint}</p>
                      <p className="ml-dataset-note">Version: <code>{model.sha256 ? model.sha256.slice(0, 16) : "checkpoint missing"}</code></p>
                      <p className="ml-dataset-note">{model.size_bytes == null ? "" : `${(model.size_bytes / (1024 * 1024)).toFixed(1)} MB · ${model.runtime_device.toUpperCase()} runtime`}</p>
                    </article>
                  ))}
                </div>
              </section>
            </>
          )}
        </section>}
      </main>
    </div>
  );
}
