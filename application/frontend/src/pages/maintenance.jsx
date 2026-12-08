import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AppSidebar from "../components/AppSidebar";
import { CalendarDays, RefreshCw, Wrench } from "lucide-react";
import api from "../api/api";
import { hasPermission } from "../auth/permissions";
import "../index.css";

const STATUS_OPTIONS = ["Pending", "Scheduled", "In Progress", "Completed", "Deferred"];

function formatDate(value) {
  if (!value) return "Not scheduled";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Not scheduled" : date.toLocaleString("en-IN");
}

function toLocalDateTime(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function priorityClass(priority) {
  return `priority-${String(priority || "manual").toLowerCase().replaceAll(" ", "-")}`;
}

export default function Maintenance() {
  const navigate = useNavigate();
  const [recommendations, setRecommendations] = useState([]);
  const [records, setRecords] = useState([]);
  const [inspections, setInspections] = useState([]);
  const [maintenanceEngineers, setMaintenanceEngineers] = useState([]);
  const [ruleNote, setRuleNote] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [drafts, setDrafts] = useState({});
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [now, setNow] = useState(0);
  const canManage = hasPermission("maintenance.create") || hasPermission("maintenance.update");

  const loadData = useCallback(async (signal) => {
    try {
      const requests = [
        api.get("/maintenance/recommendations", { signal }),
        api.get("/maintenance", { params: { limit: 300, offset: 0 }, signal }),
        api.get("/images/history", { params: { limit: 500, offset: 0 }, signal }),
      ];
      if (hasPermission("maintenance.assign")) requests.push(api.get("/assignable-users", { params: { role: "Maintenance Engineer" }, signal }));
      const [recommendationResponse, maintenanceResponse, inspectionResponse, engineerResponse] = await Promise.all(requests);
      if (signal?.aborted) return;
      const items = Array.isArray(recommendationResponse.data?.recommendations) ? recommendationResponse.data.recommendations : [];
      const saved = Array.isArray(maintenanceResponse.data?.items) ? maintenanceResponse.data.items : [];
      setRecommendations(items);
      setRecords(saved);
      setInspections(Array.isArray(inspectionResponse.data) ? inspectionResponse.data : []);
      setMaintenanceEngineers(Array.isArray(engineerResponse?.data) ? engineerResponse.data : []);
      setRuleNote(recommendationResponse.data?.disclaimer || "");
      setDrafts(Object.fromEntries(saved.map((item) => [item.id, {
        status: item.status,
        scheduled_at: toLocalDateTime(item.scheduled_at),
        notes: item.notes || "",
        follow_up_inspection_id: item.follow_up_inspection_id || "",
        assignee_user_id: item.assignee_user_id || "",
      }])));
    } catch (err) {
      if (!signal?.aborted) setError(err.response?.data?.detail || "Unable to load maintenance data.");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => { const controller = new AbortController(); const timer = window.setTimeout(() => loadData(controller.signal), 0); return () => { window.clearTimeout(timer); controller.abort(); }; }, [loadData]);
  function refreshData() { setLoading(true); setError(""); return loadData(); }

  useEffect(() => {
    const updateNow = () => setNow(Date.now());
    const initialUpdate = window.setTimeout(updateNow, 0);
    const interval = window.setInterval(updateNow, 60_000);
    return () => {
      window.clearTimeout(initialUpdate);
      window.clearInterval(interval);
    };
  }, []);

  const filteredRecommendations = useMemo(() => recommendations.filter((item) => priorityFilter === "all" || item.priority === priorityFilter), [recommendations, priorityFilter]);
  const filteredRecords = useMemo(() => records.filter((item) => (priorityFilter === "all" || item.priority === priorityFilter) && (statusFilter === "all" || item.status === statusFilter)), [records, priorityFilter, statusFilter]);
  const overdueCount = records.filter((item) => item.status === "Scheduled" && item.scheduled_at && new Date(item.scheduled_at).getTime() < now).length;
  const existingPlans = new Set(records.map((item) => item.inspection_id ? `${item.asset_id}:${item.inspection_id}` : `${item.asset_id}:none`));

  async function createPlan(item) {
    setError(""); setMessage("");
    try {
      await api.post("/maintenance", {
        asset_id: item.asset_id,
        inspection_id: item.inspection_id,
        priority: item.priority,
        priority_score: item.score,
        priority_reasons: item.reasons,
        provisional: true,
        recommendation: item.recommendation,
      });
      setMessage(`Maintenance plan created for ${item.asset_name}.`);
      await refreshData();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to create the maintenance plan.");
    }
  }

  async function saveRecord(record) {
    const draft = drafts[record.id] || {};
    if (draft.status === "Scheduled" && !draft.scheduled_at) {
      setError("Choose a scheduled date before setting a plan to Scheduled.");
      return;
    }
    setSavingId(record.id); setError(""); setMessage("");
    try {
      await api.patch(`/maintenance/${record.id}`, {
        status: draft.status,
        scheduled_at: draft.scheduled_at ? new Date(draft.scheduled_at).toISOString() : null,
        notes: draft.notes || null,
        follow_up_inspection_id: draft.follow_up_inspection_id ? Number(draft.follow_up_inspection_id) : null,
      });
      setMessage(`Maintenance record for ${record.asset_name} updated.`);
      await refreshData();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update the maintenance record.");
    } finally {
      setSavingId(null);
    }
  }

  async function assignRecord(record) {
    const draft = drafts[record.id] || {};
    if (!draft.assignee_user_id) return;
    setSavingId(record.id); setError(""); setMessage("");
    try {
      await api.post(`/maintenance/${record.id}/assignment`, { maintenance_engineer_user_id: Number(draft.assignee_user_id) });
      setMessage(`Maintenance record for ${record.asset_name} assigned.`);
      await refreshData();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to assign the maintenance record.");
    } finally { setSavingId(null); }
  }

  function exportRecords() {
    const columns = ["asset_name", "priority", "priority_score", "status", "recommendation", "inspection_filename", "scheduled_at", "completed_at", "notes", "priority_reasons"];
    const quote = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;
    const csv = [columns.map(quote).join(","), ...filteredRecords.map((record) => columns.map((key) => quote(Array.isArray(record[key]) ? record[key].join("; ") : record[key])).join(","))].join("\r\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const anchor = document.createElement("a"); anchor.href = url; anchor.download = "infrascan-maintenance-records.csv"; anchor.click(); URL.revokeObjectURL(url);
  }

  function updateDraft(id, key, value) {
    setDrafts((current) => ({ ...current, [id]: { ...current[id], [key]: value } }));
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
        <div className="page-container history-container feature-page">
          <header className="page-header"><div><p className="page-eyebrow">TASK 19 · MAINTENANCE WORKFLOW</p><h1>Maintenance Priorities</h1><p className="page-description">Review rule-based recommendations and manage saved maintenance plans.</p></div><button className="secondary-button" onClick={refreshData} disabled={loading}><RefreshCw size={16} /> Refresh</button></header>
          {error && <p className="error-message" role="alert">{error}</p>}
          {message && <p className="info-message" role="status">{message}</p>}
          <section className="summary-grid feature-summary-grid">
            <article className="summary-card"><p>Critical and high</p><h2>{recommendations.filter((item) => ["Critical Priority", "High Priority"].includes(item.priority)).length}</h2></article>
            <article className="summary-card"><p>Pending</p><h2>{records.filter((item) => item.status === "Pending").length}</h2></article>
            <article className="summary-card"><p>Scheduled</p><h2>{records.filter((item) => item.status === "Scheduled").length}</h2></article>
            <article className="summary-card"><p>Completed</p><h2>{records.filter((item) => item.status === "Completed").length}</h2></article>
            <article className="summary-card"><p>Overdue scheduled</p><h2>{overdueCount}</h2></article>
          </section>

          <section className="content-panel">
            <div className="section-heading"><div><h2>Suggested priorities</h2><p className="muted small">These are computed from saved inspection results and are not maintenance records until saved.</p></div></div>
            {ruleNote && <p className="priority-disclaimer">{ruleNote}</p>}
            <p className="priority-rules-note"><strong>Rule summary:</strong> saved severity category points (Critical 70, High 50, Medium 30, Low 10); image-relative coverage adds up to 15; observed coverage progression adds 10; repeated damage adds 5. Missing severity or Review Required routes to manual review. Classifier confidence and asset importance are not scored.</p>
            <div className="feature-filter-grid single-filter-grid"><label>Priority<select value={priorityFilter} onChange={(event) => setPriorityFilter(event.target.value)}><option value="all">All priorities</option>{[...new Set(recommendations.map((item) => item.priority))].sort().map((item) => <option key={item} value={item}>{item}</option>)}</select></label></div>
            {loading ? <p className="history-message">Loading priority recommendations…</p> : filteredRecommendations.length ? <div className="maintenance-recommendation-list">{filteredRecommendations.map((item) => {
              const planKey = item.inspection_id ? `${item.asset_id}:${item.inspection_id}` : `${item.asset_id}:none`;
              const saved = existingPlans.has(planKey);
              return <article className="maintenance-recommendation" key={item.asset_id}>
                <div className="maintenance-recommendation-header"><div><h3>{item.asset_name}</h3><Link to={`/comparison?asset_id=${item.asset_id}`}>View inspection history and comparison</Link></div><span className={`priority-chip ${priorityClass(item.priority)}`}>{item.priority}{item.score !== null ? ` · ${item.score}/100` : ""}</span></div>
                <p>{item.recommendation}</p>
                <ul>{(item.reasons || []).map((reason, index) => <li key={`${item.asset_id}-${index}`}>{reason}</li>)}</ul>
                <small>Last inspection: {formatDate(item.last_inspected_at)} · {item.provisional ? "Provisional" : "Confirmed"}</small>
                <button type="button" className="primary-button small-button" onClick={() => createPlan(item)} disabled={!canManage || saved}>{saved ? "Plan already exists" : canManage ? "Create pending plan" : "Inspector access required"}</button>
              </article>;
            })}</div> : <div className="feature-empty compact-empty"><h3>No priority recommendations</h3><p>Saved inspections will appear here after analysis.</p></div>}
          </section>

          <section className="content-panel">
            <div className="section-heading"><div><h2>Saved maintenance plans</h2><p className="muted small">Only user-created records appear here; no work items are generated automatically.</p></div>{hasPermission("reports.generate") && <button className="secondary-button" onClick={exportRecords} disabled={!filteredRecords.length}>Export CSV</button>}</div>
            <div className="feature-filter-grid two-filter-grid"><label>Priority<select value={priorityFilter} onChange={(event) => setPriorityFilter(event.target.value)}><option value="all">All priorities</option>{[...new Set(records.map((item) => item.priority))].sort().map((item) => <option key={item} value={item}>{item}</option>)}</select></label><label>Status<select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="all">All statuses</option>{STATUS_OPTIONS.map((item) => <option key={item} value={item}>{item}</option>)}</select></label></div>
            {loading ? <p className="history-message">Loading saved plans…</p> : filteredRecords.length ? <div className="maintenance-record-list">{filteredRecords.map((item) => {
              const draft = drafts[item.id] || { status: item.status, scheduled_at: toLocalDateTime(item.scheduled_at), notes: item.notes || "" };
              return <article className="maintenance-record" key={item.id}>
                <header><div><h3>{item.asset_name}</h3><p>{item.recommendation}</p></div><span className={`priority-chip ${priorityClass(item.priority)}`}>{item.priority}{item.priority_score !== null ? ` · ${item.priority_score}/100` : ""}</span></header>
                <div className="maintenance-record-meta"><span><CalendarDays size={14} /> Created {formatDate(item.created_at)}</span><span>Inspection: {item.inspection_filename || "Manual / no linked inspection"}</span><span>Scheduled: {formatDate(item.scheduled_at)}</span><span>Completed: {formatDate(item.completed_at)}</span></div>
                {item.priority_reasons?.length > 0 && <details><summary>Priority rationale</summary><ul>{item.priority_reasons.map((reason, index) => <li key={index}>{reason}</li>)}</ul></details>}
                {hasPermission("maintenance.assign") && <div className="maintenance-edit-grid"><label>Assigned engineer<select value={draft.assignee_user_id} onChange={(event) => updateDraft(item.id, "assignee_user_id", event.target.value)}><option value="">Select engineer</option>{maintenanceEngineers.map((engineer) => <option key={engineer.id} value={engineer.id}>{engineer.name}</option>)}</select></label><button className="secondary-button" onClick={() => assignRecord(item)} disabled={!draft.assignee_user_id || savingId === item.id}>Assign task</button></div>}
                <div className="maintenance-edit-grid">
                  <label>Status<select value={draft.status} onChange={(event) => updateDraft(item.id, "status", event.target.value)} disabled={!canManage}>{STATUS_OPTIONS.map((value) => <option key={value} value={value}>{value}</option>)}</select></label>
                  <label>Scheduled date<input type="datetime-local" value={draft.scheduled_at} onChange={(event) => updateDraft(item.id, "scheduled_at", event.target.value)} disabled={!canManage} /></label>
                  <label className="maintenance-notes-field">Notes<textarea rows="2" maxLength="2000" value={draft.notes} onChange={(event) => updateDraft(item.id, "notes", event.target.value)} disabled={!canManage} /></label>
                  <label>Follow-up inspection<select value={draft.follow_up_inspection_id} onChange={(event) => updateDraft(item.id, "follow_up_inspection_id", event.target.value)} disabled={!canManage || draft.status !== "Completed"}><option value="">No follow-up linked</option>{inspections.filter((inspection) => inspection.asset_id === item.asset_id).map((inspection) => <option key={inspection.id} value={inspection.id}>{inspection.original_filename} · {formatDate(inspection.uploaded_at)}</option>)}</select></label>
                  <button className="secondary-button" onClick={() => saveRecord(item)} disabled={!canManage || savingId === item.id}>{savingId === item.id ? "Saving…" : "Save status"}</button>
                </div>
              </article>;
            })}</div> : <div className="feature-empty compact-empty"><Wrench size={28} /><h3>No saved maintenance records</h3><p>Create a plan from a recommendation when an action is appropriate.</p></div>}
          </section>
        </div>
      </main>
    </div>
  );
}
