import React, { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { MapLegend } from "./MapLegend";

const TILE_PROVIDERS = {
  dark: {
    url: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
    attribution: "&copy; OpenStreetMap contributors &copy; CARTO",
  },
  street: {
    url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: "&copy; OpenStreetMap contributors",
  },
  satellite: {
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri",
  },
};

const DEFAULT_CENTER = [22.5937, 78.9629];
const DEFAULT_ZOOM = 5;

function getMarkerColorForLayer(asset, activeLayer) {
  if (!asset.isAssessed && activeLayer !== "distribution") {
    return "#64748b";
  }
  if (activeLayer === "distribution") {
    const cat = String(asset.asset_type || "").toLowerCase();
    if (cat === "bridge") return "#38bdf8";
    if (cat === "tunnel") return "#a78bfa";
    if (cat === "road") return "#14b8a6";
    return "#2dd4bf";
  }
  if (activeLayer === "coverage") {
    return asset.isAssessed ? "#14b8a6" : "#475569";
  }
  if (activeLayer === "defects") {
    const count = asset.defectsCount ?? 0;
    if (asset.conditionTier === "Critical" || count >= 5) return "#ef4444";
    if (count > 0) return "#f59e0b";
    return "#10b981";
  }
  if (activeLayer === "priority") {
    const label = String(asset.priorityLabel || "").toLowerCase();
    if (label.includes("critical") || label.includes("immediate")) return "#ef4444";
    if (label.includes("high")) return "#f97316";
    if (label.includes("moderate")) return "#f59e0b";
    return "#10b981";
  }
  // Default: "health" or "density"
  if (asset.conditionTier === "Critical") return "#ef4444";
  if (asset.conditionTier === "Poor") return "#f97316";
  if (asset.conditionTier === "Fair") return "#f59e0b";
  if (asset.conditionTier === "Good") return "#10b981";
  return "#64748b";
}

function buildSpatialClusters(assets, zoom) {
  // Cluster nearby assets at zoom < 12; expand individually at zoom >= 12
  if (zoom >= 12 || assets.length <= 1) {
    return assets.map((a) => ({
      id: a.asset_id,
      lat: Number(a.latitude),
      lng: Number(a.longitude),
      assets: [a],
    }));
  }

  const thresholdDeg = 18 / Math.pow(2, zoom);
  const clusters = [];

  for (const asset of assets) {
    const lat = Number(asset.latitude);
    const lng = Number(asset.longitude);
    let placed = false;

    for (const cluster of clusters) {
      if (
        Math.abs(cluster.lat - lat) <= thresholdDeg &&
        Math.abs(cluster.lng - lng) <= thresholdDeg
      ) {
        const count = cluster.assets.length;
        cluster.lat = (cluster.lat * count + lat) / (count + 1);
        cluster.lng = (cluster.lng * count + lng) / (count + 1);
        cluster.assets.push(asset);
        placed = true;
        break;
      }
    }

    if (!placed) {
      clusters.push({
        id: `cluster-${asset.asset_id}`,
        lat,
        lng,
        assets: [asset],
      });
    }
  }

  return clusters;
}

export function GisMapCanvas({
  assets = [],
  selectedAssetId = null,
  onSelectAsset,
  activeLayer = "health",
  basemap = "dark",
  showLegend = true,
  legendStats = {},
  onCursorMove,
  mapActionSignal = null,
}) {
  const containerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const tileLayerRef = useRef(null);
  const markersLayerRef = useRef(null);
  const [currentZoom, setCurrentZoom] = useState(DEFAULT_ZOOM);

  const plottableAssets = useMemo(
    () => assets.filter((a) => a.hasValidCoords),
    [assets]
  );

  // Initialize Leaflet Map once
  useEffect(() => {
    if (!containerRef.current || mapInstanceRef.current) return;

    const map = L.map(containerRef.current, {
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      zoomControl: false,
      attributionControl: true,
    });

    const provider = TILE_PROVIDERS[basemap] || TILE_PROVIDERS.dark;
    const tileLayer = L.tileLayer(provider.url, {
      attribution: provider.attribution,
      maxZoom: 19,
    }).addTo(map);

    const markersGroup = L.layerGroup().addTo(map);

    map.on("zoomend", () => {
      setCurrentZoom(map.getZoom());
    });

    map.on("mousemove", (e) => {
      if (onCursorMove) {
        onCursorMove({ lat: e.latlng.lat, lng: e.latlng.lng });
      }
    });

    map.on("mouseout", () => {
      if (onCursorMove) onCursorMove(null);
    });

    mapInstanceRef.current = map;
    tileLayerRef.current = tileLayer;
    markersLayerRef.current = markersGroup;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
      tileLayerRef.current = null;
      markersLayerRef.current = null;
    };
  }, []);

  // Switch basemap tile URL when basemap prop changes
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (tileLayerRef.current) {
      tileLayerRef.current.remove();
    }
    const provider = TILE_PROVIDERS[basemap] || TILE_PROVIDERS.dark;
    tileLayerRef.current = L.tileLayer(provider.url, {
      attribution: provider.attribution,
      maxZoom: 19,
    }).addTo(map);
  }, [basemap]);

  // Execute toolbar zoom / fit / reset commands
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !mapActionSignal) return;

    if (mapActionSignal.type === "zoomIn") {
      map.zoomIn();
    } else if (mapActionSignal.type === "zoomOut") {
      map.zoomOut();
    } else if (mapActionSignal.type === "reset") {
      map.setView(DEFAULT_CENTER, DEFAULT_ZOOM);
    } else if (mapActionSignal.type === "fit") {
      if (plottableAssets.length === 1) {
        map.setView(
          [Number(plottableAssets[0].latitude), Number(plottableAssets[0].longitude)],
          13
        );
      } else if (plottableAssets.length > 1) {
        const bounds = L.latLngBounds(
          plottableAssets.map((a) => [Number(a.latitude), Number(a.longitude)])
        );
        map.fitBounds(bounds, { padding: [44, 44], maxZoom: 14 });
      } else {
        map.setView(DEFAULT_CENTER, DEFAULT_ZOOM);
      }
    }
  }, [mapActionSignal, plottableAssets]);

  // Pan/zoom map smoothly when an asset is selected from AssetExplorer
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !selectedAssetId) return;

    const target = plottableAssets.find((a) => a.asset_id === selectedAssetId);
    if (target) {
      const targetZoom = Math.max(map.getZoom(), 13);
      map.setView([Number(target.latitude), Number(target.longitude)], targetZoom, {
        animate: true,
      });
    }
  }, [selectedAssetId, plottableAssets]);

  // Render Markers & Clusters synchronized with activeLayer, filters & zoom
  useEffect(() => {
    const map = mapInstanceRef.current;
    const group = markersLayerRef.current;
    if (!map || !group) return;

    group.clearLayers();
    const clusters = buildSpatialClusters(plottableAssets, currentZoom);

    for (const cluster of clusters) {
      if (cluster.assets.length > 1) {
        const hasSelectedInside = cluster.assets.some((a) => a.asset_id === selectedAssetId);
        const hasCriticalInside = cluster.assets.some((a) => a.conditionTier === "Critical");
        const ringColor = hasCriticalInside ? "#ef4444" : "#14b8a6";
        const size = activeLayer === "density" ? Math.min(54, 32 + cluster.assets.length * 4) : 34;

        const icon = L.divIcon({
          className: "infrascan-gis-cluster-icon",
          iconSize: [size, size],
          iconAnchor: [size / 2, size / 2],
          html: `<div style="
            width:${size}px;
            height:${size}px;
            border-radius:9999px;
            background:rgba(15,23,42,0.92);
            border:2.5px solid ${hasSelectedInside ? "#38bdf8" : ringColor};
            color:#ffffff;
            display:flex;
            align-items:center;
            justify-content:center;
            font-weight:700;
            font-size:12px;
            box-shadow:0 2px 8px rgba(0,0,0,0.45);
          ">${cluster.assets.length}</div>`,
        });

        const marker = L.marker([cluster.lat, cluster.lng], { icon });
        marker.bindTooltip(
          `${cluster.assets.length} infrastructure assets clustered — click to expand`,
          { direction: "top" }
        );
        marker.on("click", () => {
          const bounds = L.latLngBounds(
            cluster.assets.map((a) => [Number(a.latitude), Number(a.longitude)])
          );
          map.fitBounds(bounds, { padding: [50, 50], maxZoom: 14 });
        });
        marker.addTo(group);
      } else {
        const asset = cluster.assets[0];
        const isSelected = asset.asset_id === selectedAssetId;
        const fill = getMarkerColorForLayer(asset, activeLayer);
        const radius = activeLayer === "density" ? 20 : isSelected ? 16 : 13;
        const borderStyle =
          !asset.isAssessed && activeLayer === "coverage"
            ? "2px dashed #e2e8f0"
            : isSelected
            ? "3px solid #38bdf8"
            : "2px solid #ffffff";

        const icon = L.divIcon({
          className: "infrascan-gis-asset-icon",
          iconSize: [radius * 2, radius * 2],
          iconAnchor: [radius, radius],
          html: `<div style="
            width:${radius * 2}px;
            height:${radius * 2}px;
            border-radius:9999px;
            background:${fill};
            opacity:${activeLayer === "density" ? "0.78" : "0.96"};
            border:${borderStyle};
            box-shadow:${isSelected ? "0 0 0 4px rgba(56,189,248,0.35)" : "0 2px 6px rgba(0,0,0,0.5)"};
            display:flex;
            align-items:center;
            justify-content:center;
            color:#ffffff;
            font-size:9px;
            font-weight:800;
          ">${String(asset.asset_type || "A").slice(0, 1).toUpperCase()}</div>`,
        });

        const marker = L.marker([cluster.lat, cluster.lng], { icon });
        const scoreLabel =
          asset.isAssessed && typeof asset.conditionScore === "number"
            ? `${asset.conditionTier} (${asset.conditionScore}/100)`
            : "Not assessed";

        marker.bindTooltip(
          `<strong>${asset.name}</strong> (${asset.asset_code})<br/>${asset.asset_type} • ${scoreLabel}`,
          { direction: "top" }
        );

        marker.on("click", () => {
          if (onSelectAsset) onSelectAsset(asset.asset_id);
        });

        marker.addTo(group);
      }
    }
  }, [plottableAssets, currentZoom, selectedAssetId, activeLayer, onSelectAsset]);

  // Layer-specific data sufficiency notice
  const layerNotice =
    activeLayer === "defects" && plottableAssets.every((a) => (a.defectsCount ?? 0) === 0)
      ? "Defect Distribution: No recorded defects with spatial coordinates in active dataset."
      : activeLayer === "density" && plottableAssets.length < 3
      ? "Geographic Density: Limited spatial sample count; displaying available asset positions."
      : null;

  return (
    <div
      style={{
        position: "relative",
        width: "100%",
        height: "46rem",
        backgroundColor: "#090e1a",
        border: "1px solid #334155",
        borderRadius: "var(--radius-lg)",
        overflow: "hidden",
        minWidth: 0,
      }}
    >
      <div ref={containerRef} style={{ width: "100%", height: "100%", zIndex: 1 }} />

      {/* Layer Sufficiency or Empty-Coordinates Overlay Notice */}
      {(plottableAssets.length === 0 || layerNotice) && (
        <div
          style={{
            position: "absolute",
            top: "var(--space-3)",
            left: "var(--space-3)",
            zIndex: 500,
            backgroundColor: "rgba(15, 23, 42, 0.92)",
            color: "#fcd34d",
            border: "1px solid #475569",
            borderRadius: "var(--radius-md)",
            padding: "6px var(--space-3)",
            fontSize: "0.6875rem",
            maxWidth: "24rem",
          }}
        >
          {plottableAssets.length === 0
            ? "No assets with valid WGS84 coordinates match the active filter criteria."
            : layerNotice}
        </div>
      )}

      {/* Floating Legend Overlay */}
      {showLegend && (
        <div
          style={{
            position: "absolute",
            bottom: "var(--space-4)",
            left: "var(--space-3)",
            zIndex: 500,
          }}
        >
          <MapLegend activeLayer={activeLayer} stats={legendStats} />
        </div>
      )}
    </div>
  );
}

export default GisMapCanvas;
