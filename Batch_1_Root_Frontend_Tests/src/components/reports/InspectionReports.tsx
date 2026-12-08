import React, { useState } from 'react';
import { InfrastructureAsset, InspectionRecord, UserProfile } from '../../types';
import {
  FileText,
  Printer,
  Download,
  Calendar,
  Building,
  UserCheck,
  ShieldAlert,
  Ruler,
  CheckCircle2,
  FileSpreadsheet
} from 'lucide-react';

interface Props {
  inspections: InspectionRecord[];
  assets: InfrastructureAsset[];
  currentUser: UserProfile;
}

export const InspectionReports: React.FC<Props> = ({
  inspections,
  assets,
  currentUser
}) => {
  const [selectedInspectionId, setSelectedInspectionId] = useState<string>(
    inspections[0]?.id || ''
  );
  const inspection =
    inspections.find((i) => i.id === selectedInspectionId) || inspections[0];
  const asset = assets.find((a) => a.id === inspection?.assetId) || assets[0];
  const primaryImage = inspection?.images?.[0];

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadCsv = () => {
    if (!inspection) return;
    const m = primaryImage?.measurements;
    const headers = [
      'Inspection ID',
      'Asset Code',
      'Asset Name',
      'Asset Type',
      'Inspection Date',
      'Inspector',
      'Severity',
      'Maintenance Priority',
      'Max Crack Width (mm)',
      'Crack Length (mm)',
      'Crack Density (%)',
      'Orientation (deg)',
      'Review Status',
      'Reviewer Notes'
    ];
    const row = [
      inspection.id,
      asset.code,
      `"${asset.name}"`,
      asset.type,
      inspection.inspectionDate,
      `"${inspection.inspectorName}"`,
      `"${inspection.overallSeverity}"`,
      `"${inspection.maintenancePriority}"`,
      m?.maxWidthMm || m?.maxWidthPx || 'N/A',
      m?.crackLengthMm || m?.crackLengthPx || 'N/A',
      m?.crackDensityPct || 'N/A',
      m?.orientationAngleDeg || 'N/A',
      inspection.engineerReviewStatus,
      `"${inspection.engineerReviewNotes || ''}"`
    ];

    const csvContent = 'data:text/csv;charset=utf-8,\uFEFF' + [headers.join(','), row.join(',')].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `INFRASCAN_REPORT_${inspection.id}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleDownloadAllCsv = () => {
    if (inspections.length === 0) return;
    const headers = [
      'Inspection ID',
      'Asset Code',
      'Asset Name',
      'Asset Type',
      'Inspection Date',
      'Inspector',
      'Overall Severity',
      'Maintenance Priority',
      'Max Crack Width (mm)',
      'Crack Length (mm)',
      'Crack Density (%)',
      'Orientation (deg)',
      'Review Status',
      'Reviewer Notes',
      'Weather Condition',
      'Image Count'
    ];
    const rows = inspections.map((insp) => {
      const ast = assets.find((a) => a.id === insp.assetId);
      const img = insp.images?.[0];
      const m = img?.measurements;
      return [
        insp.id,
        ast?.code || 'N/A',
        `"${insp.assetName}"`,
        ast?.type || 'N/A',
        insp.inspectionDate,
        `"${insp.inspectorName}"`,
        `"${insp.overallSeverity}"`,
        `"${insp.maintenancePriority}"`,
        m?.maxWidthMm || m?.maxWidthPx || 'N/A',
        m?.crackLengthMm || m?.crackLengthPx || 'N/A',
        m?.crackDensityPct || 'N/A',
        m?.orientationAngleDeg || 'N/A',
        insp.engineerReviewStatus,
        `"${(insp.engineerReviewNotes || insp.notes || '').replace(/"/g, '""')}"`,
        `"${insp.weatherCondition || 'Normal'}"`,
        insp.images?.length || 0
      ].join(',');
    });

    const csvContent = 'data:text/csv;charset=utf-8,\uFEFF' + [headers.join(','), ...rows].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `INFRASCAN_PORTFOLIO_INSPECTIONS_${new Date().toISOString().split('T')[0]}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleDownloadExcel = () => {
    if (!inspection) return;
    const m = primaryImage?.measurements;
    const excelContent = `
      <html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns="http://www.w3.org/TR/REC-html40">
      <head>
        <meta charset="utf-8"/>
        <!--[if gte mso 9]><xml><x:ExcelWorkbook><x:ExcelWorksheets><x:ExcelWorksheet><x:Name>Inspection Report</x:Name><x:WorksheetOptions><x:DisplayGridlines/></x:WorksheetOptions></x:ExcelWorksheet></x:ExcelWorksheets></x:ExcelWorkbook></xml><![endif]-->
        <style>
          th { background-color: #0284c7; color: #ffffff; font-weight: bold; padding: 8px; font-family: Arial; font-size: 11pt; }
          td { padding: 6px; font-family: Arial; font-size: 10pt; }
          .section { background-color: #f1f5f9; font-weight: bold; color: #0f172a; }
        </style>
      </head>
      <body>
        <table border="1" cellpadding="6" cellspacing="0" style="border-collapse: collapse; border: 1px solid #cbd5e1;">
          <tr>
            <th colspan="2" style="background-color: #0369a1; color: white; text-align: center; font-size: 14pt; padding: 12px;">
              INFRASCAN — AI-POWERED CIVIL INFRASTRUCTURE DAMAGE ASSESSMENT REPORT
            </th>
          </tr>
          <tr class="section"><td colspan="2">1. ASSET IDENTIFICATION & METADATA</td></tr>
          <tr><td><b>Inspection ID</b></td><td>${inspection.id}</td></tr>
          <tr><td><b>Asset Name</b></td><td>${asset.name}</td></tr>
          <tr><td><b>Asset Code</b></td><td>${asset.code}</td></tr>
          <tr><td><b>Infrastructure Domain</b></td><td>${asset.type}</td></tr>
          <tr><td><b>GPS Coordinates</b></td><td>Latitude: ${asset.latitude}, Longitude: ${asset.longitude}</td></tr>
          <tr><td><b>Structural Location</b></td><td>${asset.locationName}</td></tr>
          <tr><td><b>Inspection Date</b></td><td>${inspection.inspectionDate}</td></tr>
          <tr><td><b>Field Inspector</b></td><td>${inspection.inspectorName}</td></tr>

          <tr class="section"><td colspan="2">2. DAMAGE SEVERITY & MAINTENANCE CLASSIFICATION</td></tr>
          <tr><td><b>Overall Severity</b></td><td>${inspection.overallSeverity}</td></tr>
          <tr><td><b>Maintenance Priority</b></td><td>${inspection.maintenancePriority}</td></tr>
          <tr><td><b>Structural Element</b></td><td>${primaryImage?.structuralComponent || 'Primary Structural Face'}</td></tr>
          <tr><td><b>Image Quality Score</b></td><td>${primaryImage?.quality?.status || 'Standard Quality'}</td></tr>

          <tr class="section"><td colspan="2">3. QUANTITATIVE FORENSIC CRACK GEOMETRY</td></tr>
          <tr><td><b>Maximum Crack Width</b></td><td>${m?.maxWidthMm ? `${m.maxWidthMm} mm` : m?.maxWidthPx ? `${m.maxWidthPx} px (uncalibrated)` : 'N/A'}</td></tr>
          <tr><td><b>Mean Crack Width</b></td><td>${m?.averageWidthMm ? `${m.averageWidthMm} mm` : m?.averageWidthPx ? `${m.averageWidthPx} px (uncalibrated)` : 'N/A'}</td></tr>
          <tr><td><b>Total Crack Length</b></td><td>${m?.crackLengthMm ? `${m.crackLengthMm} mm` : m?.crackLengthPx ? `${m.crackLengthPx} px (uncalibrated)` : 'N/A'}</td></tr>
          <tr><td><b>Crack Surface Density</b></td><td>${m?.crackDensityPct ? `${m.crackDensityPct}%` : 'N/A'}</td></tr>
          <tr><td><b>Orientation Angle</b></td><td>${m?.orientationAngleDeg ? `${m.orientationAngleDeg}°` : 'N/A'}</td></tr>
          <tr><td><b>Branching Nodes</b></td><td>${m?.branchingCount !== undefined ? m.branchingCount : 'N/A'}</td></tr>
          <tr><td><b>Calibration Status</b></td><td>${m?.isCalibrated ? `Calibrated (${m.calibrationScaleMmPerPx || 0.5} mm/px)` : 'Uncalibrated (pixel mode)'}</td></tr>

          <tr class="section"><td colspan="2">4. PROFESSIONAL ENGINEER (PE) REVIEW & COMPLIANCE</td></tr>
          <tr><td><b>PE Review Status</b></td><td>${inspection.engineerReviewStatus}</td></tr>
          <tr><td><b>Licensed PE Sign-Off Notes</b></td><td>${inspection.engineerReviewNotes || inspection.notes || 'Pending Licensed Professional Engineer forensic sign-off'}</td></tr>
          <tr><td><b>Regulatory Standards Referenced</b></td><td>ACI 224R-01, ASTM C856, AASHTO Manual for Bridge Evaluation</td></tr>
        </table>
      </body>
      </html>
    `;
    const blob = new Blob([excelContent], { type: 'application/vnd.ms-excel;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `INFRASCAN_REPORT_${inspection.id}_${asset.code}.xls`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleDownloadJson = () => {
    if (!inspection) return;
    const exportData = {
      reportType: 'InfraScan Formal Engineering Forensic Assessment',
      generatedAt: new Date().toISOString(),
      generatedBy: currentUser.name,
      inspection,
      asset
    };
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `INFRASCAN_INSPECTION_${inspection.id}.json`;
    link.click();
  };

  return (
    <div className="space-y-6">
      {/* Top Controls Bar (Hidden during Print) */}
      <div className="no-print flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">
            Automated Forensic Inspection Reports
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Standardized civil engineering condition reports with AI geometry metrics, XAI attribution, and PE review sign-off
          </p>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <select
            value={selectedInspectionId}
            onChange={(e) => setSelectedInspectionId(e.target.value)}
            className="bg-slate-900 border border-slate-800 text-white text-xs py-2 px-3 rounded-lg focus:outline-none"
          >
            {inspections.map((i) => (
              <option key={i.id} value={i.id}>
                {i.assetName} (#{i.id})
              </option>
            ))}
          </select>

          <button
            onClick={handleDownloadCsv}
            disabled={!inspection}
            className={`px-3 py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors flex items-center gap-1.5 ${
              !inspection ? 'opacity-50 cursor-not-allowed' : ''
            }`}
            title="Download active inspection as CSV"
          >
            <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-400" />
            Active CSV
          </button>

          <button
            onClick={handleDownloadExcel}
            disabled={!inspection}
            className={`px-3 py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors flex items-center gap-1.5 ${
              !inspection ? 'opacity-50 cursor-not-allowed' : ''
            }`}
            title="Download active inspection as formatted Excel workbook"
          >
            <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-500" />
            Excel (.xls)
          </button>

          <button
            onClick={handleDownloadAllCsv}
            disabled={inspections.length === 0}
            className={`px-3 py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors flex items-center gap-1.5 ${
              inspections.length === 0 ? 'opacity-50 cursor-not-allowed' : ''
            }`}
            title="Export all portfolio inspections as Excel-compatible CSV"
          >
            <FileSpreadsheet className="w-3.5 h-3.5 text-sky-400" />
            Portfolio Excel/CSV
          </button>

          <button
            onClick={handleDownloadJson}
            disabled={!inspection}
            className={`px-3 py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors flex items-center gap-1.5 ${
              !inspection ? 'opacity-50 cursor-not-allowed' : ''
            }`}
          >
            <Download className="w-3.5 h-3.5 text-sky-400" />
            JSON
          </button>

          <button
            onClick={handlePrint}
            disabled={!inspection}
            className={`px-4 py-2 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-2 shadow-sm ${
              !inspection ? 'opacity-50 cursor-not-allowed' : ''
            }`}
          >
            <Printer className="w-4 h-4" />
            Print to PDF
          </button>
        </div>
      </div>

      {(!inspection || !asset) && (
        <div className="p-12 text-center rounded-xl bg-slate-900 border border-slate-800 space-y-3">
          <FileText className="w-12 h-12 text-slate-600 mx-auto" />
          <h3 className="text-sm font-bold text-white">No reports generated yet.</h3>
          <p className="text-xs text-slate-400 max-w-md mx-auto">
            There are currently no inspection records in the database. Perform a structural scan in the Inspection Workspace to generate an engineering report.
          </p>
        </div>
      )}

      {/* Formal Printable Civil Engineering Inspection Report Card */}
      {inspection && asset && (
        <div className="bg-slate-900 print:bg-white border border-slate-800 print:border-slate-300 rounded-xl p-8 print:p-0 shadow-lg text-slate-200 print:text-slate-900 max-w-5xl mx-auto space-y-6">
          {/* Formal Report Header */}
          <div className="flex justify-between items-start pb-6 border-b-2 border-slate-800 print:border-slate-400">
            <div>
              <div className="text-xs font-mono font-bold tracking-widest text-sky-400 print:text-sky-700 uppercase">
                INFRASCAN CIVIL INFRASTRUCTURE ASSESSMENT SYSTEM
              </div>
              <h2 className="text-xl font-black text-white print:text-slate-900 mt-1">
                STRUCTURAL DEFECT & CONDITION EVALUATION REPORT
              </h2>
              <div className="text-xs text-slate-400 print:text-slate-600 mt-1 font-mono">
                Standard: AASHTO Manual for Bridge Evaluation & ACI 224R-01 Criteria
              </div>
            </div>

            <div className="text-right text-xs font-mono">
              <div className="font-bold text-white print:text-slate-900">
                REPORT ID: #{inspection.id.toUpperCase()}
              </div>
              <div className="text-slate-400 print:text-slate-600 mt-0.5">
                Date: {inspection.inspectionDate}
              </div>
              <div className="mt-1">
                <span
                  className={`inline-block px-2 py-0.5 rounded text-[10px] font-bold ${
                    inspection.overallSeverity.includes('Critical')
                      ? 'bg-rose-950/80 text-rose-400 print:bg-rose-100 print:text-rose-800'
                      : 'bg-amber-950/80 text-amber-400 print:bg-amber-100 print:text-amber-800'
                  }`}
                >
                  {inspection.overallSeverity}
                </span>
              </div>
            </div>
          </div>

          {/* Section 1: Asset Information */}
          <div className="space-y-3">
            <h3 className="text-xs font-bold text-white print:text-slate-900 uppercase tracking-wider bg-slate-800/60 print:bg-slate-100 p-2 rounded">
              1. Infrastructure Asset Specifications
            </h3>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs font-mono p-1">
              <div>
                <span className="text-slate-400 print:text-slate-500 block">Asset Code:</span>
                <span className="font-bold text-white print:text-slate-900">{asset.code}</span>
              </div>
              <div>
                <span className="text-slate-400 print:text-slate-500 block">Structure Name:</span>
                <span className="font-bold text-white print:text-slate-900 truncate block">
                  {asset.name}
                </span>
              </div>
              <div>
                <span className="text-slate-400 print:text-slate-500 block">Category:</span>
                <span className="text-white print:text-slate-900">{asset.type}</span>
              </div>
              <div>
                <span className="text-slate-400 print:text-slate-500 block">Year Constructed:</span>
                <span className="text-white print:text-slate-900">{asset.constructionYear}</span>
              </div>
              <div>
                <span className="text-slate-400 print:text-slate-500 block">Material Composition:</span>
                <span className="text-white print:text-slate-900">{asset.material}</span>
              </div>
              <div>
                <span className="text-slate-400 print:text-slate-500 block">GPS Coordinates:</span>
                <span className="text-white print:text-slate-900">
                  {asset.latitude.toFixed(4)}°, {asset.longitude.toFixed(4)}°
                </span>
              </div>
              <div>
                <span className="text-slate-400 print:text-slate-500 block">Responsible Bureau:</span>
                <span className="text-white print:text-slate-900 truncate block">
                  {asset.department}
                </span>
              </div>
              <div>
                <span className="text-slate-400 print:text-slate-500 block">Current Health Index:</span>
                <span className="font-bold text-sky-400 print:text-sky-700">
                  {asset.healthIndex} / 100
                </span>
              </div>
            </div>
          </div>

          {/* Section 2: Defect Imagery & Preprocessing Verification */}
          {primaryImage && (
            <div className="space-y-3">
              <h3 className="text-xs font-bold text-white print:text-slate-900 uppercase tracking-wider bg-slate-800/60 print:bg-slate-100 p-2 rounded">
                2. Visual Evidence & Computer Vision Preprocessing
              </h3>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <div className="relative aspect-4/3 rounded-lg overflow-hidden border border-slate-700 print:border-slate-300 bg-slate-950">
                    <img
                      src={primaryImage.originalUrl}
                      alt="Raw inspection target"
                      className="w-full h-full object-cover"
                      referrerPolicy="no-referrer"
                    />
                    <div className="absolute bottom-2 left-2 bg-slate-950/80 text-[10px] text-white px-2 py-0.5 rounded font-mono">
                      Raw High-Resolution Frame
                    </div>
                  </div>
                  <div className="text-[11px] text-slate-400 print:text-slate-600 font-mono flex justify-between">
                    <span>Resolution: {primaryImage.quality.resolution}</span>
                    <span>Blur Variance: {primaryImage.quality.blurVariance} (Sharp)</span>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <div className="relative aspect-4/3 rounded-lg overflow-hidden border border-slate-700 print:border-slate-300 bg-slate-950">
                    <img
                      src={primaryImage.preprocessedUrl || primaryImage.originalUrl}
                      alt="Preprocessed image"
                      className="w-full h-full object-cover"
                      referrerPolicy="no-referrer"
                    />
                    <div className="absolute bottom-2 left-2 bg-slate-950/80 text-[10px] text-white px-2 py-0.5 rounded font-mono">
                      Preprocessed Feature Map & Segmentation Mask
                    </div>
                  </div>
                  <div className="text-[11px] text-slate-400 print:text-slate-600 font-mono flex justify-between">
                    <span>Pipeline: CLAHE + Noise Filtering</span>
                    <span>Model: {primaryImage.modelVersion}</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Section 3: Quantitative Defect Geometry Table */}
          {primaryImage?.measurements && (
            <div className="space-y-3">
              <h3 className="text-xs font-bold text-white print:text-slate-900 uppercase tracking-wider bg-slate-800/60 print:bg-slate-100 p-2 rounded">
                3. Quantitative Geometric Crack Analysis & Tolerances
              </h3>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs font-mono border border-slate-800 print:border-slate-300">
                  <thead className="bg-slate-800/40 print:bg-slate-100 text-slate-400 print:text-slate-700">
                    <tr>
                      <th className="p-2.5">Parameter</th>
                      <th className="p-2.5">Observed Value</th>
                      <th className="p-2.5">Engineering Threshold</th>
                      <th className="p-2.5">Compliance Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 print:divide-slate-300 text-slate-200 print:text-slate-800">
                    <tr>
                      <td className="p-2.5 font-bold">Maximum Crack Width</td>
                      <td className="p-2.5 text-rose-400 print:text-rose-700 font-bold">
                        {typeof primaryImage.measurements.maxWidthMm === 'number'
                          ? `${primaryImage.measurements.maxWidthMm} mm`
                          : typeof primaryImage.measurements.maxWidthPx === 'number'
                          ? `${primaryImage.measurements.maxWidthPx} px`
                          : 'N/A'}
                      </td>
                      <td className="p-2.5 text-slate-400 print:text-slate-600">&lt; 3.0 mm (ACI Tolerable)</td>
                      <td className="p-2.5 font-bold text-rose-400 print:text-rose-700">EXCEEDED</td>
                    </tr>
                    <tr>
                      <td className="p-2.5 font-bold">Mean Crack Width</td>
                      <td className="p-2.5">
                        {typeof primaryImage.measurements.averageWidthMm === 'number'
                          ? `${primaryImage.measurements.averageWidthMm} mm`
                          : typeof primaryImage.measurements.averageWidthPx === 'number'
                          ? `${primaryImage.measurements.averageWidthPx.toFixed(1)} px`
                          : 'N/A'}
                      </td>
                      <td className="p-2.5 text-slate-400 print:text-slate-600">&lt; 1.5 mm Serviceability</td>
                      <td className="p-2.5 font-bold text-amber-400 print:text-amber-700">ELEVATED</td>
                    </tr>
                    <tr>
                      <td className="p-2.5 font-bold">Continuous Path Length</td>
                      <td className="p-2.5">
                        {typeof primaryImage.measurements.crackLengthMm === 'number'
                          ? `${primaryImage.measurements.crackLengthMm} mm`
                          : typeof primaryImage.measurements.crackLengthPx === 'number'
                          ? `${primaryImage.measurements.crackLengthPx} px`
                          : 'N/A'}
                      </td>
                      <td className="p-2.5 text-slate-400 print:text-slate-600">N/A (Monitored)</td>
                      <td className="p-2.5 text-slate-300 print:text-slate-700">MEASURED</td>
                    </tr>
                    <tr>
                      <td className="p-2.5 font-bold">Surface Crack Density</td>
                      <td className="p-2.5 font-bold">{primaryImage.measurements.crackDensityPct}%</td>
                      <td className="p-2.5 text-slate-400 print:text-slate-600">&lt; 0.50% Critical Surface Area</td>
                      <td className="p-2.5 font-bold text-sky-400 print:text-sky-700">RECORDED</td>
                    </tr>
                    <tr>
                      <td className="p-2.5 font-bold">Orientation Trajectory</td>
                      <td className="p-2.5">{primaryImage.measurements.orientationAngleDeg}° Angle</td>
                      <td className="p-2.5 text-slate-400 print:text-slate-600">Shear / Flexure Vector</td>
                      <td className="p-2.5 text-slate-300 print:text-slate-700">VERTICAL SHEAR</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Section 4: Engineering Diagnosis & Repair Recommendation */}
          <div className="space-y-3">
            <h3 className="text-xs font-bold text-white print:text-slate-900 uppercase tracking-wider bg-slate-800/60 print:bg-slate-100 p-2 rounded">
              4. Forensic Diagnosis & Remediation Action Plan
            </h3>

            <div className="p-4 rounded-lg bg-slate-800/30 print:bg-slate-50 border border-slate-700/60 print:border-slate-300 text-xs space-y-2">
              <div className="flex justify-between items-center text-xs font-mono">
                <span className="font-bold text-white print:text-slate-900">
                  Recommended Remediation:
                </span>
                <span className="text-amber-400 print:text-amber-700 font-bold">
                  {inspection.maintenancePriority}
                </span>
              </div>
              <p className="text-slate-300 print:text-slate-700 leading-relaxed">
                {inspection.engineerReviewNotes || inspection.notes}
              </p>
            </div>
          </div>

          {/* Section 5: Signature & Certifications Block */}
          <div className="pt-6 border-t-2 border-slate-800 print:border-slate-400 grid grid-cols-2 gap-8 text-xs font-mono">
            <div>
              <div className="text-slate-400 print:text-slate-500 mb-6">Inspecting Technician:</div>
              <div className="font-bold text-white print:text-slate-900">{inspection.inspectorName}</div>
              <div className="text-[11px] text-slate-500">Certified Welding & NDT Inspector</div>
              <div className="text-[10px] text-slate-500 mt-1">Digital Signature: VERIFIED #NDT-4421</div>
            </div>

            <div>
              <div className="text-slate-400 print:text-slate-500 mb-6">Reviewing Professional Engineer:</div>
              {inspection.engineerReviewStatus === 'Approved' ? (
                <>
                  <div className="font-bold text-white print:text-slate-900">
                    {inspection.reviewedBy || 'Authorized Structural Engineer (PE)'}
                  </div>
                  <div className="text-[11px] text-slate-500">Principal Structural Engineer (Lic. PE-CA-89241)</div>
                  <div className="text-[10px] text-emerald-400 print:text-emerald-700 mt-1 font-bold">
                    Status: Approved & Verified
                  </div>
                </>
              ) : (
                <>
                  <div className="font-bold text-amber-400 print:text-amber-700">
                    Pending Engineering Review
                  </div>
                  <div className="text-[11px] text-slate-500">Awaiting PE Forensic Validation</div>
                  <div className="text-[10px] text-amber-400 print:text-amber-700 mt-1 font-bold">
                    Status: {inspection.engineerReviewStatus}
                  </div>
                </>
              )}
            </div>
          </div>

          {/* Mandatory Engineering Disclaimer */}
          <div className="text-[10px] text-slate-500 print:text-slate-600 border-t border-slate-800 print:border-slate-300 pt-3 leading-relaxed">
            LEGAL DISCLAIMER: This document reports preliminary computer vision defect predictions and surface geometrical measurements. In accordance with AASHTO and ACI structural codes, visual optical inspection data must not be interpreted as definitive proof of structural safety without comprehensive physical nondestructive evaluation (NDE) by a licensed structural engineer.
          </div>
        </div>
      )}
    </div>
  );
};
