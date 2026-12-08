import { useCallback, useEffect, useState } from "react";
import { RefreshCw, UserPlus } from "lucide-react";
import api from "../api/api";
import "../index.css";

import AppSidebar from "../components/AppSidebar";
const ROLES = ["Civil Engineer", "Infrastructure Inspector", "Maintenance Engineer", "Infrastructure Manager", "Administrator"];

export default function AdminUsers() {
  const [users, setUsers] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [selfId, setSelfId] = useState(null);
  const [error, setError] = useState("");
  const [form, setForm] = useState({ name: "", email: "", password: "", role: ROLES[1] });
  const loadUsers = useCallback(async (signal) => {
    try { const [result, profile, audit] = await Promise.all([api.get("/admin/users", { signal }), api.get("/auth/me", { signal }), api.get("/admin/audit-logs", { signal })]); if (!signal?.aborted) { setUsers(result.data); setSelfId(profile.data.id); setAuditLogs(audit.data); setError(""); } }
    catch (err) { if (!signal?.aborted) setError(err.response?.data?.detail || "Unable to load users"); }
  }, []);
  useEffect(() => { const controller = new AbortController(); const timer = window.setTimeout(() => loadUsers(controller.signal), 0); return () => { window.clearTimeout(timer); controller.abort(); }; }, [loadUsers]);
  function refreshUsers() { loadUsers(); }
  async function createUser(event) {
    event.preventDefault();
    try { await api.post("/admin/users", form); setForm({ name: "", email: "", password: "", role: ROLES[1] }); await loadUsers(); }
    catch (err) { setError(err.response?.data?.detail || "Unable to create user"); }
  }
  async function setRole(user, role) {
    try { await api.patch(`/admin/users/${user.id}`, { role }); await loadUsers(); }
    catch (err) { setError(err.response?.data?.detail || "Unable to update role"); }
  }
  async function setActive(user, is_active) {
    try { await api.patch(`/admin/users/${user.id}/status`, { is_active }); await loadUsers(); }
    catch (err) { setError(err.response?.data?.detail || "Unable to update account status"); }
  }
  return <div className="dashboard-layout history-page"><AppSidebar />
    <main className="dashboard-main history-main"><div className="page-container history-container feature-page"><header className="page-header"><div><p className="page-eyebrow">ACCESS CONTROL</p><h1>User administration</h1><p className="page-description">Assign official roles and disable accounts. Changes are audit logged.</p></div><button className="secondary-button" onClick={refreshUsers}><RefreshCw size={16}/> Refresh</button></header>
      {error && <p className="error-message" role="alert">{error}</p>}
      <section className="content-panel"><h2><UserPlus size={19}/> Create user</h2><form className="feature-filter-grid" onSubmit={createUser}><label>Name<input required minLength="2" value={form.name} onChange={e=>setForm({...form,name:e.target.value})}/></label><label>Email<input required type="email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></label><label>Temporary password<input required minLength="8" type="password" value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></label><label>Role<select value={form.role} onChange={e=>setForm({...form,role:e.target.value})}>{ROLES.map(role=><option key={role}>{role}</option>)}</select></label><button className="primary-button" type="submit">Create account</button></form></section>
      <section className="content-panel"><h2>Accounts</h2><div className="table-scroll"><table><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>{users.map(user=><tr key={user.id}><td>{user.name}</td><td>{user.email}</td><td><select aria-label={`Role for ${user.email}`} value={user.role} disabled={user.id === selfId} onChange={e=>setRole(user,e.target.value)}>{ROLES.map(role=><option key={role}>{role}</option>)}</select></td><td>{user.is_active ? "Active" : "Inactive"}</td><td><button className="secondary-button" disabled={user.id === selfId} onClick={()=>setActive(user,!user.is_active)}>{user.is_active ? "Deactivate" : "Activate"}</button></td></tr>)}</tbody></table></div></section>
      <section className="content-panel"><h2>Recent audit activity</h2><div className="table-scroll"><table><thead><tr><th>When</th><th>Actor</th><th>Action</th><th>Target user</th><th>Details</th></tr></thead><tbody>{auditLogs.map(log=><tr key={log.id}><td>{log.created_at ? new Date(log.created_at).toLocaleString("en-IN") : "—"}</td><td>{log.actor_user_id ?? "Deleted account"}</td><td>{log.action}</td><td>{log.target_user_id ?? "Deleted account"}</td><td>{JSON.stringify(log.details || {})}</td></tr>)}</tbody></table></div></section>
    </div></main></div>;
}
