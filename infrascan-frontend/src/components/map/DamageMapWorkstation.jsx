import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { MapToolbar } from "./MapToolbar";
import { AssetExplorer } from "./AssetExplorer";
import { GisMapCanvas } from "./GisMapCanvas";
import { AssetIntelligencePanel } from "./AssetIntelligencePanel";

function deriveConditionTier(isAssessed, score, rating) {
  if (!isAssessed) return "Not assessed";
  const r = String(rating || "").toLowerCase();
  if (r.includes("critical") || r.includes("very poor") || (typeof score === "number" && score < 40)) {
    return "Critical";
  }
  if (r === "poor" || (typeof score === "number" && score < 55)) {
    return "Poor";
  }
  if (r === "fair" || (typeof score === "number" && score < 70)) {
    return "Fair";
  }
  return "Good";
}

export function DamageMapWorkstation({
  apiBase = "http://127.0.0.1:8000",
  currentUser = null,
  assets = [],
  maintenanceData = null,
  recentInspections = [],
  onSelectInspectionAsset,
  onSelectMaintenanceAsset,
  onOpenAssetHistory,
}) {
  const wrapperRef = useRef(null);

  const [gisPayload, setGisPayload] = useState(null);
  const [isLoadingGis, setIsLoadingGis] = useState(false);
  const [gisError, setGisError] = useState(null);

  const [selectedAssetId, setSelectedAssetId] = useState(null);
  const [activeLayer, setActiveLayer] = useState("health");
  const [basemap, setBasemap] = useState("dark");
  const [showLegend, setShowLegend] = useState(true);
  const [cursorCoords, setCursorCoords] = useState(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [mapActionSignal, setMapActionSignal] = useState(null);

  // Explorer Filters
  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [conditionFilter, setConditionFilter] = useState("all");
  const [inspectionStatusFilter, setInspectionStatusFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");

  const fetchGisSpatialLayer = useCallback(async () => {
    setIsLoadingGis(true);
    setGisError(null);
    try {
      const res = await fetch(`${apiBase}/api/gis/infrastructure-map`);
      if (!res.ok) {
        throw new Error(`GIS spatial endpoint returned HTTP ${res.status}`);
      }
      const data = await res.json();
      setGisPayload(data);
    } catch (err) {
      setGisError(err?.message || "Unable to fetch PostGIS spatial map data.");
    } finally {
      setIsLoadingGis(false);
    }
  }, [apiBase]);

  useEffect(() => {
    fetchGisSpatialLayer();
  }, [fetchGisSpatialLayer]);

  useEffect(() => {
    const handleFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
    };
    document.addEventListener("fullscreenchange", handleFsChange);
    return () => document.removeEventListener("fullscreenchange", handleFsChange);
  }, []);

  const toggleFullscreen = async () => {
    try {
      if (!document.fullscreenElement && wrapperRef.current) {
        await wrapperRef.current.requestFullscreen();
      } else if (document.fullscreenElement) {
        await document.exitFullscreen();
      }
    } catch {
      setIsFullscreen((prev) => !prev);
    }
  };

  // Merge PostGIS map records, base assets list, maintenance priorities & latest inspection metadata
  const enrichedAssets = useMemo(() => {
    const priorityMap = {};
    const prioritizedList = Array.isArray(maintenanceData?.prioritized_assets)
      ? maintenanceData.prioritized_assets
      : [];
    prioritizedList.forEach((p, idx) => {
      priorityMap[p.asset_id] = { ...p, rank: idx + 1 };
    });

    const gisMap = {};
    const gisRecords = Array.isArray(gisPayload?.assets)
      ? gisPayload.assets
      : Array.isArray(gisPayload?.features)
      ? gisPayload.features.map((f) => ({
          ...(f.properties || {}),
          longitude: f.geometry?.coordinates?.[0],
          latitude: f.geometry?.coordinates?.[1],
        }))
      : Array.isArray(gisPayload)
      ? gisPayload
      : [];

    for (const rec of gisRecords) {
      if (rec.asset_id) gisMap[rec.asset_id] = rec;
    }

    const inspectionStatsByAsset = {};
    for (const insp of recentInspections) {
      if (!insp.asset_id) continue;
      if (!inspectionStatsByAsset[insp.asset_id]) {
        inspectionStatsByAsset[insp.asset_id] = {
          count: 0,
          latest: insp,
        };
      }
      inspectionStatsByAsset[insp.asset_id].count += 1;
    }

    const baseList = assets.length > 0 ? assets : gisRecords;

    return baseList.map((base) => {
      const gis = gisMap[base.asset_id] || {};
      const prio = priorityMap[base.asset_id] || null;
      const inspInfo = inspectionStatsByAsset[base.asset_id] || null;

      const lat = base.latitude ?? gis.latitude;
      const lng = base.longitude ?? gis.longitude;
      const latNum = Number(lat);
      const lngNum = Number(lng);
      const hasValidCoords =
        lat !== null &&
        lat !== undefined &&
        lng !== null &&
        lng !== undefined &&
        !Number.isNaN(latNum) &&
        !Number.isNaN(lngNum) &&
        Math.abs(latNum) <= 90 &&
        Math.abs(lngNum) <= 180 &&
        !(latNum === 0 && lngNum === 0);

      const rawScore =
        prio?.condition_score ??
        gis.condition_score ??
        inspInfo?.latest?.condition_score ??
        null;
      const rawRating =
        prio?.rating ??
        gis.structural_rating ??
        gis.rating ??
        inspInfo?.latest?.structural_rating ??
        null;

      const inspectionCount =
        inspInfo?.count ??
        gis.inspections_count ??
        (typeof rawScore === "number" ? 1 : 0);

      const isAssessed =
        inspectionCount > 0 ||
        (typeof rawScore === "number" && !Number.isNaN(rawScore));

      const conditionTier = deriveConditionTier(isAssessed, rawScore, rawRating);

      return {
        ...base,
        latitude: lat,
        longitude: lng,
        hasValidCoords,
        isAssessed,
        conditionScore: typeof rawScore === "number" ? rawScore : null,
        rating: rawRating,
        conditionTier,
        defectsCount: prio?.defects_count ?? gis.defects_count ?? inspInfo?.latest?.total_defects ?? 0,
        priorityRank: prio?.rank || null,
        priorityLabel: prio?.priority_label || null,
        recommendedAction: prio?.recommended_action || null,
        estimatedRepairCost:
          typeof prio?.estimated_repair_cost === "number" ? prio.estimated_repair_cost : null,
        inspectionCount,
        latestInspectionStatus: inspInfo?.latest?.status || gis.latest_status || null,
        latestInspectionDate: inspInfo?.latest?.scheduled_date || gis.last_inspected || null,
      };
    });
  }, [assets, gisPayload, maintenanceData, recentInspections]);

  const availableCategories = useMemo(
    () => Array.from(new Set(enrichedAssets.map((a) => a.asset_type).filter(Boolean))),
    [enrichedAssets]
  );

  const availablePriorities = useMemo(
    () => Array.from(new Set(enrichedAssets.map((a) => a.priorityLabel).filter(Boolean))),
    [enrichedAssets]
  );

  const filteredAssets = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return enrichedAssets.filter((asset) => {
      if (q) {
        const matchesName = String(asset.name || "").toLowerCase().includes(q);
        const matchesCode = String(asset.asset_code || "").toLowerCase().includes(q);
        const matchesId = String(asset.asset_id || "").toLowerCase().includes(q);
        if (!matchesName && !matchesCode && !matchesId) return false;
      }
      if (categoryFilter !== "all" && asset.asset_type !== categoryFilter) {
        return false;
      }
      if (conditionFilter !== "all" && asset.conditionTier !== conditionFilter) {
        return false;
      }
      if (inspectionStatusFilter === "assessed" && !asset.isAssessed) {
        return false;
      }
      if (inspectionStatusFilter === "unassessed" && asset.isAssessed) {
        return false;
      }
      if (priorityFilter !== "all" && asset.priorityLabel !== priorityFilter) {
        return false;
      }
      return true;
    });
  }, [
    enrichedAssets,
    searchQuery,
    categoryFilter,
    conditionFilter,
    inspectionStatusFilter,
    priorityFilter,
  ]);

  const selectedAssetObj = useMemo(
    () => enrichedAssets.find((a) => a.asset_id === selectedAssetId) || null,
    [enrichedAssets, selectedAssetId]
  );

  const legendStats = useMemo(() => {
    const validCoordsCount = enrichedAssets.filter((a) => a.hasValidCoords).length;
    const assessedCount = enrichedAssets.filter((a) => a.isAssessed).length;
    return {
      totalAssets: enrichedAssets.length,
      validCoordsCount,
      missingCoordsCount: enrichedAssets.length - validCoordsCount,
      visibleCount: filteredAssets.filter((a) => a.hasValidCoords).length,
      assessedCount,
      unassessedCount: enrichedAssets.length - assessedCount,
    };
  }, [enrichedAssets, filteredAssets]);

  const clearAllFilters = () => {
    setSearchQuery("");
    setCategoryFilter("all");
    setConditionFilter("all");
    setInspectionStatusFilter("all");
    setPriorityFilter("all");
  };

  return (
    <div
      ref={wrapperRef}
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-3)",
        backgroundColor: isFullscreen ? "var(--color-bg-app)" : "transparent",
        padding: isFullscreen ? "var(--space-3)" : 0,
      }}
    >
      <style>{`
        .infrascan-gis-three-pane {
          display: grid;
          grid-template-columns: 18.5rem minmax(0, 1fr) 20.5rem;
          gap: var(--space-3);
          align-items: stretch;
        }
        @media (max-width: 1240px) {
          .infrascan-gis-three-pane {
            grid-template-columns: 17rem minmax(0, 1fr);
          }
          .infrascan-gis-three-pane > aside:last-child {
            grid-column: 1 / -1;
            max-height: none !important;
          }
        }
        @media (max-width: 820px) {
          .infrascan-gis-three-pane {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      {/* Top GIS Toolbar */}
      <MapToolbar
        activeLayer={activeLayer}
        onSelectLayer={setActiveLayer}
        basemap={basemap}
        onSelectBasemap={setBasemap}
        onZoomIn={() => setMapActionSignal({ type: "zoomIn", ts: Date.now() })}
        onZoomOut={() => setMapActionSignal({ type: "zoomOut", ts: Date.now() })}
        onResetExtent={() => setMapActionSignal({ type: "reset", ts: Date.now() })}
        onFitAllAssets={() => setMapActionSignal({ type: "fit", ts: Date.now() })}
        isFullscreen={isFullscreen}
        onToggleFullscreen={toggleFullscreen}
        onRefreshData={fetchGisSpatialLayer}
        isLoading={isLoadingGis}
        cursorCoords={cursorCoords}
        showLegend={showLegend}
        onToggleLegend={() => setShowLegend((prev) => !prev)}
        visibleCount={legendStats.visibleCount}
        totalValidCoords={legendStats.validCoordsCount}
      />

      {/* Non-blocking API Status Banner if PostGIS Map Endpoint is Offline */}
      {gisError && (
        <div
          role="alert"
          style={{
            padding: "var(--space-2) var(--space-3)",
            backgroundColor: "var(--color-status-warning-bg)",
            border: "1px solid var(--color-status-warning-border)",
            borderRadius: "var(--radius-md)",
            fontSize: "var(--text-xs)",
            color: "var(--color-status-warning-fg)",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "var(--space-2)",
          }}
        >
          <span>
            Spatial telemetry notice: {gisError} Displaying available registry coordinates.
          </span>
        </div>
      )}

      {/* Three-Pane GIS Workstation: Left Explorer + Center Map + Right Intelligence Panel */}
      <div className="infrascan-gis-three-pane">
        <AssetExplorer
          assets={filteredAssets}
          totalCount={enrichedAssets.length}
          selectedAssetId={selectedAssetId}
          onSelectAsset={setSelectedAssetId}
          searchQuery={searchQuery}
          onChangeSearch={setSearchQuery}
          categoryFilter={categoryFilter}
          onChangeCategory={setCategoryFilter}
          availableCategories={availableCategories}
          conditionFilter={conditionFilter}
          onChangeCondition={setConditionFilter}
          inspectionStatusFilter={inspectionStatusFilter}
          onChangeInspectionStatus={setInspectionStatusFilter}
          priorityFilter={priorityFilter}
          onChangePriority={setPriorityFilter}
          availablePriorities={availablePriorities}
          onClearFilters={clearAllFilters}
        />

        <GisMapCanvas
          assets={filteredAssets}
          selectedAssetId={selectedAssetId}
          onSelectAsset={setSelectedAssetId}
          activeLayer={activeLayer}
          basemap={basemap}
          showLegend={showLegend}
          legendStats={legendStats}
          onCursorMove={setCursorCoords}
          mapActionSignal={mapActionSignal}
        />

        <AssetIntelligencePanel
          asset={selectedAssetObj}
          currentUser={currentUser}
          onViewInspectionDetails={onSelectInspectionAsset}
          onOpenEngineeringAssessment={onSelectInspectionAsset}
          onViewMaintenanceRecommendations={onSelectMaintenanceAsset}
          onViewAssetHistory={onOpenAssetHistory}
        />
      </div>
    </div>
  );
}

export default DamageMapWorkstation;
