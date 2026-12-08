import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, ClipboardCheck } from "lucide-react";
import api from "../api/api";
import { hasPermission } from "../auth/permissions";
import "../index.css";

import AppSidebar from "../components/AppSidebar";
const DECISIONS = ["Approved", "Rejected", "Requires Changes"];

export default function EngineeringReview() {
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [selected, setSelected] = useState(null);
  const [history, setHistory] = useState([]);
  const [decision, setDecision] = useState("Approved");
  const [comments, setComments] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const canDecide = hasPermission("engineering_review.update");

  const loadQueue = useCallback(async (signal) => {
    try {
      const response = await api.get("/engineering-reviews/pending", { signal });
      if (!signal?.aborted) { setItems(response.data || []); setError(""); }
    } catch (err) { if (!signal?.aborted) setError(err.response?.data?.detail || "Unable to load review queue."); }
  }, []);
  useEffect(() => { const controller = new AbortController(); const timer = window.setTimeout(() => loadQueue(controller.signal), 0); return () => { window.clearTimeout(timer); controller.abort(); }; }, [loadQueue]);
  async function selectInspection(item) {
    setSelected(item);
    try {
      const response = await api.get("/engineering-reviews/" + item.inspection_id + "/history");
      setHistory(response.data || []);
    } catch (err) { setError(err.response?.data?.detail || "Unable to load review history."); }
  }
  async function submitReview(event) {
    event.preventDefault();
    if (!selected || !canDecide) return;
    try {
      await api.post("/engineering-reviews/" + selected.inspection_id, { decision, comments: comments || null });
      setMessage("Engineering review decision recorded separately from AI analysis.");
      setComments("");
      setSelected(null);
      setHistory([]);
      await loadQueue();
    } catch (err) { setError(err.response?.data?.detail || "Unable to save engineering review."); }
  }
  function logout() {
    ["infrascan_token", "infrascan_role", "infrascan_permissions"].forEach((key) => localStorage.removeItem(key));
    navigate("/login", { replace: true });
  }

  return <div className="dashboard-layout history-page">
    <AppSidebar onLogout={logout} />
    <main className="dashboard-main history-main"><div className="page-container history-container feature-page">
      <header className="page-header"><div><p className="page-eyebrow">ENGINEERING REVIEW</p><h1>AI findings review queue</h1><p className="page-description">Engineering decisions are recorded as a separate review history and never overwrite model analysis.</p></div></header>
      {error && <p className="error-message" role="alert">{error}</p>}{message && <p className="info-message" role="status">{message}</p>}
      <section className="content-panel"><h2>Submitted inspections</h2>{items.length ? <div className="table-scroll"><table><thead><tr><th>Asset</th><th>Image</th><th>Submitted</th><th>AI status</th><th>Action</th></tr></thead><tbody>{items.map((item)=><tr key={item.inspection_id}><td>{item.asset_name}</td><td>{item.original_filename}</td><td>{item.uploaded_at ? new Date(item.uploaded_at).toLocaleString("en-IN") : "—"}</td><td>{item.analysis?.severity_assessment?.status_label || item.analysis?.inspection_status || "Analysis available"}</td><td><button className="secondary-button" onClick={()=>selectInspection(item)}>Review evidence</button></td></tr>)}</tbody></table></div> : <p className="muted">No inspections are currently waiting for review.</p>}</section>
      {selected && <section className="content-panel"><h2><ClipboardCheck size={20}/> Inspection evidence · {selected.asset_name}</h2><p><strong>{selected.original_filename}</strong> · Image ID {selected.image_id}</p><pre className="review-evidence-json">{JSON.stringify(selected.analysis, null, 2)}</pre>
        <h3>Review history</h3>{history.length ? <ul className="dashboard-activity-list">{history.map((row)=><li key={row.id}><CheckCircle2 size={16}/><span>{row.decision} by {row.reviewer_name}{row.comments ? " · " + row.comments : ""}</span><small>{row.reviewed_at ? new Date(row.reviewed_at).toLocaleString("en-IN") : ""}</small></li>)}</ul> : <p className="muted">No engineering decision has been recorded for this inspection.</p>}
        {canDecide ? <form className="form-stack" onSubmit={submitReview}><label>Decision<select value={decision} onChange={(event)=>setDecision(event.target.value)}>{DECISIONS.map((value)=><option key={value}>{value}</option>)}</select></label><label>Comments<textarea rows="4" maxLength="4000" value={comments} onChange={(event)=>setComments(event.target.value)} placeholder="Record the engineering rationale or requested changes"/></label><button className="primary-button">Record engineering decision</button></form> : <p className="priority-disclaimer">You can view the submitted AI analysis, but only a Civil Engineer or Administrator can record a decision.</p>}
      </section>}
    </div></main>
  </div>;
}
