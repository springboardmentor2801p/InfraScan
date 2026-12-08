import React from 'react';
import { UserRole, canAccessTab } from '../../types';
import {
  LayoutDashboard,
  Building2,
  ScanEye,
  MapPin,
  TrendingUp,
  BarChart3,
  Wrench,
  Cpu,
  FileText,
  ShieldCheck,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';

interface Props {
  activeTab: string;
  onSelectTab: (tab: string) => void;
  userRole: UserRole;
  isCollapsed: boolean;
  onToggleCollapse: () => void;
}

export const Sidebar: React.FC<Props> = ({
  activeTab,
  onSelectTab,
  userRole,
  isCollapsed,
  onToggleCollapse
}) => {
  const menuItems = [
    {
      id: 'dashboard',
      label: 'Role Dashboard',
      icon: LayoutDashboard,
      badge: userRole.split('_')[0]
    },
    {
      id: 'assets',
      label: 'Asset Inventory',
      icon: Building2
    },
    {
      id: 'inspection',
      label: 'Inspection Workspace',
      icon: ScanEye,
      highlight: true
    },
    {
      id: 'map',
      label: 'Geospatial Damage Map',
      icon: MapPin
    },
    {
      id: 'progression',
      label: 'Damage Progression',
      icon: TrendingUp
    },
    {
      id: 'analytics',
      label: 'Damage Analytics',
      icon: BarChart3
    },
    {
      id: 'maintenance',
      label: 'Maintenance & Work Orders',
      icon: Wrench
    },
    {
      id: 'models',
      label: 'AI Model Registry',
      icon: Cpu
    },
    {
      id: 'reports',
      label: 'Inspection Reports',
      icon: FileText
    },
    {
      id: 'audit',
      label: 'Audit & System Health',
      icon: ShieldCheck
    }
  ];

  return (
    <aside
      className={`relative shrink-0 border-r border-slate-800 bg-slate-900/90 flex flex-col transition-all duration-200 select-none ${
        isCollapsed ? 'w-18' : 'w-64'
      }`}
    >
      {/* Collapse Toggle */}
      <button
        onClick={onToggleCollapse}
        className="absolute -right-3 top-6 z-10 w-6 h-6 rounded-full bg-slate-800 border border-slate-700 text-slate-300 hover:text-white flex items-center justify-center hover:bg-slate-700 transition-colors shadow-sm"
        title={isCollapsed ? 'Expand navigation' : 'Collapse navigation'}
      >
        {isCollapsed ? <ChevronRight className="w-3.5 h-3.5" /> : <ChevronLeft className="w-3.5 h-3.5" />}
      </button>

      {/* Navigation list */}
      <div className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {!isCollapsed && (
          <div className="px-3 pb-2 text-[11px] font-semibold tracking-wider text-slate-500 uppercase">
            Platform Modules
          </div>
        )}

        {menuItems
          .filter((item) => canAccessTab(userRole, item.id))
          .map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;

          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-xs font-medium transition-colors text-left group ${
                isActive
                  ? 'bg-sky-600/15 text-sky-400 border border-sky-500/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 border border-transparent'
              }`}
              title={isCollapsed ? item.label : undefined}
            >
              <Icon
                className={`w-4 h-4 shrink-0 transition-colors ${
                  isActive ? 'text-sky-400' : 'text-slate-400 group-hover:text-slate-200'
                }`}
              />

              {!isCollapsed && (
                <div className="flex items-center justify-between flex-1 truncate">
                  <span className="truncate">{item.label}</span>
                  {item.badge && (
                    <span className="text-[10px] font-mono text-slate-400 bg-slate-800 px-1.5 py-0.5 rounded">
                      {item.badge}
                    </span>
                  )}
                  {item.highlight && !item.badge && (
                    <span className="text-[9px] font-mono font-bold text-sky-400 bg-sky-950/60 px-1 py-0.5 rounded border border-sky-800/40">
                      AI
                    </span>
                  )}
                </div>
              )}
            </button>
          );
        })}
      </div>

      {/* Footer Info */}
      {!isCollapsed && (
        <div className="p-4 border-t border-slate-800/80 text-[11px] text-slate-400">
          <div className="flex items-center justify-between text-slate-400">
            <span>Engineering Standard</span>
            <span className="font-mono text-slate-400">AASHTO / ACI 318</span>
          </div>
          <div className="mt-1 text-slate-400 text-[10px] leading-tight">
            Visual damage predictions require qualified engineer sign-off.
          </div>
        </div>
      )}
    </aside>
  );
};
