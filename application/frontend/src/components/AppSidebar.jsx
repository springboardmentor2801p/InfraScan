import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  ArrowLeftRight,
  BarChart2,
  Building2,
  ClipboardCheck,
  ClipboardList,
  History,
  LayoutDashboard,
  LogOut,
  MapPin,
  ShieldCheck,
  Upload,
  Users,
  Wrench,
  Bell,
} from "lucide-react";
import { useEffect, useState } from "react";
import api from "../api/api";
import { hasPermission } from "../auth/permissions";

const links = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard, permission: "dashboard.view" },
  { to: "/assets", label: "Infrastructure Assets", icon: Building2, permission: "assets.view" },
  { to: "/image-upload", label: "Upload Image", icon: Upload, permission: "images.upload" },
  { to: "/mapping", label: "Damage Map", icon: MapPin, permission: "mapping.view" },
  { to: "/history", label: "Inspection History", icon: History, permission: "inspections.view" },
  { to: "/comparison", label: "Historical Comparison", icon: ArrowLeftRight, permission: "inspections.view" },
  { to: "/maintenance", label: "Maintenance", icon: Wrench, permission: "maintenance.view" },
  { to: "/analytics", label: "Damage Analytics", icon: BarChart2, permission: "analytics.view" },
  { to: "/admin/users", label: "Users and roles", icon: Users, permission: "users.view" },
  { to: "/assignments", label: "Assignments", icon: ClipboardList, visible: () => hasPermission("inspections.assign") || hasPermission("assignments.view_assigned") },
  { to: "/engineering-review", label: "Engineering Review", icon: ClipboardCheck, permission: "engineering_review.view" },
];

export default function AppSidebar({ onLogout }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [notifications, setNotifications] = useState([]);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    let active = true;
    const load = () => api.get("/notifications").then(({data}) => { if (active) { setNotifications(data.items || []); setUnread(data.unread_count || 0); } }).catch(() => {});
    load(); const timer = window.setInterval(load, 60000);
    return () => { active = false; window.clearInterval(timer); };
  }, []);
  async function openNotification(item) {
    if (!item.read) { await api.patch(`/notifications/${item.id}/read`).catch(() => {}); setUnread((value) => Math.max(0, value - 1)); setNotifications((items) => items.map((n) => n.id === item.id ? {...n, read:true} : n)); }
    setOpen(false); navigate(item.url || "/dashboard");
  }
  const visibleLinks = links.filter((item) => item.permission ? hasPermission(item.permission) : item.visible?.());

  function logout() {
    localStorage.removeItem("infrascan_token");
    localStorage.removeItem("infrascan_role");
    localStorage.removeItem("infrascan_permissions");
    navigate("/login", { replace: true });
  }

  return (
    <aside className="sidebar">
      <Link to="/dashboard" className="brand sidebar-brand"><ShieldCheck size={27} /><span>InfraScan</span></Link>
      <div className="sidebar-notifications">
        <button type="button" className="sidebar-link notification-toggle" aria-label={`Notifications, ${unread} unread`} aria-expanded={open} onClick={() => setOpen((value) => !value)}><Bell size={18}/><span>Notifications</span>{unread > 0 && <b className="notification-count">{unread}</b>}</button>
        {open && <div className="notification-popover" role="region" aria-label="Notifications"><div className="notification-popover-head"><strong>Notifications</strong>{unread > 0 && <button type="button" onClick={() => api.post("/notifications/read-all").then(() => { setUnread(0); setNotifications((items) => items.map((item) => ({...item,read:true}))); }).catch(() => {})}>Mark all read</button>}</div>{notifications.length ? notifications.map((item) => <button type="button" key={item.id} className={`notification-item${item.read ? "" : " unread"}`} onClick={() => openNotification(item)}><span>{item.message}</span><small>{item.created_at ? new Date(item.created_at).toLocaleString() : ""}</small></button>) : <p className="muted small">No notifications yet.</p>}</div>}
      </div>
      <p className="sidebar-label">WORKSPACE</p>
      <nav className="sidebar-nav" aria-label="Workspace navigation">
        {visibleLinks.map(({ to, label, icon: Icon }) => {
          const active = location.pathname === to || (to !== "/dashboard" && location.pathname.startsWith(`${to}/`));
          return <Link key={to} to={to} className={`sidebar-link${active ? " active" : ""}`} aria-current={active ? "page" : undefined}>
            <Icon size={18} /><span>{label}</span>
          </Link>;
        })}
      </nav>
      <button type="button" className="sidebar-link logout-button" onClick={onLogout || logout}><LogOut size={18} /><span>Sign out</span></button>
    </aside>
  );
}
