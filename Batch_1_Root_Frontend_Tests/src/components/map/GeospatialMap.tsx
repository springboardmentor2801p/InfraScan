import React, { useEffect, useRef, useState } from 'react';
import { ConditionRating, InfrastructureAsset, InfrastructureType } from '../../types';
import L from 'leaflet';
import {
  MapPin,
  Filter,
  Layers,
  Building,
  Navigation,
  ChevronRight,
  ShieldAlert
} from 'lucide-react';

interface Props {
  assets: InfrastructureAsset[];
  onSelectAssetToInspect: (assetId: string) => void;
}

export const GeospatialMap: React.FC<Props> = ({
  assets,
  onSelectAssetToInspect
}) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const markersLayerRef = useRef<L.LayerGroup | null>(null);

  const [typeFilter, setTypeFilter] = useState<string>('ALL');
  const [conditionFilter, setConditionFilter] = useState<string>('ALL');
  const [selectedAsset, setSelectedAsset] = useState<InfrastructureAsset | null>(assets[0] || null);

  const filteredAssets = assets.filter((asset) => {
    const hasValidCoords =
      typeof asset.latitude === 'number' &&
      typeof asset.longitude === 'number' &&
      !isNaN(asset.latitude) &&
      !isNaN(asset.longitude) &&
      asset.latitude >= -90 &&
      asset.latitude <= 90 &&
      asset.longitude >= -180 &&
      asset.longitude <= 180;
    const matchesType = typeFilter === 'ALL' || asset.type === typeFilter;
    const matchesCondition =
      conditionFilter === 'ALL' || asset.currentCondition === conditionFilter;
    return hasValidCoords && matchesType && matchesCondition;
  });

  // Initialize Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      // Default center around US average or first asset
      const initialLat = assets[0]?.latitude || 38.5;
      const initialLng = assets[0]?.longitude || -98.0;

      const map = L.map(mapContainerRef.current, {
        center: [initialLat, initialLng],
        zoom: 4,
        zoomControl: true
      });

      // OpenStreetMap tiles (no API key required)
      L.tileLayer(
        'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        {
          attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
          maxZoom: 19
        }
      ).addTo(map);

      const markersGroup = L.layerGroup().addTo(map);
      markersLayerRef.current = markersGroup;
      mapInstanceRef.current = map;
    }

    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, []);

  // Update markers when filteredAssets or selection changes
  useEffect(() => {
    const map = mapInstanceRef.current;
    const markersGroup = markersLayerRef.current;
    if (!map || !markersGroup) return;

    markersGroup.clearLayers();

    filteredAssets.forEach((asset) => {
      const isSelected = selectedAsset?.id === asset.id;
      const isCritical = asset.currentCondition === 'Critical';
      const isPoor = asset.currentCondition === 'Poor';

      const color = isCritical
        ? '#ef4444' // red
        : isPoor
        ? '#f59e0b' // amber
        : asset.currentCondition === 'Fair'
        ? '#0284c7' // sky
        : '#10b981'; // emerald

      // Create custom SVG DivIcon
      const markerHtml = `
        <div style="
          width: ${isSelected ? '32px' : '26px'};
          height: ${isSelected ? '32px' : '26px'};
          background-color: ${color};
          border: 2px solid #ffffff;
          border-radius: 50%;
          box-shadow: 0 4px 12px rgba(0,0,0,0.5);
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-weight: bold;
          font-size: 11px;
          cursor: pointer;
          transform: translate(-50%, -50%);
          transition: transform 0.2s;
        ">
          ${asset.currentCondition === 'Critical' ? '!' : ''}
        </div>
      `;

      const customIcon = L.divIcon({
        className: 'custom-infra-marker',
        html: markerHtml,
        iconSize: [26, 26],
        iconAnchor: [13, 13]
      });

      const marker = L.marker([asset.latitude, asset.longitude], {
        icon: customIcon
      });

      marker.on('click', () => {
        setSelectedAsset(asset);
        map.flyTo([asset.latitude, asset.longitude], 12, { duration: 1.2 });
      });

      markersGroup.addLayer(marker);
    });

    if (filteredAssets.length > 0 && selectedAsset) {
      // Focus on active selected asset if inside filtered set
      const found = filteredAssets.find((a) => a.id === selectedAsset.id);
      if (found) {
        map.setView([found.latitude, found.longitude], map.getZoom() < 8 ? 8 : map.getZoom());
      }
    }
  }, [filteredAssets, selectedAsset]);

  const handleAssetCardClick = (asset: InfrastructureAsset) => {
    setSelectedAsset(asset);
    if (mapInstanceRef.current) {
      mapInstanceRef.current.flyTo([asset.latitude, asset.longitude], 12, { duration: 1 });
    }
  };

  return (
    <div className="space-y-6">
      {/* Title & Filters */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">
            Geospatial Infrastructure Damage Map
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Spatial distribution of civil assets, critical defect clusters, and GPS-tagged inspection locations
          </p>
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg">
            <Filter className="w-3.5 h-3.5 text-slate-500" />
            <span>Type:</span>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="bg-transparent text-white font-medium focus:outline-none"
            >
              <option value="ALL" className="bg-slate-900">All Types</option>
              <option value="Bridges" className="bg-slate-900">Bridges</option>
              <option value="Tunnels" className="bg-slate-900">Tunnels</option>
              <option value="Roads" className="bg-slate-900">Roads</option>
              <option value="Dams" className="bg-slate-900">Dams</option>
              <option value="Retaining walls" className="bg-slate-900">Retaining walls</option>
              <option value="Buildings" className="bg-slate-900">Buildings</option>
              <option value="Industrial structures" className="bg-slate-900">Industrial</option>
            </select>
          </div>

          <div className="flex items-center gap-1.5 text-xs text-slate-400 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg">
            <span>Condition:</span>
            <select
              value={conditionFilter}
              onChange={(e) => setConditionFilter(e.target.value)}
              className="bg-transparent text-white font-medium focus:outline-none"
            >
              <option value="ALL" className="bg-slate-900">All Severity</option>
              <option value="Critical" className="bg-slate-900">Critical (!)</option>
              <option value="Poor" className="bg-slate-900">Poor</option>
              <option value="Fair" className="bg-slate-900">Fair</option>
              <option value="Good" className="bg-slate-900">Good</option>
            </select>
          </div>
        </div>
      </div>

      {/* Map + Side Panel Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Map Container (8 Cols) */}
        <div className="lg:col-span-8 rounded-xl bg-slate-900 border border-slate-800 overflow-hidden relative h-[560px] flex flex-col shadow-sm">
          {/* Map Status Bar */}
          <div className="p-3 bg-slate-900/90 backdrop-blur-md border-b border-slate-800 z-10 flex items-center justify-between text-xs">
            <div className="flex items-center gap-3 text-slate-300">
              <span className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block" /> Critical / Urgent
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" /> Poor / Scheduled
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 inline-block" /> Good Condition
              </span>
            </div>
            <div className="text-[11px] font-mono text-slate-400 tabular-nums">
              {filteredAssets.length} GPS Coordinates Rendered
            </div>
          </div>

          {filteredAssets.length === 0 ? (
            <div className="w-full flex-1 flex flex-col items-center justify-center p-8 text-center bg-slate-950/90 z-10 backdrop-blur-xs">
              <MapPin className="w-10 h-10 text-slate-600 mb-3" />
              <h3 className="text-sm font-semibold text-white">
                {assets.length === 0 ? 'No assets registered yet.' : 'No Mappable Assets Found'}
              </h3>
              <p className="text-xs text-slate-400 mt-1 max-w-sm">
                {assets.length === 0
                  ? 'Register civil infrastructure assets with GPS coordinates to view geospatial map markers.'
                  : 'No infrastructure assets with valid GPS coordinates (-90° to 90° Lat, -180° to 180° Lng) match the selected criteria.'}
              </p>
            </div>
          ) : (
            <div ref={mapContainerRef} className="w-full flex-1 z-0" />
          )}
        </div>

        {/* Selected Asset Details Panel (4 Cols) */}
        <div className="lg:col-span-4 space-y-4">
          {selectedAsset ? (
            <div className="rounded-xl bg-slate-900 border border-slate-800 p-5 space-y-4">
              <div className="relative h-44 rounded-lg overflow-hidden border border-slate-800 bg-slate-950">
                <img
                  src={selectedAsset.imageUrl}
                  alt={selectedAsset.name}
                  className="w-full h-full object-cover"
                  referrerPolicy="no-referrer"
                />
                <div className="absolute top-2.5 left-2.5">
                  <span className="text-xs font-mono font-bold bg-slate-950/80 text-white px-2 py-0.5 rounded border border-slate-700">
                    {selectedAsset.code}
                  </span>
                </div>
                <div className="absolute top-2.5 right-2.5">
                  <span
                    className={`text-xs font-bold px-2 py-0.5 rounded border ${
                      selectedAsset.currentCondition === 'Critical'
                        ? 'bg-rose-950/90 text-rose-300 border-rose-800'
                        : selectedAsset.currentCondition === 'Poor'
                        ? 'bg-amber-950/90 text-amber-300 border-amber-800'
                        : 'bg-emerald-950/90 text-emerald-300 border-emerald-800'
                    }`}
                  >
                    {selectedAsset.currentCondition}
                  </span>
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold text-sky-400">{selectedAsset.type}</div>
                <h3 className="text-base font-bold text-white mt-0.5 leading-snug">
                  {selectedAsset.name}
                </h3>
                <div className="flex items-center gap-1.5 text-xs text-slate-400 mt-1">
                  <MapPin className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                  <span>{selectedAsset.locationName}</span>
                </div>
              </div>

              <div className="p-3 rounded-lg bg-slate-800/40 border border-slate-700/60 text-xs space-y-1.5 font-mono">
                <div className="flex justify-between">
                  <span className="text-slate-400">GPS Coordinates:</span>
                  <span className="text-white">
                    {selectedAsset.latitude.toFixed(4)}°, {selectedAsset.longitude.toFixed(4)}°
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Structural Material:</span>
                  <span className="text-white truncate max-w-[150px]">{selectedAsset.material}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Health Index:</span>
                  <span className="text-sky-400 font-bold">{selectedAsset.healthIndex} / 100</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Inspection Due:</span>
                  <span className="text-amber-400">{selectedAsset.nextInspectionDue}</span>
                </div>
              </div>

              <p className="text-xs text-slate-400 leading-relaxed">
                {selectedAsset.description}
              </p>

              <div className="pt-2">
                <button
                  onClick={() => onSelectAssetToInspect(selectedAsset.id)}
                  className="w-full py-2.5 px-4 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center justify-center gap-2"
                >
                  <span>Launch Inspection In Workspace</span>
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          ) : (
            <div className="rounded-xl bg-slate-900 border border-slate-800 p-8 text-center text-xs text-slate-500">
              Select an infrastructure marker on the map to view asset details and inspection history.
            </div>
          )}

          {/* Quick List of Filtered Assets */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 space-y-2.5">
            <div className="text-xs font-bold text-white uppercase tracking-wider pb-2 border-b border-slate-800">
              Spatial Asset Queue ({filteredAssets.length})
            </div>
            <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
              {filteredAssets.map((asset) => (
                <div
                  key={asset.id}
                  onClick={() => handleAssetCardClick(asset)}
                  className={`p-2.5 rounded-lg border text-xs cursor-pointer transition-colors flex items-center justify-between gap-3 ${
                    selectedAsset?.id === asset.id
                      ? 'bg-sky-950/40 border-sky-500 text-white'
                      : 'bg-slate-800/30 border-slate-700/60 text-slate-300 hover:bg-slate-800/70'
                  }`}
                >
                  <div className="truncate">
                    <div className="font-semibold text-white truncate">{asset.name}</div>
                    <div className="text-[10px] text-slate-400">{asset.code} · {asset.type}</div>
                  </div>
                  <span className="text-[10px] font-mono font-bold text-slate-400 shrink-0">
                    {asset.healthIndex}%
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
