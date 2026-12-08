import React, { useState } from 'react';
import {
  ConditionRating,
  InfrastructureAsset,
  InfrastructureType,
  MaterialType,
  UserProfile
} from '../../types';
import {
  Building2,
  Plus,
  Search,
  Filter,
  ArrowUpDown,
  MapPin,
  Calendar,
  Layers,
  Edit2,
  Trash2,
  X,
  Check,
  Eye,
  ShieldAlert
} from 'lucide-react';

interface Props {
  assets: InfrastructureAsset[];
  onSaveAssets?: (updated: InfrastructureAsset[]) => void;
  onCreateAsset?: (newAsset: any) => Promise<void>;
  onUpdateAsset?: (id: string, updates: any) => Promise<void>;
  onDeleteAsset?: (id: string, name?: string) => Promise<any>;
  currentUser: UserProfile;
  onNavigateToInspection: (assetId: string) => void;
}

export const AssetManagement: React.FC<Props> = ({
  assets,
  onSaveAssets,
  onCreateAsset,
  onUpdateAsset,
  onDeleteAsset,
  currentUser,
  onNavigateToInspection
}) => {
  const canCreate = currentUser.role === 'INSPECTOR' || currentUser.role === 'CIVIL_ENGINEER' || currentUser.role === 'MANAGER' || currentUser.role === 'ADMIN';
  const canEdit = currentUser.role === 'CIVIL_ENGINEER' || currentUser.role === 'MANAGER' || currentUser.role === 'ADMIN';
  const canDelete = currentUser.role === 'MANAGER' || currentUser.role === 'ADMIN';

  const [searchQuery, setSearchQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState<string>('ALL');
  const [conditionFilter, setConditionFilter] = useState<string>('ALL');
  const [selectedAsset, setSelectedAsset] = useState<InfrastructureAsset | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingAsset, setEditingAsset] = useState<InfrastructureAsset | null>(null);

  // Form state
  const [formData, setFormData] = useState({
    code: '',
    name: '',
    type: 'Bridges' as InfrastructureType,
    locationName: '',
    latitude: 37.8,
    longitude: -122.4,
    constructionYear: 2000,
    material: 'Reinforced Concrete' as MaterialType,
    department: 'State Dept of Transportation',
    inspectionFrequencyMonths: 6,
    currentCondition: 'Good' as ConditionRating,
    healthIndex: 85,
    criticalityTier: 'Tier 2 - Major' as any,
    description: '',
    imageUrl: ''
  });

  const infrastructureTypes: InfrastructureType[] = [
    'Bridges',
    'Buildings',
    'Roads',
    'Tunnels',
    'Dams',
    'Concrete structures',
    'Retaining walls',
    'Industrial structures'
  ];

  const materialTypes: MaterialType[] = [
    'Reinforced Concrete',
    'Pre-stressed Concrete',
    'Steel-Concrete Composite',
    'Masonry',
    'Asphalt Composite'
  ];

  const filteredAssets = assets.filter((asset) => {
    const matchesSearch =
      asset.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      asset.code.toLowerCase().includes(searchQuery.toLowerCase()) ||
      asset.locationName.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesType = typeFilter === 'ALL' || asset.type === typeFilter;
    const matchesCondition = conditionFilter === 'ALL' || asset.currentCondition === conditionFilter;
    return matchesSearch && matchesType && matchesCondition;
  });

  const handleOpenCreateModal = () => {
    setEditingAsset(null);
    setFormData({
      code: `AST-${Math.floor(100 + Math.random() * 900)}`,
      name: '',
      type: 'Bridges',
      locationName: '',
      latitude: 37.7749,
      longitude: -122.4194,
      constructionYear: 1995,
      material: 'Reinforced Concrete',
      department: 'Infrastructure Maintenance Bureau',
      inspectionFrequencyMonths: 6,
      currentCondition: 'Good',
      healthIndex: 85,
      criticalityTier: 'Tier 2 - Major',
      description: '',
      imageUrl: assets[0]?.imageUrl || ''
    });
    setIsModalOpen(true);
  };

  const handleOpenEditModal = (asset: InfrastructureAsset) => {
    setEditingAsset(asset);
    setFormData({
      code: asset.code,
      name: asset.name,
      type: asset.type,
      locationName: asset.locationName,
      latitude: asset.latitude,
      longitude: asset.longitude,
      constructionYear: asset.constructionYear,
      material: asset.material,
      department: asset.department,
      inspectionFrequencyMonths: asset.inspectionFrequencyMonths,
      currentCondition: asset.currentCondition,
      healthIndex: asset.healthIndex,
      criticalityTier: asset.criticalityTier,
      description: asset.description,
      imageUrl: asset.imageUrl
    });
    setIsModalOpen(true);
  };

  const handleSaveForm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isNaN(formData.latitude) || formData.latitude < -90 || formData.latitude > 90) {
      alert('Invalid Latitude: must be a valid number between -90.0 and 90.0 degrees.');
      return;
    }
    if (isNaN(formData.longitude) || formData.longitude < -180 || formData.longitude > 180) {
      alert('Invalid Longitude: must be a valid number between -180.0 and 180.0 degrees.');
      return;
    }
    try {
      if (editingAsset) {
        if (onUpdateAsset) {
          await onUpdateAsset(editingAsset.id, formData);
        } else if (onSaveAssets) {
          const updated = assets.map((a) =>
            a.id === editingAsset.id
              ? {
                  ...a,
                  ...formData,
                  updatedAt: new Date().toISOString()
                }
              : a
          );
          onSaveAssets(updated);
        }
      } else {
        if (onCreateAsset) {
          await onCreateAsset(formData);
        } else if (onSaveAssets) {
          const newAsset: InfrastructureAsset = {
            id: `ast-${Date.now()}`,
            ...formData,
            lastInspectedDate: new Date().toISOString().split('T')[0],
            nextInspectionDue: new Date(Date.now() + formData.inspectionFrequencyMonths * 30 * 86400000)
              .toISOString()
              .split('T')[0],
            createdAt: new Date().toISOString(),
            updatedAt: new Date().toISOString()
          };
          onSaveAssets([newAsset, ...assets]);
        }
      }
      setIsModalOpen(false);
    } catch (err: any) {
      alert(`Asset save failed: ${err?.message || 'Operation unauthorized or rejected by server'}`);
    }
  };

  const handleDeleteAsset = async (id: string, name: string) => {
    if (window.confirm(`Are you sure you want to decommission and remove asset "${name}"?`)) {
      try {
        if (onDeleteAsset) {
          await onDeleteAsset(id);
        } else if (onSaveAssets) {
          onSaveAssets(assets.filter((a) => a.id !== id));
        }
        if (selectedAsset?.id === id) setSelectedAsset(null);
      } catch (err: any) {
        alert(`Asset deletion failed: ${err?.message || 'Operation unauthorized or rejected by server'}`);
      }
    }
  };

  const getConditionColor = (cond: ConditionRating) => {
    switch (cond) {
      case 'Good':
        return 'text-emerald-400 bg-emerald-950/70 border-emerald-800/60';
      case 'Fair':
        return 'text-sky-400 bg-sky-950/70 border-sky-800/60';
      case 'Poor':
        return 'text-amber-400 bg-amber-950/70 border-amber-800/60';
      case 'Critical':
        return 'text-rose-400 bg-rose-950/70 border-rose-800/60';
      case 'Under Maintenance':
        return 'text-purple-400 bg-purple-950/70 border-purple-800/60';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header and Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">
            Civil Infrastructure Asset Registry
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Structural registration, materials, inspection frequencies, and condition indices
          </p>
        </div>

        {canCreate && (
          <div className="flex items-center gap-3">
            <button
              onClick={handleOpenCreateModal}
              className="px-4 py-2 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-2 shadow-sm whitespace-nowrap"
            >
              <Plus className="w-4 h-4" />
              Register Asset
            </button>
          </div>
        )}
      </div>

      {/* Filter and Search Bar */}
      <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search by code, infrastructure name, or district location..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-4 py-2 text-xs bg-slate-800/70 border border-slate-700 rounded-lg text-slate-100 placeholder-slate-500 focus:outline-none focus:border-sky-500"
          />
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <div className="flex items-center gap-1.5 text-xs text-slate-400">
            <Filter className="w-3.5 h-3.5 text-slate-500" />
            <span>Type:</span>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-slate-200 text-xs py-1.5 px-2.5 rounded-lg focus:outline-none"
            >
              <option value="ALL">All Structure Types</option>
              {infrastructureTypes.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-1.5 text-xs text-slate-400">
            <span>Condition:</span>
            <select
              value={conditionFilter}
              onChange={(e) => setConditionFilter(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-slate-200 text-xs py-1.5 px-2.5 rounded-lg focus:outline-none"
            >
              <option value="ALL">All Conditions</option>
              <option value="Good">Good</option>
              <option value="Fair">Fair</option>
              <option value="Poor">Poor</option>
              <option value="Critical">Critical</option>
              <option value="Under Maintenance">Under Maintenance</option>
            </select>
          </div>
        </div>
      </div>

      {/* Asset Cards Grid */}
      {filteredAssets.length === 0 ? (
        <div className="p-12 text-center bg-slate-900 border border-slate-800 rounded-xl">
          <p className="text-slate-400 text-sm">No assets registered yet.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {filteredAssets.map((asset) => (
          <div
            key={asset.id}
            className="group rounded-xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition-all flex flex-col overflow-hidden"
          >
            <div className="relative h-44 w-full bg-slate-950 overflow-hidden">
              <img
                src={asset.imageUrl}
                alt={asset.name}
                className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                referrerPolicy="no-referrer"
              />
              <div className="absolute top-2.5 left-2.5">
                <span className="text-[11px] font-mono font-bold bg-slate-950/80 backdrop-blur-md text-white px-2 py-0.5 rounded border border-slate-700">
                  {asset.code}
                </span>
              </div>
              <div className="absolute top-2.5 right-2.5">
                <span
                  className={`text-[10px] font-bold px-2 py-0.5 rounded border backdrop-blur-md ${getConditionColor(
                    asset.currentCondition
                  )}`}
                >
                  {asset.currentCondition}
                </span>
              </div>
              <div className="absolute bottom-2 right-2">
                <span className="text-[11px] font-mono font-bold bg-slate-950/90 text-sky-400 px-2 py-0.5 rounded border border-slate-700 tabular-nums">
                  Health: {asset.healthIndex}/100
                </span>
              </div>
            </div>

            <div className="p-4 flex-1 flex flex-col justify-between space-y-3">
              <div>
                <div className="text-xs text-sky-400 font-medium">{asset.type}</div>
                <h3 className="text-sm font-bold text-white line-clamp-1 mt-0.5">
                  {asset.name}
                </h3>
                <p className="text-xs text-slate-400 mt-1 flex items-center gap-1 line-clamp-1">
                  <MapPin className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                  <span>{asset.locationName}</span>
                </p>
              </div>

              <div className="space-y-1.5 pt-2 border-t border-slate-800/80 text-[11px] text-slate-400 font-mono">
                <div className="flex justify-between">
                  <span className="text-slate-500">Material:</span>
                  <span className="text-slate-300 truncate max-w-[140px]">{asset.material}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Built:</span>
                  <span className="text-slate-300">{asset.constructionYear}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Next Inspection:</span>
                  <span className="text-sky-400">{asset.nextInspectionDue}</span>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 flex items-center justify-between gap-2">
                <button
                  onClick={() => onNavigateToInspection(asset.id)}
                  className="flex-1 py-1.5 px-3 text-xs font-semibold bg-sky-600/20 hover:bg-sky-600/30 text-sky-400 border border-sky-500/30 rounded-lg transition-colors text-center"
                >
                  Run Inspection
                </button>
                {canEdit && (
                  <button
                    onClick={() => handleOpenEditModal(asset)}
                    className="p-1.5 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition-colors"
                    title="Edit Asset"
                  >
                    <Edit2 className="w-3.5 h-3.5" />
                  </button>
                )}
                {canDelete && (
                  <button
                    onClick={() => handleDeleteAsset(asset.id, asset.name)}
                    className="p-1.5 text-slate-400 hover:text-rose-400 rounded-lg hover:bg-slate-800 transition-colors"
                    title="Decommission Asset"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
      )}

      {/* Modal for Registering / Editing Asset */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-xl max-w-2xl w-full p-6 shadow-2xl text-slate-100 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <h2 className="text-base font-bold text-white">
                {editingAsset ? 'Edit Infrastructure Asset' : 'Register New Infrastructure Asset'}
              </h2>
              <button
                onClick={() => setIsModalOpen(false)}
                className="text-slate-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveForm} className="mt-4 space-y-4 text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-slate-400 mb-1">Asset Code</label>
                  <input
                    type="text"
                    required
                    value={formData.code}
                    onChange={(e) => setFormData({ ...formData, code: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Structure Name</label>
                  <input
                    type="text"
                    required
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-slate-400 mb-1">Infrastructure Type</label>
                  <select
                    value={formData.type}
                    onChange={(e) => setFormData({ ...formData, type: e.target.value as any })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  >
                    {infrastructureTypes.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Material Composition</label>
                  <select
                    value={formData.material}
                    onChange={(e) => setFormData({ ...formData, material: e.target.value as any })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  >
                    {materialTypes.map((m) => (
                      <option key={m} value={m}>
                        {m}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="sm:col-span-2">
                  <label className="block text-slate-400 mb-1">Location / District</label>
                  <input
                    type="text"
                    required
                    value={formData.locationName}
                    onChange={(e) => setFormData({ ...formData, locationName: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Construction Year</label>
                  <input
                    type="number"
                    required
                    min={1800}
                    max={2030}
                    value={formData.constructionYear}
                    onChange={(e) =>
                      setFormData({ ...formData, constructionYear: parseInt(e.target.value) || 2000 })
                    }
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-slate-400 mb-1">GPS Latitude</label>
                  <input
                    type="number"
                    step="0.0001"
                    required
                    value={formData.latitude}
                    onChange={(e) =>
                      setFormData({ ...formData, latitude: parseFloat(e.target.value) || 0 })
                    }
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">GPS Longitude</label>
                  <input
                    type="number"
                    step="0.0001"
                    required
                    value={formData.longitude}
                    onChange={(e) =>
                      setFormData({ ...formData, longitude: parseFloat(e.target.value) || 0 })
                    }
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div>
                  <label className="block text-slate-400 mb-1">Responsible Dept</label>
                  <input
                    type="text"
                    required
                    value={formData.department}
                    onChange={(e) => setFormData({ ...formData, department: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Inspection Cycle (Months)</label>
                  <input
                    type="number"
                    min={1}
                    max={36}
                    required
                    value={formData.inspectionFrequencyMonths}
                    onChange={(e) =>
                      setFormData({
                        ...formData,
                        inspectionFrequencyMonths: parseInt(e.target.value) || 6
                      })
                    }
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-mono"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Condition Rating</label>
                  <select
                    value={formData.currentCondition}
                    onChange={(e) =>
                      setFormData({ ...formData, currentCondition: e.target.value as any })
                    }
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  >
                    <option value="Good">Good</option>
                    <option value="Fair">Fair</option>
                    <option value="Poor">Poor</option>
                    <option value="Critical">Critical</option>
                    <option value="Under Maintenance">Under Maintenance</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Structural Overview & Notes</label>
                <textarea
                  rows={2}
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  placeholder="Structural component details, primary load paths, critical inspection checkpoints..."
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
                  className="px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white font-semibold rounded-lg transition-colors flex items-center gap-2"
                >
                  <Check className="w-4 h-4" />
                  Save Asset
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
