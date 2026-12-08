import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRightLeft, Building2, ClipboardList, Trash2 } from "lucide-react";
import api from "../api/api";
import "../index.css";

import AppSidebar from "../components/AppSidebar";
export default function Assignments() {
  const navigate = useNavigate();
  const role = localStorage.getItem("infrascan_role") || "";
  const inspectorView = role.toLowerCase().includes("inspector");
  const [assets, setAssets] = useState([]);
  const [inspections, setInspections] = useState([]);
  const [inspectors, setInspectors] = useState([]);
  const [selectedAsset, setSelectedAsset] = useState("");
  const [selectedInspector, setSelectedInspector] = useState("");
  const [selectedInspection, setSelectedInspection] = useState("");
  const [assetAssignments, setAssetAssignments] = useState([]);
  const [inspectionAssignment, setInspectionAssignment] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const loadAssignments = useCallback(async (signal) => {
    if (inspectorView) {
      const [assetResponse, inspectionResponse] = await Promise.all([api.get("/assets/assigned", { signal }), api.get("/inspections/assigned", { signal })]);
      setAssets(assetResponse.data || []);
      setInspections(inspectionResponse.data || []);
      return;
    }
    const [assetResponse, inspectionResponse, userResponse] = await Promise.all([
      api.get("/assets", { signal }), api.get("/images/history", { signal }),
      api.get("/assignable-users", { params: { role: "Infrastructure Inspector" }, signal }),
    ]);
    setAssets(assetResponse.data || []);
    setInspections(inspectionResponse.data || []);
    setInspectors(userResponse.data || []);
  }, [inspectorView]);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => loadAssignments(controller.signal).catch((err) => {
      if (!controller.signal.aborted) setError(err.response?.data?.detail || "Unable to load assignments.");
    }), 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [loadAssignments]);
  useEffect(() => {
    if (inspectorView || !selectedAsset) return undefined;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
    api.get("/assets/" + selectedAsset + "/assignments", { signal: controller.signal })
      .then((response) => { if (!controller.signal.aborted) setAssetAssignments(response.data || []); })
      .catch((err) => { if (!controller.signal.aborted) setError(err.response?.data?.detail || "Unable to load asset assignments."); });
    }, 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [inspectorView, selectedAsset]);
  useEffect(() => {
    if (inspectorView || !selectedInspection) return undefined;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
    api.get("/inspections/" + selectedInspection + "/assignment", { signal: controller.signal })
      .then((response) => { if (!controller.signal.aborted) setInspectionAssignment(response.data || null); })
      .catch((err) => { if (!controller.signal.aborted) setError(err.response?.data?.detail || "Unable to load inspection assignment."); });
    }, 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [inspectorView, selectedInspection]);

  function changeAsset(value) {
    setSelectedAsset(value);
    setAssetAssignments([]);
  }
  function changeInspection(value) {
    setSelectedInspection(value);
    setInspectionAssignment(null);
  }

  async function assignAsset() {
    try {
      await api.post("/assets/" + selectedAsset + "/assignments", { inspector_user_id: Number(selectedInspector) });
      setMessage("Asset assigned to Inspector.");
      const result = await api.get("/assets/" + selectedAsset + "/assignments");
      setAssetAssignments(result.data || []);
    } catch (err) { setError(err.response?.data?.detail || "Could not assign asset."); }
  }
  async function removeAssetAssignment(inspectorUserId) {
    try {
      await api.delete("/assets/" + selectedAsset + "/assignments/" + inspectorUserId);
      setAssetAssignments((rows) => rows.filter((row) => row.inspector_user_id !== inspectorUserId));
    } catch (err) { setError(err.response?.data?.detail || "Could not remove asset assignment."); }
  }
  async function saveInspectionAssignment() {
    try {
      await api.post("/inspections/" + selectedInspection + "/assignment", { inspector_user_id: Number(selectedInspector) });
      setInspectionAssignment({ inspector_user_id: Number(selectedInspector), inspector_name: inspectors.find((user) => user.id === Number(selectedInspector))?.name });
      setMessage("Inspection assigned to Inspector.");
    } catch (err) { setError(err.response?.data?.detail || "Could not assign inspection."); }
  }
  async function removeInspectionAssignment() {
    try { await api.delete("/inspections/" + selectedInspection + "/assignment"); setInspectionAssignment(null); }
    catch (err) { setError(err.response?.data?.detail || "Could not remove inspection assignment."); }
  }
  function logout() {
    ["infrascan_token", "infrascan_role", "infrascan_permissions"].forEach((key) => localStorage.removeItem(key));
    navigate("/login", { replace: true });
  }

  return <div className="dashboard-layout history-page">
    <AppSidebar onLogout={logout} />
    <main className="dashboard-main history-main"><div className="page-container history-container feature-page">
      <header className="page-header"><div><p className="page-eyebrow">ASSIGNMENT WORKSPACE</p><h1>{inspectorView ? "My assigned work" : "Asset and inspection assignments"}</h1><p className="page-description">{inspectorView ? "Assets and inspections assigned to your account." : "Assign infrastructure and inspection records to active Inspectors."}</p></div></header>
      {error && <p className="error-message" role="alert">{error}</p>}{message && <p className="info-message" role="status">{message}</p>}
      {inspectorView ? <>
        <section className="content-panel"><h2><Building2 size={19}/> Assigned assets</h2>{assets.length ? <ul className="dashboard-activity-list">{assets.map((asset)=><li key={asset.id}><Building2 size={16}/><span>{asset.name} · {asset.location}</span><Link to="/assets">Open</Link></li>)}</ul> : <p className="muted">No assets have been assigned to you.</p>}</section>
        <section className="content-panel"><h2><ClipboardList size={19}/> Assigned inspections</h2>{inspections.length ? <div className="table-scroll"><table><thead><tr><th>Asset</th><th>Image</th><th>Uploaded</th><th>Status</th><th>Open</th></tr></thead><tbody>{inspections.map((item)=><tr key={item.id}><td>{item.asset_name}</td><td>{item.original_filename}</td><td>{item.uploaded_at ? new Date(item.uploaded_at).toLocaleString("en-IN") : "—"}</td><td>{item.inspection_status}</td><td><Link to={"/history?image_id=" + item.image_id}>Review</Link></td></tr>)}</tbody></table></div> : <p className="muted">No inspections have been assigned to you.</p>}</section>
      </> : <>
        <section className="content-panel"><h2><Building2 size={19}/> Assign an asset</h2><div className="feature-filter-grid"><label>Asset<select value={selectedAsset} onChange={(event)=>changeAsset(event.target.value)}><option value="">Choose an asset</option>{assets.map((asset)=><option key={asset.id} value={asset.id}>{asset.name} — {asset.location}</option>)}</select></label><label>Infrastructure Inspector<select value={selectedInspector} onChange={(event)=>setSelectedInspector(event.target.value)}><option value="">Choose an active Inspector</option>{inspectors.map((user)=><option key={user.id} value={user.id}>{user.name} · {user.email}</option>)}</select></label><button className="primary-button" disabled={!selectedAsset || !selectedInspector} onClick={assignAsset}>Assign asset</button></div>{assetAssignments.map((assignment)=><p key={assignment.id} className="assignment-row">{assignment.inspector_name} · {assignment.email}<button className="icon-button danger" onClick={()=>removeAssetAssignment(assignment.inspector_user_id)} aria-label={"Remove " + assignment.inspector_name}><Trash2 size={16}/></button></p>)}</section>
        <section className="content-panel"><h2><ArrowRightLeft size={19}/> Assign or reassign an inspection</h2><div className="feature-filter-grid"><label>Inspection<select value={selectedInspection} onChange={(event)=>changeInspection(event.target.value)}><option value="">Choose an inspection</option>{inspections.map((item)=><option key={item.id} value={item.id}>{item.asset_name} · {item.original_filename}</option>)}</select></label><label>Infrastructure Inspector<select value={selectedInspector} onChange={(event)=>setSelectedInspector(event.target.value)}><option value="">Choose an active Inspector</option>{inspectors.map((user)=><option key={user.id} value={user.id}>{user.name} · {user.email}</option>)}</select></label><button className="primary-button" disabled={!selectedInspection || !selectedInspector} onClick={saveInspectionAssignment}>{inspectionAssignment ? "Reassign inspection" : "Assign inspection"}</button></div>{inspectionAssignment && <p className="assignment-row">Assigned to {inspectionAssignment.inspector_name || inspectors.find((user)=>user.id === inspectionAssignment.inspector_user_id)?.name || ("user " + inspectionAssignment.inspector_user_id)}<button className="icon-button danger" onClick={removeInspectionAssignment} aria-label="Remove inspection assignment"><Trash2 size={16}/></button></p>}</section>
      </>}
    </div></main>
  </div>;
}
