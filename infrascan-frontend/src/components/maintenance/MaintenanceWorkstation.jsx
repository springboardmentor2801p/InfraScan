import React, { useEffect, useMemo, useState } from "react";
import { Button } from "../ui";
import { MaintenanceOverviewStrip } from "./MaintenanceOverviewStrip";
import { PriorityDistributionBar } from "./PriorityDistributionBar";
import { MaintenanceRegisterTable } from "./MaintenanceRegisterTable";
import { AssetMaintenancePanel } from "./AssetMaintenancePanel";
import { MaintenanceAnalyticsSection } from "./MaintenanceAnalyticsSection";

function normalizePriorityBucket(priorityLabel) {
  const s = String(priorityLabel || "").toLowerCase();
  if (s.includes("critical") || s.includes("immediate")) return "Critical";
  if (s.includes("high")) return "High";
  if (s.includes("medium") || s.includes("moderate")) return "Medium";
  if (s.includes("low") || s.includes("routine")) return "Low";
  return "Unclassified";
}

function deriveMaintenanceStatus(latestInspection) {
  if (!latestInspection || !latestInspection.status) return "AI Recommendation";
  const s = String(latestInspection.status).toLowerCase();
  if (s.includes("completed")) return "Completed Intervention";
  if (s.includes("scheduled")) return "Scheduled Intervention";
  if (s.includes("approved")) return "Approved Intervention";
  return "Pending Review";
}

function classifyConditionBucket(rating, score) {
  const r = String(rating || "").toLowerCase();
  if (r.includes("critical") || r.includes("very poor") || (typeof score === "number" && score < 40)) {
    return "Critical";
  }
  if (r === "poor" || (typeof score === "number" && score < 55)) return "Poor";
  if (r === "fair" || (typeof score === "number" && score < 70)) return "Fair";
  return "Good";
}

export function MaintenanceWorkstation({
  currentUser = null,
  assets = [],
  maintenanceData = null,
  recentInspections = [],
  isLoadingAnalytics = false,
  initialFilterAssetId = "",
  onClearInitialFilterAsset,
  onRefreshAnalytics,
  onPersistInspectionStatus,
  onExportFleetPdf,
  onExportInspectionPdf,
  onNavigateInspection,
  onNavigateMap,
  onOpenAssetHistory,
}) {
  const [selectedAssetId, setSelectedAssetId] = useState(initialFilterAssetId || null);
  const [searchQuery, setSearchQuery] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [conditionFilter, setConditionFilter] = useState("all");
  const [sortBy, setSortBy] = useState("priority");
  const [sortDir, setSortDir] = useState("asc");

  useEffect(() => {
    if (initialFilterAssetId) {
      setSelectedAssetId(initialFilterAssetId);
    }
  }, [initialFilterAssetId]);

  const prioritizedList = Array.isArray(maintenanceData?.prioritized_assets)
    ? maintenanceData.prioritized_assets
    : [];

  // Map latest inspection session per asset
  const latestInspectionByAsset = useMemo(() => {
    const map = {};
    for (const insp of recentInspections) {
      if (insp.asset_id && !map[insp.asset_id]) {
        map[insp.asset_id] = insp;
      }
    }
    return map;
  }, [recentInspections]);

  // Merge maintenance priority records with inspection session metadata
  const enrichedRecords = useMemo(() => {
    return prioritizedList.map((item, idx) => {
      const latestInsp = latestInspectionByAsset[item.asset_id] || null;
      const priorityBucket = normalizePriorityBucket(item.priority_label);
      const maintenanceStatus = deriveMaintenanceStatus(latestInsp);
      const conditionBucket = classifyConditionBucket(item.rating, item.condition_score);

      return {
        ...item,
        rank: idx + 1,
        priorityBucket,
        maintenanceStatus,
        conditionBucket,
        latest_inspection_id: latestInsp?.inspection_id || null,
        scheduled_date: latestInsp?.scheduled_date || null,
        max_crack_width_mm:
          typeof item.max_crack_width_mm === "number"
            ? item.max_crack_width_mm
            : typeof latestInsp?.max_width_mm === "number"
            ? latestInsp.max_width_mm
            : null,
      };
    });
  }, [prioritizedList, latestInspectionByAsset]);

  // Priority Distribution Counts (each asset assigned to exactly one bucket)
  const priorityCounts = useMemo(() => {
    const counts = { Critical: 0, High: 0, Medium: 0, Low: 0, Unclassified: 0 };
    for (const r of enrichedRecords) {
      counts[r.priorityBucket] = (counts[r.priorityBucket] || 0) + 1;
    }
    return counts;
  }, [enrichedRecords]);

  // Non-overlapping Overview Metrics
  const overviewMetrics = useMemo(() => {
    const requiringMaintenanceCount = enrichedRecords.filter(
      (r) => (r.defects_count || 0) > 0 || (typeof r.condition_score === "number" && r.condition_score < 85)
    ).length;

    const scheduledCount = enrichedRecords.filter(
      (r) => r.maintenanceStatus === "Scheduled Intervention"
    ).length;

    const pendingApprovalCount = enrichedRecords.filter(
      (r) => r.maintenanceStatus === "Pending Review" || r.maintenanceStatus === "AI Recommendation"
    ).length;

    return {
      requiringMaintenanceCount,
      criticalCount: priorityCounts.Critical,
      highCount: priorityCounts.High,
      scheduledCount,
      pendingApprovalCount,
      totalBudget:
        typeof maintenanceData?.fleet_summary?.total_estimated_budget === "number"
          ? maintenanceData.fleet_summary.total_estimated_budget
          : null,
    };
  }, [enrichedRecords, priorityCounts, maintenanceData]);

  const availableCategories = useMemo(
    () => Array.from(new Set(enrichedRecords.map((r) => r.asset_type).filter(Boolean))),
    [enrichedRecords]
  );

  // Filter & Sort Register Records
  const filteredSortedRecords = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();

    const filtered = enrichedRecords.filter((r) => {
      if (initialFilterAssetId && r.asset_id !== initialFilterAssetId) return false;
      if (q) {
        const matchName = String(r.asset_name || "").toLowerCase().includes(q);
        const matchCode = String(r.asset_code || "").toLowerCase().includes(q);
        const matchId = String(r.asset_id || "").toLowerCase().includes(q);
        if (!matchName && !matchCode && !matchId) return false;
      }
      if (priorityFilter !== "all" && r.priorityBucket !== priorityFilter) return false;
      if (categoryFilter !== "all" && r.asset_type !== categoryFilter) return false;
      if (statusFilter !== "all" && r.maintenanceStatus !== statusFilter) return false;
      if (conditionFilter !== "all" && r.conditionBucket !== conditionFilter) return false;
      return true;
    });

    const mult = sortDir === "asc" ? 1 : -1;
    return [...filtered].sort((a, b) => {
      if (sortBy === "condition") {
        const sa = typeof a.condition_score === "number" ? a.condition_score : 999;
        const sb = typeof b.condition_score === "number" ? b.condition_score : 999;
        return (sa - sb) * mult;
      }
      if (sortBy === "cost") {
        const ca = typeof a.estimated_repair_cost === "number" ? a.estimated_repair_cost : -1;
        const cb = typeof b.estimated_repair_cost === "number" ? b.estimated_repair_cost : -1;
        return (ca - cb) * mult;
      }
      if (sortBy === "date") {
        return String(a.scheduled_date || "9999").localeCompare(String(b.scheduled_date || "9999")) * mult;
      }
      return (a.rank - b.rank) * mult;
    });
  }, [
    enrichedRecords,
    initialFilterAssetId,
    searchQuery,
    priorityFilter,
    categoryFilter,
    statusFilter,
    conditionFilter,
    sortBy,
    sortDir,
  ]);

  const selectedRecord = useMemo(
    () =>
      enrichedRecords.find((r) => r.asset_id === selectedAssetId) ||
      filteredSortedRecords[0] ||
      null,
    [enrichedRecords, selectedAssetId, filteredSortedRecords]
  );

  const clearAllFilters = () => {
    setSearchQuery("");
    setPriorityFilter("all");
    setCategoryFilter("all");
    setStatusFilter("all");
    setConditionFilter("all");
    if (onClearInitialFilterAsset) onClearInitialFilterAsset();
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-4)" }}>
      <style>{`
        .infrascan-maint-two-col {
          display: grid;
          grid-template-columns: minmax(0, 1.85fr) minmax(21.5rem, 1fr);
          gap: var(--space-4);
          align-items: start;
        }
        @media (max-width: 1180px) {
          .infrascan-maint-two-col {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      {/* Asset Filter Banner when navigated from Damage Map */}
      {initialFilterAssetId && (
        <div
          style={{
            padding: "var(--space-2) var(--space-4)",
            backgroundColor: "var(--color-accent-subtle)",
            border: "1px solid var(--color-accent-interactive)",
            borderRadius: "var(--radius-md)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "var(--space-2)",
            fontSize: "var(--text-xs)",
          }}
        >
          <span>
            Scoped to selected asset:{" "}
            <strong>
              {assets.find((a) => a.asset_id === initialFilterAssetId)?.name || initialFilterAssetId}
            </strong>
          </span>
          <Button variant="secondary" size="sm" onClick={onClearInitialFilterAsset}>
            Show Full Fleet Matrix
          </Button>
        </div>
      )}

      {/* 1. Maintenance Overview Indicators */}
      <MaintenanceOverviewStrip
        hasData={Boolean(maintenanceData?.fleet_summary)}
        metrics={overviewMetrics}
        isLoading={isLoadingAnalytics}
        onRefresh={onRefreshAnalytics}
        onExportFleetPdf={onExportFleetPdf}
      />

      {/* 2. Priority Distribution & Filter Bar */}
      <PriorityDistributionBar
        counts={priorityCounts}
        totalAssets={enrichedRecords.length}
        selectedPriority={priorityFilter}
        onSelectPriority={setPriorityFilter}
      />

      {/* 3 & 4. Two-Column Engineering Register + Asset Maintenance Intelligence Panel */}
      <div className="infrascan-maint-two-col">
        <MaintenanceRegisterTable
          records={filteredSortedRecords}
          totalRecords={enrichedRecords.length}
          isLoading={isLoadingAnalytics}
          selectedAssetId={selectedRecord?.asset_id || null}
          onSelectAsset={setSelectedAssetId}
          searchQuery={searchQuery}
          onChangeSearch={setSearchQuery}
          priorityFilter={priorityFilter}
          onChangePriorityFilter={setPriorityFilter}
          categoryFilter={categoryFilter}
          onChangeCategoryFilter={setCategoryFilter}
          availableCategories={availableCategories}
          statusFilter={statusFilter}
          onChangeStatusFilter={setStatusFilter}
          conditionFilter={conditionFilter}
          onChangeConditionFilter={setConditionFilter}
          sortBy={sortBy}
          onChangeSortBy={setSortBy}
          sortDir={sortDir}
          onToggleSortDir={() => setSortDir((d) => (d === "asc" ? "desc" : "asc"))}
          onClearFilters={clearAllFilters}
        />

        <AssetMaintenancePanel
          record={selectedRecord}
          currentUser={currentUser}
          onPersistInspectionStatus={onPersistInspectionStatus}
          onNavigateInspection={onNavigateInspection}
          onNavigateMap={onNavigateMap}
          onOpenAssetHistory={onOpenAssetHistory}
          onExportInspectionPdf={onExportInspectionPdf}
        />
      </div>

      {/* 5. Maintenance Engineering Analytics */}
      <MaintenanceAnalyticsSection
        records={enrichedRecords}
        defectDistribution={maintenanceData?.fleet_summary?.defect_type_distribution || null}
      />
    </div>
  );
}

export default MaintenanceWorkstation;
