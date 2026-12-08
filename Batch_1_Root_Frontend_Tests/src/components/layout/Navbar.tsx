import React, { useState } from 'react';
import { UserProfile, NotificationItem, ROLE_LABELS, canAccessTab } from '../../types';
import { BackendStatus } from '../../services/apiClient';
import { Bell, ShieldCheck, Check, Sparkles, LogOut, User, X, KeyRound, Award, Shield } from 'lucide-react';

interface Props {
  currentUser: UserProfile;
  notifications: NotificationItem[];
  activeTab: string;
  onNavigate: (tab: string) => void;
  onMarkNotificationRead: (id: string) => void;
  backendStatus?: BackendStatus;
  onLogout?: () => void;
}

export const Navbar: React.FC<Props> = ({
  currentUser,
  notifications,
  activeTab,
  onNavigate,
  onMarkNotificationRead,
  backendStatus,
  onLogout
}) => {
  const [showNotifications, setShowNotifications] = useState(false);
  const [showProfileModal, setShowProfileModal] = useState(false);
  const unreadCount = notifications.filter((n) => !n.read).length;

  const navLinks = [
    { id: 'dashboard', label: 'Dashboard' },
    { id: 'assets', label: 'Assets' },
    { id: 'inspection', label: 'Inspection Workspace' },
    { id: 'map', label: 'Geospatial Map' },
    { id: 'maintenance', label: 'Maintenance' },
    { id: 'reports', label: 'Reports' }
  ].filter((link) => canAccessTab(currentUser.role, link.id));

  return (
    <header className="sticky top-0 z-40 flex items-center justify-between gap-8 px-6 py-3.5 bg-slate-900/95 backdrop-blur-md border-b border-slate-800 text-slate-100">
      {/* Zone 1: Single text element wordmark */}
      <div className="flex items-center gap-3 shrink-0">
        <a
          href="#dashboard"
          onClick={(e) => {
            e.preventDefault();
            onNavigate('dashboard');
          }}
          className="text-lg font-bold tracking-tight text-white whitespace-nowrap hover:text-sky-400 transition-colors flex items-center gap-2"
        >
          <div className="w-7 h-7 rounded-lg bg-sky-600 flex items-center justify-center text-white font-black text-sm shadow-sm">
            IS
          </div>
          <span>InfraScan</span>
        </a>
        <span className="hidden sm:inline-block text-xs text-slate-500 font-mono">v3.4-CIVIL</span>
        {backendStatus && (
          <span
            title={backendStatus.message}
            className={`hidden md:inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[11px] font-mono font-medium border ${
              backendStatus.isOnline
                ? 'bg-emerald-950/70 text-emerald-400 border-emerald-800/60'
                : 'bg-amber-950/70 text-amber-400 border-amber-800/60'
            }`}
          >
            <span className={`w-1.5 h-1.5 rounded-full ${backendStatus.isOnline ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
            {backendStatus.isOnline ? 'FastAPI Connected' : 'Offline Cache'}
          </span>
        )}
      </div>

      {/* Zone 2: 4–5 clean single-line text navigation links */}
      <nav className="hidden lg:flex items-center gap-6 text-sm font-medium text-slate-400">
        {navLinks.map((link) => {
          const isActive = activeTab === link.id;
          return (
            <button
              key={link.id}
              onClick={() => onNavigate(link.id)}
              className={`whitespace-nowrap shrink-0 transition-colors py-1 ${
                isActive
                  ? 'text-sky-400 font-semibold border-b-2 border-sky-400 -mb-[15px]'
                  : 'hover:text-slate-100'
              }`}
            >
              {link.label}
            </button>
          );
        })}
      </nav>

      {/* Zone 3: 1 primary action / user controls */}
      <div className="flex items-center gap-3 shrink-0">
        <span className="hidden sm:inline-block text-xs px-2.5 py-1 rounded-md bg-slate-800 text-sky-400 border border-slate-700 font-mono font-medium">
          {ROLE_LABELS[currentUser.role] || currentUser.role.replace('_', ' ')}
        </span>

        {/* Notifications Popover */}
        <div className="relative">
          <button
            onClick={() => setShowNotifications(!showNotifications)}
            className="relative p-2 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition-colors"
            title="Notifications"
          >
            <Bell className="w-4 h-4" />
            {unreadCount > 0 && (
              <span className="absolute top-1 right-1 w-2 h-2 bg-rose-500 rounded-full" />
            )}
          </button>

          {showNotifications && (
            <div className="absolute right-0 mt-2 w-80 bg-slate-900 border border-slate-700/90 rounded-xl shadow-2xl p-4 z-50 text-slate-200 animate-in fade-in zoom-in-95 duration-100">
              <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                <div className="text-xs font-bold text-white uppercase tracking-wider">
                  Notifications
                </div>
                <div className="text-[11px] text-slate-400 tabular-nums">
                  {unreadCount} unread
                </div>
              </div>

              <div className="mt-2 space-y-2 max-h-72 overflow-y-auto pr-1">
                {notifications.length === 0 ? (
                  <p className="text-xs text-slate-500 py-4 text-center">No notifications available.</p>
                ) : (
                  notifications.map((n) => (
                    <div
                      key={n.id}
                      onClick={() => {
                        onMarkNotificationRead(n.id);
                        if (n.linkTab) {
                          onNavigate(n.linkTab);
                          setShowNotifications(false);
                        }
                      }}
                      className={`p-2.5 rounded-lg text-xs cursor-pointer transition-colors border ${
                        n.read
                          ? 'bg-slate-800/30 border-slate-800/80 text-slate-400'
                          : 'bg-slate-800/80 border-slate-700 text-slate-200'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <span className="font-semibold text-white">{n.title}</span>
                        <span className="text-[10px] text-slate-500">{n.timestamp}</span>
                      </div>
                      <p className="mt-1 text-slate-400 line-clamp-2 leading-relaxed">
                        {n.message}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* User Profile Avatar */}
        <div
          onClick={() => setShowProfileModal(true)}
          className="flex items-center gap-2 cursor-pointer hover:opacity-90 transition-opacity pl-1"
          title={`${currentUser.name} (${currentUser.role}) - View Profile & Credentials`}
        >
          <img
            src={currentUser.avatar}
            alt={currentUser.name}
            className="w-8 h-8 rounded-full object-cover border border-slate-700"
            referrerPolicy="no-referrer"
          />
        </div>

        {/* Logout Button */}
        {onLogout && (
          <button
            onClick={onLogout}
            className="p-1.5 text-slate-400 hover:text-rose-400 rounded-lg hover:bg-slate-800 transition-colors ml-1"
            title="Log Out of Session"
          >
            <LogOut className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* User Profile Credentials Modal */}
      {showProfileModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-xl shadow-2xl p-6 space-y-5 animate-in fade-in duration-200 text-slate-200">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2 text-sky-400">
                <ShieldCheck className="w-5 h-5" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                  Agency Personnel Profile
                </h3>
              </div>
              <button
                onClick={() => setShowProfileModal(false)}
                className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex items-center gap-3.5 p-3 rounded-lg bg-slate-800/40 border border-slate-700/60">
              <img
                src={currentUser.avatar}
                alt={currentUser.name}
                className="w-12 h-12 rounded-full object-cover border-2 border-sky-500 shrink-0"
              />
              <div className="min-w-0">
                <div className="text-sm font-bold text-white truncate">{currentUser.name}</div>
                <div className="text-xs font-mono text-slate-400 truncate">{currentUser.email}</div>
                <div className="mt-1">
                  <span className="inline-block px-2 py-0.5 text-[10px] font-mono font-bold text-sky-300 bg-sky-950/70 border border-sky-800/60 rounded">
                    {currentUser.role.replace('_', ' ')}
                  </span>
                </div>
              </div>
            </div>

            <div className="space-y-2.5 text-xs">
              <div className="flex justify-between items-center p-2.5 rounded bg-slate-800/30 border border-slate-800">
                <span className="text-slate-400">Department</span>
                <span className="text-white font-medium">{currentUser.department || 'Civil Infrastructure Division'}</span>
              </div>
              <div className="flex justify-between items-center p-2.5 rounded bg-slate-800/30 border border-slate-800">
                <span className="text-slate-400">License / Accreditation</span>
                <span className="text-white font-mono">{currentUser.licenseNumber || 'None Required / General Inspector'}</span>
              </div>
              <div className="flex justify-between items-center p-2.5 rounded bg-slate-800/30 border border-slate-800">
                <span className="text-slate-400">Active Token</span>
                <span className="text-emerald-400 font-mono font-bold">
                  {localStorage.getItem('infrascan_jwt_token') ? 'RFC 7519 Bearer (Valid)' : 'None'}
                </span>
              </div>
              <div className="flex justify-between items-center p-2.5 rounded bg-slate-800/30 border border-slate-800">
                <span className="text-slate-400">Security Clearance</span>
                <span className="text-sky-400 font-medium">State DOT Level 2 Verified</span>
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-800 text-xs">
              <div className="flex items-center gap-2">
                {onLogout && (
                  <button
                    onClick={() => {
                      setShowProfileModal(false);
                      onLogout();
                    }}
                    className="px-3 py-2 bg-rose-950/50 hover:bg-rose-900/60 text-rose-300 border border-rose-800/50 rounded-lg transition-colors font-medium"
                  >
                    Log Out
                  </button>
                )}
                <button
                  onClick={() => setShowProfileModal(false)}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg transition-colors"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </header>
  );
};
