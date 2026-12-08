/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useEffect, useCallback } from 'react';
import {
  AuditLogEntry,
  InfrastructureAsset,
  InspectionRecord,
  MaintenanceTask,
  NotificationItem,
  UserProfile,
  canAccessTab
} from './types';
import {
  getActiveUser,
  getStoredAssets,
  getStoredAuditLogs,
  getStoredInspections,
  getStoredMaintenance,
  getStoredNotifications,
  saveActiveUser,
  saveAssets,
  saveInspections,
  saveMaintenance,
  saveNotifications
} from './services/dataStorage';
import { apiClient, BackendStatus } from './services/apiClient';
import { Navbar } from './components/layout/Navbar';
import { Sidebar } from './components/layout/Sidebar';
import { RoleDashboard } from './components/dashboard/RoleDashboard';
import { AssetManagement } from './components/assets/AssetManagement';
import { InspectionWorkspace } from './components/inspection/InspectionWorkspace';
import { GeospatialMap } from './components/map/GeospatialMap';
import { DamageProgression } from './components/progression/DamageProgression';
import { DamageAnalytics } from './components/analytics/DamageAnalytics';
import { MaintenancePrioritization } from './components/maintenance/MaintenancePrioritization';
import { ModelRegistry } from './components/models/ModelRegistry';
import { InspectionReports } from './components/reports/InspectionReports';
import { AuditSystemHealth } from './components/audit/AuditSystemHealth';
import { LoginPage } from './components/auth/LoginPage';
import { RegisterPage } from './components/auth/RegisterPage';
import { InfraBotWidget } from './components/chatbot/InfraBotWidget';

export default function App() {
  // Authentication & Session States
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(() => {
    try {
      const p = new URLSearchParams(window.location.search);
      if (p.get('token')) return true;
    } catch {}
    return Boolean(localStorage.getItem('infrascan_jwt_token') && localStorage.getItem('infrascan_active_user'));
  });
  const [authView, setAuthView] = useState<'login' | 'register'>('login');

  // Application Data States
  const [currentUser, setCurrentUser] = useState<UserProfile | null>(() => {
    try {
      const p = new URLSearchParams(window.location.search);
      if (p.get('token')) {
        const roleParam = p.get('role');
        let u: UserProfile = {
          id: 'usr-1',
          name: 'Dr. Marcus Vance, PE, SE',
          email: 'marcus.vance@infrascan.gov',
          role: 'CIVIL_ENGINEER',
          department: 'Structural Integrity & Forensic Engineering',
          licenseNumber: 'PE-CA-89241',
          avatar: 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=256'
        };
        if (roleParam === 'INSPECTOR') {
          u = {
            id: 'usr-2',
            name: 'Sarah Lin, CWI',
            email: 'sarah.lin@infrascan.gov',
            role: 'INSPECTOR',
            department: 'Field Operations & Optical NDT',
            licenseNumber: 'AWS-CWI-19042',
            avatar: 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?auto=format&fit=crop&q=80&w=256'
          };
        } else if (roleParam === 'MAINTENANCE_ENGINEER') {
          u = {
            id: 'usr-3',
            name: 'Carlos Rodriguez',
            email: 'carlos.rodriguez@infrascan.gov',
            role: 'MAINTENANCE_ENGINEER',
            department: 'Civil Remediation & Asset Preservation',
            licenseNumber: 'GC-WA-44109',
            avatar: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&q=80&w=256'
          };
        } else if (roleParam === 'MANAGER') {
          u = {
            id: 'usr-4',
            name: 'Elena Rostova',
            email: 'elena.rostova@infrascan.gov',
            role: 'MANAGER',
            department: 'Department of Transportation Infrastructure Division',
            licenseNumber: 'PMP-DOT-5501',
            avatar: 'https://images.unsplash.com/photo-1580489944761-15a19d654956?auto=format&fit=crop&q=80&w=256'
          };
        } else if (roleParam === 'ADMIN' || roleParam === 'ADMINISTRATOR') {
          u = {
            id: 'usr-5',
            name: 'David Chen',
            email: 'david.chen@infrascan.gov',
            role: 'ADMIN',
            department: 'Infrastructure AI Systems & Security',
            licenseNumber: 'CISSP-5501',
            avatar: 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&q=80&w=256'
          };
        }
        localStorage.setItem('infrascan_active_user', JSON.stringify(u));
        return u;
      }
    } catch {}
    return getActiveUser();
  });
  const [assets, setAssets] = useState<InfrastructureAsset[]>(getStoredAssets());
  const [inspections, setInspections] = useState<InspectionRecord[]>(getStoredInspections());
  const [tasks, setTasks] = useState<MaintenanceTask[]>(getStoredMaintenance());
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>(getStoredAuditLogs());
  const [notifications, setNotifications] = useState<NotificationItem[]>(getStoredNotifications());

  // Backend Connectivity Status
  const [backendStatus, setBackendStatus] = useState<BackendStatus>(apiClient.getStatus());
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // UI Navigation States
  const [activeTab, setActiveTab] = useState<string>(() => {
    try {
      const p = new URLSearchParams(window.location.search);
      return p.get('tab') || 'dashboard';
    } catch {
      return 'dashboard';
    }
  });
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);

  // Deep linking meta (e.g. from Dashboard or Map to Inspection Workspace)
  const [targetAssetId, setTargetAssetId] = useState<string | undefined>(undefined);
  const [targetInspectionId, setTargetInspectionId] = useState<string | undefined>(undefined);

  const syncBackendData = useCallback(async () => {
    try {
      setIsLoading(true);
      await apiClient.checkHealth();
      const [remoteUser, remoteAssets, remoteInspections, remoteTasks, remoteLogs, remoteNotifs] =
        await Promise.all([
          apiClient.getCurrentUser(),
          apiClient.getAssets(),
          apiClient.getInspections(),
          apiClient.getMaintenanceTasks(),
          apiClient.getAuditLogs(),
          apiClient.getNotifications()
        ]);

      if (remoteUser) setCurrentUser(remoteUser);
      if (Array.isArray(remoteAssets)) setAssets(remoteAssets);
      if (Array.isArray(remoteInspections)) setInspections(remoteInspections);
      if (Array.isArray(remoteTasks)) setTasks(remoteTasks);
      if (Array.isArray(remoteLogs)) setAuditLogs(remoteLogs);
      if (Array.isArray(remoteNotifs)) setNotifications(remoteNotifs);
    } catch (err) {
      console.warn('Sync error, falling back to local dataset:', err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Connect to FastAPI backend on mount
  useEffect(() => {
    let isMounted = true;
    const unsubscribe = apiClient.onStatusChange((status) => {
      if (isMounted) setBackendStatus(status);
    });

    syncBackendData();
    return () => {
      isMounted = false;
      unsubscribe();
    };
  }, [syncBackendData]);

  const handleCreateAsset = async (assetData: any): Promise<void> => {
    const created = await apiClient.createAsset(assetData);
    setAssets((prev) => [created, ...prev.filter((a) => a.id !== created.id)]);
    await apiClient.appendAuditLog({
      userId: currentUser?.id ?? 'system',
      userName: currentUser?.name ?? 'System User',
      userRole: currentUser?.role ?? 'ADMIN',
      action: 'Asset Registered',
      entityType: 'Asset',
      entityId: created.id,
      details: `New asset ${created.name} (${created.code}) registered in database.`
    });
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
  };

  const handleUpdateAsset = async (id: string, assetData: any): Promise<void> => {
    const updated = await apiClient.updateAsset(id, assetData);
    setAssets((prev) => prev.map((a) => (a.id === id ? updated : a)));
    await apiClient.appendAuditLog({
      userId: currentUser?.id ?? 'system',
      userName: currentUser?.name ?? 'System User',
      userRole: currentUser?.role ?? 'ADMIN',
      action: 'Asset Updated',
      entityType: 'Asset',
      entityId: id,
      details: `Asset ${updated.name} (${updated.code}) details updated.`
    });
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
  };

  const handleDeleteAsset = async (id: string): Promise<void> => {
    await apiClient.deleteAsset(id);
    setAssets((prev) => prev.filter((a) => a.id !== id));
    await apiClient.appendAuditLog({
      userId: currentUser?.id ?? 'system',
      userName: currentUser?.name ?? 'System User',
      userRole: currentUser?.role ?? 'ADMIN',
      action: 'Asset Decommissioned',
      entityType: 'Asset',
      entityId: id,
      details: `Asset ${id} decommissioned and removed.`
    });
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
  };

  const handleSaveAssets = async (updated: InfrastructureAsset[]) => {
    setAssets(updated);
    await apiClient.saveAssets(updated);
    await apiClient.appendAuditLog({
      userId: currentUser?.id ?? 'system',
      userName: currentUser?.name ?? 'System User',
      userRole: currentUser?.role ?? 'ADMIN',
      action: 'Asset Database Updated',
      entityType: 'Asset',
      entityId: 'PORTFOLIO',
      details: `Asset registry modified. Total active assets: ${updated.length}.`
    });
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
  };

  const handleSaveInspection = async (newInspection: InspectionRecord) => {
    try {
      const persisted = await apiClient.createInspection(newInspection);
      setInspections((prev) => [persisted, ...prev.filter((i) => i.id !== persisted.id)]);
      const freshAssets = await apiClient.getAssets();
      setAssets(freshAssets);
    } catch (err: any) {
      console.warn('Failed to persist inspection to backend, saving in local fallback:', err);
      const updated = [newInspection, ...inspections];
      setInspections(updated);
      saveInspections(updated);
    }

    await apiClient.appendAuditLog({
      userId: currentUser?.id ?? 'system',
      userName: currentUser?.name ?? 'System User',
      userRole: currentUser?.role ?? 'ADMIN',
      action: 'Inspection Record Saved',
      entityType: 'Inspection',
      entityId: newInspection.id,
      details: `Forensic scan for ${newInspection.assetName} recorded with severity: ${newInspection.overallSeverity}.`
    });
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
  };

  const handleReviewInspection = async (
    inspectionId: string,
    review: {
      engineerReviewStatus: string;
      engineerReviewNotes: string;
      overallSeverity?: string;
      maintenancePriority?: string;
    }
  ) => {
    const updated = await apiClient.reviewInspection(inspectionId, review);
    setInspections((prev) =>
      prev.map((insp) =>
        insp.id === inspectionId
          ? {
              ...insp,
              status: updated.status,
              overallSeverity: updated.overallSeverity,
              maintenancePriority: updated.maintenancePriority,
              engineerReviewStatus: updated.engineerReviewStatus,
              engineerReviewNotes: updated.engineerReviewNotes,
              reviewedBy: updated.reviewedBy,
              reviewedAt: updated.reviewedAt,
              updatedAt: updated.updatedAt
            }
          : insp
      )
    );
    await apiClient.appendAuditLog({
      userId: currentUser?.id ?? 'system',
      userName: currentUser?.name ?? 'System User',
      userRole: currentUser?.role ?? 'ADMIN',
      action: 'Engineering Review Submitted',
      entityType: 'Inspection',
      entityId: inspectionId,
      details: `PE sign-off status updated to "${review.engineerReviewStatus}" (${review.overallSeverity || 'Retained severity'}).`
    });
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
  };

  const handleCreateWorkOrder = async (task: any) => {
    try {
      const persisted = await apiClient.createMaintenanceTask(task);
      setTasks((prev) => [persisted, ...prev.filter((t) => t.id !== persisted.id)]);
      await apiClient.appendAuditLog({
        userId: currentUser?.id ?? 'system',
        userName: currentUser?.name ?? 'System User',
        userRole: currentUser?.role ?? 'ADMIN',
        action: 'Work Order Generated',
        entityType: 'WorkOrder',
        entityId: persisted.code || persisted.id,
        details: `Remediation order "${persisted.title}" assigned to ${persisted.assignedToName} ($${persisted.estimatedCostUsd}).`
      });
      const freshLogs = await apiClient.getAuditLogs();
      setAuditLogs(freshLogs);
      return persisted;
    } catch (err: any) {
      console.warn('Failed to dispatch work order to backend:', err);
      throw err;
    }
  };

  const handleUpdateWorkOrder = async (taskId: string, updateData: any) => {
    await apiClient.updateMaintenanceTask(taskId, updateData);
    setTasks((prev) =>
      prev.map((t) => (t.id === taskId ? { ...t, ...updateData } : t))
    );
    await apiClient.appendAuditLog({
      userId: currentUser?.id ?? 'system',
      userName: currentUser?.name ?? 'System User',
      userRole: currentUser?.role ?? 'ADMIN',
      action: 'Work Order Updated',
      entityType: 'WorkOrder',
      entityId: taskId,
      details: `Work order ${taskId} status modified.`
    });
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
  };

  const handleDeleteWorkOrder = async (taskId: string) => {
    await apiClient.deleteMaintenanceTask(taskId);
    setTasks((prev) => prev.filter((t) => t.id !== taskId));
    await apiClient.appendAuditLog({
      userId: currentUser?.id ?? 'system',
      userName: currentUser?.name ?? 'System User',
      userRole: currentUser?.role ?? 'ADMIN',
      action: 'Work Order Deleted',
      entityType: 'WorkOrder',
      entityId: taskId,
      details: `Work order ${taskId} removed from queue.`
    });
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
  };

  const handleSaveTasks = async (updated: MaintenanceTask[]) => {
    setTasks(updated);
    saveMaintenance(updated);
    for (const t of updated) {
      await apiClient.updateMaintenanceTask(t.id, t);
    }

    await apiClient.appendAuditLog({
      userId: currentUser?.id ?? 'system',
      userName: currentUser?.name ?? 'System User',
      userRole: currentUser?.role ?? 'ADMIN',
      action: 'Work Orders Updated',
      entityType: 'WorkOrder',
      entityId: 'QUEUE',
      details: 'Maintenance task statuses synchronized.'
    });
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
  };

  const handleMarkNotificationRead = async (id: string) => {
    const updated = notifications.map((n) => (n.id === id ? { ...n, read: true } : n));
    setNotifications(updated);
    saveNotifications(updated);
    await apiClient.markNotificationRead(id);
  };

  const handleNavigate = (tab: string, meta?: any) => {
    const safeTab = canAccessTab(currentUser?.role, tab) ? tab : 'dashboard';
    setActiveTab(safeTab);
    if (meta?.assetId) setTargetAssetId(meta.assetId);
    if (meta?.inspectionId) setTargetInspectionId(meta.inspectionId);
  };

  useEffect(() => {
    if (currentUser && !canAccessTab(currentUser.role, activeTab)) {
      setActiveTab('dashboard');
    }
  }, [currentUser, activeTab]);

  const handleAssignInspection = async (payload: {
    assetId: string;
    inspectorId: string;
    dueDate: string;
    notes?: string;
    priority?: string;
  }) => {
    const created = await apiClient.assignInspectionTask(payload);
    setInspections((prev) => [created, ...prev]);
    const [freshNotifs, freshLogs] = await Promise.all([
      apiClient.getNotifications(),
      apiClient.getAuditLogs()
    ]);
    setNotifications(freshNotifs);
    setAuditLogs(freshLogs);
    return created;
  };

  const handleUploadRepairPhoto = async (taskId: string, file: File) => {
    const updatedTask = await apiClient.uploadRepairPhoto(taskId, file);
    setTasks((prev) => prev.map((t) => (t.id === taskId ? updatedTask : t)));
    const freshLogs = await apiClient.getAuditLogs();
    setAuditLogs(freshLogs);
    return updatedTask;
  };

  const handleLoginSuccess = async (user: UserProfile) => {
    setCurrentUser(user);
    setIsAuthenticated(true);
    await syncBackendData();
  };

  const handleLogout = () => {
    apiClient.logout();
    setCurrentUser(null);
    setIsAuthenticated(false);
    setAuthView('login');
  };

  if (!isAuthenticated || !currentUser) {
    if (authView === 'register') {
      return (
        <RegisterPage
          onRegisterSuccess={handleLoginSuccess}
          onNavigateToLogin={() => setAuthView('login')}
        />
      );
    }
    return (
      <LoginPage
        onLoginSuccess={handleLoginSuccess}
        onNavigateToRegister={() => setAuthView('register')}
      />
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col antialiased">
      {/* Top Bar Contract Navigation */}
      <Navbar
        currentUser={currentUser}
        notifications={notifications}
        activeTab={activeTab}
        onNavigate={(tab) => handleNavigate(tab)}
        onMarkNotificationRead={handleMarkNotificationRead}
        backendStatus={backendStatus}
        onLogout={handleLogout}
      />

      <div className="flex-1 flex overflow-hidden">
        {/* Collapsible Civil Engineering Sidebar */}
        <Sidebar
          activeTab={activeTab}
          onSelectTab={(tab) => handleNavigate(tab)}
          userRole={currentUser.role}
          isCollapsed={isSidebarCollapsed}
          onToggleCollapse={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
        />

        {/* Main Content Area */}
        <main className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8">
          <div className="max-w-7xl mx-auto">
            {activeTab === 'dashboard' && (
              <RoleDashboard
                currentUser={currentUser}
                assets={assets}
                inspections={inspections}
                tasks={tasks}
                notifications={notifications}
                onNavigate={handleNavigate}
                onAssignInspection={handleAssignInspection}
                onUpdateWorkOrder={handleUpdateWorkOrder}
                onRefreshData={syncBackendData}
              />
            )}

            {activeTab === 'assets' && (
              <AssetManagement
                assets={assets}
                onSaveAssets={handleSaveAssets}
                onCreateAsset={handleCreateAsset}
                onUpdateAsset={handleUpdateAsset}
                onDeleteAsset={handleDeleteAsset}
                currentUser={currentUser}
                onNavigateToInspection={(assetId) =>
                  handleNavigate(canAccessTab(currentUser.role, 'inspection') ? 'inspection' : 'maintenance', { assetId })
                }
              />
            )}

            {activeTab === 'inspection' && canAccessTab(currentUser.role, 'inspection') && (
              <InspectionWorkspace
                assets={assets}
                inspections={inspections}
                currentUser={currentUser}
                onSaveInspection={handleSaveInspection}
                onReviewInspection={handleReviewInspection}
                onCreateWorkOrder={handleCreateWorkOrder}
                initialAssetId={targetAssetId}
                initialInspectionId={targetInspectionId}
              />
            )}

            {activeTab === 'map' && canAccessTab(currentUser.role, 'map') && (
              <GeospatialMap
                assets={assets}
                onSelectAssetToInspect={(assetId) =>
                  handleNavigate(canAccessTab(currentUser.role, 'inspection') ? 'inspection' : 'assets', { assetId })
                }
              />
            )}

            {activeTab === 'progression' && canAccessTab(currentUser.role, 'progression') && (
              <DamageProgression
                assets={assets}
                inspections={inspections}
                onNavigateToWorkspace={(assetId) => handleNavigate('inspection', { assetId })}
              />
            )}

            {activeTab === 'analytics' && canAccessTab(currentUser.role, 'analytics') && (
              <DamageAnalytics
                assets={assets}
                inspections={inspections}
                tasks={tasks}
                onNavigateToInspection={(assetId) =>
                  handleNavigate(canAccessTab(currentUser.role, 'inspection') ? 'inspection' : 'reports', { assetId })
                }
              />
            )}

            {activeTab === 'maintenance' && canAccessTab(currentUser.role, 'maintenance') && (
              <MaintenancePrioritization
                tasks={tasks}
                assets={assets}
                currentUser={currentUser}
                onSaveTasks={handleSaveTasks}
                onCreateTask={handleCreateWorkOrder}
                onUpdateTask={handleUpdateWorkOrder}
                onDeleteTask={handleDeleteWorkOrder}
                onUploadRepairPhoto={handleUploadRepairPhoto}
              />
            )}

            {activeTab === 'models' && canAccessTab(currentUser.role, 'models') && <ModelRegistry currentUser={currentUser} />}

            {activeTab === 'reports' && canAccessTab(currentUser.role, 'reports') && (
              <InspectionReports
                inspections={inspections}
                assets={assets}
                currentUser={currentUser}
              />
            )}

            {activeTab === 'audit' && canAccessTab(currentUser.role, 'audit') && (
              <AuditSystemHealth logs={auditLogs} currentUser={currentUser} />
            )}
          </div>
        </main>
      </div>

      {/* Optional Isolated InfraBot Add-on Assistant */}
      <InfraBotWidget
        currentUser={currentUser}
        activeTab={activeTab}
        selectedAssetName={assets.find((a) => a.id === targetAssetId)?.name}
      />
    </div>
  );
}
