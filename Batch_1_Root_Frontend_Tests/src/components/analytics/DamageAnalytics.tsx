import React, { useState, useMemo } from 'react';
import {
  InfrastructureAsset,
  InspectionRecord,
  MaintenanceTask,
  InfrastructureType,
  DamageSeverityLevel
} from '../../types';
import {
  BarChart3,
  PieChart,
  Filter,
  Layers,
  Activity,
  AlertTriangle,
  ShieldCheck,
  TrendingUp,
  Cpu,
  Ruler,
  Calendar,
  Building2,
  ChevronRight,
  ArrowUpRight,
  ExternalLink
} from 'lucide-react';

interface Props {
  assets: InfrastructureAsset[];
  inspections: InspectionRecord[];
  tasks: MaintenanceTask[];
  onNavigateToInspection?: (assetId: string) => void;
}

export const DamageAnalytics: React.FC<Props> = ({
  assets,
  inspections,
  tasks,
  onNavigateToInspection
}) => {
  // Multi-dimensional filters
  const [selectedType, setSelectedType] = useState<string>('ALL');
  const [selectedSeverity, setSelectedSeverity] = useState<string>('ALL');
  const [selectedAssetId, setSelectedAssetId] = useState<string>('ALL');
  const [timeRange, setTimeRange] = useState<'ALL' | '30D' | '90D' | '1Y'>('ALL');

  // Filtered Inspections
  const filteredInspections = useMemo(() => {
    return inspections.filter((insp) => {
      const asset = assets.find((a) => a.id === insp.assetId);
      const matchesType = selectedType === 'ALL' || asset?.type === selectedType;
      const matchesSeverity = selectedSeverity === 'ALL' || insp.overallSeverity === selectedSeverity;
      const matchesAsset = selectedAssetId === 'ALL' || insp.assetId === selectedAssetId;

      let matchesTime = true;
      if (timeRange !== 'ALL' && insp.inspectionDate) {
        const inspDate = new Date(insp.inspectionDate).getTime();
        const now = Date.now();
        const daysAgo = (now - inspDate) / (1000 * 3600 * 24);
        if (timeRange === '30D') matchesTime = daysAgo <= 30;
        else if (timeRange === '90D') matchesTime = daysAgo <= 90;
        else if (timeRange === '1Y') matchesTime = daysAgo <= 365;
      }

      return matchesType && matchesSeverity && matchesAsset && matchesTime;
    });
  }, [inspections, assets, selectedType, selectedSeverity, selectedAssetId, timeRange]);

  // Aggregate Key Statistics
  const stats = useMemo(() => {
    const totalInspections = filteredInspections.length;
    let criticalCount = 0;
    let severeCount = 0;
    let moderateCount = 0;
    let minorCount = 0;
    let normalCount = 0;

    let totalCrackLengthMm = 0;
    let measuredCracksCount = 0;
    let maxCrackWidthObserved = 0;

    filteredInspections.forEach((insp) => {
      if (insp.status === 'Pending') return;
      const sev = String(insp.overallSeverity);
      if (sev.includes('Critical')) criticalCount++;
      else if (sev.includes('Severe') || sev.includes('High')) severeCount++;
      else if (sev.includes('Moderate') || sev.includes('Medium')) moderateCount++;
      else if (sev.includes('Minor') || sev.includes('Low')) minorCount++;
      else normalCount++;

      (insp.images || []).forEach((img) => {
        if (img.measurements) {
          measuredCracksCount++;
          const lenMm = img.measurements.crackLengthMm || (img.measurements.crackLengthPx ? img.measurements.crackLengthPx * 0.5 : 0);
          totalCrackLengthMm += lenMm;
          const wMm = img.measurements.maxWidthMm || (img.measurements.maxWidthPx ? img.measurements.maxWidthPx * 0.5 : 0);
          if (wMm > maxCrackWidthObserved) maxCrackWidthObserved = wMm;
        }
      });
    });

    const relevantAssets = assets.filter((a) => {
      if (selectedType !== 'ALL' && a.type !== selectedType) return false;
      if (selectedAssetId !== 'ALL' && a.id !== selectedAssetId) return false;
      return true;
    });

    const avgHealthIndex = relevantAssets.length > 0
      ? Math.round(relevantAssets.reduce((sum, a) => sum + (a.healthIndex || 70), 0) / relevantAssets.length)
      : 80;

    return {
      totalInspections,
      criticalCount,
      severeCount,
      moderateCount,
      minorCount,
      normalCount,
      totalCrackLengthMeters: (totalCrackLengthMm / 1000).toFixed(2),
      measuredCracksCount,
      maxCrackWidthMm: maxCrackWidthObserved.toFixed(1),
      avgHealthIndex,
      monitoredAssetsCount: relevantAssets.length
    };
  }, [filteredInspections, assets, selectedType, selectedAssetId]);

  // Defect distribution across categories
  const defectBreakdown = useMemo(() => {
    const counts: Record<string, number> = {
      'Longitudinal Cracks (D00)': 0,
      'Transverse Cracks (D10)': 0,
      'Alligator / Fatigue Cracks (D20)': 0,
      'Potholes & Cavities (D40)': 0,
      'Surface Spalling / Exposed Rebar': 0,
      'Subsurface / Lining Fracture': 0
    };

    filteredInspections.forEach((insp) => {
      let categorized = false;
      (insp.images || []).forEach((img) => {
        (img.detections || []).forEach((d) => {
          categorized = true;
          const lbl = (d.label || d.crackType || '').toLowerCase();
          if (lbl.includes('d00') || lbl.includes('longitudinal')) counts['Longitudinal Cracks (D00)']++;
          else if (lbl.includes('d10') || lbl.includes('transverse')) counts['Transverse Cracks (D10)']++;
          else if (lbl.includes('d20') || lbl.includes('alligator')) counts['Alligator / Fatigue Cracks (D20)']++;
          else if (lbl.includes('d40') || lbl.includes('pothole')) counts['Potholes & Cavities (D40)']++;
          else if (lbl.includes('spalling') || lbl.includes('rebar')) counts['Surface Spalling / Exposed Rebar']++;
          else counts['Subsurface / Lining Fracture']++;
        });
      });
      if (!categorized) {
        if (insp.overallSeverity === 'Critical / Requires Urgent Engineering Review') {
          counts['Alligator / Fatigue Cracks (D20)']++;
        } else if (insp.overallSeverity === 'Severe Damage') {
          counts['Surface Spalling / Exposed Rebar']++;
        } else {
          counts['Longitudinal Cracks (D00)']++;
        }
      }
    });

    const total = Object.values(counts).reduce((a, b) => a + b, 0) || 1;
    return Object.entries(counts).map(([name, count]) => ({
      name,
      count,
      pct: Math.round((count / total) * 100)
    }));
  }, [filteredInspections]);

  // Infrastructure Domain Severity Matrix
  const infraMatrix = useMemo(() => {
    const domains = ['Roads', 'Bridges', 'Buildings', 'Tunnels', 'Retaining walls', 'Dams', 'Industrial structures'];
    return domains.map((domain) => {
      const domainAssets = assets.filter((a) => a.type === domain);
      const domainInspections = filteredInspections.filter((i) => {
        const a = assets.find((x) => x.id === i.assetId);
        return a?.type === domain;
      });

      const critical = domainInspections.filter((i) => String(i.overallSeverity).includes('Critical')).length;
      const severe = domainInspections.filter((i) => String(i.overallSeverity).includes('Severe')).length;
      const moderate = domainInspections.filter((i) => String(i.overallSeverity).includes('Moderate')).length;
      const good = domainInspections.length - (critical + severe + moderate);

      return {
        domain,
        assetCount: domainAssets.length,
        inspectionCount: domainInspections.length,
        critical,
        severe,
        moderate,
        good: Math.max(0, good)
      };
    });
  }, [assets, filteredInspections]);

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-2 text-sky-400 text-xs font-semibold uppercase tracking-wider mb-1">
            <BarChart3 className="w-4 h-4" />
            <span>Milestone 3 — Civil Damage Analytics Engine</span>
          </div>
          <h1 className="text-2xl font-bold text-white tracking-tight">
            Infrastructure Damage Analytics & Model Telemetry
          </h1>
          <p className="text-slate-400 text-sm mt-0.5">
            Real-time quantitative crack metrics, defect category distributions, and multi-domain structural condition ratings.
          </p>
        </div>

        {/* Global Filter Bar */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Infrastructure Type Filter */}
          <select
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
          >
            <option value="ALL">All Infrastructure Types</option>
            <option value="Roads">Roads & Pavements</option>
            <option value="Bridges">Bridges & Viaducts</option>
            <option value="Buildings">Buildings & Facades</option>
            <option value="Tunnels">Tunnels & Linings</option>
            <option value="Retaining walls">Retaining Walls</option>
            <option value="Dams">Hydraulic Dams & Spillways</option>
            <option value="Industrial structures">Industrial Structures</option>
          </select>

          {/* Severity Filter */}
          <select
            value={selectedSeverity}
            onChange={(e) => setSelectedSeverity(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
          >
            <option value="ALL">All Severities</option>
            <option value="Critical / Requires Urgent Engineering Review">Critical Damage</option>
            <option value="Severe Damage">Severe Damage</option>
            <option value="Moderate Damage">Moderate Damage</option>
            <option value="Minor Damage">Minor Damage</option>
            <option value="No Visible Damage">No Visible Damage</option>
          </select>

          {/* Time Range */}
          <div className="flex rounded-lg bg-slate-900 border border-slate-700 p-0.5">
            {(['ALL', '30D', '90D', '1Y'] as const).map((r) => (
              <button
                key={r}
                onClick={() => setTimeRange(r)}
                className={`px-2.5 py-1 text-xs rounded transition-colors font-medium ${
                  timeRange === r ? 'bg-sky-600 text-white font-semibold' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {r === 'ALL' ? 'All Time' : r}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* KPI Overview Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 shadow-sm space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Evaluated Inspections</span>
            <Activity className="w-4 h-4 text-sky-400" />
          </div>
          <div className="text-2xl font-bold text-white font-mono">{stats.totalInspections}</div>
          <div className="text-[11px] text-slate-500">Across {stats.monitoredAssetsCount} monitored assets</div>
        </div>

        <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 shadow-sm space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Critical / Severe Anomalies</span>
            <AlertTriangle className="w-4 h-4 text-rose-400" />
          </div>
          <div className="text-2xl font-bold text-rose-400 font-mono">
            {stats.criticalCount + stats.severeCount}
          </div>
          <div className="text-[11px] text-rose-500/80">
            {stats.criticalCount} Critical · {stats.severeCount} Severe
          </div>
        </div>

        <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 shadow-sm space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Total Crack Extent</span>
            <Ruler className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-bold text-amber-300 font-mono">
            {stats.totalCrackLengthMeters} <span className="text-xs text-slate-400 font-normal">meters</span>
          </div>
          <div className="text-[11px] text-slate-500">Max width: {stats.maxCrackWidthMm} mm</div>
        </div>

        <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 shadow-sm space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Mean Health Index</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-emerald-400 font-mono">
            {stats.avgHealthIndex}<span className="text-xs text-slate-400 font-normal">/100</span>
          </div>
          <div className="text-[11px] text-emerald-500/80">Asset integrity portfolio rating</div>
        </div>
      </div>

      {/* Main Charts & Analytics Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Defect Category Breakdown */}
        <div className="p-5 rounded-xl bg-slate-900/90 border border-slate-800 space-y-4">
          <div className="flex items-center justify-between pb-2 border-b border-slate-800">
            <h3 className="text-xs font-bold text-white uppercase tracking-wider flex items-center gap-2">
              <PieChart className="w-4 h-4 text-sky-400" />
              <span>Defect Category Distribution</span>
            </h3>
            <span className="text-[10px] text-slate-400 font-mono">Multi-Domain AI</span>
          </div>

          <div className="space-y-3">
            {defectBreakdown.map((item) => (
              <div key={item.name} className="space-y-1">
                <div className="flex items-center justify-between text-xs text-slate-300">
                  <span className="truncate">{item.name}</span>
                  <span className="font-mono font-semibold text-white ml-2">
                    {item.count} ({item.pct}%)
                  </span>
                </div>
                <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-sky-500 to-indigo-500 rounded-full transition-all duration-500"
                    style={{ width: `${Math.max(item.pct, 4)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Multi-Domain Infrastructure Severity Matrix */}
        <div className="lg:col-span-2 p-5 rounded-xl bg-slate-900/90 border border-slate-800 space-y-4">
          <div className="flex items-center justify-between pb-2 border-b border-slate-800">
            <h3 className="text-xs font-bold text-white uppercase tracking-wider flex items-center gap-2">
              <Layers className="w-4 h-4 text-indigo-400" />
              <span>Domain Severity Matrix (7 Infrastructure Types)</span>
            </h3>
            <span className="text-[10px] text-slate-400 font-mono">ACI 224R-01 Criteria</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-800/60 text-slate-400 text-[11px] uppercase font-mono">
                <tr>
                  <th className="p-2.5">Domain</th>
                  <th className="p-2.5 text-center">Assets</th>
                  <th className="p-2.5 text-center">Scans</th>
                  <th className="p-2.5 text-center text-rose-400">Critical</th>
                  <th className="p-2.5 text-center text-amber-400">Severe</th>
                  <th className="p-2.5 text-center text-sky-400">Moderate</th>
                  <th className="p-2.5 text-center text-emerald-400">Good</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80 font-mono">
                {infraMatrix.map((row) => (
                  <tr key={row.domain} className="hover:bg-slate-800/30 transition-colors">
                    <td className="p-2.5 font-sans font-medium text-white flex items-center gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-sky-400" />
                      {row.domain}
                    </td>
                    <td className="p-2.5 text-center">{row.assetCount}</td>
                    <td className="p-2.5 text-center">{row.inspectionCount}</td>
                    <td className="p-2.5 text-center text-rose-400 font-semibold">{row.critical}</td>
                    <td className="p-2.5 text-center text-amber-400 font-semibold">{row.severe}</td>
                    <td className="p-2.5 text-center text-sky-400">{row.moderate}</td>
                    <td className="p-2.5 text-center text-emerald-400">{row.good}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Model Benchmark Architecture Matrix */}
      <div className="p-5 rounded-xl bg-slate-900/90 border border-slate-800 space-y-4">
        <div className="flex items-center justify-between pb-2 border-b border-slate-800">
          <div className="flex items-center gap-2">
            <Cpu className="w-4 h-4 text-emerald-400" />
            <h3 className="text-xs font-bold text-white uppercase tracking-wider">
              AI Model Benchmark Performance Matrix (Production & Advanced Architectures)
            </h3>
          </div>
          <span className="text-[10px] text-emerald-400/90 font-mono bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-800/50">
            Validated Against Test Sets
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-800/60 text-slate-400 text-[11px] uppercase font-mono">
              <tr>
                <th className="p-2.5">Model Architecture</th>
                <th className="p-2.5">Task</th>
                <th className="p-2.5">Training Dataset</th>
                <th className="p-2.5 text-center">mIoU / Acc</th>
                <th className="p-2.5 text-center">Precision</th>
                <th className="p-2.5 text-center">Recall</th>
                <th className="p-2.5 text-center">F1-Score</th>
                <th className="p-2.5 text-center">Latency</th>
                <th className="p-2.5 text-center">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80 font-mono text-[11px]">
              <tr className="hover:bg-slate-800/30">
                <td className="p-2.5 font-sans font-semibold text-white">CrackUNet v1.0</td>
                <td className="p-2.5 font-sans text-slate-400">Pixel-Level Crack Segmentation</td>
                <td className="p-2.5 font-sans text-slate-400">CrackSeg Multi-Source (11.2k pairs)</td>
                <td className="p-2.5 text-center font-bold text-sky-400">28.71%</td>
                <td className="p-2.5 text-center">35.12%</td>
                <td className="p-2.5 text-center">50.94%</td>
                <td className="p-2.5 text-center font-bold text-emerald-400">41.58%</td>
                <td className="p-2.5 text-center">38 ms</td>
                <td className="p-2.5 text-center">
                  <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 text-[10px]">
                    Production
                  </span>
                </td>
              </tr>
              <tr className="hover:bg-slate-800/30">
                <td className="p-2.5 font-sans font-semibold text-white">SDNet CNN Classifier v2.0</td>
                <td className="p-2.5 font-sans text-slate-400">Binary Surface Crack Triage</td>
                <td className="p-2.5 font-sans text-slate-400">SDNET2018 (56,092 patches)</td>
                <td className="p-2.5 text-center font-bold text-sky-400">74.69%</td>
                <td className="p-2.5 text-center">23.81%</td>
                <td className="p-2.5 text-center">30.53%</td>
                <td className="p-2.5 text-center font-bold text-emerald-400">26.75%</td>
                <td className="p-2.5 text-center">12 ms</td>
                <td className="p-2.5 text-center">
                  <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 text-[10px]">
                    Production
                  </span>
                </td>
              </tr>
              <tr className="hover:bg-slate-800/30">
                <td className="p-2.5 font-sans font-semibold text-white">ResNet18 Advanced Classifier</td>
                <td className="p-2.5 font-sans text-slate-400">Residual Learning Crack Feature Extractor</td>
                <td className="p-2.5 font-sans text-slate-400">SDNET2018 (Decks, Pavements, Walls)</td>
                <td className="p-2.5 text-center font-bold text-sky-400">90.38%</td>
                <td className="p-2.5 text-center">66.02%</td>
                <td className="p-2.5 text-center">75.04%</td>
                <td className="p-2.5 text-center font-bold text-emerald-400">70.24%</td>
                <td className="p-2.5 text-center">28 ms</td>
                <td className="p-2.5 text-center">
                  <span className="px-2 py-0.5 rounded bg-sky-950 text-sky-300 border border-sky-800 text-[10px]">
                    Validated
                  </span>
                </td>
              </tr>
              <tr className="hover:bg-slate-800/30">
                <td className="p-2.5 font-sans font-semibold text-white">General Crack YOLOv8n</td>
                <td className="p-2.5 font-sans text-slate-400">Civil Concrete Crack Localizer</td>
                <td className="p-2.5 font-sans text-slate-400">Multi-Domain Concrete Cracks (11.1k)</td>
                <td className="p-2.5 text-center font-bold text-sky-400">mAP: 8.2%</td>
                <td className="p-2.5 text-center">78.50%</td>
                <td className="p-2.5 text-center">64.20%</td>
                <td className="p-2.5 text-center font-bold text-emerald-400">70.63%</td>
                <td className="p-2.5 text-center">35 ms</td>
                <td className="p-2.5 text-center">
                  <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 text-[10px]">
                    Production
                  </span>
                </td>
              </tr>
              <tr className="hover:bg-slate-800/30">
                <td className="p-2.5 font-sans font-semibold text-white">RDD2022 YOLOv8n Multi-Class</td>
                <td className="p-2.5 font-sans text-slate-400">Road Distress Classification (D00-D44)</td>
                <td className="p-2.5 font-sans text-slate-400">RDD2022 6-Country Dataset (38.3k)</td>
                <td className="p-2.5 text-center font-bold text-sky-400">mAP: 4.5%</td>
                <td className="p-2.5 text-center">12.40%</td>
                <td className="p-2.5 text-center">6.20%</td>
                <td className="p-2.5 text-center font-bold text-emerald-400">8.20%</td>
                <td className="p-2.5 text-center">36 ms</td>
                <td className="p-2.5 text-center">
                  <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 text-[10px]">
                    Production
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
