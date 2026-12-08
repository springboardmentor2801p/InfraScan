import React, { useState, useEffect } from 'react';
import { AIModelRecord, DatasetRecord, UserProfile } from '../../types';
import { DATASETS } from '../../services/dataStorage';
import { apiClient } from '../../services/apiClient';
import {
  Cpu,
  Database,
  BarChart2,
  CheckCircle2,
  Clock,
  Sparkles,
  Layers,
  ArrowRight,
  TrendingUp,
  Table,
  RotateCcw,
  Download,
  Activity
} from 'lucide-react';

interface Props {
  currentUser: UserProfile;
}

export const ModelRegistry: React.FC<Props> = ({ currentUser }) => {
  const [models, setModels] = useState<AIModelRecord[]>([]);
  const [datasets] = useState<DatasetRecord[]>(DATASETS);
  const [selectedModel, setSelectedModel] = useState<AIModelRecord | null>(null);
  const [activeTab, setActiveTab] = useState<'models' | 'compare' | 'datasets' | 'confusion' | 'training'>('models');
  const [trainingLogs, setTrainingLogs] = useState<any[]>([]);
  const [evalReport, setEvalReport] = useState<any>(null);
  const [engineHealth, setEngineHealth] = useState<any>(null);
  const [actionNotice, setActionNotice] = useState<string | null>(null);

  const getModelScope = (m: AIModelRecord) => {
    const key = (m.id || '').toLowerCase();
    if (key.includes('rdd2022')) {
      return {
        assets: 'Roads, Highways & Asphalt Pavements Only',
        classes: ['D00 Longitudinal', 'D10 Transverse', 'D20 Alligator', 'D40 Pothole', 'D44 Other Corruption'],
        dims: '3 × 512 × 512 px',
      };
    }
    if (key.includes('ccss')) {
      return {
        assets: 'Roads & Pavement Surfaces',
        classes: ['Binary Road Crack Pixel Mask'],
        dims: '3 × 256 × 256 px',
      };
    }
    if (key.includes('unet') || key.includes('crackseg')) {
      return {
        assets: 'Bridges, Walls, Buildings, Tunnels, Dams & Roads',
        classes: ['Binary Structural Crack Mask'],
        dims: '3 × 256 × 256 px',
      };
    }
    if (key.includes('yolo-crack') || m.task.includes('Localization')) {
      return {
        assets: 'Bridges, Concrete Walls, Buildings, Tunnels & Dams',
        classes: ['Crack (Single-Class Localization)'],
        dims: '3 × 448 × 448 px',
      };
    }
    return {
      assets: 'Concrete Decks, Walls & Pavements (SDNET2018)',
      classes: ['Non-Cracked (0)', 'Cracked (1) — Binary Presence Only'],
      dims: '3 × 128 × 128 px',
    };
  };

  useEffect(() => {
    apiClient.getModels().then((remoteModels) => {
      if (remoteModels && remoteModels.length > 0) {
        setModels(remoteModels);
        try {
          const p = new URLSearchParams(window.location.search);
          const selKey = p.get('model');
          if (selKey) {
            const matched = remoteModels.find(m => m.id === selKey || m.id.includes(selKey));
            if (matched) {
              setSelectedModel(matched);
              return;
            }
          }
        } catch {}
        setSelectedModel(remoteModels[0]);
      }
    });

    apiClient.getAiEngineHealth().then((h) => {
      if (h) setEngineHealth(h);
    }).catch(() => {});

    apiClient.getEvaluationReport().then((report) => {
      if (report) setEvalReport(report);
    }).catch(() => {});

    apiClient.getTrainingHistory().then((logs) => {
      if (logs && logs.length > 0) {
        setTrainingLogs(logs);
      }
    });
  }, []);

  const formatMetricPct = (v: number) => (v > 1 ? v.toFixed(2) : (v * 100).toFixed(2));

  const handleValidateModel = async (id: string) => {
    try {
      await apiClient.validateModel(id);
      const refreshed = await apiClient.getModels();
      if (refreshed.length > 0) {
        setModels(refreshed);
        const match = refreshed.find((m) => m.id === id);
        if (match) setSelectedModel(match);
      }
      setActionNotice(`Model ${id} marked empirically Validated and eligible for governance approval.`);
      setTimeout(() => setActionNotice(null), 4500);
    } catch (err: any) {
      setActionNotice(err.message || 'Validation failed');
    }
  };

  const handlePromoteModel = async (id: string) => {
    try {
      await apiClient.promoteModel(id);
      const refreshed = await apiClient.getModels();
      if (refreshed.length > 0) {
        setModels(refreshed);
        const match = refreshed.find((m) => m.id === id);
        if (match) setSelectedModel(match);
      }
      setActionNotice(`Model ${id} promoted to Production pipeline.`);
      setTimeout(() => setActionNotice(null), 4000);
    } catch (err: any) {
      setActionNotice(err.message || 'Promotion failed');
    }
  };

  const handleRollbackModel = async (id: string) => {
    try {
      await apiClient.rollbackModel(id, 'v2.0-SDNet');
      const refreshed = await apiClient.getModels();
      if (refreshed.length > 0) {
        setModels(refreshed);
        const match = refreshed.find((m) => m.id === id);
        if (match) setSelectedModel(match);
      }
      setActionNotice(`Model ${id} rolled back to baseline checkpoint.`);
      setTimeout(() => setActionNotice(null), 4000);
    } catch (err: any) {
      setActionNotice(err.message || 'Rollback failed');
    }
  };

  const handleExportReport = async () => {
    try {
      const report = await apiClient.getEvaluationReport();
      const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `InfraScan_AI_Evaluation_Report_${new Date().toISOString().split('T')[0]}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      alert('Could not export evaluation report');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">
            AI Model Registry & Evaluation Benchmarks
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Deep learning pipelines for detection, segmentation, typography classification, and MLOps metrics
          </p>
        </div>

        <div className="flex items-center gap-2">
          {/* Tab switcher */}
          <div className="flex items-center gap-1 p-1 bg-slate-900 border border-slate-800 rounded-lg text-xs font-medium">
            <button
              onClick={() => setActiveTab('models')}
              className={`px-3 py-1.5 rounded-md transition-colors ${
                activeTab === 'models'
                  ? 'bg-sky-600 text-white font-semibold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Deployed Models ({models.length})
            </button>
            <button
              onClick={() => setActiveTab('compare')}
              className={`px-3 py-1.5 rounded-md transition-colors ${
                activeTab === 'compare'
                  ? 'bg-sky-600 text-white font-semibold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Compare Models
            </button>
            <button
              onClick={() => setActiveTab('datasets')}
              className={`px-3 py-1.5 rounded-md transition-colors ${
                activeTab === 'datasets'
                  ? 'bg-sky-600 text-white font-semibold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Registered Datasets ({datasets.length})
            </button>
            <button
              onClick={() => setActiveTab('confusion')}
              className={`px-3 py-1.5 rounded-md transition-colors ${
                activeTab === 'confusion'
                  ? 'bg-sky-600 text-white font-semibold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Confusion Matrix
            </button>
            <button
              onClick={() => setActiveTab('training')}
              className={`px-3 py-1.5 rounded-md transition-colors ${
                activeTab === 'training'
                  ? 'bg-sky-600 text-white font-semibold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Training Curves & MLOps
            </button>
          </div>

          <button
            onClick={handleExportReport}
            className="flex items-center gap-1.5 px-3 py-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-xs font-semibold text-slate-200 transition-colors shadow-sm"
            title="Download JSON Evaluation Report"
          >
            <Download className="w-3.5 h-3.5 text-sky-400" />
            <span className="hidden sm:inline">Export Evaluation Report</span>
          </button>
        </div>
      </div>

      {actionNotice && (
        <div className="p-3 rounded-xl bg-sky-950/70 border border-sky-700/60 text-xs text-sky-300 font-medium">
          {actionNotice}
        </div>
      )}

      {engineHealth && (
        <div className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono">
          <div className="flex items-center gap-2 text-emerald-400 font-semibold">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>AI Inference Engine: {String(engineHealth.status).toUpperCase()} ({String(engineHealth.device).toUpperCase()})</span>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-slate-300">
            <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700">Cls: {engineHealth.active_checkpoints?.classifier}</span>
            <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700">U-Net: {engineHealth.active_checkpoints?.unet}</span>
            <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700">Civil YOLO: {engineHealth.active_checkpoints?.general_yolo}</span>
            <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700">Road YOLO: {engineHealth.active_checkpoints?.rdd2022_yolo}</span>
          </div>
        </div>
      )}

      {activeTab === 'models' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Models List (7 Cols) */}
          <div className="lg:col-span-7 space-y-3">
            {models.map((model) => {
              const isSelected = selectedModel?.id === model.id;
              return (
                <div
                  key={model.id}
                  onClick={() => setSelectedModel(model)}
                  className={`p-4 rounded-xl border transition-all cursor-pointer ${
                    isSelected
                      ? 'bg-slate-900 border-sky-500 ring-1 ring-sky-500/50'
                      : 'bg-slate-900/60 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <div className="p-2 bg-sky-500/10 rounded-lg text-sky-400">
                        <Cpu className="w-4 h-4" />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-sm font-bold text-white">{model.name}</h3>
                          <span className="text-xs font-mono text-slate-400">{model.version}</span>
                        </div>
                        <div className="text-[11px] text-slate-400">{model.architecture}</div>
                      </div>
                    </div>

                    <span
                      className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded border ${
                        model.status === 'Active' || model.status === 'Production'
                          ? 'bg-emerald-950/70 text-emerald-400 border-emerald-800/60'
                          : model.status === 'Validated'
                          ? 'bg-sky-950/70 text-sky-400 border-sky-800/60'
                          : 'bg-amber-950/70 text-amber-400 border-amber-800/60'
                      }`}
                    >
                      {model.status}
                    </span>
                  </div>

                  <p className="text-xs text-slate-400 mt-2.5 line-clamp-2 leading-relaxed">
                    {model.description}
                  </p>

                  <div className="mt-3 pt-2.5 border-t border-slate-800/80 flex items-center justify-between text-xs font-mono">
                    <span className="text-slate-500">Task: {model.task}</span>
                    <div className="flex items-center gap-3">
                      {model.mAP50 > 0 && (
                        <span className="text-sky-400">
                          {model.task.includes('Binary') ? 'Acc' : model.task.includes('Segmentation') ? 'mIoU' : 'mAP@50'}: {formatMetricPct(model.mAP50)}%
                        </span>
                      )}
                      {model.diceScore > 0 && (
                        <span className="text-emerald-400">Dice: {formatMetricPct(model.diceScore)}%</span>
                      )}
                      <span className="text-slate-400">Latency: {model.inferenceTimeMs}ms</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Model Specification & Weights (5 Cols) */}
          <div className="lg:col-span-5 space-y-4">
            {selectedModel ? (
              <div className="rounded-xl bg-slate-900 border border-slate-800 p-5 space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <div>
                    <h3 className="text-sm font-bold text-white">{selectedModel.name}</h3>
                    <div className="text-xs text-sky-400 font-mono mt-0.5">
                      {selectedModel.task} · Version {selectedModel.version}
                    </div>
                  </div>
                  {currentUser.role === 'ADMIN' && (
                    <div className="flex items-center gap-2">
                      {selectedModel.status === 'Candidate' ? (
                        <button
                          onClick={() => handleValidateModel(selectedModel.id)}
                          className="px-3 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-1.5"
                          title="Mark candidate as empirically validated before promotion"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>Validate</span>
                        </button>
                      ) : selectedModel.status !== 'Active' && selectedModel.status !== 'Production' ? (
                        <button
                          onClick={() => handlePromoteModel(selectedModel.id)}
                          className="px-3 py-1.5 text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg transition-colors flex items-center gap-1.5"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>Promote</span>
                        </button>
                      ) : (
                        <button
                          onClick={() => handleRollbackModel(selectedModel.id)}
                          className="px-3 py-1.5 text-xs font-semibold bg-amber-600/80 hover:bg-amber-500 text-white rounded-lg transition-colors flex items-center gap-1.5"
                        >
                          <RotateCcw className="w-3.5 h-3.5" />
                          <span>Rollback</span>
                        </button>
                      )}
                    </div>
                  )}
                </div>

                <div className="space-y-2.5 text-xs">
                  <div className="p-3 rounded-lg bg-slate-800/40 border border-slate-700/60 space-y-1.5 font-mono">
                    <div className="flex justify-between">
                      <span className="text-slate-400">Architecture:</span>
                      <span className="text-white text-right">{selectedModel.architecture}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Target Framework:</span>
                      <span className="text-white">PyTorch 2.x + TorchVision</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Input Dimensions:</span>
                      <span className="text-white">{getModelScope(selectedModel).dims}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Supported Assets:</span>
                      <span className="text-sky-300 text-right">{getModelScope(selectedModel).assets}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Inference Status:</span>
                      <span className="text-emerald-400 font-bold">{selectedModel.status.toUpperCase()}</span>
                    </div>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-800/40 border border-slate-700/60 space-y-1.5">
                    <span className="text-slate-400 font-medium block">Supported Damage Classes</span>
                    <div className="flex flex-wrap gap-1">
                      {getModelScope(selectedModel).classes.map((c) => (
                        <span key={c} className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-slate-200">
                          {c}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-800/40 border border-slate-700/60 space-y-2">
                    <span className="text-slate-400 font-medium block">Training Dataset Lineage</span>
                    <p className="text-slate-300 text-[11px] leading-relaxed">
                      {selectedModel.trainingDataset}
                    </p>
                  </div>

                  <div className="grid grid-cols-2 gap-2 text-center font-mono">
                    <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60">
                      <span className="text-[10px] text-slate-400 block">F1 Macro Score</span>
                      <span className="text-base font-bold text-white tabular-nums">
                        {(selectedModel.f1Score * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60">
                      <span className="text-[10px] text-slate-400 block">Single Batch Latency</span>
                      <span className="text-base font-bold text-sky-400 tabular-nums">
                        {selectedModel.inferenceTimeMs} ms
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="rounded-xl bg-slate-900 border border-slate-800 p-8 text-center text-xs text-slate-500">
                Select a model from the registry to inspect specifications.
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'compare' && (
        <div className="rounded-xl bg-slate-900 border border-slate-800 p-5 space-y-4">
          <div className="pb-3 border-b border-slate-800">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">
              Side-by-Side Model Comparison Matrix
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Empirical holdout test metrics, asset routing scope, supported defect classes, and operational status across registered models
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-mono text-[11px]">
                  <th className="py-2.5 px-3">Model / Version</th>
                  <th className="py-2.5 px-3">Task & Asset Scope</th>
                  <th className="py-2.5 px-3">Classes Supported</th>
                  <th className="py-2.5 px-3">Primary Metric</th>
                  <th className="py-2.5 px-3">F1 / Dice</th>
                  <th className="py-2.5 px-3">Latency</th>
                  <th className="py-2.5 px-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {models.map((m) => {
                  const scope = getModelScope(m);
                  const primaryLabel = m.task.includes('Binary')
                    ? `Acc ${formatMetricPct(m.mAP50)}%`
                    : m.task.includes('Segmentation')
                    ? `mIoU ${formatMetricPct(m.mAP50)}%`
                    : `mAP@50 ${formatMetricPct(m.mAP50)}%`;
                  return (
                    <tr key={m.id} className="hover:bg-slate-800/30">
                      <td className="py-2.5 px-3">
                        <div className="font-bold text-white">{m.name}</div>
                        <div className="text-[10px] font-mono text-slate-400">{m.version} · {scope.dims}</div>
                      </td>
                      <td className="py-2.5 px-3">
                        <div className="text-sky-300 font-medium">{m.task}</div>
                        <div className="text-[10px] text-slate-400">{scope.assets}</div>
                      </td>
                      <td className="py-2.5 px-3 text-[10px] font-mono text-slate-300">{scope.classes.join(', ')}</td>
                      <td className="py-2.5 px-3 font-mono text-sky-400 font-semibold">{primaryLabel}</td>
                      <td className="py-2.5 px-3 font-mono text-emerald-400">
                        {m.diceScore > 0 ? `Dice ${formatMetricPct(m.diceScore)}%` : `F1 ${formatMetricPct(m.f1Score)}%`}
                      </td>
                      <td className="py-2.5 px-3 font-mono text-slate-300">{m.inferenceTimeMs} ms</td>
                      <td className="py-2.5 px-3 font-mono font-bold text-white">{m.status}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {activeTab === 'datasets' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {datasets.map((ds) => (
            <div
              key={ds.id}
              className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-3"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="p-2 bg-sky-500/10 rounded-lg text-sky-400">
                    <Database className="w-4 h-4" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-white">{ds.name}</h3>
                    <div className="text-[11px] text-slate-400">{ds.domain}</div>
                  </div>
                </div>
                <span className="text-xs font-mono font-bold text-sky-400 bg-slate-800 px-2 py-0.5 rounded tabular-nums">
                  {ds.totalImages.toLocaleString()} images
                </span>
              </div>

              <div className="p-3 rounded-lg bg-slate-800/40 border border-slate-700/60 text-xs space-y-1.5 font-mono">
                <div className="flex justify-between">
                  <span className="text-slate-400">Annotation Format:</span>
                  <span className="text-white text-right">{ds.annotationType}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Train/Val/Test Split:</span>
                  <span className="text-white">{ds.splitRatio}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">License:</span>
                  <span className="text-slate-300">{ds.license}</span>
                </div>
              </div>

              <div>
                <div className="text-[11px] text-slate-400 mb-1">Target Defect Classes:</div>
                <div className="flex flex-wrap gap-1.5">
                  {ds.defectClasses.map((cls, idx) => (
                    <span
                      key={idx}
                      className="text-[10px] font-mono text-slate-300 bg-slate-800/80 px-2 py-0.5 rounded border border-slate-700/70"
                    >
                      {cls}
                    </span>
                  ))}
                </div>
              </div>

              <div className="text-xs text-slate-400 pt-1">
                <span className="text-slate-500 font-medium">Optimal Task: </span>
                {ds.suitability}
              </div>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'confusion' && (
        <div className="space-y-6">
          {/* Improved ResNet18 Classifier Confusion Matrix from real SDNET2018 holdout test evaluation */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-800">
              <div>
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                  ResNet18 Advanced Crack Classifier (SDNET2018 Holdout Test Partition)
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Model: {evalReport?.models?.resnet_crack_classifier?.name || 'InfraScan-ResNet18-Residual-Classifier-v3.0'} · Evaluated Samples N={evalReport?.models?.resnet_crack_classifier?.metrics?.test_samples_evaluated || 8417}
                </p>
              </div>
              <div className="flex items-center gap-3 font-mono text-xs">
                <span className="text-emerald-400">
                  Accuracy: {((evalReport?.models?.resnet_crack_classifier?.metrics?.accuracy ?? 0.9038) * 100).toFixed(2)}%
                </span>
                <span className="text-sky-400">
                  Crack F1: {((evalReport?.models?.resnet_crack_classifier?.metrics?.f1 ?? 0.7024) * 100).toFixed(2)}%
                </span>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-center text-xs border-collapse">
                <thead>
                  <tr className="text-slate-400 font-mono text-[11px]">
                    <th className="p-2.5 text-left">Ground Truth \ Predicted</th>
                    <th className="p-2.5">Predicted Sound (Negative)</th>
                    <th className="p-2.5">Predicted Cracked (Positive)</th>
                    <th className="p-2.5">Total Class Count</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800 font-mono">
                  <tr>
                    <td className="p-3 text-left font-sans font-semibold text-slate-300">
                      Sound Concrete Substrate
                    </td>
                    <td className="p-3 bg-emerald-950/60 text-emerald-300 font-bold">
                      {evalReport?.models?.resnet_crack_classifier?.metrics?.confusion_matrix?.[0]?.[0] ?? 6651} (TN)
                    </td>
                    <td className="p-3 text-amber-300">
                      {evalReport?.models?.resnet_crack_classifier?.metrics?.confusion_matrix?.[0]?.[1] ?? 492} (FP)
                    </td>
                    <td className="p-3 text-slate-400">
                      {(evalReport?.models?.resnet_crack_classifier?.metrics?.confusion_matrix?.[0]?.[0] ?? 6651) +
                        (evalReport?.models?.resnet_crack_classifier?.metrics?.confusion_matrix?.[0]?.[1] ?? 492)}
                    </td>
                  </tr>
                  <tr>
                    <td className="p-3 text-left font-sans font-semibold text-slate-300">
                      Cracked Structural Face
                    </td>
                    <td className="p-3 text-rose-300">
                      {evalReport?.models?.resnet_crack_classifier?.metrics?.confusion_matrix?.[1]?.[0] ?? 318} (FN)
                    </td>
                    <td className="p-3 bg-emerald-950/60 text-emerald-300 font-bold">
                      {evalReport?.models?.resnet_crack_classifier?.metrics?.confusion_matrix?.[1]?.[1] ?? 956} (TP)
                    </td>
                    <td className="p-3 text-slate-400">
                      {(evalReport?.models?.resnet_crack_classifier?.metrics?.confusion_matrix?.[1]?.[0] ?? 318) +
                        (evalReport?.models?.resnet_crack_classifier?.metrics?.confusion_matrix?.[1]?.[1] ?? 956)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 border-t border-slate-800 text-center font-mono">
              <div className="p-2 rounded bg-slate-800/40">
                <span className="text-[10px] text-slate-400 block">Crack Precision</span>
                <span className="text-sm font-bold text-white tabular-nums">
                  {((evalReport?.models?.resnet_crack_classifier?.metrics?.precision ?? 0.6602) * 100).toFixed(2)}%
                </span>
              </div>
              <div className="p-2 rounded bg-slate-800/40">
                <span className="text-[10px] text-slate-400 block">Crack Recall</span>
                <span className="text-sm font-bold text-white tabular-nums">
                  {((evalReport?.models?.resnet_crack_classifier?.metrics?.recall ?? 0.7504) * 100).toFixed(2)}%
                </span>
              </div>
              <div className="p-2 rounded bg-slate-800/40">
                <span className="text-[10px] text-slate-400 block">ROC-AUC</span>
                <span className="text-sm font-bold text-sky-400 tabular-nums">
                  {((evalReport?.models?.resnet_crack_classifier?.metrics?.roc_auc ?? 0.9197) * 100).toFixed(2)}%
                </span>
              </div>
              <div className="p-2 rounded bg-slate-800/40">
                <span className="text-[10px] text-slate-400 block">Holdout Samples</span>
                <span className="text-sm font-bold text-emerald-400 tabular-nums">
                  {evalReport?.models?.resnet_crack_classifier?.metrics?.test_samples_evaluated ?? 8417}
                </span>
              </div>
            </div>
          </div>

          {/* U-Net Segmentation Benchmark */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-800">
              <div>
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                  Pixel-Level Segmentation Benchmark (CrackSeg U-Net)
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Dataset: CrackSeg Multi-Source Benchmark ({evalReport?.models?.unet_segmentation?.metrics?.test_samples_evaluated || 1695} held-out test pairs)
                </p>
              </div>
              <div className="text-xs font-mono text-emerald-400">
                mIoU: {((evalReport?.models?.unet_segmentation?.metrics?.mIoU ?? 0.2871) * 100).toFixed(2)}%
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center font-mono">
              <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60">
                <span className="text-[10px] text-slate-400 block">Mean IoU</span>
                <span className="text-base font-bold text-emerald-400 tabular-nums">
                  {((evalReport?.models?.unet_segmentation?.metrics?.mIoU ?? 0.2871) * 100).toFixed(2)}%
                </span>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60">
                <span className="text-[10px] text-slate-400 block">Pixel Precision</span>
                <span className="text-base font-bold text-white tabular-nums">
                  {((evalReport?.models?.unet_segmentation?.metrics?.precision ?? 0.3512) * 100).toFixed(2)}%
                </span>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60">
                <span className="text-[10px] text-slate-400 block">Pixel Recall</span>
                <span className="text-base font-bold text-white tabular-nums">
                  {((evalReport?.models?.unet_segmentation?.metrics?.recall ?? 0.5094) * 100).toFixed(2)}%
                </span>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60">
                <span className="text-[10px] text-slate-400 block">Dice / F1 Score</span>
                <span className="text-base font-bold text-sky-400 tabular-nums">
                  {((evalReport?.models?.unet_segmentation?.metrics?.f1 ?? 0.4158) * 100).toFixed(2)}%
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'training' && (
        <div className="rounded-xl bg-slate-900 border border-slate-800 p-6 space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-4 border-b border-slate-800">
            <div>
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Activity className="w-5 h-5 text-sky-400" />
                <span>PyTorch ResNet18, U-Net & YOLOv8 Training History</span>
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Empirical training convergence & validation progression loaded from SQLite training logs and evaluation reports
              </p>
            </div>
            <div className="text-xs font-mono text-emerald-400 bg-emerald-950/60 px-2.5 py-1 rounded border border-emerald-800/60">
              Active Checkpoints: resnet18_sdnet_production.pth | crackseg_unet_production.pth
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/60 text-center">
              <span className="text-xs text-slate-400 block mb-1">Primary Classifier</span>
              <span className="text-sm font-bold text-white">ResNet18 v3.0.1</span>
            </div>
            <div className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/60 text-center">
              <span className="text-xs text-slate-400 block mb-1">Holdout Test Accuracy</span>
              <span className="text-sm font-bold text-sky-400 font-mono">
                {((evalReport?.models?.resnet_crack_classifier?.metrics?.accuracy ?? 0.9038) * 100).toFixed(2)}%
              </span>
            </div>
            <div className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/60 text-center">
              <span className="text-xs text-slate-400 block mb-1">Crack F1-Score</span>
              <span className="text-sm font-bold text-emerald-400 font-mono">
                {((evalReport?.models?.resnet_crack_classifier?.metrics?.f1 ?? 0.7024) * 100).toFixed(2)}%
              </span>
            </div>
            <div className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/60 text-center">
              <span className="text-xs text-slate-400 block mb-1">Baseline Rollback Acc</span>
              <span className="text-sm font-bold text-amber-400 font-mono">
                {((evalReport?.models?.sdnet_crack_classifier?.metrics?.accuracy ?? 0.7469) * 100).toFixed(2)}%
              </span>
            </div>
          </div>

          <div className="space-y-3">
            <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
              Epoch Loss & Metric Progression Log
            </h4>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 font-mono">
                    <th className="py-2.5 px-3">Model / Run</th>
                    <th className="py-2.5 px-3">Epoch</th>
                    <th className="py-2.5 px-3">Train Loss</th>
                    <th className="py-2.5 px-3">Val Loss</th>
                    <th className="py-2.5 px-3">Validation Metric</th>
                    <th className="py-2.5 px-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {trainingLogs.length > 0 ? (
                    trainingLogs.map((log: any, idx: number) => (
                      <tr key={`${log.model_key || 'run'}-${log.epoch}-${idx}`} className="hover:bg-slate-800/30">
                        <td className="py-2 px-3 text-sky-400">{log.model_key || 'resnet18-classifier'}</td>
                        <td className="py-2 px-3 text-white">Epoch {log.epoch}</td>
                        <td className="py-2 px-3 text-slate-300">{log.train_loss}</td>
                        <td className="py-2 px-3 text-slate-300">{log.val_loss}</td>
                        <td className="py-2 px-3 text-emerald-400 font-semibold">{log.metric_score ?? log.mIoU}</td>
                        <td className="py-2 px-3 text-emerald-400">Logged</td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={6} className="py-4 text-center text-slate-500">
                        No training logs available
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
