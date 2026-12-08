import React, { useEffect, useMemo, useState } from 'react';
import { InfrastructureAsset, InspectionRecord } from '../../types';
import { apiClient } from '../../services/apiClient';
import {
  TrendingUp,
  TrendingDown,
  Minus,
  GitCompare,
  AlertTriangle,
  Clock,
  Ruler,
  Info,
  ArrowRight
} from 'lucide-react';

interface Props {
  assets: InfrastructureAsset[];
  inspections: InspectionRecord[];
  onNavigateToWorkspace: (assetId: string) => void;
}

const formatSigned = (val: number | null | undefined, unit = '', decimals = 1): string => {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A';
  const sign = val > 0 ? '+' : '';
  return `${sign}${val.toFixed(decimals)}${unit ? ` ${unit}` : ''}`;
};

export const DamageProgression: React.FC<Props> = ({
  assets,
  inspections,
  onNavigateToWorkspace
}) => {
  const [selectedAssetId, setSelectedAssetId] = useState<string>(assets[0]?.id || '');
  const selectedAsset = assets.find((a) => a.id === selectedAssetId) || assets[0];

  const [sliderPosition, setSliderPosition] = useState(50);

  // Real chronological inspections scoped strictly to the selected asset
  const assetInspections = useMemo(() => {
    if (!selectedAsset) return [];
    return inspections
      .filter((i) => i.assetId === selectedAsset.id)
      .sort((a, b) => new Date(a.inspectionDate).getTime() - new Date(b.inspectionDate).getTime());
  }, [inspections, selectedAsset?.id]);

  const [baselineId, setBaselineId] = useState<string>('');
  const [targetId, setTargetId] = useState<string>('');
  const [remoteCompare, setRemoteCompare] = useState<any>(null);

  useEffect(() => {
    if (assetInspections.length === 0) {
      setBaselineId('');
      setTargetId('');
      setRemoteCompare(null);
      return;
    }
    const first = assetInspections[0].id;
    const last = assetInspections[assetInspections.length - 1].id;
    setBaselineId(first);
    setTargetId(last);
  }, [selectedAsset?.id, assetInspections.length]);

  useEffect(() => {
    if (!selectedAsset || !baselineId || !targetId) {
      setRemoteCompare(null);
      return;
    }
    let cancelled = false;
    apiClient
      .compareInspections(selectedAsset.id, baselineId, targetId)
      .then((res) => {
        if (!cancelled) setRemoteCompare(res);
      })
      .catch(() => {
        if (!cancelled) setRemoteCompare(null);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedAsset?.id, baselineId, targetId]);

  const timelineEvents = useMemo(() => {
    return assetInspections.map((insp, index) => {
      const imgWithMeas = (insp.images || []).find((img) => img.measurements);
      const meas = imgWithMeas?.measurements;
      const isCalibrated = Boolean(meas?.isCalibrated);
      const lengthVal = isCalibrated
        ? meas?.crackLengthMm ?? null
        : meas?.crackLengthPx ?? null;
      const widthVal = isCalibrated
        ? meas?.maxWidthMm ?? null
        : meas?.maxWidthPx ?? null;
      const sev = String(insp.overallSeverity || 'Unknown');
      const derivedScore = sev.includes('Critical')
        ? 30
        : sev.includes('Severe')
        ? 50
        : sev.includes('Moderate')
        ? 68
        : sev.includes('Minor')
        ? 85
        : 95;

      return {
        id: insp.id,
        date: insp.inspectionDate,
        title: index === 0 ? 'Earlier Baseline Scan' : `Inspection #${index + 1}`,
        severity: insp.overallSeverity,
        status: insp.status,
        inspectorName: insp.inspectorName,
        isCalibrated,
        lengthVal: typeof lengthVal === 'number' ? Number(lengthVal.toFixed(1)) : null,
        widthVal: typeof widthVal === 'number' ? Number(widthVal.toFixed(1)) : null,
        densityPct: typeof meas?.crackDensityPct === 'number' ? meas.crackDensityPct : null,
        findingsCount: (insp.images || []).reduce((acc, im) => acc + (im.detections?.length || 0), 0),
        notes: insp.notes || `Scan recorded for ${insp.assetName}.`,
        hasRealMeasurements: Boolean(meas),
        imageUrl: insp.images?.[0]?.originalUrl || selectedAsset?.imageUrl,
        imageWidth: insp.images?.[0]?.quality?.width,
        imageHeight: insp.images?.[0]?.quality?.height,
        derivedScore,
      };
    });
  }, [assetInspections, selectedAsset?.imageUrl]);

  const baselineEvent =
    timelineEvents.find((e) => e.id === baselineId) || timelineEvents[0] || null;
  const targetEvent =
    timelineEvents.find((e) => e.id === targetId) ||
    timelineEvents[timelineEvents.length - 1] ||
    null;

  // Compute comparison faithfully from remote endpoint or exact selected records
  const comparison = useMemo(() => {
    if (!baselineEvent || !targetEvent) {
      return null;
    }
    if (remoteCompare) {
      return remoteCompare;
    }
    const bothCal = baselineEvent.isCalibrated && targetEvent.isCalibrated;
    const unit = bothCal ? 'mm' : 'px';
    const bLen = baselineEvent.lengthVal;
    const tLen = targetEvent.lengthVal;
    const bW = baselineEvent.widthVal;
    const tW = targetEvent.widthVal;
    const lengthDelta = bLen !== null && tLen !== null ? Number((tLen - bLen).toFixed(2)) : null;
    const lengthPct =
      bLen && tLen !== null ? Number((((tLen - bLen) / bLen) * 100).toFixed(1)) : null;
    const widthDelta = bW !== null && tW !== null ? Number((tW - bW).toFixed(2)) : null;
    const widthPct =
      bW && tW !== null ? Number((((tW - bW) / bW) * 100).toFixed(1)) : null;

    const warnings: string[] = [];
    if (!baselineEvent.hasRealMeasurements || !targetEvent.hasRealMeasurements) {
      warnings.push('Quantitative crack geometry is missing on one or both selected scans.');
    }
    if (!bothCal) {
      warnings.push('Physical calibration unavailable on one or both scans; displaying uncalibrated pixel (px) values.');
    }
    if (
      baselineEvent.imageWidth &&
      targetEvent.imageWidth &&
      (baselineEvent.imageWidth !== targetEvent.imageWidth ||
        baselineEvent.imageHeight !== targetEvent.imageHeight)
    ) {
      warnings.push(
        `Resolution difference (${baselineEvent.imageWidth}x${baselineEvent.imageHeight} vs ${targetEvent.imageWidth}x${targetEvent.imageHeight}); perspective/scale difference may affect direct comparison.`
      );
    }

    let trend = 'Insufficient Data';
    if (lengthDelta !== null || widthDelta !== null) {
      if ((lengthPct !== null && lengthPct > 5) || (widthPct !== null && widthPct > 5)) {
        trend = 'Increased';
      } else if ((lengthPct !== null && lengthPct < -5) || (widthPct !== null && widthPct < -5)) {
        trend = 'Decreased';
      } else {
        trend = 'Approximately Stable';
      }
    }

    return {
      unit,
      both_calibrated: bothCal,
      baseline: {
        id: baselineEvent.id,
        date: baselineEvent.date,
        severity: baselineEvent.severity,
        image_url: baselineEvent.imageUrl,
        length_mm: bothCal ? bLen : null,
        length_px: !bothCal ? bLen : null,
        max_width_mm: bothCal ? bW : null,
        max_width_px: !bothCal ? bW : null,
        density_pct: baselineEvent.densityPct,
        findings_count: baselineEvent.findingsCount,
      },
      target: {
        id: targetEvent.id,
        date: targetEvent.date,
        severity: targetEvent.severity,
        image_url: targetEvent.imageUrl,
        length_mm: bothCal ? tLen : null,
        length_px: !bothCal ? tLen : null,
        max_width_mm: bothCal ? tW : null,
        max_width_px: !bothCal ? tW : null,
        density_pct: targetEvent.densityPct,
        findings_count: targetEvent.findingsCount,
      },
      deltas: {
        length_delta: lengthDelta,
        length_pct: lengthPct,
        max_width_delta: widthDelta,
        max_width_pct: widthPct,
        density_delta_pct:
          baselineEvent.densityPct !== null && targetEvent.densityPct !== null
            ? Number((targetEvent.densityPct - baselineEvent.densityPct).toFixed(3))
            : null,
        findings_delta: targetEvent.findingsCount - baselineEvent.findingsCount,
      },
      trend,
      reliability_warnings: warnings,
    };
  }, [baselineEvent, targetEvent, remoteCompare]);

  const epochDays =
    baselineEvent && targetEvent
      ? Math.max(
          0,
          Math.round(
            Math.abs(new Date(targetEvent.date).getTime() - new Date(baselineEvent.date).getTime()) /
              86400000
          )
        )
      : 0;
  const epochMonths = Math.max(1, Math.round(epochDays / 30));

  const maxChartVal = Math.max(
    10,
    ...timelineEvents.map((e) => e.lengthVal || 0)
  );

  return (
    <div className="space-y-6">
      {/* Header & Asset + Inspection Pair Selectors */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">
            Historical Damage Progression & Comparative Analysis
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Compare actual persisted inspections from the same asset with explicit calibration and reliability checks
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
            <span className="text-slate-400">Asset:</span>
            <select
              value={selectedAsset?.id || ''}
              onChange={(e) => setSelectedAssetId(e.target.value)}
              className="bg-transparent text-white font-semibold focus:outline-none"
            >
              {assets.map((a) => (
                <option key={a.id} value={a.id} className="bg-slate-900 text-white">
                  {a.code} – {a.name}
                </option>
              ))}
            </select>
          </div>

          {assetInspections.length > 0 && (
            <>
              <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
                <span className="text-sky-400 font-semibold">Earlier:</span>
                <select
                  value={baselineId}
                  onChange={(e) => setBaselineId(e.target.value)}
                  className="bg-transparent text-white font-mono focus:outline-none"
                >
                  {assetInspections.map((i) => (
                    <option key={i.id} value={i.id} className="bg-slate-900 text-white">
                      {i.inspectionDate} (#{i.id.toUpperCase()})
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
                <span className="text-rose-400 font-semibold">Later:</span>
                <select
                  value={targetId}
                  onChange={(e) => setTargetId(e.target.value)}
                  className="bg-transparent text-white font-mono focus:outline-none"
                >
                  {assetInspections.map((i) => (
                    <option key={i.id} value={i.id} className="bg-slate-900 text-white">
                      {i.inspectionDate} (#{i.id.toUpperCase()})
                    </option>
                  ))}
                </select>
              </div>
            </>
          )}
        </div>
      </div>

      {assets.length === 0 || assetInspections.length === 0 ? (
        <div className="p-10 text-center bg-slate-900 border border-slate-800 rounded-xl space-y-3">
          <Info className="w-8 h-8 text-sky-400 mx-auto" />
          <div className="text-sm font-semibold text-white">
            No saved historical inspections found for {selectedAsset?.name || 'this asset'}.
          </div>
          <p className="text-xs text-slate-400 max-w-md mx-auto">
            Run and save inspections in the AI Inspection Workspace to track genuine temporal changes across dates.
          </p>
          {selectedAsset && (
            <button
              onClick={() => onNavigateToWorkspace(selectedAsset.id)}
              className="px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-semibold text-white inline-flex items-center gap-1.5"
            >
              <span>Inspect {selectedAsset.code}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      ) : (
        <>
          {/* Reliability / Perspective / Calibration Banner */}
          {comparison && comparison.reliability_warnings?.length > 0 && (
            <div className="p-3.5 rounded-xl bg-amber-950/50 border border-amber-800/70 text-xs text-amber-200 space-y-1">
              <div className="font-bold flex items-center gap-2 text-amber-300">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>Comparison Reliability & Calibration Notice ({comparison.unit} Mode)</span>
              </div>
              {comparison.reliability_warnings.map((w: string, i: number) => (
                <div key={i} className="text-[11px] text-amber-200/90 pl-6">
                  • {w}
                </div>
              ))}
            </div>
          )}

          {/* Progression KPI Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <div className="text-xs text-slate-400 flex justify-between items-center">
                <span>Damage Trend Classification</span>
                {comparison?.trend === 'Increased' ? (
                  <TrendingUp className="w-4 h-4 text-rose-400" />
                ) : comparison?.trend === 'Decreased' ? (
                  <TrendingDown className="w-4 h-4 text-emerald-400" />
                ) : (
                  <Minus className="w-4 h-4 text-sky-400" />
                )}
              </div>
              <div
                className={`mt-2 text-lg font-bold font-mono ${
                  comparison?.trend === 'Increased'
                    ? 'text-rose-400'
                    : comparison?.trend === 'Decreased'
                    ? 'text-emerald-400'
                    : 'text-sky-400'
                }`}
              >
                {comparison?.trend || 'Insufficient Data'}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Span: {epochDays} day{epochDays === 1 ? '' : 's'} ({baselineEvent?.date} → {targetEvent?.date})
              </div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <div className="text-xs text-slate-400 flex justify-between items-center">
                <span>Crack Length Change</span>
                <Ruler className="w-4 h-4 text-sky-400" />
              </div>
              <div className="mt-2 text-2xl font-bold text-white font-mono tabular-nums">
                {comparison?.deltas?.length_delta !== null && comparison?.deltas?.length_delta !== undefined
                  ? formatSigned(comparison.deltas.length_delta, comparison.unit, 1)
                  : 'N/A'}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Relative change:{' '}
                {comparison?.deltas?.length_pct !== null && comparison?.deltas?.length_pct !== undefined
                  ? formatSigned(comparison.deltas.length_pct, '%', 1)
                  : 'Geometry unavailable'}
              </div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <div className="text-xs text-slate-400 flex justify-between items-center">
                <span>Max Width Change</span>
                <Ruler className="w-4 h-4 text-amber-400" />
              </div>
              <div className="mt-2 text-2xl font-bold text-amber-400 font-mono tabular-nums">
                {comparison?.deltas?.max_width_delta !== null && comparison?.deltas?.max_width_delta !== undefined
                  ? formatSigned(comparison.deltas.max_width_delta, comparison.unit, 1)
                  : 'N/A'}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Units: {comparison?.both_calibrated ? 'Calibrated mm' : 'Uncalibrated px'}
              </div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <div className="text-xs text-slate-400 flex justify-between items-center">
                <span>Detected Boxes / Density</span>
                <Clock className="w-4 h-4 text-purple-400" />
              </div>
              <div className="mt-2 text-2xl font-bold text-purple-400 font-mono tabular-nums">
                {formatSigned(comparison?.deltas?.findings_delta, 'boxes', 0)}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Density delta:{' '}
                {comparison?.deltas?.density_delta_pct !== null && comparison?.deltas?.density_delta_pct !== undefined
                  ? formatSigned(comparison.deltas.density_delta_pct, '%', 2)
                  : 'N/A'}{' '}
                ({epochMonths} mo window)
              </div>
            </div>
          </div>

          {/* Progression Chart Across Recorded Asset Inspections */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-5 space-y-3">
            <div className="flex items-center justify-between text-xs">
              <div>
                <span className="font-bold text-white uppercase tracking-wider">
                  Multi-Epoch Crack Measurement Progression ({comparison?.unit || 'px'})
                </span>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  Actual persisted values across {timelineEvents.length} recorded inspection{timelineEvents.length === 1 ? '' : 's'} for {selectedAsset?.code}
                </p>
              </div>
              <span className="font-mono text-[11px] text-slate-400">
                {comparison?.both_calibrated ? 'Physical Scale (mm)' : 'Pixel Space (px)'}
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-2.5 pt-2">
              {timelineEvents.map((ev) => {
                const pctH = ev.lengthVal !== null ? Math.max(8, Math.round((ev.lengthVal / maxChartVal) * 100)) : 4;
                const isSelectedPair = ev.id === baselineId || ev.id === targetId;
                return (
                  <div
                    key={ev.id}
                    className={`p-2.5 rounded-lg border flex flex-col justify-between gap-2 ${
                      isSelectedPair ? 'bg-slate-800/70 border-sky-500/60' : 'bg-slate-950/60 border-slate-800'
                    }`}
                  >
                    <div className="flex items-center justify-between text-[10px] font-mono">
                      <span className="text-slate-300 font-bold">{ev.date}</span>
                      <span className="text-slate-500">#{ev.id.toUpperCase()}</span>
                    </div>
                    <div className="h-16 flex items-end bg-slate-900 rounded p-1">
                      <div
                        className={`w-full rounded-sm transition-all ${
                          ev.id === targetId ? 'bg-rose-500' : ev.id === baselineId ? 'bg-sky-500' : 'bg-slate-600'
                        }`}
                        style={{ height: `${pctH}%` }}
                      />
                    </div>
                    <div className="text-[10px] font-mono text-slate-300">
                      <div>Len: {ev.lengthVal !== null ? `${ev.lengthVal} ${ev.isCalibrated ? 'mm' : 'px'}` : 'N/A'}</div>
                      <div className="text-slate-400">Width: {ev.widthVal !== null ? `${ev.widthVal} ${ev.isCalibrated ? 'mm' : 'px'}` : 'N/A'}</div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Main Split-Curtain Comparison Viewer */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-800 text-xs">
              <div>
                <span className="font-bold text-white uppercase tracking-wider">
                  Dual-Epoch Comparative Inspection Slider
                </span>
                <p className="text-slate-400 text-[11px] mt-0.5">
                  Comparing {baselineEvent?.date} (#{baselineEvent?.id.toUpperCase()}) vs {targetEvent?.date} (#{targetEvent?.id.toUpperCase()})
                </p>
              </div>

              <div className="flex items-center gap-4 text-xs font-mono">
                <span className="text-sky-400">◄ Earlier ({100 - sliderPosition}%)</span>
                <span className="text-rose-400">Later ({sliderPosition}%) ►</span>
              </div>
            </div>

            <div className="relative w-full aspect-16/9 max-h-[500px] rounded-lg overflow-hidden bg-slate-950 border border-slate-800 select-none">
              <img
                src={comparison?.target?.image_url || targetEvent?.imageUrl || selectedAsset?.imageUrl}
                alt="Later inspection"
                className="absolute inset-0 w-full h-full object-cover"
                referrerPolicy="no-referrer"
              />

              <div className="absolute top-4 right-4 z-10 bg-rose-950/90 backdrop-blur-md px-3 py-1 rounded border border-rose-800 text-xs font-mono font-bold text-rose-300">
                {targetEvent?.date} LATER:{' '}
                {targetEvent?.widthVal !== null
                  ? `${targetEvent?.widthVal} ${targetEvent?.isCalibrated ? 'mm' : 'px'}`
                  : 'No Meas'}{' '}
                ({targetEvent?.severity})
              </div>

              <div
                className="absolute inset-0 overflow-hidden"
                style={{ clipPath: `polygon(0 0, ${sliderPosition}% 0, ${sliderPosition}% 100%, 0 100%)` }}
              >
                <img
                  src={comparison?.baseline?.image_url || baselineEvent?.imageUrl || selectedAsset?.imageUrl}
                  alt="Baseline inspection"
                  className="absolute inset-0 w-full h-full object-cover"
                  referrerPolicy="no-referrer"
                />
                <div className="absolute top-4 left-4 z-10 bg-sky-950/90 backdrop-blur-md px-3 py-1 rounded border border-sky-800 text-xs font-mono font-bold text-sky-300">
                  {baselineEvent?.date} EARLIER:{' '}
                  {baselineEvent?.widthVal !== null
                    ? `${baselineEvent?.widthVal} ${baselineEvent?.isCalibrated ? 'mm' : 'px'}`
                    : 'No Meas'}{' '}
                  ({baselineEvent?.severity})
                </div>
              </div>

              <div
                className="absolute top-0 bottom-0 w-1 bg-white shadow-2xl z-20 pointer-events-none"
                style={{ left: `${sliderPosition}%` }}
              >
                <div className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-8 h-8 rounded-full bg-slate-900 border-2 border-white flex items-center justify-center text-white shadow-lg cursor-ew-resize">
                  <GitCompare className="w-4 h-4" />
                </div>
              </div>

              <input
                type="range"
                min="0"
                max="100"
                value={sliderPosition}
                onChange={(e) => setSliderPosition(parseInt(e.target.value))}
                className="absolute inset-0 w-full h-full opacity-0 cursor-ew-resize z-30"
              />
            </div>

            {/* Timeline Records */}
            <div className="pt-4 border-t border-slate-800">
              <div className="text-xs font-bold text-white uppercase tracking-wider mb-4">
                Inspection History & Progression Timeline
              </div>

              <div className="relative pl-6 border-l border-slate-700/80 space-y-6">
                {timelineEvents.map((event, idx) => {
                  const isLatest = idx === timelineEvents.length - 1;
                  const unitLabel = event.isCalibrated ? 'mm' : 'px';
                  return (
                    <div key={event.id} className="relative group">
                      <div
                        className={`absolute -left-[31px] top-0.5 w-4 h-4 rounded-full border-2 border-slate-900 ${
                          isLatest ? 'bg-rose-500 ring-4 ring-rose-500/20' : 'bg-sky-500'
                        }`}
                      />
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-white">
                            {event.title} (#{event.id.toUpperCase()})
                          </span>
                          <span
                            className={`text-[10px] font-bold px-2 py-0.5 rounded border ${
                              isLatest
                                ? 'bg-rose-950/70 text-rose-400 border-rose-800/60'
                                : 'bg-sky-950/70 text-sky-400 border-sky-800/60'
                            }`}
                          >
                            {event.severity}
                          </span>
                        </div>
                        <span className="text-xs font-mono text-slate-500">{event.date} · {event.inspectorName}</span>
                      </div>

                      <p className="text-xs text-slate-400 mt-1 leading-relaxed">{event.notes}</p>

                      <div className="mt-2 flex flex-wrap items-center gap-4 text-[11px] font-mono text-slate-400">
                        <span>Crack Path: {event.lengthVal !== null ? `${event.lengthVal} ${unitLabel}` : 'Not Measured'}</span>
                        <span>·</span>
                        <span>Max Width: {event.widthVal !== null ? `${event.widthVal} ${unitLabel}` : 'Not Measured'}</span>
                        <span>·</span>
                        <span>Scale: {event.isCalibrated ? 'Calibrated (mm)' : 'Uncalibrated (px)'}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
