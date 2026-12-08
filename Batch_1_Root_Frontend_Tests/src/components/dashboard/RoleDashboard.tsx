import React from 'react';
import {
  AIModelRecord,
  InfrastructureAsset,
  InspectionRecord,
  MaintenanceTask,
  NotificationItem,
  UserProfile,
  UserRole,
  ROLE_LABELS,
  canAccessTab
} from '../../types';
import {
  AlertTriangle,
  Building,
  CheckCircle2,
  Clock,
  FileCheck2,
  HardHat,
  ScanEye,
  ShieldAlert,
  ShieldCheck,
  TrendingDown,
  Wrench,
  Activity,
  ArrowUpRight,
  Users,
  UserCheck,
  Plus,
  Bell,
  Trash2,
  Save,
  X
} from 'lucide-react';
import { apiClient } from '../../services/apiClient';

interface Props {
  currentUser: UserProfile;
  assets: InfrastructureAsset[];
  inspections: InspectionRecord[];
  tasks: MaintenanceTask[];
  notifications?: NotificationItem[];
  onNavigate: (tab: string, meta?: any) => void;
  onAssignInspection?: (payload: {
    assetId: string;
    inspectorId: string;
    dueDate: string;
    notes?: string;
    priority?: string;
  }) => Promise<any>;
  onUpdateWorkOrder?: (taskId: string, updateData: any) => Promise<any>;
  onRefreshData?: () => Promise<any>;
}

export const RoleDashboard: React.FC<Props> = ({
  currentUser,
  assets,
  inspections,
  tasks,
  notifications = [],
  onNavigate,
  onAssignInspection,
  onUpdateWorkOrder,
  onRefreshData
}) => {
  const criticalAssets = assets.filter(
    (a) => a.currentCondition === 'Critical' || a.currentCondition === 'Poor'
  );
  const pendingReviews = inspections.filter((i) => i.engineerReviewStatus === 'Pending Review');
  const openTasks = tasks.filter((t) => t.status !== 'Verified' && t.status !== 'Repaired');
  const avgHealth = assets.length === 0
    ? 0
    : Math.round(assets.reduce((acc, curr) => acc + curr.healthIndex, 0) / assets.length);

  // Dynamic Budget calculation for Manager view
  const urgentTasks = tasks.filter(
    (t) => t.priority === 'Urgent Engineering Review' || t.priority === 'High Priority'
  );
  const scheduledTasks = tasks.filter((t) => t.priority === 'Medium Priority');
  const routineTasks = tasks.filter(
    (t) => t.priority === 'Low Priority' || t.priority === 'Routine Monitoring'
  );

  const urgentCost = urgentTasks.reduce((acc, t) => acc + (t.estimatedCostUsd || 0), 0);
  const scheduledCost = scheduledTasks.reduce((acc, t) => acc + (t.estimatedCostUsd || 0), 0);
  const routineCost = routineTasks.reduce((acc, t) => acc + (t.estimatedCostUsd || 0), 0);
  const totalCost = (urgentCost + scheduledCost + routineCost) || 1;

  // Dynamic Defect breakdown for Civil Engineer view derived from actual inspections
  const defectItems = React.useMemo(() => {
    const map = new Map<string, { count: number; maxSeverity: string; latestAsset: string }>();
    inspections.forEach((insp) => {
      let foundDetection = false;
      (insp.images || []).forEach((img) => {
        (img.detections || []).forEach((det) => {
          foundDetection = true;
          const key = (det as any).defectType || det.crackType || det.label || 'Surface Fracture';
          const existing = map.get(key) || { count: 0, maxSeverity: insp.overallSeverity, latestAsset: insp.assetName };
          existing.count += 1;
          map.set(key, existing);
        });
      });
      if (!foundDetection) {
        const key = `${insp.overallSeverity} Structural Anomaly`;
        const existing = map.get(key) || { count: 0, maxSeverity: insp.overallSeverity, latestAsset: insp.assetName };
        existing.count += 1;
        map.set(key, existing);
      }
    });
    return Array.from(map.entries());
  }, [inspections]);

  const [userList, setUserList] = React.useState<UserProfile[]>([]);
  const [selectedUser, setSelectedUser] = React.useState<UserProfile | null>(null);
  const [editUserForm, setEditUserForm] = React.useState<{
    role: UserRole;
    department: string;
    licenseNumber: string;
  }>({ role: 'INSPECTOR', department: '', licenseNumber: '' });
  const [isCreateUserOpen, setIsCreateUserOpen] = React.useState(false);
  const [newUserForm, setNewUserForm] = React.useState({
    fullName: '',
    email: '',
    password: '',
    role: 'INSPECTOR' as UserRole,
    department: 'Field Operations & NDT Inspections',
    licenseNumber: ''
  });
  const [userRoleFilter, setUserRoleFilter] = React.useState<string>('ALL');
  const [adminModels, setAdminModels] = React.useState<AIModelRecord[]>([]);
  const [healthStatus, setHealthStatus] = React.useState<any>(null);
  const [adminActionMsg, setAdminActionMsg] = React.useState<string | null>(null);

  // Manager Assignment Modal state
  const [isAssignModalOpen, setIsAssignModalOpen] = React.useState(false);
  const [assignForm, setAssignForm] = React.useState({
    assetId: assets[0]?.id || '',
    inspectorId: '',
    dueDate: new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0],
    priority: 'High Priority',
    notes: ''
  });
  const [managerMsg, setManagerMsg] = React.useState<string | null>(null);

  // Admin notification broadcast state
  const [notifForm, setNotifForm] = React.useState({
    title: '',
    message: '',
    type: 'info'
  });

  React.useEffect(() => {
    if (currentUser.role === 'ADMIN' || currentUser.role === 'MANAGER') {
      apiClient.listUsers().then((users) => {
        setUserList(users);
        const firstInspector = users.find((u) => u.role === 'INSPECTOR');
        if (firstInspector) {
          setAssignForm((prev) => ({ ...prev, inspectorId: prev.inspectorId || firstInspector.id }));
        }
      }).catch(() => {});
    }
    if (currentUser.role === 'ADMIN') {
      apiClient.getModels().then((models) => {
        if (models && models.length > 0) setAdminModels(models);
      }).catch(() => {});
      fetch('/api/audit/system-health', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('infrascan_jwt_token') || ''}` }
      })
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          if (data) setHealthStatus(data);
        })
        .catch(() => {});
    }
  }, [currentUser.role]);

  React.useEffect(() => {
    if (!assignForm.assetId && assets[0]?.id) {
      setAssignForm((prev) => ({ ...prev, assetId: assets[0].id }));
    }
  }, [assets]);

  const inspectorsList = React.useMemo(
    () => userList.filter((u) => u.role === 'INSPECTOR'),
    [userList]
  );

  const assignedInspections = React.useMemo(
    () =>
      inspections.filter(
        (i) =>
          i.status === 'Pending' ||
          i.inspectorId === currentUser.id ||
          i.inspectorName === currentUser.name
      ),
    [inspections, currentUser.id, currentUser.name]
  );

  const filteredUsers = React.useMemo(() => {
    if (userRoleFilter === 'ALL') return userList;
    return userList.filter((u) => u.role === userRoleFilter);
  }, [userList, userRoleFilter]);

  const formatModelPct = (v: number) => (v > 1 ? v.toFixed(2) : (v * 100).toFixed(2));

  return (
    <div className="space-y-6">
      {/* Role Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-5 rounded-xl bg-slate-900 border border-slate-800">
        <div className="flex items-center gap-4">
          <div className="p-3 bg-sky-500/10 border border-sky-500/20 rounded-xl text-sky-400 shrink-0">
            {currentUser.role === 'CIVIL_ENGINEER' && <HardHat className="w-6 h-6" />}
            {currentUser.role === 'INSPECTOR' && <ScanEye className="w-6 h-6" />}
            {currentUser.role === 'MAINTENANCE_ENGINEER' && <Wrench className="w-6 h-6" />}
            {currentUser.role === 'MANAGER' && <Building className="w-6 h-6" />}
            {currentUser.role === 'ADMIN' && <ShieldAlert className="w-6 h-6" />}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold text-white tracking-tight">
                {currentUser.name}
              </h1>
              <span className="text-xs font-mono font-medium text-sky-400 bg-sky-950/70 border border-sky-800/60 px-2 py-0.5 rounded">
                {currentUser.role.replace('_', ' ')}
              </span>
            </div>
            <div className="flex items-center gap-2 text-xs text-slate-400 mt-1">
              <span>{currentUser.department}</span>
              {currentUser.licenseNumber && (
                <>
                  <span aria-hidden="true">·</span>
                  <span className="font-mono">{currentUser.licenseNumber}</span>
                </>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          {canAccessTab(currentUser.role, 'inspection') && (
            <button
              onClick={() => onNavigate('inspection')}
              className="px-4 py-2 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-2 shadow-sm whitespace-nowrap"
            >
              <ScanEye className="w-4 h-4" />
              Launch AI Inspection
            </button>
          )}
          {currentUser.role === 'INSPECTOR' && (
            <button
              onClick={() => onNavigate('assets')}
              className="px-4 py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-emerald-300 border border-slate-700 rounded-lg transition-colors flex items-center gap-2 whitespace-nowrap"
            >
              <Plus className="w-4 h-4" />
              Register Asset
            </button>
          )}
          {currentUser.role === 'MAINTENANCE_ENGINEER' && (
            <button
              onClick={() => onNavigate('maintenance')}
              className="px-4 py-2 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-2 shadow-sm whitespace-nowrap"
            >
              <Wrench className="w-4 h-4" />
              Manage Work Orders
            </button>
          )}
          {currentUser.role === 'MANAGER' && (
            <>
              <button
                onClick={() => setIsAssignModalOpen(true)}
                className="px-4 py-2 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-2 shadow-sm whitespace-nowrap"
              >
                <UserCheck className="w-4 h-4" />
                Assign Inspection Task
              </button>
              <button
                onClick={() => onNavigate('reports')}
                className="px-4 py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors whitespace-nowrap"
              >
                Management Reports
              </button>
            </>
          )}
          {currentUser.role === 'ADMIN' && (
            <button
              onClick={() => onNavigate('audit')}
              className="px-4 py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors flex items-center gap-2 whitespace-nowrap"
            >
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              Audit & System Health
            </button>
          )}
        </div>
      </div>

      {/* Top Level Metric Strip (Tabular Figures) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Portfolio Infrastructure</span>
            <Building className="w-4 h-4 text-slate-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-white font-mono tabular-nums">
            {assets.length}
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            {assets.length === 0 ? 'No assets registered yet.' : 'Active portfolio infrastructure'}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Critical & Degraded Assets</span>
            <AlertTriangle className="w-4 h-4 text-rose-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-rose-400 font-mono tabular-nums">
            {criticalAssets.length}
          </div>
          <div className="mt-1 text-[11px] text-rose-400/80">
            {assets.length === 0 ? 'No assets registered yet.' : 'Requires engineering inspection'}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Pending Engineering Reviews</span>
            <Clock className="w-4 h-4 text-amber-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-amber-400 font-mono tabular-nums">
            {pendingReviews.length}
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            {inspections.length === 0 ? 'No inspections available yet.' : 'Awaiting forensic sign-off'}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Portfolio Mean Health</span>
            <Activity className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-400 font-mono tabular-nums">
            {assets.length === 0 ? '0 / 100' : `${avgHealth} / 100`}
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            {assets.length === 0 ? 'No assets registered yet.' : 'Composite structural integrity index'}
          </div>
        </div>
      </div>

      {/* Role-Specific Content Grids */}
      {currentUser.role === 'CIVIL_ENGINEER' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Engineering Sign-off Queue */}
          <div className="lg:col-span-2 p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                  Pending Engineering Reviews & Sign-Offs
                </h2>
                <p className="text-xs text-slate-400">
                  Assess preliminary AI damage detections, verify crack dimensions, and approve repair priority
                </p>
              </div>
              <span className="text-xs font-mono text-amber-400 bg-amber-950/60 px-2 py-0.5 rounded border border-amber-800/40 tabular-nums">
                {pendingReviews.length} ACTIONABLE
              </span>
            </div>

            <div className="space-y-3">
              {inspections.length === 0 ? (
                <div className="p-8 text-center text-xs text-slate-500 bg-slate-800/30 rounded-lg">
                  No inspections available yet.
                </div>
              ) : (
                inspections.map((insp) => (
                  <div
                    key={insp.id}
                    className="p-4 rounded-lg bg-slate-800/40 border border-slate-700/60 hover:border-slate-600 transition-colors flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-white">{insp.assetName}</span>
                        <span className="text-[11px] font-mono text-slate-400">#{insp.id}</span>
                      </div>
                      <div className="text-xs text-slate-400 line-clamp-1">{insp.notes}</div>
                      <div className="flex items-center gap-3 text-[11px] text-slate-500 font-mono">
                        <span>Date: {insp.inspectionDate}</span>
                        <span>·</span>
                        <span>Inspector: {insp.inspectorName}</span>
                        <span>·</span>
                        <span className="text-rose-400">{insp.overallSeverity}</span>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <button
                        onClick={() => onNavigate('inspection', { inspectionId: insp.id })}
                        className="px-3 py-1.5 text-xs font-medium bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-1.5"
                      >
                        <span>Review In Workspace</span>
                        <ArrowUpRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Forensic Crack Summary */}
          <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider pb-2 border-b border-slate-800">
              Structural Defect Breakdown
            </h2>
            <div className="space-y-3">
              {defectItems.length === 0 ? (
                <div className="p-4 rounded-lg bg-slate-800/30 text-xs text-slate-400 text-center">
                  No structural defects logged in current inspection dataset.
                </div>
              ) : (
                defectItems.slice(0, 5).map(([defectName, data]) => (
                  <div key={defectName} className="p-3 rounded-lg bg-slate-800/50 border border-slate-700/60">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-slate-300 font-medium">{defectName}</span>
                      <span
                        className={`font-mono ${
                          data.maxSeverity === 'Critical'
                            ? 'text-rose-400'
                            : data.maxSeverity === 'Poor' || data.maxSeverity === 'Severe'
                            ? 'text-amber-400'
                            : 'text-sky-400'
                        }`}
                      >
                        {data.count} Recorded
                      </span>
                    </div>
                    <div className="mt-1 text-[11px] text-slate-400 truncate">
                      {data.latestAsset} · Severity: {data.maxSeverity}
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="pt-2">
              <button
                onClick={() => onNavigate('reports')}
                className="w-full py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg transition-colors text-center"
              >
                Generate Engineering Reports
              </button>
            </div>
          </div>
        </div>
      )}

      {currentUser.role === 'INSPECTOR' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-800">
              <div>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                  Assigned Field Inspections & Asset Captures
                </h2>
                <p className="text-xs text-slate-400">
                  Manage assigned inspections, register assets with GPS, verify quality, and submit reports
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => onNavigate('reports')}
                  className="px-3 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors"
                >
                  Submit / View Reports
                </button>
                <button
                  onClick={() => onNavigate('inspection')}
                  className="px-3 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-1.5"
                >
                  <ScanEye className="w-3.5 h-3.5" />
                  New Inspection
                </button>
              </div>
            </div>

            {/* Assigned / Pending Inspection Tasks */}
            {assignedInspections.filter((i) => i.status === 'Pending' || i.engineerReviewStatus === 'Pending Review').length > 0 && (
              <div className="space-y-2">
                <div className="text-[11px] font-mono uppercase tracking-wider text-amber-400 font-semibold">
                  Active Assignments & Pending Submissions ({assignedInspections.filter((i) => i.status === 'Pending' || i.engineerReviewStatus === 'Pending Review').length})
                </div>
                {assignedInspections
                  .filter((i) => i.status === 'Pending' || i.engineerReviewStatus === 'Pending Review')
                  .slice(0, 4)
                  .map((insp) => (
                    <div
                      key={insp.id}
                      className="p-3 rounded-lg bg-amber-950/20 border border-amber-800/40 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                    >
                      <div className="space-y-0.5">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-white">{insp.assetName}</span>
                          <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-amber-950/70 text-amber-300 border border-amber-800/50">
                            {insp.status}
                          </span>
                        </div>
                        <div className="text-[11px] text-slate-400 line-clamp-1">{insp.notes}</div>
                        <div className="text-[10px] font-mono text-slate-500">
                          Due/Date: {insp.dueDate || insp.inspectionDate} · Priority: {insp.maintenancePriority}
                          {insp.assignedBy ? ` · Assigned by ${insp.assignedBy}` : ''}
                        </div>
                      </div>
                      <button
                        onClick={() => onNavigate('inspection', { assetId: insp.assetId, inspectionId: insp.id })}
                        className="px-3 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors shrink-0"
                      >
                        Capture & Analyze
                      </button>
                    </div>
                  ))}
              </div>
            )}

            <div className="space-y-3">
              <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400 font-semibold">
                Infrastructure Assets Ready for Inspection ({assets.length})
              </div>
              {assets.length === 0 ? (
                <div className="p-8 text-center text-xs text-slate-500 bg-slate-800/30 rounded-lg">
                  No assets registered yet.
                </div>
              ) : (
                assets.slice(0, 4).map((asset) => (
                  <div
                    key={asset.id}
                    className="p-3.5 rounded-lg bg-slate-800/40 border border-slate-700/60 flex items-center justify-between gap-4"
                  >
                    <div className="flex items-center gap-3">
                      <img
                        src={asset.imageUrl}
                        alt={asset.name}
                        className="w-12 h-12 rounded-lg object-cover border border-slate-700 shrink-0"
                      />
                      <div>
                        <div className="text-xs font-bold text-white">{asset.name}</div>
                        <div className="text-[11px] text-slate-400">
                          {asset.locationName} · GPS ({asset.latitude.toFixed(4)}°, {asset.longitude.toFixed(4)}°)
                        </div>
                        <div className="text-[10px] text-slate-500 mt-0.5 font-mono">
                          Interval: {asset.inspectionFrequencyMonths} mos · Next: {asset.nextInspectionDue}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => onNavigate('inspection', { assetId: asset.id })}
                        className="px-3 py-1.5 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-sky-400 border border-slate-700 rounded-lg transition-colors"
                      >
                        Capture Imagery
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider pb-2 border-b border-slate-800">
              Image Acquisition Checklist
            </h2>
            <div className="space-y-2.5 text-xs text-slate-300">
              <div className="flex items-start gap-2.5 p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/50">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-medium text-white">Perpendicular Camera Angle</div>
                  <div className="text-[11px] text-slate-400">Keep optical axis orthogonal to wall/pier face to minimize perspective distortion.</div>
                </div>
              </div>
              <div className="flex items-start gap-2.5 p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/50">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-medium text-white">Scale Calibration Bar</div>
                  <div className="text-[11px] text-slate-400">Place high-contrast graduated scale next to crack for millimeter accuracy.</div>
                </div>
              </div>
              <div className="flex items-start gap-2.5 p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/50">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-medium text-white">Laplacian Variance Check</div>
                  <div className="text-[11px] text-slate-400">Automated blur variance threshold (≥ 85) enforced before AI inference.</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {currentUser.role === 'MAINTENANCE_ENGINEER' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                  Active Remediation Work Orders
                </h2>
                <p className="text-xs text-slate-400">
                  Track structural repairs, materials, and engineer sign-offs
                </p>
              </div>
              <button
                onClick={() => onNavigate('maintenance')}
                className="px-3 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors"
              >
                View All Work Orders
              </button>
            </div>

            <div className="space-y-3">
              {tasks.length === 0 ? (
                <div className="p-8 text-center text-xs text-slate-500 bg-slate-800/30 rounded-lg">
                  No maintenance tasks logged yet.
                </div>
              ) : (
                tasks.map((task) => (
                  <div
                    key={task.id}
                    className="p-4 rounded-lg bg-slate-800/40 border border-slate-700/60 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-white">{task.title}</span>
                        <span className="text-[11px] font-mono text-slate-400">#{task.code}</span>
                      </div>
                      <div className="text-xs text-slate-400 line-clamp-1">{task.description}</div>
                      <div className="flex items-center gap-3 text-[11px] text-slate-500 font-mono">
                        <span>Deadline: {task.targetDeadline}</span>
                        <span>·</span>
                        <span>Est: ${task.estimatedCostUsd.toLocaleString()}</span>
                        <span>·</span>
                        <span
                          className={
                            task.status === 'In Progress'
                              ? 'text-amber-400'
                              : task.status === 'Repaired'
                              ? 'text-emerald-400'
                              : 'text-sky-400'
                          }
                        >
                          {task.status}
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => onNavigate('maintenance')}
                        className="px-3 py-1.5 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors"
                      >
                        Update Status
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider pb-2 border-b border-slate-800">
              Remediation Action Library
            </h2>
            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-800/50 border border-slate-700/60">
                <div className="font-semibold text-white">Low-Viscosity Epoxy Injection</div>
                <div className="text-[11px] text-slate-400 mt-1">
                  For structural cracks &gt; 0.2mm where monolithic tensile load transfer must be re-established.
                </div>
              </div>
              <div className="p-3 rounded-lg bg-slate-800/50 border border-slate-700/60">
                <div className="font-semibold text-white">Hydrophobic PU Grouting</div>
                <div className="text-[11px] text-slate-400 mt-1">
                  For active water infiltration in tunnels, retaining walls, and dam galleries under hydrostatic head.
                </div>
              </div>
              <div className="p-3 rounded-lg bg-slate-800/50 border border-slate-700/60">
                <div className="font-semibold text-white">Cathodic Anode Passivation</div>
                <div className="text-[11px] text-slate-400 mt-1">
                  For spalling concrete with active rebar pitting oxidation to prevent accelerated sacrificial loss.
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {currentUser.role === 'MANAGER' && (
        <div className="space-y-6">
          {managerMsg && (
            <div className="p-3 rounded-xl bg-emerald-950/70 border border-emerald-800/70 text-xs text-emerald-300 font-medium">
              {managerMsg}
            </div>
          )}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-800">
                <div>
                  <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                    Civil Infrastructure Portfolio Risk Matrix
                  </h2>
                  <p className="text-xs text-slate-400">
                    Monitor assets, review engineering assessments, and assign field inspections
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => onNavigate('analytics')}
                    className="px-3 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors"
                  >
                    Damage Analytics
                  </button>
                  <button
                    onClick={() => onNavigate('map')}
                    className="px-3 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors"
                  >
                    View GIS Map
                  </button>
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 font-semibold uppercase tracking-wider">
                      <th className="pb-2.5">Asset Code & Name</th>
                      <th className="pb-2.5">Type</th>
                      <th className="pb-2.5">Condition</th>
                      <th className="pb-2.5 text-right">Health Index</th>
                      <th className="pb-2.5 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {assets.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="py-8 text-center text-slate-500">
                          No assets registered yet.
                        </td>
                      </tr>
                    ) : (
                      assets.map((a) => (
                        <tr key={a.id} className="hover:bg-slate-800/30 transition-colors">
                          <td className="py-2.5 pr-2">
                            <div className="font-bold text-white">{a.name}</div>
                            <div className="text-[11px] font-mono text-slate-500">{a.code}</div>
                          </td>
                          <td className="py-2.5 pr-2 text-slate-300">{a.type}</td>
                          <td className="py-2.5 pr-2">
                            <span
                              className={`inline-block px-2 py-0.5 text-[10px] font-bold rounded ${
                                a.currentCondition === 'Critical'
                                  ? 'bg-rose-950/80 text-rose-400 border border-rose-800/50'
                                  : a.currentCondition === 'Poor'
                                  ? 'bg-amber-950/80 text-amber-400 border border-amber-800/50'
                                  : 'bg-emerald-950/80 text-emerald-400 border border-emerald-800/50'
                              }`}
                            >
                              {a.currentCondition}
                            </span>
                          </td>
                          <td className="py-2.5 pr-2 text-right font-mono font-bold text-white tabular-nums">
                            {a.healthIndex}%
                          </td>
                          <td className="py-2.5 text-right">
                            <button
                              onClick={() => {
                                setAssignForm((prev) => ({ ...prev, assetId: a.id }));
                                setIsAssignModalOpen(true);
                              }}
                              className="text-xs text-sky-400 hover:text-sky-300 font-medium"
                            >
                              Assign Scan
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
              <h2 className="text-sm font-bold text-white uppercase tracking-wider pb-2 border-b border-slate-800">
                Budget Allocation & Backlog
              </h2>
              <div className="space-y-4">
                <div>
                  <div className="flex justify-between text-xs text-slate-300 font-medium mb-1">
                    <span>Urgent Structural Repairs ({urgentTasks.length})</span>
                    <span className="font-mono text-rose-400">${urgentCost.toLocaleString()}</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-rose-500 rounded-full"
                      style={{ width: `${Math.round((urgentCost / totalCost) * 100)}%` }}
                    />
                  </div>
                </div>
                <div>
                  <div className="flex justify-between text-xs text-slate-300 font-medium mb-1">
                    <span>Scheduled Maintenance ({scheduledTasks.length})</span>
                    <span className="font-mono text-amber-400">${scheduledCost.toLocaleString()}</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-amber-500 rounded-full"
                      style={{ width: `${Math.round((scheduledCost / totalCost) * 100)}%` }}
                    />
                  </div>
                </div>
                <div>
                  <div className="flex justify-between text-xs text-slate-300 font-medium mb-1">
                    <span>Routine Preventative Care ({routineTasks.length})</span>
                    <span className="font-mono text-emerald-400">${routineCost.toLocaleString()}</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-emerald-500 rounded-full"
                      style={{ width: `${Math.round((routineCost / totalCost) * 100)}%` }}
                    />
                  </div>
                </div>
              </div>

              <div className="pt-4 border-t border-slate-800 space-y-2 text-xs">
                <div className="text-slate-300 font-semibold">Team & Maintenance Activity Monitor</div>
                <div className="flex justify-between text-slate-400">
                  <span>Active Field Inspectors</span>
                  <span className="font-mono text-white">{inspectorsList.length}</span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>Open Remediation Work Orders</span>
                  <span className="font-mono text-amber-400">{openTasks.length} / {tasks.length}</span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>PE Approved Assessments</span>
                  <span className="font-mono text-emerald-400">
                    {inspections.filter((i) => i.engineerReviewStatus === 'Approved').length} / {inspections.length}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Manager Maintenance Plan Approvals & Engineering Assessments */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
              <div className="flex items-center justify-between pb-2 border-b border-slate-800">
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                  Maintenance Plan Approvals
                </h2>
                <button
                  onClick={() => onNavigate('maintenance')}
                  className="text-xs text-sky-400 hover:text-sky-300 font-medium"
                >
                  Open All ({tasks.length})
                </button>
              </div>
              {tasks.length === 0 ? (
                <div className="p-6 text-center text-xs text-slate-500">No maintenance work orders queued.</div>
              ) : (
                <div className="space-y-2.5">
                  {tasks.slice(0, 5).map((task) => (
                    <div key={task.id} className="p-3 rounded-lg bg-slate-800/40 border border-slate-700/60 flex items-center justify-between gap-3">
                      <div className="min-w-0">
                        <div className="text-xs font-bold text-white truncate">{task.title}</div>
                        <div className="text-[11px] font-mono text-slate-400">
                          {task.assetName} · ${task.estimatedCostUsd.toLocaleString()} · {task.status}
                        </div>
                      </div>
                      {!task.engineerSignOff && onUpdateWorkOrder ? (
                        <button
                          onClick={async () => {
                            await onUpdateWorkOrder(task.id, {
                              status: task.status === 'Open' ? 'Scheduled' : task.status,
                              engineerSignOff: true
                            });
                            setManagerMsg(`Approved maintenance plan ${task.code} (${task.title}).`);
                            setTimeout(() => setManagerMsg(null), 3500);
                          }}
                          className="px-2.5 py-1 text-[11px] font-semibold bg-emerald-600 hover:bg-emerald-500 text-white rounded shrink-0"
                        >
                          Approve Plan
                        </button>
                      ) : (
                        <span className="text-[10px] font-mono text-emerald-400 bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-800/50 shrink-0">
                          Approved
                        </span>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
              <div className="flex items-center justify-between pb-2 border-b border-slate-800">
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                  Recent Engineering Assessments
                </h2>
                <button
                  onClick={() => onNavigate('reports')}
                  className="text-xs text-sky-400 hover:text-sky-300 font-medium"
                >
                  Management Reports
                </button>
              </div>
              <div className="space-y-2.5">
                {inspections.slice(0, 5).map((insp) => (
                  <div key={insp.id} className="p-3 rounded-lg bg-slate-800/40 border border-slate-700/60 flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <div className="text-xs font-bold text-white truncate">{insp.assetName}</div>
                      <div className="text-[11px] font-mono text-slate-400">
                        {insp.inspectionDate} · {insp.inspectorName} · {insp.overallSeverity}
                      </div>
                    </div>
                    <span className={`text-[10px] font-mono px-2 py-0.5 rounded border shrink-0 ${
                      insp.engineerReviewStatus === 'Approved'
                        ? 'text-emerald-400 bg-emerald-950/60 border-emerald-800/50'
                        : 'text-amber-400 bg-amber-950/60 border-amber-800/50'
                    }`}>
                      {insp.engineerReviewStatus}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Assign Inspection Task Modal */}
          {isAssignModalOpen && (
            <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
              <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-xl shadow-2xl p-6 space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <h3 className="text-base font-bold text-white">Assign Field Inspection Task</h3>
                  <button onClick={() => setIsAssignModalOpen(false)} className="text-slate-400 hover:text-white">
                    <X className="w-5 h-5" />
                  </button>
                </div>
                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    if (!onAssignInspection || !assignForm.assetId || !assignForm.inspectorId) return;
                    try {
                      await onAssignInspection(assignForm);
                      setManagerMsg('Inspection task assigned and notification dispatched to field inspector.');
                      setTimeout(() => setManagerMsg(null), 4000);
                      setIsAssignModalOpen(false);
                    } catch (err: any) {
                      alert(err?.message || 'Failed to assign inspection task');
                    }
                  }}
                  className="space-y-3 text-xs"
                >
                  <div>
                    <label className="block text-slate-400 mb-1">Infrastructure Asset</label>
                    <select
                      value={assignForm.assetId}
                      onChange={(e) => setAssignForm({ ...assignForm, assetId: e.target.value })}
                      className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                    >
                      {assets.map((a) => (
                        <option key={a.id} value={a.id}>{a.code} – {a.name}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Assign Inspector</label>
                    <select
                      value={assignForm.inspectorId}
                      onChange={(e) => setAssignForm({ ...assignForm, inspectorId: e.target.value })}
                      className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                    >
                      {inspectorsList.map((u) => (
                        <option key={u.id} value={u.id}>{u.name} ({u.email})</option>
                      ))}
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-slate-400 mb-1">Due Date</label>
                      <input
                        type="date"
                        required
                        value={assignForm.dueDate}
                        onChange={(e) => setAssignForm({ ...assignForm, dueDate: e.target.value })}
                        className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-slate-400 mb-1">Priority</label>
                      <select
                        value={assignForm.priority}
                        onChange={(e) => setAssignForm({ ...assignForm, priority: e.target.value })}
                        className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                      >
                        <option value="Urgent Engineering Review">Urgent Engineering Review</option>
                        <option value="High Priority">High Priority</option>
                        <option value="Medium Priority">Medium Priority</option>
                        <option value="Routine Monitoring">Routine Monitoring</option>
                      </select>
                    </div>
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Inspection Directive Notes</label>
                    <textarea
                      rows={3}
                      value={assignForm.notes}
                      onChange={(e) => setAssignForm({ ...assignForm, notes: e.target.value })}
                      placeholder="Specify structural bays, calibration target requirement, and optical quality threshold..."
                      className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                    />
                  </div>
                  <div className="pt-2 flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setIsAssignModalOpen(false)}
                      className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      className="px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white font-semibold rounded-lg"
                    >
                      Dispatch Assignment
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}
        </div>
      )}

      {currentUser.role === 'ADMIN' && (
        <div className="space-y-6">
          {adminActionMsg && (
            <div className="p-3 rounded-xl bg-sky-950/70 border border-sky-700/60 text-xs text-sky-300 font-medium">
              {adminActionMsg}
            </div>
          )}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                <div>
                  <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                    AI Model Deployment & Runtime Telemetry
                  </h2>
                  <p className="text-xs text-slate-400">
                    Manage active detection, segmentation, and classification pipelines
                  </p>
                </div>
                <button
                  onClick={() => onNavigate('models')}
                  className="px-3 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors"
                >
                  Model Registry
                </button>
              </div>

              <div className="space-y-3">
                {adminModels.length === 0 ? (
                  <div className="p-4 text-center text-xs text-slate-500">
                    Loading models from registry...
                  </div>
                ) : (
                  adminModels.map((m) => (
                    <div
                      key={m.id}
                      className="p-3.5 rounded-lg bg-slate-800/40 border border-slate-700/60 flex items-center justify-between"
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-white">{m.name}</span>
                          <span
                            className={`text-[10px] font-mono px-1.5 py-0.2 rounded border ${
                              m.status === 'Active' || m.status === 'Production'
                                ? 'text-emerald-400 bg-emerald-950/60 border-emerald-800/40'
                                : m.status === 'Validated'
                                ? 'text-sky-400 bg-sky-950/60 border-sky-800/40'
                                : 'text-amber-400 bg-amber-950/60 border-amber-800/40'
                            }`}
                          >
                            {m.status.toUpperCase()}
                          </span>
                        </div>
                        <div className="text-[11px] text-slate-400 mt-0.5">
                          {m.mAP50 > 0 && `${m.task.includes('Binary') ? 'Acc' : m.task.includes('Segmentation') ? 'mIoU' : 'mAP@50'}: ${formatModelPct(m.mAP50)}% · `}
                          {m.diceScore > 0 && `Dice: ${formatModelPct(m.diceScore)}% · `}
                          Latency: {m.inferenceTimeMs}ms · {m.architecture}
                        </div>
                      </div>
                      <span className="text-xs font-mono text-slate-400">{m.version}</span>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="space-y-4">
              <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
                <h2 className="text-sm font-bold text-white uppercase tracking-wider pb-2 border-b border-slate-800">
                  Platform Health & Security
                </h2>
                <div className="space-y-2.5 text-xs">
                  <div className="flex justify-between items-center p-2.5 rounded-lg bg-slate-800/50">
                    <span className="text-slate-300">API Gateway Status</span>
                    <span className="font-mono text-emerald-400 font-bold uppercase">
                      {healthStatus?.status || 'OPERATIONAL'}
                    </span>
                  </div>
                  <div className="flex justify-between items-center p-2.5 rounded-lg bg-slate-800/50">
                    <span className="text-slate-300">Database & Latency</span>
                    <span className="font-mono text-white tabular-nums">
                      {healthStatus?.database_backend || 'sqlite'} ({healthStatus?.database_latency_ms ?? '<1'} ms)
                    </span>
                  </div>
                  <div className="flex justify-between items-center p-2.5 rounded-lg bg-slate-800/50">
                    <span className="text-slate-300">Users / Inventory</span>
                    <span className="font-mono text-emerald-400 font-bold">
                      {healthStatus?.total_users ?? userList.length} Users · {healthStatus?.active_assets ?? assets.length} Assets
                    </span>
                  </div>
                  <div className="flex justify-between items-center p-2.5 rounded-lg bg-slate-800/50">
                    <span className="text-slate-300">Auth & Security Config</span>
                    <span className="font-mono text-sky-400">
                      JWT RBAC ({healthStatus?.cors_origins_count ?? 4} CORS)
                    </span>
                  </div>
                </div>

                <button
                  onClick={() => onNavigate('audit')}
                  className="w-full py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg transition-colors text-center"
                >
                  Inspect System Audit Trail
                </button>
              </div>

              {/* Notification & Alert Configuration Governance */}
              <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
                <div className="flex items-center justify-between pb-2 border-b border-slate-800">
                  <div className="flex items-center gap-2">
                    <Bell className="w-4 h-4 text-amber-400" />
                    <h2 className="text-xs font-bold text-white uppercase tracking-wider">
                      System Alerts ({notifications.filter((n) => !n.read).length} Unread)
                    </h2>
                  </div>
                  <button
                    onClick={async () => {
                      await apiClient.markAllNotificationsRead();
                      if (onRefreshData) await onRefreshData();
                      setAdminActionMsg('All platform notifications marked as read.');
                      setTimeout(() => setAdminActionMsg(null), 3000);
                    }}
                    className="text-[11px] text-sky-400 hover:text-sky-300"
                  >
                    Mark All Read
                  </button>
                </div>
                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    if (!notifForm.title || !notifForm.message) return;
                    await apiClient.createNotification(notifForm);
                    setNotifForm({ title: '', message: '', type: 'info' });
                    if (onRefreshData) await onRefreshData();
                    setAdminActionMsg('System notification dispatched to agency users.');
                    setTimeout(() => setAdminActionMsg(null), 3500);
                  }}
                  className="space-y-2 text-xs"
                >
                  <input
                    type="text"
                    required
                    placeholder="Alert title (e.g. Scheduled Model Audit)"
                    value={notifForm.title}
                    onChange={(e) => setNotifForm({ ...notifForm, title: e.target.value })}
                    className="w-full px-2.5 py-1.5 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  />
                  <div className="flex gap-2">
                    <input
                      type="text"
                      required
                      placeholder="Alert message..."
                      value={notifForm.message}
                      onChange={(e) => setNotifForm({ ...notifForm, message: e.target.value })}
                      className="flex-1 px-2.5 py-1.5 bg-slate-800 border border-slate-700 rounded-lg text-white"
                    />
                    <select
                      value={notifForm.type}
                      onChange={(e) => setNotifForm({ ...notifForm, type: e.target.value })}
                      className="px-2 py-1.5 bg-slate-800 border border-slate-700 rounded-lg text-white"
                    >
                      <option value="info">Info</option>
                      <option value="warning">Warning</option>
                      <option value="critical">Critical</option>
                    </select>
                  </div>
                  <button
                    type="submit"
                    className="w-full py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors"
                  >
                    Dispatch System Notification
                  </button>
                </form>
              </div>
            </div>
          </div>

          {/* User Management & Role Governance Controls */}
          <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-3 border-b border-slate-800">
              <div>
                <div className="flex items-center gap-2">
                  <Users className="w-4 h-4 text-sky-400" />
                  <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                    User Management & Role Governance
                  </h2>
                </div>
                <p className="text-xs text-slate-400 mt-0.5">
                  Create accounts, assign any of the 5 RBAC roles, and manage engineering accreditations
                </p>
              </div>

              <div className="flex items-center gap-2 flex-wrap">
                {(['ALL', 'CIVIL_ENGINEER', 'INSPECTOR', 'MAINTENANCE_ENGINEER', 'MANAGER', 'ADMIN'] as const).map(
                  (roleKey) => (
                    <button
                      key={roleKey}
                      onClick={() => setUserRoleFilter(roleKey)}
                      className={`px-2.5 py-1 text-[11px] rounded font-medium transition-colors ${
                        userRoleFilter === roleKey
                          ? 'bg-sky-600 text-white font-semibold'
                          : 'bg-slate-800 text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {roleKey === 'ALL' ? `All (${userList.length})` : roleKey.replace('_', ' ')}
                    </button>
                  )
                )}
                <button
                  onClick={() => setIsCreateUserOpen(true)}
                  className="px-3 py-1 text-[11px] font-semibold bg-emerald-600 hover:bg-emerald-500 text-white rounded flex items-center gap-1"
                >
                  <Plus className="w-3.5 h-3.5" />
                  Create User
                </button>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 font-semibold uppercase tracking-wider">
                    <th className="pb-2.5">Personnel</th>
                    <th className="pb-2.5">Assigned Role</th>
                    <th className="pb-2.5">Department</th>
                    <th className="pb-2.5">License Accreditation</th>
                    <th className="pb-2.5">Gov Security Status</th>
                    <th className="pb-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {filteredUsers.map((user) => (
                    <tr key={user.id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="py-2.5 pr-3">
                        <div className="flex items-center gap-2.5">
                          <img
                            src={user.avatar}
                            alt={user.name}
                            className="w-7 h-7 rounded-full object-cover border border-slate-700"
                          />
                          <div>
                            <div className="font-bold text-white">{user.name}</div>
                            <div className="text-[11px] font-mono text-slate-400">{user.email}</div>
                          </div>
                        </div>
                      </td>
                      <td className="py-2.5 pr-3">
                        <span
                          className={`inline-block px-2 py-0.5 text-[10px] font-mono font-medium rounded border ${
                            user.role === 'ADMIN'
                              ? 'bg-purple-950/60 text-purple-300 border-purple-800/50'
                              : user.role === 'CIVIL_ENGINEER'
                              ? 'bg-sky-950/60 text-sky-300 border-sky-800/50'
                              : user.role === 'MANAGER'
                              ? 'bg-indigo-950/60 text-indigo-300 border-indigo-800/50'
                              : user.role === 'MAINTENANCE_ENGINEER'
                              ? 'bg-amber-950/60 text-amber-300 border-amber-800/50'
                              : 'bg-emerald-950/60 text-emerald-300 border-emerald-800/50'
                          }`}
                        >
                          {ROLE_LABELS[user.role] || user.role.replace('_', ' ')}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 text-slate-300">{user.department}</td>
                      <td className="py-2.5 pr-3">
                        {user.licenseNumber ? (
                          <span className="font-mono text-slate-300 bg-slate-800 px-1.5 py-0.5 rounded text-[11px] border border-slate-700">
                            {user.licenseNumber}
                          </span>
                        ) : (
                          <span className="text-slate-500 text-[11px]">N/A</span>
                        )}
                      </td>
                      <td className="py-2.5 pr-3">
                        <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400 font-medium">
                          <ShieldCheck className="w-3.5 h-3.5" />
                          Authorized
                        </span>
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          onClick={() => {
                            setSelectedUser(user);
                            setEditUserForm({
                              role: user.role,
                              department: user.department || '',
                              licenseNumber: user.licenseNumber || ''
                            });
                          }}
                          className="px-2.5 py-1 text-[11px] bg-slate-800 hover:bg-slate-700 text-sky-400 border border-slate-700 rounded transition-colors"
                        >
                          Manage Role
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Interactive User Role & Governance Modal */}
          {selectedUser && (
            <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
              <div className="w-full max-w-lg bg-slate-900 border border-slate-800 rounded-xl shadow-2xl p-6 space-y-4 animate-in fade-in duration-200">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <div className="flex items-center gap-3">
                    <img
                      src={selectedUser.avatar}
                      alt={selectedUser.name}
                      className="w-10 h-10 rounded-full object-cover border border-slate-700"
                    />
                    <div>
                      <h3 className="text-base font-bold text-white">{selectedUser.name}</h3>
                      <p className="text-xs font-mono text-slate-400">{selectedUser.email}</p>
                    </div>
                  </div>
                  <button
                    onClick={() => setSelectedUser(null)}
                    className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>

                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    try {
                      const updated = await apiClient.adminUpdateUserRole(selectedUser.id, editUserForm);
                      setUserList((prev) => prev.map((u) => (u.id === selectedUser.id ? updated : u)));
                      setSelectedUser(null);
                      setAdminActionMsg(`Updated role for ${updated.name} to ${ROLE_LABELS[updated.role]}.`);
                      setTimeout(() => setAdminActionMsg(null), 4000);
                    } catch (err: any) {
                      alert(err?.message || 'Role update failed');
                    }
                  }}
                  className="space-y-3 text-xs"
                >
                  <div>
                    <label className="block text-slate-400 mb-1">Assign RBAC Role</label>
                    <select
                      value={editUserForm.role}
                      onChange={(e) => setEditUserForm({ ...editUserForm, role: e.target.value as UserRole })}
                      className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                    >
                      <option value="CIVIL_ENGINEER">CIVIL_ENGINEER (Civil Engineer)</option>
                      <option value="INSPECTOR">INSPECTOR (Infrastructure Inspector)</option>
                      <option value="MAINTENANCE_ENGINEER">MAINTENANCE_ENGINEER (Maintenance Engineer)</option>
                      <option value="MANAGER">MANAGER (Infrastructure Manager)</option>
                      <option value="ADMIN">ADMIN (Administrator)</option>
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-slate-400 mb-1">Department</label>
                      <input
                        type="text"
                        value={editUserForm.department}
                        onChange={(e) => setEditUserForm({ ...editUserForm, department: e.target.value })}
                        className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-slate-400 mb-1">License Accreditation</label>
                      <input
                        type="text"
                        value={editUserForm.licenseNumber}
                        onChange={(e) => setEditUserForm({ ...editUserForm, licenseNumber: e.target.value })}
                        className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                      />
                    </div>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-800/60 border border-slate-700/70 space-y-1.5">
                    <div className="font-semibold text-slate-200">Effective Role Permissions ({ROLE_LABELS[editUserForm.role]})</div>
                    <ul className="space-y-1 text-slate-400 text-[11px] list-disc list-inside">
                      {editUserForm.role === 'ADMIN' && (
                        <>
                          <li>Full user & role governance, audit logs, AI model promote/rollback</li>
                          <li>Platform health monitoring, notifications, and system configuration</li>
                        </>
                      )}
                      {editUserForm.role === 'CIVIL_ENGINEER' && (
                        <>
                          <li>Analyze AI results, review crack geometry & severity, PE sign-off</li>
                          <li>Provide engineering recommendations, dispatch work orders & reports</li>
                        </>
                      )}
                      {editUserForm.role === 'INSPECTOR' && (
                        <>
                          <li>Register infrastructure assets, manage assigned inspections, upload images</li>
                          <li>Record GPS & field telemetry, verify image quality, submit reports</li>
                        </>
                      )}
                      {editUserForm.role === 'MAINTENANCE_ENGINEER' && (
                        <>
                          <li>Create/manage work orders, schedule repairs, log materials/equipment/costs</li>
                          <li>Track repair progress and upload post-repair verification photographs</li>
                        </>
                      )}
                      {editUserForm.role === 'MANAGER' && (
                        <>
                          <li>Monitor all assets, assign inspections, approve maintenance plans</li>
                          <li>View damage maps/analytics, monitor teams, and generate management reports</li>
                        </>
                      )}
                    </ul>
                  </div>

                  <div className="flex justify-between items-center pt-2">
                    {selectedUser.id !== currentUser.id ? (
                      <button
                        type="button"
                        onClick={async () => {
                          if (!window.confirm(`Remove user account ${selectedUser.name}?`)) return;
                          try {
                            await apiClient.adminDeleteUser(selectedUser.id);
                            setUserList((prev) => prev.filter((u) => u.id !== selectedUser.id));
                            setSelectedUser(null);
                            setAdminActionMsg(`Removed user account ${selectedUser.name}.`);
                            setTimeout(() => setAdminActionMsg(null), 4000);
                          } catch (err: any) {
                            alert(err?.message || 'Delete failed');
                          }
                        }}
                        className="px-3 py-2 text-xs font-semibold bg-rose-950/60 hover:bg-rose-900/80 text-rose-300 border border-rose-800/60 rounded-lg flex items-center gap-1.5"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                        Remove Account
                      </button>
                    ) : (
                      <span className="text-[11px] text-slate-500">Active session account</span>
                    )}
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => setSelectedUser(null)}
                        className="px-4 py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg"
                      >
                        Cancel
                      </button>
                      <button
                        type="submit"
                        className="px-4 py-2 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg flex items-center gap-1.5"
                      >
                        <Save className="w-3.5 h-3.5" />
                        Save Role
                      </button>
                    </div>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* Create New Agency User Modal */}
          {isCreateUserOpen && (
            <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
              <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-xl shadow-2xl p-6 space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <h3 className="text-base font-bold text-white">Create Agency User Account</h3>
                  <button onClick={() => setIsCreateUserOpen(false)} className="text-slate-400 hover:text-white">
                    <X className="w-5 h-5" />
                  </button>
                </div>
                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    try {
                      const created = await apiClient.adminCreateUser(newUserForm);
                      setUserList((prev) => [...prev, created]);
                      setIsCreateUserOpen(false);
                      setNewUserForm({
                        fullName: '',
                        email: '',
                        password: '',
                        role: 'INSPECTOR',
                        department: 'Field Operations & NDT Inspections',
                        licenseNumber: ''
                      });
                      setAdminActionMsg(`Created account ${created.name} (${ROLE_LABELS[created.role]}).`);
                      setTimeout(() => setAdminActionMsg(null), 4000);
                    } catch (err: any) {
                      alert(err?.message || 'Failed to create account');
                    }
                  }}
                  className="space-y-3 text-xs"
                >
                  <div>
                    <label className="block text-slate-400 mb-1">Full Name *</label>
                    <input
                      type="text"
                      required
                      value={newUserForm.fullName}
                      onChange={(e) => setNewUserForm({ ...newUserForm, fullName: e.target.value })}
                      className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Email *</label>
                    <input
                      type="email"
                      required
                      value={newUserForm.email}
                      onChange={(e) => setNewUserForm({ ...newUserForm, email: e.target.value })}
                      className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-slate-400 mb-1">Password (min 8 chars) *</label>
                      <input
                        type="password"
                        required
                        minLength={8}
                        value={newUserForm.password}
                        onChange={(e) => setNewUserForm({ ...newUserForm, password: e.target.value })}
                        className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-slate-400 mb-1">Assigned Role *</label>
                      <select
                        value={newUserForm.role}
                        onChange={(e) => setNewUserForm({ ...newUserForm, role: e.target.value as UserRole })}
                        className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                      >
                        <option value="INSPECTOR">Infrastructure Inspector</option>
                        <option value="CIVIL_ENGINEER">Civil Engineer</option>
                        <option value="MAINTENANCE_ENGINEER">Maintenance Engineer</option>
                        <option value="MANAGER">Infrastructure Manager</option>
                        <option value="ADMIN">Administrator</option>
                      </select>
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-slate-400 mb-1">Department</label>
                      <input
                        type="text"
                        value={newUserForm.department}
                        onChange={(e) => setNewUserForm({ ...newUserForm, department: e.target.value })}
                        className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-slate-400 mb-1">License ID</label>
                      <input
                        type="text"
                        value={newUserForm.licenseNumber}
                        onChange={(e) => setNewUserForm({ ...newUserForm, licenseNumber: e.target.value })}
                        className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                      />
                    </div>
                  </div>
                  <div className="pt-2 flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setIsCreateUserOpen(false)}
                      className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-semibold rounded-lg"
                    >
                      Create Account
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
