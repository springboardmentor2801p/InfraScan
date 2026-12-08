import React, { useState } from 'react';
import {
  InfrastructureAsset,
  MaintenancePriority,
  MaintenanceTask,
  UserProfile,
  WorkOrderStatus
} from '../../types';
import {
  Wrench,
  Plus,
  Filter,
  CheckCircle2,
  Clock,
  AlertTriangle,
  DollarSign,
  User,
  Calendar,
  ShieldCheck,
  ChevronRight,
  X,
  Trash2,
  Camera,
  Edit2,
  Package
} from 'lucide-react';

interface Props {
  tasks: MaintenanceTask[];
  assets: InfrastructureAsset[];
  currentUser: UserProfile;
  onSaveTasks?: (tasks: MaintenanceTask[]) => void;
  onCreateTask?: (taskData: any) => Promise<any>;
  onUpdateTask?: (taskId: string, updateData: any) => Promise<any>;
  onDeleteTask?: (taskId: string) => Promise<any>;
  onUploadRepairPhoto?: (taskId: string, file: File) => Promise<any>;
}

export const MaintenancePrioritization: React.FC<Props> = ({
  tasks,
  assets,
  currentUser,
  onSaveTasks,
  onCreateTask,
  onUpdateTask,
  onDeleteTask,
  onUploadRepairPhoto
}) => {
  const canCreateTask = currentUser.role !== 'INSPECTOR';
  const canUpdateStatus = currentUser.role === 'MAINTENANCE_ENGINEER' || currentUser.role === 'CIVIL_ENGINEER' || currentUser.role === 'MANAGER' || currentUser.role === 'ADMIN';
  const canApprovePlan = currentUser.role === 'MANAGER' || currentUser.role === 'CIVIL_ENGINEER' || currentUser.role === 'ADMIN';
  const canVerify = currentUser.role === 'CIVIL_ENGINEER' || currentUser.role === 'ADMIN';
  const canDeleteTask = currentUser.role === 'MANAGER' || currentUser.role === 'ADMIN';

  const [priorityFilter, setPriorityFilter] = useState<string>('ALL');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<MaintenanceTask | null>(null);
  const [executionTask, setExecutionTask] = useState<MaintenanceTask | null>(null);
  const [execForm, setExecForm] = useState({
    assignedToName: '',
    targetDeadline: '',
    materialsUsed: '',
    equipmentUsed: '',
    actualCostUsd: 0,
    repairNotes: ''
  });
  const [uploadingPhotoId, setUploadingPhotoId] = useState<string | null>(null);

  // New Work Order Form state
  const [formData, setFormData] = useState({
    assetId: assets[0]?.id || '',
    title: '',
    description: '',
    priority: 'High Priority' as MaintenancePriority,
    status: 'Scheduled' as WorkOrderStatus,
    assignedToName: currentUser.role === 'MAINTENANCE_ENGINEER' ? currentUser.name : 'Civil Maintenance Operations',
    assignedToRole: 'Lead Maintenance Engineer',
    targetDeadline: new Date(Date.now() + 14 * 86400000).toISOString().split('T')[0],
    recommendedAction: '',
    estimatedCostUsd: 0,
    engineerSignOff: false
  });

  const filteredTasks = tasks.filter((task) => {
    const matchesPriority = priorityFilter === 'ALL' || task.priority === priorityFilter;
    const matchesStatus = statusFilter === 'ALL' || task.status === statusFilter;
    return matchesPriority && matchesStatus;
  });

  const handleOpenCreateModal = () => {
    setEditingTask(null);
    setFormData({
      assetId: assets[0]?.id || '',
      title: '',
      description: '',
      priority: 'High Priority',
      status: 'Open',
      assignedToName: currentUser.role === 'MAINTENANCE_ENGINEER' ? currentUser.name : 'Civil Maintenance Operations',
      assignedToRole: 'Lead Maintenance Engineer',
      targetDeadline: new Date(Date.now() + 14 * 86400000).toISOString().split('T')[0],
      recommendedAction: '',
      estimatedCostUsd: 0,
      engineerSignOff: currentUser.role === 'CIVIL_ENGINEER'
    });
    setIsModalOpen(true);
  };

  const handleSaveTask = async (e: React.FormEvent) => {
    e.preventDefault();
    const asset = assets.find((a) => a.id === formData.assetId) || assets[0];
    try {
      if (onCreateTask) {
        await onCreateTask({
          code: `WO-2026-${Math.floor(4000 + Math.random() * 5000)}`,
          assetId: asset?.id || '',
          assetName: asset?.name || 'Infrastructure Structure',
          title: formData.title,
          description: formData.description,
          priority: formData.priority,
          status: formData.status,
          assignedToName: formData.assignedToName,
          assignedToRole: formData.assignedToRole,
          targetDeadline: formData.targetDeadline,
          recommendedAction: formData.recommendedAction,
          estimatedCostUsd: Number(formData.estimatedCostUsd),
          engineerSignOff: formData.engineerSignOff
        });
      } else if (onSaveTasks) {
        if (editingTask) {
          const updated = tasks.map((t) =>
            t.id === editingTask.id
              ? {
                  ...t,
                  ...formData,
                  assetName: asset?.name || 'Structure'
                }
              : t
          );
          onSaveTasks(updated);
        } else {
          const newTask: MaintenanceTask = {
            ...formData,
            id: `tsk-${Date.now()}`,
            code: `WO-2026-${Math.floor(4000 + Math.random() * 900)}`,
            inspectionId: `insp-${Date.now()}`,
            assetId: asset?.id || '',
            assetName: asset?.name || 'Structure',
            createdDate: new Date().toISOString().split('T')[0]
          };
          onSaveTasks([newTask, ...tasks]);
        }
      }
      setIsModalOpen(false);
    } catch (err: any) {
      alert(`Work order creation failed: ${err?.message || 'Operation unauthorized or rejected by server'}`);
    }
  };

  const handleUpdateStatus = async (taskId: string, newStatus: WorkOrderStatus) => {
    try {
      if (onUpdateTask) {
        await onUpdateTask(taskId, {
          status: newStatus,
          completedDate: newStatus === 'Repaired' || newStatus === 'Verified' ? new Date().toISOString().split('T')[0] : undefined,
          engineerSignOff: newStatus === 'Verified' ? true : undefined
        });
      } else if (onSaveTasks) {
        const updated = tasks.map((t) =>
          t.id === taskId
            ? {
                ...t,
                status: newStatus,
                completedDate: newStatus === 'Repaired' || newStatus === 'Verified' ? new Date().toISOString().split('T')[0] : t.completedDate,
                engineerSignOff: newStatus === 'Verified' ? true : t.engineerSignOff
              }
            : t
        );
        onSaveTasks(updated);
      }
    } catch (err: any) {
      alert(`Status update failed: ${err?.message || 'Operation unauthorized or rejected by server'}`);
    }
  };

  const handleDeleteTask = async (taskId: string, title: string) => {
    if (window.confirm(`Delete work order "${title}"?`)) {
      try {
        if (onDeleteTask) {
          await onDeleteTask(taskId);
        } else if (onSaveTasks) {
          onSaveTasks(tasks.filter((t) => t.id !== taskId));
        }
      } catch (err: any) {
        alert(`Deletion failed: ${err?.message || 'Operation unauthorized or rejected by server'}`);
      }
    }
  };

  const getPriorityBadge = (priority: MaintenancePriority) => {
    switch (priority) {
      case 'Urgent Engineering Review':
        return 'bg-rose-950/70 text-rose-400 border-rose-800/60';
      case 'High Priority':
        return 'bg-amber-950/70 text-amber-400 border-amber-800/60';
      case 'Medium Priority':
        return 'bg-sky-950/70 text-sky-400 border-sky-800/60';
      case 'Low Priority':
      case 'Routine Monitoring':
        return 'bg-slate-800 text-slate-300 border-slate-700';
    }
  };

  const getStatusBadge = (status: WorkOrderStatus) => {
    switch (status) {
      case 'Open':
        return 'bg-slate-800 text-slate-300';
      case 'Scheduled':
        return 'bg-sky-950/70 text-sky-400 border border-sky-800/60';
      case 'In Progress':
        return 'bg-amber-950/70 text-amber-400 border border-amber-800/60';
      case 'Repaired':
        return 'bg-emerald-950/70 text-emerald-400 border border-emerald-800/60';
      case 'Verified':
        return 'bg-emerald-900 text-white font-bold';
    }
  };

  return (
    <div className="space-y-6">
      {/* Title & Action */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">
            Maintenance Prioritization & Work Orders
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Traceable remediation work orders, risk-based maintenance scheduling, and engineering sign-offs
          </p>
        </div>

        {canCreateTask && (
          <button
            onClick={handleOpenCreateModal}
            className="px-4 py-2 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-2 shadow-sm whitespace-nowrap"
          >
            <Plus className="w-4 h-4" />
            Create Work Order
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 flex flex-wrap gap-4 items-center justify-between text-xs">
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center gap-2 text-slate-400">
            <Filter className="w-3.5 h-3.5 text-slate-500" />
            <span>Priority:</span>
            <select
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-slate-200 py-1.5 px-2.5 rounded-lg focus:outline-none"
            >
              <option value="ALL">All Priorities</option>
              <option value="Urgent Engineering Review">Urgent Engineering Review</option>
              <option value="High Priority">High Priority</option>
              <option value="Medium Priority">Medium Priority</option>
              <option value="Low Priority">Low Priority</option>
              <option value="Routine Monitoring">Routine Monitoring</option>
            </select>
          </div>

          <div className="flex items-center gap-2 text-slate-400">
            <span>Status:</span>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-slate-200 py-1.5 px-2.5 rounded-lg focus:outline-none"
            >
              <option value="ALL">All Statuses</option>
              <option value="Open">Open</option>
              <option value="Scheduled">Scheduled</option>
              <option value="In Progress">In Progress</option>
              <option value="Repaired">Repaired</option>
              <option value="Verified">Verified (PE Signed)</option>
            </select>
          </div>
        </div>

        <div className="text-slate-400 font-mono text-[11px] tabular-nums">
          {filteredTasks.length} Work Orders Assigned
        </div>
      </div>

      {/* Work Orders List */}
      <div className="space-y-4">
        {filteredTasks.length === 0 ? (
          <div className="p-12 text-center bg-slate-900 border border-slate-800 rounded-xl">
            <p className="text-slate-400 text-sm">No maintenance tasks logged yet.</p>
          </div>
        ) : (
          filteredTasks.map((task) => (
          <div
            key={task.id}
            className="p-5 rounded-xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition-colors flex flex-col lg:flex-row lg:items-center justify-between gap-6"
          >
            <div className="space-y-2 flex-1">
              <div className="flex flex-wrap items-center gap-2.5">
                <span className="text-xs font-mono font-bold bg-slate-800 text-slate-300 px-2 py-0.5 rounded border border-slate-700">
                  {task.code}
                </span>
                <span
                  className={`text-[10px] font-bold px-2 py-0.5 rounded border ${getPriorityBadge(
                    task.priority
                  )}`}
                >
                  {task.priority}
                </span>
                <span className={`text-[10px] font-medium px-2 py-0.5 rounded ${getStatusBadge(task.status)}`}>
                  {task.status}
                </span>
                {task.engineerSignOff && (
                  <span className="text-[10px] font-mono text-emerald-400 bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-800/40 flex items-center gap-1">
                    <ShieldCheck className="w-3 h-3" /> PE Approved
                  </span>
                )}
              </div>

              <h3 className="text-sm font-bold text-white leading-snug">{task.title}</h3>
              <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                {task.description}
              </p>

              <div className="flex flex-wrap items-center gap-4 text-xs font-mono text-slate-400 pt-1">
                <span className="text-sky-400 font-medium">Asset: {task.assetName}</span>
                <span>·</span>
                <span>Assigned: {task.assignedToName}</span>
                <span>·</span>
                <span>Action: {task.recommendedAction}</span>
                <span>·</span>
                <span>Est: ${task.estimatedCostUsd.toLocaleString()}</span>
                {task.actualCostUsd !== undefined && task.actualCostUsd !== null && (
                  <>
                    <span>·</span>
                    <span className="text-emerald-400">Actual: ${task.actualCostUsd.toLocaleString()}</span>
                  </>
                )}
                <span>·</span>
                <span className="text-amber-400">Deadline: {task.targetDeadline}</span>
              </div>

              {(task.materialsUsed || task.equipmentUsed || task.repairNotes || task.repairPhotoUrl) && (
                <div className="mt-2 p-3 rounded-lg bg-slate-800/50 border border-slate-700/60 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-[11px]">
                  <div className="space-y-1 text-slate-300">
                    {task.materialsUsed && (
                      <div><span className="text-slate-400 font-semibold">Materials:</span> {task.materialsUsed}</div>
                    )}
                    {task.equipmentUsed && (
                      <div><span className="text-slate-400 font-semibold">Equipment:</span> {task.equipmentUsed}</div>
                    )}
                    {task.repairNotes && (
                      <div><span className="text-slate-400 font-semibold">Repair Log:</span> {task.repairNotes}</div>
                    )}
                  </div>
                  {task.repairPhotoUrl && (
                    <a
                      href={task.repairPhotoUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="shrink-0 flex items-center gap-2 p-1.5 rounded bg-slate-900 border border-slate-700 hover:border-sky-500 transition-colors"
                    >
                      <img
                        src={task.repairPhotoUrl}
                        alt="Repair Verification"
                        className="w-12 h-12 rounded object-cover"
                      />
                      <span className="text-sky-400 font-mono text-[10px]">Repair Photo</span>
                    </a>
                  )}
                </div>
              )}
            </div>

            {/* Quick Status Controller */}
            <div className="flex flex-wrap items-center gap-2 shrink-0 border-t lg:border-t-0 pt-3 lg:pt-0 border-slate-800">
              {canApprovePlan && (task.status === 'Open' || !task.engineerSignOff) && task.status !== 'Verified' && (
                <button
                  onClick={async () => {
                    if (onUpdateTask) {
                      await onUpdateTask(task.id, {
                        status: task.status === 'Open' ? 'Scheduled' : task.status,
                        engineerSignOff: true
                      });
                    }
                  }}
                  className="px-3 py-1.5 text-xs font-medium bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 border border-indigo-500/40 rounded-lg transition-colors flex items-center gap-1"
                >
                  <ShieldCheck className="w-3.5 h-3.5" />
                  Approve Plan
                </button>
              )}

              {canUpdateStatus && (
                <button
                  onClick={() => {
                    setExecutionTask(task);
                    setExecForm({
                      assignedToName: task.assignedToName || '',
                      targetDeadline: task.targetDeadline || '',
                      materialsUsed: task.materialsUsed || '',
                      equipmentUsed: task.equipmentUsed || '',
                      actualCostUsd: task.actualCostUsd ?? task.estimatedCostUsd ?? 0,
                      repairNotes: task.repairNotes || ''
                    });
                  }}
                  className="px-3 py-1.5 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors flex items-center gap-1.5"
                >
                  <Package className="w-3.5 h-3.5 text-sky-400" />
                  Materials & Photo
                </button>
              )}

              {canUpdateStatus && task.status !== 'In Progress' && task.status !== 'Repaired' && task.status !== 'Verified' && (
                <button
                  onClick={() => handleUpdateStatus(task.id, 'In Progress')}
                  className="px-3 py-1.5 text-xs font-medium bg-amber-600/20 hover:bg-amber-600/30 text-amber-300 border border-amber-500/40 rounded-lg transition-colors"
                >
                  Mark In Progress
                </button>
              )}

              {canUpdateStatus && task.status === 'In Progress' && (
                <button
                  onClick={() => handleUpdateStatus(task.id, 'Repaired')}
                  className="px-3 py-1.5 text-xs font-medium bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 border border-emerald-500/40 rounded-lg transition-colors flex items-center gap-1.5"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  Mark Repaired
                </button>
              )}

              {canVerify && task.status === 'Repaired' && (
                <button
                  onClick={() => handleUpdateStatus(task.id, 'Verified')}
                  className="px-3 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-1.5"
                >
                  <ShieldCheck className="w-3.5 h-3.5" />
                  Verify Repair
                </button>
              )}

              {canDeleteTask && (
                <button
                  onClick={() => handleDeleteTask(task.id, task.title)}
                  className="p-1.5 text-slate-400 hover:text-rose-400 rounded-lg hover:bg-slate-800 transition-colors"
                  title="Delete Work Order"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
          </div>
        ))
        )}
      </div>

      {/* Modal for creating a work order */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-xl max-w-xl w-full p-6 shadow-2xl text-slate-100 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <h2 className="text-base font-bold text-white">Create Infrastructure Work Order</h2>
              <button onClick={() => setIsModalOpen(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveTask} className="mt-4 space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Target Infrastructure Asset</label>
                <select
                  value={formData.assetId}
                  onChange={(e) => setFormData({ ...formData, assetId: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                >
                  {assets.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.code} – {a.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Work Order Title</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Epoxy Pressure Injection for Bent 4 Pier"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-slate-400 mb-1">Priority Classification</label>
                  <select
                    value={formData.priority}
                    onChange={(e) => setFormData({ ...formData, priority: e.target.value as any })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  >
                    <option value="Urgent Engineering Review">Urgent Engineering Review</option>
                    <option value="High Priority">High Priority</option>
                    <option value="Medium Priority">Medium Priority</option>
                    <option value="Low Priority">Low Priority</option>
                    <option value="Routine Monitoring">Routine Monitoring</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Recommended Remediation Action</label>
                  <input
                    type="text"
                    required
                    value={formData.recommendedAction}
                    onChange={(e) => setFormData({ ...formData, recommendedAction: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  />
                  <div className="flex flex-wrap gap-1 mt-1.5">
                    {[
                      'Structural Low-Viscosity Epoxy Pressure Injection',
                      'Hydrophobic Polyurethane Grouting',
                      'V-Groove Routing & Elastomeric Polymer Sealing',
                      'Cathodic Sacrificial Zinc Anode Passivation & Mortar Patch'
                    ].map((act) => (
                      <button
                        key={act}
                        type="button"
                        onClick={() => setFormData({ ...formData, recommendedAction: act })}
                        className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300 hover:text-white hover:bg-slate-700 border border-slate-700 truncate max-w-[200px]"
                        title={act}
                      >
                        {act.split(' ')[0]} {act.split(' ')[1]}...
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-slate-400 mb-1">Target Completion Deadline</label>
                  <input
                    type="date"
                    required
                    value={formData.targetDeadline}
                    onChange={(e) => setFormData({ ...formData, targetDeadline: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Estimated Remediation Cost (USD)</label>
                  <input
                    type="number"
                    required
                    value={formData.estimatedCostUsd}
                    onChange={(e) =>
                      setFormData({ ...formData, estimatedCostUsd: parseInt(e.target.value) || 0 })
                    }
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Technical Scope of Work</label>
                <textarea
                  rows={3}
                  required
                  placeholder="Describe crack surface prep, injection port spacing, mortar mix specifications, and safety clearances..."
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                />
              </div>

              <div className="pt-3 border-t border-slate-800 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white font-semibold rounded-lg transition-colors"
                >
                  Dispatch Work Order
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal for Materials, Equipment, Cost & Repair Photograph Upload */}
      {executionTask && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-xl max-w-lg w-full p-6 shadow-2xl text-slate-100 max-h-[90vh] overflow-y-auto space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div>
                <h2 className="text-base font-bold text-white">Manage Repair Execution & Materials</h2>
                <p className="text-[11px] font-mono text-sky-400">{executionTask.code} · {executionTask.assetName}</p>
              </div>
              <button onClick={() => setExecutionTask(null)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (onUpdateTask) {
                  await onUpdateTask(executionTask.id, {
                    assignedToName: execForm.assignedToName,
                    targetDeadline: execForm.targetDeadline,
                    materialsUsed: execForm.materialsUsed,
                    equipmentUsed: execForm.equipmentUsed,
                    actualCostUsd: Number(execForm.actualCostUsd),
                    repairNotes: execForm.repairNotes
                  });
                }
                setExecutionTask(null);
              }}
              className="space-y-3 text-xs"
            >
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Assigned Engineer / Crew</label>
                  <input
                    type="text"
                    value={execForm.assignedToName}
                    onChange={(e) => setExecForm({ ...execForm, assignedToName: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Scheduled Target Date</label>
                  <input
                    type="date"
                    value={execForm.targetDeadline}
                    onChange={(e) => setExecForm({ ...execForm, targetDeadline: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Materials Consumed</label>
                <input
                  type="text"
                  placeholder="e.g. Low-viscosity epoxy resin (12L), ASTM C881 mortar, zinc anode tape"
                  value={execForm.materialsUsed}
                  onChange={(e) => setExecForm({ ...execForm, materialsUsed: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Equipment Deployed</label>
                  <input
                    type="text"
                    placeholder="e.g. Pneumatic injection pump, hydrodemolition rig"
                    value={execForm.equipmentUsed}
                    onChange={(e) => setExecForm({ ...execForm, equipmentUsed: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Actual Expenditure (USD)</label>
                  <input
                    type="number"
                    min={0}
                    value={execForm.actualCostUsd}
                    onChange={(e) => setExecForm({ ...execForm, actualCostUsd: Number(e.target.value) || 0 })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Field Remediation Notes</label>
                <textarea
                  rows={2}
                  value={execForm.repairNotes}
                  onChange={(e) => setExecForm({ ...execForm, repairNotes: e.target.value })}
                  placeholder="Document crack sealing pressure, curing conditions, and post-repair surface checks..."
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                />
              </div>

              {onUploadRepairPhoto && (
                <div className="p-3 rounded-lg bg-slate-800/50 border border-slate-700/70 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-white flex items-center gap-1.5">
                      <Camera className="w-3.5 h-3.5 text-emerald-400" />
                      Post-Repair Verification Photograph
                    </span>
                    {uploadingPhotoId === executionTask.id && (
                      <span className="text-[11px] text-sky-400 font-mono">Uploading...</span>
                    )}
                  </div>
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={async (e) => {
                      const file = e.target.files?.[0];
                      if (!file) return;
                      try {
                        setUploadingPhotoId(executionTask.id);
                        const updated = await onUploadRepairPhoto(executionTask.id, file);
                        setExecutionTask(updated);
                      } catch (err: any) {
                        alert(err?.message || 'Repair photo upload failed');
                      } finally {
                        setUploadingPhotoId(null);
                      }
                    }}
                    className="block w-full text-[11px] text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:bg-sky-600 file:text-white file:font-semibold hover:file:bg-sky-500"
                  />
                  {executionTask.repairPhotoUrl && (
                    <div className="flex items-center gap-3 pt-1">
                      <img src={executionTask.repairPhotoUrl} alt="Uploaded repair" className="w-16 h-16 rounded object-cover border border-slate-700" />
                      <span className="text-[11px] text-emerald-400 font-mono">Photo persisted: {executionTask.repairPhotoUrl}</span>
                    </div>
                  )}
                </div>
              )}

              <div className="pt-3 border-t border-slate-800 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setExecutionTask(null)}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white font-semibold rounded-lg"
                >
                  Save Repair Log & Costs
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
