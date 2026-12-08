import React, { useMemo, useState } from "react";
import { Button, Card, CardBody, StatusBadge } from "../ui";
import { AlertOverviewStrip } from "./AlertOverviewStrip";
import { NotificationRegister } from "./NotificationRegister";
import { AlertIntelligencePanel } from "./AlertIntelligencePanel";

const BROADCAST_ALLOWED_ROLES = [
  "Infrastructure_Manager",
  "Administrator",
  "Civil_Engineer",
];

function classifyAlertSeverityBucket(severity) {
  const s = String(severity || "").toLowerCase();
  if (s === "critical") return "Critical";
  if (s === "severe" || s === "moderate" || s === "warning") return "Warning";
  if (s === "system") return "System";
  return "Info";
}

function getRoleAlertEmphasis(role) {
  const r = String(role || "").replace(/_/g, " ");
  if (r === "Infrastructure Inspector" || r === "Field Inspector") {
    return "Field Inspector View: Monitoring inspection capture completions, quality advisories, and field hazard dispatches.";
  }
  if (r === "Civil Engineer") {
    return "Lead Civil Engineer View: Prioritizing critical structural hazards, crack metrology thresholds, and pending engineering sign-offs.";
  }
  if (r === "Infrastructure Manager") {
    return "Infrastructure Manager View: Monitoring fleet-wide structural warnings, work-order dispatches, and maintenance escalations.";
  }
  if (r === "Administrator") {
    return "Administrator View: Full fleet hazard telemetry, operational advisory broadcast, and system notification oversight.";
  }
  return "Operations Safety Feed: Real-time structural hazard alerts and engineering review notifications.";
}

export function AlertCenterWorkstation({
  currentUser = null,
  notificationsData = { total_alerts: 0, unread_count: 0, critical_unread_count: 0, alerts: [] },
  assets = [],
  maintenanceData = null,
  recentInspections = [],
  lastSyncedAt = null,
  onRefreshNotifications,
  onAcknowledgeAlert,
  onAcknowledgeAllAlerts,
  onDispatchBroadcastAlert,
  onNavigateInspection,
  onNavigateMap,
  onNavigateMaintenance,
  onOpenAssetHistory,
}) {
  const [selectedAlertId, setSelectedAlertId] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [severityFilter, setSeverityFilter] = useState("all");
  const [readFilter, setReadFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [sortOrder, setSortOrder] = useState("newest");

  const [isRefreshing, setIsRefreshing] = useState(false);
  const [acknowledgingId, setAcknowledgingId] = useState(null);
  const [isAcknowledgingAll, setIsAcknowledgingAll] = useState(false);
  const [actionError, setActionError] = useState(null);

  // Operational Broadcast Form State (Role-gated to match backend require_roles)
  const [broadcastTitle, setBroadcastTitle] = useState("");
  const [broadcastMessage, setBroadcastMessage] = useState("");
  const [broadcastSeverity, setBroadcastSeverity] = useState("Severe");
  const [broadcastAssetId, setBroadcastAssetId] = useState("");
  const [isBroadcasting, setIsBroadcasting] = useState(false);
  const [broadcastFeedback, setBroadcastFeedback] = useState(null);

  const rawAlerts = Array.isArray(notificationsData?.alerts) ? notificationsData.alerts : [];

  const counts = useMemo(() => {
    let critical = 0;
    let warning = 0;
    let info = 0;
    let system = 0;

    for (const a of rawAlerts) {
      const bucket = classifyAlertSeverityBucket(a.severity);
      if (bucket === "Critical") critical += 1;
      else if (bucket === "Warning") warning += 1;
      else if (bucket === "System") system += 1;
      else info += 1;
    }

    return {
      total: notificationsData?.total_alerts ?? rawAlerts.length,
      critical,
      warning,
      info,
      system,
      unread: notificationsData?.unread_count ?? rawAlerts.filter((a) => !a.is_read).length,
      criticalUnread: notificationsData?.critical_unread_count ?? 0,
    };
  }, [rawAlerts, notificationsData]);

  const availableCategories = useMemo(
    () => Array.from(new Set(rawAlerts.map((a) => a.category).filter(Boolean))),
    [rawAlerts]
  );

  const filteredAlerts = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();

    const filtered = rawAlerts.filter((item) => {
      if (q) {
        const matchTitle = String(item.title || "").toLowerCase().includes(q);
        const matchMsg = String(item.message || "").toLowerCase().includes(q);
        const matchAsset =
          String(item.asset_name || "").toLowerCase().includes(q) ||
          String(item.asset_code || "").toLowerCase().includes(q);
        if (!matchTitle && !matchMsg && !matchAsset) return false;
      }

      if (severityFilter === "unread") {
        if (item.is_read) return false;
      } else if (severityFilter !== "all") {
        if (classifyAlertSeverityBucket(item.severity) !== severityFilter) return false;
      }

      if (readFilter === "unread" && item.is_read) return false;
      if (readFilter === "read" && !item.is_read) return false;

      if (categoryFilter !== "all" && item.category !== categoryFilter) return false;

      return true;
    });

    if (sortOrder === "oldest") {
      return [...filtered].reverse();
    }
    return filtered;
  }, [rawAlerts, searchQuery, severityFilter, readFilter, categoryFilter, sortOrder]);

  const selectedAlertObj = useMemo(
    () =>
      rawAlerts.find((a) => a.alert_id === selectedAlertId) ||
      filteredAlerts[0] ||
      null,
    [rawAlerts, selectedAlertId, filteredAlerts]
  );

  // Enrich selected alert with engineering context from existing frontend stores
  const linkedAsset = useMemo(
    () =>
      selectedAlertObj?.asset_id
        ? assets.find((a) => a.asset_id === selectedAlertObj.asset_id) || null
        : null,
    [selectedAlertObj, assets]
  );

  const linkedPriorityRecord = useMemo(
    () =>
      selectedAlertObj?.asset_id && Array.isArray(maintenanceData?.prioritized_assets)
        ? maintenanceData.prioritized_assets.find((p) => p.asset_id === selectedAlertObj.asset_id) || null
        : null,
    [selectedAlertObj, maintenanceData]
  );

  const linkedInspection = useMemo(
    () =>
      selectedAlertObj?.inspection_id
        ? recentInspections.find((i) => i.inspection_id === selectedAlertObj.inspection_id) || null
        : selectedAlertObj?.asset_id
        ? recentInspections.find((i) => i.asset_id === selectedAlertObj.asset_id) || null
        : null,
    [selectedAlertObj, recentInspections]
  );

  const handleRefresh = async () => {
    if (!onRefreshNotifications) return;
    setIsRefreshing(true);
    try {
      await onRefreshNotifications();
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleAcknowledgeSingle = async (alertId) => {
    if (!onAcknowledgeAlert) return;
    setAcknowledgingId(alertId);
    setActionError(null);
    try {
      await onAcknowledgeAlert(alertId);
    } catch (err) {
      setActionError(err?.message || "Failed to acknowledge alert.");
    } finally {
      setAcknowledgingId(null);
    }
  };

  const handleAcknowledgeAll = async () => {
    if (!onAcknowledgeAllAlerts) return;
    setIsAcknowledgingAll(true);
    setActionError(null);
    try {
      await onAcknowledgeAllAlerts();
    } catch (err) {
      setActionError(err?.message || "Failed to acknowledge all alerts.");
    } finally {
      setIsAcknowledgingAll(false);
    }
  };

  const handleBroadcastSubmit = async (e) => {
    e.preventDefault();
    if (!broadcastTitle.trim() || !broadcastMessage.trim() || !onDispatchBroadcastAlert) return;
    setIsBroadcasting(true);
    setBroadcastFeedback(null);
    try {
      await onDispatchBroadcastAlert({
        title: broadcastTitle.trim(),
        message: broadcastMessage.trim(),
        severity: broadcastSeverity,
        asset_id: broadcastAssetId || null,
      });
      setBroadcastTitle("");
      setBroadcastMessage("");
      setBroadcastFeedback({ type: "success", text: "Safety advisory dispatched to operations feed." });
    } catch (err) {
      setBroadcastFeedback({ type: "error", text: err?.message || "Failed to dispatch advisory." });
    } finally {
      setIsBroadcasting(false);
    }
  };

  const canBroadcast =
    Boolean(currentUser) &&
    BROADCAST_ALLOWED_ROLES.includes(String(currentUser.role || ""));

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-4)" }}>
      <style>{`
        .infrascan-alerts-bottom-grid {
          display: grid;
          grid-template-columns: 1.6fr 1fr;
          gap: var(--space-4);
        }
        @media (max-width: 1024px) {
          .infrascan-alerts-bottom-grid {
            grid-template-columns: 1fr;
          }
        }
        .infrascan-alerts-two-col {
          display: grid;
          grid-template-columns: minmax(0, 1.75fr) minmax(21.5rem, 1fr);
          gap: var(--space-4);
          align-items: start;
        }
        @media (max-width: 1140px) {
          .infrascan-alerts-bottom-grid {
          display: grid;
          grid-template-columns: 1.6fr 1fr;
          gap: var(--space-4);
        }
        @media (max-width: 1024px) {
          .infrascan-alerts-bottom-grid {
            grid-template-columns: 1fr;
          }
        }
        .infrascan-alerts-two-col {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      {/* 1. Alert Overview & Severity KPI Strip */}
      <AlertOverviewStrip
        hasData={Boolean(notificationsData)}
        counts={counts}
        lastSyncedAt={lastSyncedAt}
        isRefreshing={isRefreshing}
        canAcknowledgeAll={Boolean(currentUser) && counts.unread > 0}
        isAcknowledgingAll={isAcknowledgingAll}
        onRefresh={handleRefresh}
        onAcknowledgeAll={handleAcknowledgeAll}
        selectedSeverityFilter={severityFilter}
        onSelectSeverityFilter={setSeverityFilter}
      />

      {/* Role-Based Operational Context Strip */}
      <div
        style={{
          padding: "var(--space-2) var(--space-4)",
          backgroundColor: "var(--color-bg-surface)",
          border: "var(--border-default)",
          borderLeft: "4px solid var(--color-accent-primary)",
          borderRadius: "var(--radius-md)",
          fontSize: "var(--text-xs)",
          color: "var(--color-text-secondary)",
        }}
      >
        {getRoleAlertEmphasis(currentUser?.role)}
      </div>

      {/* 2 & 3. Two-Column Notification Register + Alert Intelligence Panel */}
      <div className="infrascan-alerts-two-col">
        <NotificationRegister
          alerts={filteredAlerts}
          totalAlerts={rawAlerts.length}
          selectedAlertId={selectedAlertObj?.alert_id || null}
          onSelectAlert={(id) => {
            setSelectedAlertId(id);
            setActionError(null);
          }}
          searchQuery={searchQuery}
          onChangeSearch={setSearchQuery}
          severityFilter={severityFilter}
          onChangeSeverityFilter={setSeverityFilter}
          readFilter={readFilter}
          onChangeReadFilter={setReadFilter}
          categoryFilter={categoryFilter}
          onChangeCategoryFilter={setCategoryFilter}
          availableCategories={availableCategories}
          sortOrder={sortOrder}
          onChangeSortOrder={setSortOrder}
          onClearFilters={() => {
            setSearchQuery("");
            setSeverityFilter("all");
            setReadFilter("all");
            setCategoryFilter("all");
          }}
          canAcknowledge={Boolean(currentUser)}
          acknowledgingId={acknowledgingId}
          onAcknowledgeAlert={handleAcknowledgeSingle}
        />

        <AlertIntelligencePanel
          alertItem={selectedAlertObj}
          linkedAsset={linkedAsset}
          linkedPriorityRecord={linkedPriorityRecord}
          linkedInspection={linkedInspection}
          currentUser={currentUser}
          isAcknowledging={acknowledgingId === selectedAlertObj?.alert_id}
          actionError={actionError}
          onAcknowledgeAlert={handleAcknowledgeSingle}
          onNavigateInspection={onNavigateInspection}
          onNavigateMap={onNavigateMap}
          onNavigateMaintenance={onNavigateMaintenance}
          onOpenAssetHistory={onOpenAssetHistory}
        />
      </div>

      {/* 4. Operations Advisory Broadcast & Notification Preferences Transparency */}
      <div
        className={canBroadcast ? "infrascan-alerts-bottom-grid" : undefined} style={{ display: "grid", gridTemplateColumns: canBroadcast ? undefined : "1fr", gap: "var(--space-4)" }}
      >
        {canBroadcast && (
          <Card
            compact
            title="Dispatch Field Safety Advisory"
            subtitle="Broadcast operational hazard notifications via POST /api/notifications/broadcast"
          >
            <CardBody compact>
              <form
                onSubmit={handleBroadcastSubmit}
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr 1.5fr 0.9fr 0.8fr auto",
                  gap: "var(--space-2)",
                  alignItems: "center",
                }}
              >
                <input
                  type="text"
                  value={broadcastTitle}
                  onChange={(e) => setBroadcastTitle(e.target.value)}
                  placeholder="Advisory headline..."
                  required
                  style={{
                    minHeight: "2rem",
                    padding: "0 8px",
                    fontSize: "var(--text-xs)",
                    color: "var(--color-text-primary)",
                    backgroundColor: "var(--color-bg-input)",
                    border: "var(--border-default)",
                    borderRadius: "var(--radius-sm)",
                  }}
                />
                <input
                  type="text"
                  value={broadcastMessage}
                  onChange={(e) => setBroadcastMessage(e.target.value)}
                  placeholder="Operational directive or safety notice..."
                  required
                  style={{
                    minHeight: "2rem",
                    padding: "0 8px",
                    fontSize: "var(--text-xs)",
                    color: "var(--color-text-primary)",
                    backgroundColor: "var(--color-bg-input)",
                    border: "var(--border-default)",
                    borderRadius: "var(--radius-sm)",
                  }}
                />
                <select
                  value={broadcastAssetId}
                  onChange={(e) => setBroadcastAssetId(e.target.value)}
                  aria-label="Target asset for advisory"
                  style={{
                    minHeight: "2rem",
                    padding: "0 6px",
                    fontSize: "var(--text-xs)",
                    color: "var(--color-text-primary)",
                    backgroundColor: "var(--color-bg-input)",
                    border: "var(--border-default)",
                    borderRadius: "var(--radius-sm)",
                  }}
                >
                  <option value="">Fleet-Wide</option>
                  {assets.map((a) => (
                    <option key={a.asset_id} value={a.asset_id}>
                      {a.asset_code}
                    </option>
                  ))}
                </select>
                <select
                  value={broadcastSeverity}
                  onChange={(e) => setBroadcastSeverity(e.target.value)}
                  aria-label="Advisory severity"
                  style={{
                    minHeight: "2rem",
                    padding: "0 6px",
                    fontSize: "var(--text-xs)",
                    color: "var(--color-text-primary)",
                    backgroundColor: "var(--color-bg-input)",
                    border: "var(--border-default)",
                    borderRadius: "var(--radius-sm)",
                  }}
                >
                  <option value="Critical">Critical</option>
                  <option value="Severe">Severe</option>
                  <option value="Moderate">Moderate</option>
                  <option value="Info">Info</option>
                </select>
                <Button type="submit" variant="primary" size="sm" loading={isBroadcasting} disabled={isBroadcasting}>
                  Dispatch
                </Button>
              </form>

              {broadcastFeedback && (
                <div
                  role="status"
                  style={{
                    marginTop: "var(--space-2)",
                    padding: "4px 8px",
                    borderRadius: "var(--radius-sm)",
                    fontSize: "0.6875rem",
                    backgroundColor:
                      broadcastFeedback.type === "error"
                        ? "var(--color-status-critical-bg)"
                        : "var(--color-status-success-bg)",
                    color:
                      broadcastFeedback.type === "error"
                        ? "var(--color-status-critical-fg)"
                        : "var(--color-status-success-fg)",
                  }}
                >
                  {broadcastFeedback.text}
                </div>
              )}
            </CardBody>
          </Card>
        )}

        <Card
          compact
          title="Notification Delivery Preferences"
          actions={<StatusBadge status="neutral" showDot={false}>Unavailable</StatusBadge>}
        >
          <CardBody compact>
            <p style={{ margin: 0, fontSize: "var(--text-xs)", lineHeight: "var(--leading-normal)", color: "var(--color-text-secondary)" }}>
              Per-user notification subscription preferences are not currently persisted by the backend notification API. All structural hazard alerts, engineering review events, and system advisories remain active in the live feed.
            </p>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}

export default AlertCenterWorkstation;

