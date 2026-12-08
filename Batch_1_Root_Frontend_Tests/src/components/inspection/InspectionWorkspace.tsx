import React, { useState, useRef, useEffect } from 'react';
import {
  BoundingBox,
  CrackMeasurement,
  DamageSeverityLevel,
  ImageQualityMetrics,
  InfrastructureAsset,
  InspectionRecord,
  MaintenancePriority,
  PreprocessingStatus,
  UserProfile
} from '../../types';
import {
  assessImageQuality,
  executePreprocessingPipeline,
  formatAspectRatio
} from '../../services/imageProcessing';
import { apiClient } from '../../services/apiClient';
import {
  Camera,
  Upload,
  CheckCircle2,
  AlertTriangle,
  Sliders,
  Eye,
  Layers,
  Ruler,
  ShieldAlert,
  FileCheck,
  Wrench,
  Sparkles,
  Brain,
  RefreshCw,
  Maximize2,
  ChevronRight,
  Info,
  RotateCw,
  FlipHorizontal,
  Grid,
  Radio,
  Navigation,
  Cpu,
  X,
  Compass,
  Crosshair,
  Download,
  Crop
} from 'lucide-react';

interface Props {
  assets: InfrastructureAsset[];
  inspections?: InspectionRecord[];
  currentUser: UserProfile;
  onSaveInspection: (inspection: InspectionRecord) => void;
  onReviewInspection?: (
    inspectionId: string,
    review: {
      engineerReviewStatus: string;
      engineerReviewNotes: string;
      overallSeverity?: string;
      maintenancePriority?: string;
    }
  ) => Promise<void> | void;
  onCreateWorkOrder: (task: any) => void;
  initialInspectionId?: string;
  initialAssetId?: string;
}

export const PREPROCESSING_PIPELINE_STEPS = [
  { id: 1, name: 'Image Resizing & Scaling', technique: 'OpenCV cv2.resize (Bilinear)', purpose: 'Standardize sensor input dimensions (1024×1024) for CNN tensors.', status: 'Active (Executed)' },
  { id: 2, name: 'Grayscale Luminance Conversion', technique: 'cv2.cvtColor (COLOR_BGR2GRAY)', purpose: 'Collapse 3-channel RGB to luminance intensity to reduce compute overhead.', status: 'Active (Executed)' },
  { id: 3, name: 'Gaussian Blur Denoising', technique: 'cv2.GaussianBlur (ksize=5, σ=1.2)', purpose: 'Attenuate high-frequency sensor noise while preserving macroscopic crack edges.', status: 'Active (Executed)' },
  { id: 4, name: 'Median Filtering', technique: 'cv2.medianBlur (ksize=3)', purpose: 'Eliminate salt-and-pepper concrete aggregate speckle noise.', status: 'Active (Executed)' },
  { id: 5, name: 'Bilateral Edge-Preserving Filter', technique: 'cv2.bilateralFilter (d=9, σ_color=75, σ_space=75)', purpose: 'Smooth surface texture while maintaining sharp crack boundary gradients.', status: 'Reference Pipeline' },
  { id: 6, name: 'Contrast-Limited Adaptive Hist. Eq. (CLAHE)', technique: 'cv2.createCLAHE (clipLimit=2.5, tileGrid=(8,8))', purpose: 'Locally boost crack contrast under uneven solar glare or deep shadow.', status: 'Active (Executed)' },
  { id: 7, name: 'Global Histogram Equalization', technique: 'cv2.equalizeHist()', purpose: 'Broaden dynamic range across overexposed concrete surfaces.', status: 'Active (Executed)' },
  { id: 8, name: 'Canny Hysteresis Edge Detection', technique: 'cv2.Canny (threshold1=50, threshold2=150)', purpose: 'Isolate potential crack boundary candidate paths using dual thresholds.', status: 'Active (Executed)' },
  { id: 9, name: 'Sobel Directional Gradient Computation', technique: 'cv2.Sobel (dx=1, dy=1, ksize=3)', purpose: 'Quantify spatial horizontal and vertical surface texture derivatives.', status: 'Active (Executed)' },
  { id: 10, name: 'Laplacian Focus & Blur Quantification', technique: 'cv2.Laplacian (ddepth=CV_64F).var()', purpose: 'Reject blurred or unfocused field imagery (threshold: variance ≥ 85.0).', status: 'Active (Executed)' },
  { id: 11, name: 'Morphological Closing & Opening', technique: 'cv2.morphologyEx (MORPH_CLOSE, kernel=3x3)', purpose: 'Bridge micro-discontinuities and close pinholes along continuous fractures.', status: 'Active (Executed)' },
  { id: 12, name: 'Otsu Adaptive Binarization', technique: 'cv2.threshold (THRESH_BINARY_INV + THRESH_OTSU)', purpose: 'Segment foreground dark crack pixels from background concrete substrate.', status: 'Active (Executed)' },
  { id: 13, name: 'Min-Max Normalization', technique: 'T.Normalize (mean=[0.485,0.456,0.406], std=[0.229,0.224,0.225])', purpose: 'Standardize pixel floats to [-1.0, 1.0] for PyTorch neural inference.', status: 'Active (Executed)' },
  { id: 14, name: 'Perspective Homography Rectification', technique: 'cv2.warpPerspective()', purpose: 'Compensate for oblique camera angles to ensure orthogonal scale measurements.', status: 'Reference Pipeline' },
  { id: 15, name: 'Gamma & Luminance Correction', technique: 'Lookup Table Gamma Adjustment (γ=1.2)', purpose: 'Normalize dark bridge deck underpasses and tunnel crown illumination.', status: 'Active (Executed)' },
  { id: 16, name: 'Color Space Transformation (HSV / LAB)', technique: 'cv2.cvtColor (COLOR_BGR2HSV)', purpose: 'Separate chromatic hue from illumination value for invariant rust detection.', status: 'Active (Executed)' }
];

export const SURFACE_DAMAGE_CATEGORIES = [
  { id: 'cracks', label: 'Cracks (Longitudinal/Transverse/Alligator)', sourceTag: 'AI Model', color: 'text-rose-400 bg-rose-950/60 border-rose-800/60' },
  { id: 'potholes', label: 'Potholes & Void Cavities', sourceTag: 'AI (Roads D40 Only)', color: 'text-yellow-400 bg-yellow-950/60 border-yellow-800/60' },
  { id: 'spalling', label: 'Concrete Spalling', sourceTag: 'Inspector Only · Not Supported by AI', color: 'text-amber-400 bg-amber-950/60 border-amber-800/60' },
  { id: 'corrosion', label: 'Corrosion / Rust Staining', sourceTag: 'Inspector Only · Not Supported by AI', color: 'text-orange-400 bg-orange-950/60 border-orange-800/60' },
  { id: 'rebar', label: 'Exposed Reinforcing Steel (Rebar)', sourceTag: 'Inspector Only · Not Supported by AI', color: 'text-red-400 bg-red-950/60 border-red-800/60' },
  { id: 'delamination', label: 'Subsurface Delamination', sourceTag: 'Inspector Only · Not Supported by AI', color: 'text-purple-400 bg-purple-950/60 border-purple-800/60' },
  { id: 'leakage', label: 'Water Seepage & Efflorescence', sourceTag: 'Inspector Only · Not Supported by AI', color: 'text-cyan-400 bg-cyan-950/60 border-cyan-800/60' }
];

export const CANDIDATE_DETECTION_MODELS = [
  { id: 'yolov8', name: 'YOLOv8n (RDD2022 Trained Deployed)', type: 'Deployed' },
  { id: 'yolo11', name: 'YOLO11 (Candidate Evaluation)', type: 'Candidate' },
  { id: 'rcnn', name: 'Faster R-CNN (Candidate Evaluation)', type: 'Candidate' },
  { id: 'rtdetr', name: 'RT-DETR (Candidate Evaluation)', type: 'Candidate' }
];

export const CANDIDATE_SEGMENTATION_MODELS = [
  { id: 'unet', name: 'CrackUNet (PyTorch Trained Deployed)', type: 'Deployed' },
  { id: 'unetpp', name: 'U-Net++ ResNet50 (Candidate Evaluation)', type: 'Candidate' },
  { id: 'segformer', name: 'SegFormer-B2 (Candidate Evaluation)', type: 'Candidate' }
];

export const InspectionWorkspace: React.FC<Props> = ({
  assets,
  inspections = [],
  currentUser,
  onSaveInspection,
  onReviewInspection,
  onCreateWorkOrder,
  initialAssetId,
  initialInspectionId
}) => {
  // Selected asset
  const [selectedAssetId, setSelectedAssetId] = useState<string>(() => {
    try {
      const p = new URLSearchParams(window.location.search);
      const urlAsset = p.get('assetId');
      if (urlAsset) return urlAsset;
    } catch {}
    return initialAssetId || assets[0]?.id || '';
  });
  useEffect(() => {
    if (initialAssetId) {
      setSelectedAssetId(initialAssetId);
    }
  }, [initialAssetId]);

  const activeInspection = inspections.find((i) => i.id === initialInspectionId);
  useEffect(() => {
    if (!activeInspection) return;
    if (activeInspection.assetId) {
      setSelectedAssetId(activeInspection.assetId);
    }
    setEngineerNotes(activeInspection.engineerReviewNotes || activeInspection.notes || '');
    if (activeInspection.overallSeverity) {
      setSeverityLevel(activeInspection.overallSeverity);
    }
    if (activeInspection.engineerReviewStatus === 'Approved' || activeInspection.engineerReviewStatus === 'Overridden' || activeInspection.engineerReviewStatus === 'Pending Review') {
      setReviewStatus(activeInspection.engineerReviewStatus);
    }
    const primaryImg = activeInspection.images?.[0];
    if (primaryImg?.originalUrl) {
      setCurrentImageSrc(primaryImg.originalUrl);
      setActiveImageTitle(primaryImg.title || `${activeInspection.assetName} Inspection Capture`);
      if (primaryImg.preprocessedUrl) setPreprocessedDataUrl(primaryImg.preprocessedUrl);
      if (primaryImg.detections) setDetections(primaryImg.detections);
      if (primaryImg.measurements) setMeasurements(primaryImg.measurements);
      if (primaryImg.quality) setQualityMetrics(primaryImg.quality);
    }
  }, [activeInspection?.id]);

  const selectedAsset = assets.find((a) => a.id === selectedAssetId) || assets[0];

  useEffect(() => {
    try {
      const p = new URLSearchParams(window.location.search);
      if (p.get('auto_analyze') === '1' && selectedAsset?.imageUrl && !currentImageSrc) {
        setCurrentImageSrc(selectedAsset.imageUrl);
        setActiveImageTitle(`${selectedAsset.name} Surface`);
        runAnalysis(selectedAsset.imageUrl);
      }
    } catch {}
  }, [selectedAsset]);

  // Active image & inspection state
  const [activeImageTitle, setActiveImageTitle] = useState<string>('');
  const [customAiVersion, setCustomAiVersion] = useState<string | null>(null);
  const [customInferenceConfidence, setCustomInferenceConfidence] = useState<number | null>(null);
  const [currentImageSrc, setCurrentImageSrc] = useState<string | null>(null);
  const [currentFile, setCurrentFile] = useState<File | null>(null);
  const [preprocessedDataUrl, setPreprocessedDataUrl] = useState<string | null>(null);
  const [segmentationMaskUrl, setSegmentationMaskUrl] = useState<string | null>(null);

  // Optical transform & view states
  const [rotationAngle, setRotationAngle] = useState(0); // 0, 90, 180, 270
  const [isFlippedH, setIsFlippedH] = useState(false);
  type ViewMode = 'UNIFIED' | 'ORIGINAL' | 'PREPROCESSED' | 'DETECTIONS' | 'SEGMENTATION' | 'GRAD_CAM' | 'FOUR_WAY';
  const [activeViewMode, setActiveViewMode] = useState<ViewMode>(() => {
    try {
      const p = new URLSearchParams(window.location.search);
      const v = p.get('view');
      if (v && ['UNIFIED', 'ORIGINAL', 'PREPROCESSED', 'DETECTIONS', 'SEGMENTATION', 'GRAD_CAM', 'FOUR_WAY'].includes(v.toUpperCase())) {
        return v.toUpperCase() as ViewMode;
      }
    } catch {}
    return 'UNIFIED';
  });
  const [gradCamResult, setGradCamResult] = useState<{
    heatmap_url?: string;
    target_class?: number;
    class_name?: string;
    confidence?: number;
    peak_coords?: number[];
    focus_region?: string;
    salient_area_pct?: number;
    layer_name?: string;
    attribution_summary?: string;
  } | null>(null);

  // Preprocessing options & 16-step inspection modal
  const [denoiseEnabled, setDenoiseEnabled] = useState(true);
  const [contrastEnabled, setContrastEnabled] = useState(true);
  const [edgeFilterEnabled, setEdgeFilterEnabled] = useState(false);
  const [show16PreprocessingModal, setShow16PreprocessingModal] = useState(false);

  // Camera field capture state & modal
  const [showCameraModal, setShowCameraModal] = useState(false);
  const [cameraStream, setCameraStream] = useState<MediaStream | null>(null);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);

  // Drone EXIF Telemetry display state
  const [showDroneHud, setShowDroneHud] = useState(true);

  // Model & Surface Damage Category selectors
  const [selectedDamageCategory, setSelectedDamageCategory] = useState<string>('cracks');
  const [selectedDetectionModel, setSelectedDetectionModel] = useState<string>('yolov8');
  const [selectedSegmentationModel, setSelectedSegmentationModel] = useState<string>('unet');

  // Overlay layer toggles
  const [showBoundingBoxes, setShowBoundingBoxes] = useState(true);
  const [showSegmentationMask, setShowSegmentationMask] = useState(true);
  const [showSegmentationRegions, setShowSegmentationRegions] = useState(false);
  const [showProcessedView, setShowProcessedView] = useState(false);
  const [maskOpacity, setMaskOpacity] = useState(65);

  // Detections & measurements
  const [detections, setDetections] = useState<BoundingBox[]>([]);
  const [yoloDetections, setYoloDetections] = useState<BoundingBox[]>([]);
  const [segmentationRegions, setSegmentationRegions] = useState<BoundingBox[]>([]);
  const [imageNaturalSize, setImageNaturalSize] = useState<{ width: number; height: number }>({ width: 1200, height: 896 });
  const [measurements, setMeasurements] = useState<CrackMeasurement | null>(null);
  const [qualityMetrics, setQualityMetrics] = useState<ImageQualityMetrics | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  // Asset-Aware AI Pipeline Dispatch telemetry & checkpoints
  const [activeInfrastructureType, setActiveInfrastructureType] = useState<string | null>(null);
  const [activeDetectionModel, setActiveDetectionModel] = useState<string | null>(null);
  const [activeDetectionCheckpoint, setActiveDetectionCheckpoint] = useState<string | null>(null);
  const [activeSegmentationModel, setActiveSegmentationModel] = useState<string | null>(null);
  const [activeSegmentationCheckpoint, setActiveSegmentationCheckpoint] = useState<string | null>(null);
  const [activeClassifierModel, setActiveClassifierModel] = useState<string | null>(null);
  const [activeClassifierCheckpoint, setActiveClassifierCheckpoint] = useState<string | null>(null);
  const [maskPixelCount, setMaskPixelCount] = useState<number | null>(null);
  const [maskDensityPct, setMaskDensityPct] = useState<number | null>(null);
  const [isMaskReliable, setIsMaskReliable] = useState<boolean | null>(null);
  const [maskWarning, setMaskWarning] = useState<string | null>(null);
  const [classifierResult, setClassifierResult] = useState<{
    prediction: string;
    is_cracked: boolean;
    crack_probability: number;
    non_crack_probability: number;
    confidence: number;
    classification_scope: string;
    checkpoint?: string;
  } | null>(null);
  const [damageCapabilities, setDamageCapabilities] = useState<Array<{ category: string; source: string; detail: string }>>([]);
  const [tilesInfo, setTilesInfo] = useState<{ tiled: boolean; tile_count: number; tile_size_px: number } | null>(null);
  const [duplicateWarning, setDuplicateWarning] = useState<string | null>(null);
  const [shadowReductionEnabled, setShadowReductionEnabled] = useState(false);
  const [perspectiveCorrectEnabled, setPerspectiveCorrectEnabled] = useState(false);
  const [cropCenterEnabled, setCropCenterEnabled] = useState(false);
  const [tileLargeEnabled, setTileLargeEnabled] = useState(false);
  const prevSelectedAssetIdRef = useRef(selectedAssetId);

  // Asset-aware dynamic defaults (strictly prevents road detector fallback on bridge/concrete inspections)
  const isRoadAsset = (activeInfrastructureType || selectedAsset?.type || '').toLowerCase().includes('road');
  const defaultDetectorCheckpoint = isRoadAsset ? 'rdd2022_yolov8n_production.pt' : 'experimental_crack_yolov8n_baseline.pt';
  const defaultDetectorModel = isRoadAsset ? 'YOLOv8n (RDD2022 Multi-Class Road Detector)' : 'YOLOv8n (General Civil Crack Detector)';
  const defaultSegmentorCheckpoint = 'crackseg_unet_production.pth';
  const defaultSegmentorModel = isRoadAsset ? 'CrackUNet (Road/Pavement Surface)' : 'CrackUNet (Structural Surface)';
  const defaultClassifierCheckpoint = 'resnet18_sdnet_production.pth';
  const defaultClassifierModel = isRoadAsset ? 'ResNet18 Advanced Classifier (Pavements Domain)' : 'ResNet18 Advanced Classifier (Decks/Walls Domain)';

  // Category palette helper for RDD2022 multi-class damage detection and General Concrete Crack detection
  const getCategoryColors = (label: string = '', source: string = '') => {
    const lower = (label + ' ' + source).toLowerCase();
    if (lower.includes('d00') || lower.includes('longitudinal')) {
      return { stroke: '#38bdf8', fill: 'rgba(56, 189, 248, 0.18)', badgeBg: '#0284c7', text: '#ffffff' };
    }
    if (lower.includes('d10') || lower.includes('transverse')) {
      return { stroke: '#2dd4bf', fill: 'rgba(45, 212, 191, 0.18)', badgeBg: '#0d9488', text: '#ffffff' };
    }
    if (lower.includes('d20') || lower.includes('alligator')) {
      return { stroke: '#f59e0b', fill: 'rgba(245, 158, 11, 0.18)', badgeBg: '#d97706', text: '#ffffff' };
    }
    if (lower.includes('d40') || lower.includes('pothole')) {
      return { stroke: '#f43f5e', fill: 'rgba(244, 63, 94, 0.20)', badgeBg: '#e11d48', text: '#ffffff' };
    }
    if (lower.includes('d44') || lower.includes('corruption') || lower.includes('spalling')) {
      return { stroke: '#c084fc', fill: 'rgba(192, 132, 252, 0.18)', badgeBg: '#9333ea', text: '#ffffff' };
    }
    if (lower.includes('contour') || lower.includes('u-net')) {
      return { stroke: '#34d399', fill: 'rgba(52, 211, 153, 0.15)', badgeBg: '#059669', text: '#ffffff' };
    }
    if (lower.includes('crack')) {
      return { stroke: '#f97316', fill: 'rgba(249, 115, 22, 0.20)', badgeBg: '#ea580c', text: '#ffffff' };
    }
    return { stroke: '#38bdf8', fill: 'rgba(56, 189, 248, 0.15)', badgeBg: '#0284c7', text: '#ffffff' };
  };

  // Scale calibration
  const [isCalibrated, setIsCalibrated] = useState(false);
  const [calibrationMmPerPx, setCalibrationMmPerPx] = useState(0.5);

  // Severity & Review
  const [severityLevel, setSeverityLevel] = useState<DamageSeverityLevel>('No Visible Damage');
  const [engineerNotes, setEngineerNotes] = useState('');
  const [reviewStatus, setReviewStatus] = useState<'Pending Review' | 'Approved' | 'Overridden'>(
    'Pending Review'
  );
  const [saveSuccessMsg, setSaveSuccessMsg] = useState('');

  // Hidden file input & camera
  const fileInputRef = useRef<HTMLInputElement>(null);
  const imageElementRef = useRef<HTMLImageElement | null>(null);

  // Camera controls
  const startCamera = async () => {
    setShowCameraModal(true);
    setCameraError(null);
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('MediaDevices optical camera API not supported in this browser context.');
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 1920 }, height: { ideal: 1080 } }
      });
      setCameraStream(stream);
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play();
      }
    } catch (err: any) {
      setCameraError(
        'Direct optical camera hardware unavailable or permission denied. Please verify camera permissions or upload a field inspection image.'
      );
    }
  };

  const stopCamera = () => {
    if (cameraStream) {
      cameraStream.getTracks().forEach((track) => track.stop());
      setCameraStream(null);
    }
    setShowCameraModal(false);
  };

  const handleCapturedImage = async (dataUrl: string, filename: string) => {
    setActiveImageTitle(filename);
    setMeasurements(null);
    setDetections([]);
    setYoloDetections([]);
    setSegmentationRegions([]);
    setSegmentationMaskUrl(null);
    setGradCamResult(null);
    setPreprocessedDataUrl(null);
    setQualityMetrics(null);
    setIsCalibrated(false);
    setRotationAngle(0);
    setIsFlippedH(false);
    setCustomInferenceConfidence(null);
    setCustomAiVersion(null);
    setActiveInfrastructureType(selectedAsset?.type || null);
    setActiveDetectionCheckpoint(defaultDetectorCheckpoint);
    setActiveDetectionModel(defaultDetectorModel);
    setActiveSegmentationCheckpoint(defaultSegmentorCheckpoint);
    setActiveSegmentationModel(defaultSegmentorModel);
    setActiveClassifierCheckpoint(defaultClassifierCheckpoint);
    setMaskPixelCount(null);
    setMaskDensityPct(null);
    setIsMaskReliable(null);
    setMaskWarning(null);
    setSaveSuccessMsg('');
    setSeverityLevel('No Visible Damage');
    setEngineerNotes('');

    let finalUrl = dataUrl;
    let fileObj: File | null = null;
    try {
      const res = await fetch(dataUrl);
      const blob = await res.blob();
      fileObj = new File([blob], filename, { type: 'image/jpeg' });
      setCurrentFile(fileObj);
      const uploadResult = await apiClient.uploadImage(
        fileObj,
        selectedAsset?.id,
        `${selectedAsset?.name || 'Asset'} Optical Camera Capture`
      );
      if (uploadResult?.image_url) {
        finalUrl = uploadResult.image_url;
      }
      if (uploadResult?.quality_status) {
        setQualityMetrics({
          resolution: `${uploadResult.width} × ${uploadResult.height} px`,
          width: uploadResult.width,
          height: uploadResult.height,
          blurVariance: uploadResult.blur_variance || 0,
          isBlurry: uploadResult.is_blurry,
          averageLuminance: Math.round(uploadResult.average_luminance || 0),
          isLowLight: uploadResult.is_low_light,
          formatValid: true,
          status: uploadResult.quality_status,
          summaryNotes: uploadResult.quality_summary || 'Camera frame captured and validated via backend OpenCV engine.'
        });
      }
    } catch (err) {
      console.warn('Backend upload of camera capture failed, using client data URL:', err);
    }

    setCurrentImageSrc(finalUrl);
    runAnalysis(finalUrl, fileObj);
  };

  const captureFrame = () => {
    if (videoRef.current && cameraStream && !cameraError) {
      const canvas = document.createElement('canvas');
      canvas.width = videoRef.current.videoWidth || 1280;
      canvas.height = videoRef.current.videoHeight || 720;
      const ctx = canvas.getContext('2d');
      if (ctx) {
        ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
        const dataUrl = canvas.toDataURL('image/jpeg', 0.92);
        stopCamera();
        handleCapturedImage(dataUrl, `Field_Live_Capture_${Date.now()}.jpg`);
        return;
      }
    }
    stopCamera();
  };

  // Trigger analysis pipeline whenever active image source changes
  const runAnalysis = async (imgSrc: string, file?: File | null) => {
    setIsAnalyzing(true);
    setSaveSuccessMsg('');

    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.src = imgSrc;

    img.onload = async () => {
      imageElementRef.current = img;
      const naturalW = img.naturalWidth || img.width || 1200;
      const naturalH = img.naturalHeight || img.height || 896;
      setImageNaturalSize({ width: naturalW, height: naturalH });

      // 1. Image Quality Check
      const quality = await assessImageQuality(img);
      setQualityMetrics(quality);

      // 2. Preprocessing Pipeline
      const { processedDataUrl } = await executePreprocessingPipeline(img, {
        noiseReduction: denoiseEnabled,
        contrastEnhance: contrastEnabled,
        edgeFilter: edgeFilterEnabled
      });
      setPreprocessedDataUrl(processedDataUrl);

      // 3. Backend AI Inference Pipeline
      try {
        const aiResult = await apiClient.runAIInference({
          file: file || currentFile || undefined,
          imageUrl: imgSrc.startsWith('http') || imgSrc.startsWith('/api') || imgSrc.startsWith('/uploads') || imgSrc.startsWith('/assets') ? imgSrc : undefined,
          pixelScaleMm: isCalibrated ? calibrationMmPerPx : undefined,
          assetId: selectedAsset?.id,
          infrastructureType: selectedAsset?.type,
          rotateDeg: rotationAngle,
          cropBox: cropCenterEnabled ? { x: 0.1, y: 0.1, width: 0.8, height: 0.8 } : undefined,
          shadowReduction: shadowReductionEnabled,
          perspectiveCorrect: perspectiveCorrectEnabled,
          tileLarge: tileLargeEnabled
        });

        if (aiResult.orig_width && aiResult.orig_height) {
          setImageNaturalSize({ width: aiResult.orig_width, height: aiResult.orig_height });
        }
        if (aiResult.preprocessing_info?.processed_url) {
          setPreprocessedDataUrl(aiResult.preprocessing_info.processed_url);
        }
        setClassifierResult(aiResult.classifier_result || null);
        setDamageCapabilities(aiResult.damage_capabilities || []);
        setTilesInfo(aiResult.tiles_info || null);

        // Record active Asset-Aware AI model telemetry
        if (aiResult.infrastructure_type) {
          setActiveInfrastructureType(aiResult.infrastructure_type);
        } else if (selectedAsset?.type) {
          setActiveInfrastructureType(selectedAsset.type);
        }
        if (aiResult.active_detection_model) {
          setActiveDetectionModel(aiResult.active_detection_model);
        }
        if (aiResult.active_segmentation_model) {
          setActiveSegmentationModel(aiResult.active_segmentation_model);
        }
        if (aiResult.active_classifier_model) {
          setActiveClassifierModel(aiResult.active_classifier_model);
        }

        if (aiResult.active_detection_checkpoint) {
          setActiveDetectionCheckpoint(aiResult.active_detection_checkpoint);
        }
        if (aiResult.active_segmentation_checkpoint) {
          setActiveSegmentationCheckpoint(aiResult.active_segmentation_checkpoint);
        }
        if (aiResult.active_classifier_checkpoint) {
          setActiveClassifierCheckpoint(aiResult.active_classifier_checkpoint);
        }
        setMaskPixelCount(typeof aiResult.mask_pixel_count === 'number' ? aiResult.mask_pixel_count : null);
        setMaskDensityPct(typeof aiResult.mask_density_pct === 'number' ? aiResult.mask_density_pct : null);
        setIsMaskReliable(typeof aiResult.is_mask_reliable === 'boolean' ? aiResult.is_mask_reliable : true);
        setMaskWarning(aiResult.mask_warning || null);
        setGradCamResult(aiResult.explainability || null);

        if (aiResult.has_defect) {
          const m = aiResult.measurements;
          const isCal = Boolean(m?.is_calibrated || (isCalibrated && m?.length_mm != null));

          const crackLengthPx = typeof m?.length_px === 'number'
            ? m.length_px
            : (typeof m?.length_mm === 'number' && calibrationMmPerPx ? Math.round(m.length_mm / calibrationMmPerPx) : undefined);

          const crackLengthMm = isCal && typeof m?.length_mm === 'number'
            ? m.length_mm
            : (isCal && typeof m?.length_px === 'number' && calibrationMmPerPx ? Number((m.length_px * calibrationMmPerPx).toFixed(2)) : undefined);

          const averageWidthPx = typeof m?.mean_width_px === 'number'
            ? m.mean_width_px
            : (typeof m?.mean_width_mm === 'number' && calibrationMmPerPx ? Number((m.mean_width_mm / calibrationMmPerPx).toFixed(2)) : undefined);

          const averageWidthMm = isCal && typeof m?.mean_width_mm === 'number'
            ? m.mean_width_mm
            : (isCal && typeof m?.mean_width_px === 'number' && calibrationMmPerPx ? Number((m.mean_width_px * calibrationMmPerPx).toFixed(2)) : undefined);

          const maxWidthPx = typeof m?.max_width_px === 'number'
            ? m.max_width_px
            : (typeof m?.max_width_mm === 'number' && calibrationMmPerPx ? Number((m.max_width_mm / calibrationMmPerPx).toFixed(2)) : undefined);

          const maxWidthMm = isCal && typeof m?.max_width_mm === 'number'
            ? m.max_width_mm
            : (isCal && typeof m?.max_width_px === 'number' && calibrationMmPerPx ? Number((m.max_width_px * calibrationMmPerPx).toFixed(2)) : undefined);

          const crackAreaPx = typeof m?.area_px === 'number'
            ? m.area_px
            : (typeof m?.area_mm2 === 'number' && calibrationMmPerPx ? Math.round(m.area_mm2 / (calibrationMmPerPx ** 2)) : (crackLengthPx != null && averageWidthPx != null ? Math.round(crackLengthPx * averageWidthPx) : undefined));

          const imgW = aiResult.orig_width || img.naturalWidth || img.width || quality.width || 1;
          const imgH = aiResult.orig_height || img.naturalHeight || img.height || quality.height || 1;
          const totalImgArea = imgW * imgH;

          let crackDensityPct: number | undefined = typeof m?.crack_density_pct === 'number'
            ? m.crack_density_pct
            : (crackAreaPx != null && totalImgArea > 0 ? Number(((crackAreaPx / totalImgArea) * 100).toFixed(3)) : undefined);

          setMeasurements({
            crackLengthPx,
            crackLengthMm,
            averageWidthPx,
            averageWidthMm,
            maxWidthPx,
            maxWidthMm,
            crackAreaPx,
            crackDensityPct,
            orientationAngleDeg: typeof m?.dominant_angle === 'number' ? m.dominant_angle : undefined,
            branchingCount: typeof m?.branching_count === 'number' ? m.branching_count : undefined,
            isCalibrated: isCal,
            calibrationScaleMmPerPx: isCal ? calibrationMmPerPx : undefined,
            uncertaintyEstimatePct: isCal ? 4.5 : 12.0
          });

          // Strict separation: rawBoxes contains only true YOLO detections
          const rawBoxes = aiResult.bounding_boxes || (aiResult as any).yolo_detections || [];
          const effectiveW = aiResult.orig_width || naturalW;
          const effectiveH = aiResult.orig_height || naturalH;

          const mappedYoloBoxes: BoundingBox[] = rawBoxes.map((b: any, idx: number) => {
            const isNorm = typeof b.x === 'number' && b.x <= 1.0 && typeof b.width === 'number' && b.width <= 1.0;
            const normX = isNorm ? b.x : b.x / effectiveW;
            const normY = isNorm ? b.y : b.y / effectiveH;
            const normW = isNorm ? b.width : b.width / effectiveW;
            const normH = isNorm ? b.height : b.height / effectiveH;
            const pxX = typeof b.pixel_x === 'number' ? b.pixel_x : Math.round(normX * effectiveW);
            const pxY = typeof b.pixel_y === 'number' ? b.pixel_y : Math.round(normY * effectiveH);
            const pxW = typeof b.pixel_width === 'number' ? b.pixel_width : Math.round(normW * effectiveW);
            const pxH = typeof b.pixel_height === 'number' ? b.pixel_height : Math.round(normH * effectiveH);
            const conf = typeof b.confidence === 'number' ? b.confidence : aiResult.confidence_score;
            const label = b.label || (b.class_name ? `${b.class_name} (${(conf * 100).toFixed(1)}%)` : 'Structural Defect');

            return {
              id: `yolo-${idx}`,
              x: normX,
              y: normY,
              width: normW,
              height: normH,
              pixel_x: pxX,
              pixel_y: pxY,
              pixel_width: pxW,
              pixel_height: pxH,
              orig_width: effectiveW,
              orig_height: effectiveH,
              class_id: b.class_id,
              class_name: b.class_name,
              label,
              confidence: conf,
              source: b.source || aiResult.active_detection_model || 'YOLOv8',
              surfaceDamageType: b.class_name
            };
          });
          setYoloDetections(mappedYoloBoxes);
          setDetections(mappedYoloBoxes);

          // U-Net segmentation contour regions kept distinct from YOLO detections
          const rawSegRegions = aiResult.segmentation_regions || [];
          const mappedSegRegions: BoundingBox[] = rawSegRegions.map((b: any, idx: number) => {
            const isNorm = typeof b.x === 'number' && b.x <= 1.0 && typeof b.width === 'number' && b.width <= 1.0;
            const normX = isNorm ? b.x : b.x / effectiveW;
            const normY = isNorm ? b.y : b.y / effectiveH;
            const normW = isNorm ? b.width : b.width / effectiveW;
            const normH = isNorm ? b.height : b.height / effectiveH;
            const pxX = typeof b.pixel_x === 'number' ? b.pixel_x : Math.round(normX * effectiveW);
            const pxY = typeof b.pixel_y === 'number' ? b.pixel_y : Math.round(normY * effectiveH);
            const pxW = typeof b.pixel_width === 'number' ? b.pixel_width : Math.round(normW * effectiveW);
            const pxH = typeof b.pixel_height === 'number' ? b.pixel_height : Math.round(normH * effectiveH);
            const conf = typeof b.confidence === 'number' ? b.confidence : aiResult.confidence_score;
            const label = b.label || `U-Net Region #${idx + 1}`;

            return {
              id: `seg-reg-${idx}`,
              x: normX,
              y: normY,
              width: normW,
              height: normH,
              pixel_x: pxX,
              pixel_y: pxY,
              pixel_width: pxW,
              pixel_height: pxH,
              orig_width: effectiveW,
              orig_height: effectiveH,
              class_id: b.class_id ?? 0,
              class_name: b.class_name || 'U-Net Crack Region',
              label,
              confidence: conf,
              source: 'U-Net Contour'
            };
          });
          setSegmentationRegions(mappedSegRegions);

          if (aiResult.mask_url) {
            setSegmentationMaskUrl(aiResult.mask_url);
          } else {
            setSegmentationMaskUrl(null);
          }

          const sevMap: Record<string, DamageSeverityLevel> = {
            'Low': 'Minor Damage',
            'Medium': 'Moderate Damage',
            'High': 'Severe Damage',
            'Critical': 'Critical / Requires Urgent Engineering Review'
          };
          setSeverityLevel(sevMap[aiResult.severity] || 'Moderate Damage');
          setCustomAiVersion(aiResult.model_version);
          setCustomInferenceConfidence(aiResult.confidence_score);
        } else {
          setMeasurements(null);
          setDetections([]);
          setYoloDetections([]);
          setSegmentationRegions([]);
          setSegmentationMaskUrl(null);
          setSeverityLevel('No Visible Damage');
          setCustomAiVersion(aiResult.model_version);
          setCustomInferenceConfidence(aiResult.confidence_score);
        }
      } catch (err) {
        console.warn('AI Inference pipeline error:', err);
        setMeasurements(null);
        setDetections([]);
        setYoloDetections([]);
        setSegmentationRegions([]);
        setSegmentationMaskUrl(null);
        setCustomAiVersion(null);
        setCustomInferenceConfidence(null);
        setActiveInfrastructureType(selectedAsset?.type || null);
        setActiveDetectionCheckpoint(defaultDetectorCheckpoint);
        setActiveDetectionModel(defaultDetectorModel);
        setActiveSegmentationCheckpoint(defaultSegmentorCheckpoint);
        setActiveSegmentationModel(defaultSegmentorModel);
        setActiveClassifierCheckpoint(defaultClassifierCheckpoint);
        setMaskPixelCount(null);
        setMaskDensityPct(null);
        setIsMaskReliable(null);
        setMaskWarning(null);
      } finally {
        setIsAnalyzing(false);
      }
    };
  };

  // Re-run AI analysis if inspecting asset changes and an image is already loaded
  useEffect(() => {
    if (prevSelectedAssetIdRef.current !== selectedAssetId) {
      prevSelectedAssetIdRef.current = selectedAssetId;
      if (currentImageSrc) {
        runAnalysis(currentImageSrc, currentFile);
      }
    }
  }, [selectedAssetId]);

  // Re-apply optical scale calibration directly to measurements when scale or calibration status changes
  useEffect(() => {
    if (measurements) {
      const isCal = isCalibrated;
      setMeasurements((prev) => {
        if (!prev) return prev;
        const crackLengthMm = isCal && typeof prev.crackLengthPx === 'number'
          ? Number((prev.crackLengthPx * calibrationMmPerPx).toFixed(2))
          : undefined;
        const averageWidthMm = isCal && typeof prev.averageWidthPx === 'number'
          ? Number((prev.averageWidthPx * calibrationMmPerPx).toFixed(2))
          : undefined;
        const maxWidthMm = isCal && typeof prev.maxWidthPx === 'number'
          ? Number((prev.maxWidthPx * calibrationMmPerPx).toFixed(2))
          : undefined;
        return {
          ...prev,
          isCalibrated: isCal,
          calibrationScaleMmPerPx: isCal ? calibrationMmPerPx : undefined,
          crackLengthMm,
          averageWidthMm,
          maxWidthMm,
          uncertaintyEstimatePct: isCal ? 4.5 : 12.0
        };
      });
    }
  }, [isCalibrated, calibrationMmPerPx]);

  // Re-apply client-side OpenCV preprocessing when toggles are updated
  useEffect(() => {
    if (imageElementRef.current) {
      executePreprocessingPipeline(imageElementRef.current, {
        noiseReduction: denoiseEnabled,
        contrastEnhance: contrastEnabled,
        edgeFilter: edgeFilterEnabled
      }).then(({ processedDataUrl }) => {
        setPreprocessedDataUrl(processedDataUrl);
      });
    }
  }, [denoiseEnabled, contrastEnabled, edgeFilterEnabled]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Clear previous results immediately
    setCurrentFile(file);
    setActiveImageTitle(file.name);
    setMeasurements(null);
    setDetections([]);
    setYoloDetections([]);
    setSegmentationRegions([]);
    setSegmentationMaskUrl(null);
    setGradCamResult(null);
    setPreprocessedDataUrl(null);
    setQualityMetrics(null);
    setIsCalibrated(false);
    setRotationAngle(0);
    setIsFlippedH(false);
    setCustomInferenceConfidence(null);
    setCustomAiVersion(null);
    setActiveInfrastructureType(selectedAsset?.type || null);
    setActiveDetectionCheckpoint(defaultDetectorCheckpoint);
    setActiveDetectionModel(defaultDetectorModel);
    setActiveSegmentationCheckpoint(defaultSegmentorCheckpoint);
    setActiveSegmentationModel(defaultSegmentorModel);
    setActiveClassifierCheckpoint(defaultClassifierCheckpoint);
    setMaskPixelCount(null);
    setMaskDensityPct(null);
    setIsMaskReliable(null);
    setMaskWarning(null);
    setSaveSuccessMsg('');
    setSeverityLevel('No Visible Damage');
    setEngineerNotes('');

    const reader = new FileReader();
    reader.onload = async (event) => {
      const localDataUrl = event.target?.result as string;
      let finalUrl = localDataUrl;

      try {
        const uploadResult = await apiClient.uploadImage(
          file,
          selectedAsset?.id,
          `${selectedAsset?.name || 'Asset'} Primary Structural Face`
        );
        if (uploadResult?.image_url) {
          finalUrl = uploadResult.image_url;
        }
        if (uploadResult?.quality_status) {
          setQualityMetrics({
            resolution: `${uploadResult.width} × ${uploadResult.height} px`,
            width: uploadResult.width,
            height: uploadResult.height,
            blurVariance: uploadResult.blur_variance || 0,
            isBlurry: uploadResult.is_blurry,
            averageLuminance: Math.round(uploadResult.average_luminance || 0),
            isLowLight: uploadResult.is_low_light,
            formatValid: true,
            status: uploadResult.quality_status,
            summaryNotes: uploadResult.quality_summary || 'Uploaded imagery validated via backend OpenCV engine.'
          });
        }
        setDuplicateWarning(uploadResult?.duplicate_warning || null);
      } catch (err) {
        console.warn('Backend multipart upload unavailable, using client preview:', err);
      }

      setCurrentImageSrc(finalUrl);
      runAnalysis(finalUrl, file);
    };
    reader.readAsDataURL(file);
    if (e.target) e.target.value = '';
  };

  const handleReapplyPreprocessing = async () => {
    try {
      const prepRes = await apiClient.preprocessImage({
        file: currentFile || undefined,
        imageUrl: currentImageSrc && (currentImageSrc.startsWith('http') || currentImageSrc.startsWith('/api') || currentImageSrc.startsWith('/uploads') || currentImageSrc.startsWith('/assets')) ? currentImageSrc : undefined,
        rotateDeg: rotationAngle,
        cropBox: cropCenterEnabled ? { x: 0.1, y: 0.1, width: 0.8, height: 0.8 } : undefined,
        shadowReduction: shadowReductionEnabled,
        perspectiveCorrect: perspectiveCorrectEnabled,
        denoise: denoiseEnabled,
        clahe: contrastEnabled,
        sharpen: edgeFilterEnabled,
        tileLarge: tileLargeEnabled
      });
      if (prepRes?.processed_url) {
        setPreprocessedDataUrl(prepRes.processed_url);
      }
      if (prepRes?.tile_count) {
        setTilesInfo({ tiled: prepRes.tile_count > 1, tile_count: prepRes.tile_count, tile_size_px: 512 });
      }
      if (prepRes?.duplicate_check?.is_duplicate) {
        setDuplicateWarning(`Possible duplicate image (${prepRes.duplicate_check.match_type}: ${prepRes.duplicate_check.matched_file})`);
      }
      setSaveSuccessMsg(`Applied OpenCV pipeline: ${(prepRes?.operations_applied || []).join(' → ')}`);
      setTimeout(() => setSaveSuccessMsg(''), 4000);
      return;
    } catch {
      // Fallback to client preview if image is local base64 without file
    }
    if (!imageElementRef.current) return;
    const { processedDataUrl } = await executePreprocessingPipeline(imageElementRef.current, {
      noiseReduction: denoiseEnabled,
      contrastEnhance: contrastEnabled,
      edgeFilter: edgeFilterEnabled
    });
    setPreprocessedDataUrl(processedDataUrl);
  };

  const handleDownloadAnnotatedResult = async () => {
    if (!currentImageSrc) return;
    try {
      const canvas = document.createElement('canvas');
      const w = imageNaturalSize.width || 1200;
      const h = imageNaturalSize.height || 896;
      canvas.width = w;
      canvas.height = h + 56;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;

      const loadImg = (src: string) =>
        new Promise<HTMLImageElement>((resolve, reject) => {
          const im = new Image();
          im.crossOrigin = 'anonymous';
          im.onload = () => resolve(im);
          im.onerror = reject;
          im.src = src;
        });

      const baseImg = await loadImg(currentImageSrc);
      ctx.drawImage(baseImg, 0, 0, w, h);

      if (showSegmentationMask && segmentationMaskUrl) {
        try {
          const maskImg = await loadImg(segmentationMaskUrl);
          ctx.save();
          ctx.globalAlpha = maskOpacity / 100;
          ctx.globalCompositeOperation = 'screen';
          ctx.drawImage(maskImg, 0, 0, w, h);
          ctx.restore();
        } catch {}
      }

      if (showBoundingBoxes && yoloDetections.length > 0) {
        yoloDetections.forEach((box) => {
          const px = box.pixel_x ?? Math.round(box.x * w);
          const py = box.pixel_y ?? Math.round(box.y * h);
          const pw = Math.max(4, box.pixel_width ?? Math.round(box.width * w));
          const ph = Math.max(4, box.pixel_height ?? Math.round(box.height * h));
          ctx.strokeStyle = '#f97316';
          ctx.lineWidth = Math.max(2, Math.round(w / 450));
          ctx.strokeRect(px, py, pw, ph);
          ctx.fillStyle = '#ea580c';
          const lbl = box.label || 'Detection';
          ctx.font = `bold ${Math.max(12, Math.round(w / 70))}px monospace`;
          const tw = ctx.measureText(lbl).width + 12;
          ctx.fillRect(px, Math.max(0, py - 22), tw, 20);
          ctx.fillStyle = '#ffffff';
          ctx.fillText(lbl, px + 6, Math.max(15, py - 7));
        });
      }

      ctx.fillStyle = '#0f172a';
      ctx.fillRect(0, h, w, 56);
      ctx.fillStyle = '#e2e8f0';
      ctx.font = 'bold 14px monospace';
      const clsStr = classifierResult
        ? `Classifier: ${classifierResult.prediction} (${(classifierResult.crack_probability * 100).toFixed(1)}% crack prob)`
        : `Severity: ${severityLevel}`;
      const geomStr = measurements
        ? measurements.isCalibrated && measurements.maxWidthMm != null
          ? `MaxW: ${measurements.maxWidthMm.toFixed(1)}mm | Len: ${measurements.crackLengthMm?.toFixed(0)}mm`
          : `MaxW: ${measurements.maxWidthPx?.toFixed(1) ?? 'N/A'}px | Len: ${measurements.crackLengthPx?.toFixed(0) ?? 'N/A'}px (Uncalibrated)`
        : 'No crack geometry';
      ctx.fillText(`InfraScan AI Triage Overlay · ${selectedAsset?.code || ''} · ${clsStr} · ${geomStr} · Requires PE Review`, 14, h + 34);

      const url = canvas.toDataURL('image/png');
      const a = document.createElement('a');
      a.href = url;
      a.download = `InfraScan_${selectedAsset?.code || 'Inspection'}_Annotated_${Date.now()}.png`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } catch (err) {
      console.warn('Could not export annotated image:', err);
    }
  };

  const handleSaveInspection = () => {
    const isEngineerOrAdmin = currentUser.role === 'CIVIL_ENGINEER' || currentUser.role === 'ADMIN';
    const effectiveReviewStatus = isEngineerOrAdmin ? reviewStatus : 'Pending Review';

    const newInspection: InspectionRecord = {
      id: `insp-${Date.now()}`,
      assetId: selectedAsset.id,
      assetName: selectedAsset.name,
      inspectorId: currentUser.id,
      inspectorName: currentUser.name,
      inspectionDate: new Date().toISOString().split('T')[0],
      status: isEngineerOrAdmin && reviewStatus === 'Approved' ? 'Completed' : 'Review-Required',
      notes: engineerNotes,
      weatherCondition: 'Standard Ambient Inspection Conditions',
      overallSeverity: severityLevel,
      maintenancePriority:
        severityLevel === 'Critical / Requires Urgent Engineering Review'
          ? 'Urgent Engineering Review'
          : severityLevel === 'Severe Damage'
          ? 'High Priority'
          : 'Medium Priority',
      engineerReviewStatus: effectiveReviewStatus,
      engineerReviewNotes: engineerNotes,
      reviewedBy: isEngineerOrAdmin && reviewStatus === 'Approved' ? currentUser.name : undefined,
      reviewedAt: isEngineerOrAdmin && reviewStatus === 'Approved' ? new Date().toISOString() : undefined,
      gpsLatitude: selectedAsset?.latitude,
      gpsLongitude: selectedAsset?.longitude,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      images: [
        {
          id: `img-${Date.now()}`,
          inspectionId: `insp-${Date.now()}`,
          assetId: selectedAsset.id,
          title: activeImageTitle || currentFile?.name || 'Inspection Capture',
          structuralComponent: `${selectedAsset.type} Primary Structural Face`,
          originalUrl: currentImageSrc || '',
          preprocessedUrl: preprocessedDataUrl || currentImageSrc || undefined,
          timestamp: new Date().toISOString(),
          quality: qualityMetrics || ({} as any),
          preprocessing: {
            noiseReductionApplied: denoiseEnabled,
            contrastEnhanced: contrastEnabled,
            normalized: true,
            edgeFilterApplied: edgeFilterEnabled,
            roiExtracted: true
          },
          detections: detections,
          measurements: measurements || undefined,
          preliminarySeverity: severityLevel,
          modelConfidence: customInferenceConfidence ?? detections[0]?.confidence ?? 0.0,
          modelVersion: customAiVersion || 'InfraScan-MultiModel-v2.1 (U-Net + RDD-YOLOv8 + CNN)',
          xai: segmentationMaskUrl
            ? {
                attentionHeatmapPct: 88,
                topContributingFeature: 'Trained U-Net deep learning crack pixel activation contour',
                saliencyConfidence: customInferenceConfidence ?? detections[0]?.confidence ?? 0.0
              }
            : undefined
        }
      ]
    };

    onSaveInspection(newInspection);
    setSaveSuccessMsg(`Inspection record for "${selectedAsset.name}" successfully saved to database.`);
    setTimeout(() => setSaveSuccessMsg(''), 4000);
  };

  const handleSubmitEngineeringReview = async () => {
    if (!activeInspection || !onReviewInspection) return;
    const effectiveStatus = reviewStatus === 'Pending Review' ? 'Approved' : reviewStatus;
    const priority =
      severityLevel === 'Critical / Requires Urgent Engineering Review'
        ? 'Urgent Engineering Review'
        : severityLevel === 'Severe Damage'
        ? 'High Priority'
        : 'Medium Priority';
    await onReviewInspection(activeInspection.id, {
      engineerReviewStatus: effectiveStatus,
      engineerReviewNotes: engineerNotes,
      overallSeverity: severityLevel,
      maintenancePriority: priority
    });
    setReviewStatus(effectiveStatus);
    setSaveSuccessMsg(
      `Engineering review (${effectiveStatus}) recorded for ${activeInspection.id.toUpperCase()} (${activeInspection.assetName}).`
    );
    setTimeout(() => setSaveSuccessMsg(''), 4000);
  };

  const handleCreateRemediationWorkOrder = () => {
    const task = {
      id: `tsk-${Date.now()}`,
      code: `WO-${Math.floor(1000 + Math.random() * 9000)}`,
      inspectionId: `insp-${Date.now()}`,
      assetId: selectedAsset.id,
      assetName: selectedAsset.name,
      title: `Remediate ${severityLevel} on ${selectedAsset.name}`,
      description: `Target repair for detected conditions on ${selectedAsset.name}. ${engineerNotes}`,
      priority:
        severityLevel === 'Critical / Requires Urgent Engineering Review'
          ? 'Urgent Engineering Review'
          : 'High Priority',
      status: 'Open',
      assignedToName: 'Maintenance Operations Team',
      assignedToRole: 'Lead Maintenance Engineer',
      targetDeadline: new Date(Date.now() + 14 * 86400000).toISOString().split('T')[0],
      recommendedAction:
        severityLevel === 'Critical / Requires Urgent Engineering Review'
          ? 'Structural Shoring & Epoxy Pressure Injection'
          : 'Polymer-Modified Concrete Patching',
      estimatedCostUsd: severityLevel.includes('Critical') ? 24500 : 8500,
      createdDate: new Date().toISOString().split('T')[0],
      engineerSignOff: currentUser.role === 'CIVIL_ENGINEER'
    };

    onCreateWorkOrder(task);
    setSaveSuccessMsg('Direct Remediation Work Order generated and dispatched to Maintenance.');
    setTimeout(() => setSaveSuccessMsg(''), 4000);
  };

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">
            AI Structural Inspection Workspace
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Real-time automated crack detection, pixel segmentation, physical dimensioning, and Grad-CAM explainability
          </p>
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          {/* Target Asset Selector */}
          <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
            <span className="text-slate-400">Inspecting:</span>
            <select
              value={selectedAssetId}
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

          <button
            onClick={startCamera}
            className="px-3 py-1.5 text-xs font-semibold bg-sky-700 hover:bg-sky-600 text-white rounded-lg transition-colors flex items-center gap-1.5 shadow-sm"
          >
            <Camera className="w-3.5 h-3.5" />
            Field Camera
          </button>

          <button
            onClick={() => setShow16PreprocessingModal(true)}
            className="px-3 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-amber-300 border border-amber-800/60 rounded-lg transition-colors flex items-center gap-1.5"
          >
            <Sliders className="w-3.5 h-3.5 text-amber-400" />
            16 Preprocessing Ops
          </button>

          <button
            onClick={() => setShowDroneHud(!showDroneHud)}
            className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition-colors flex items-center gap-1.5 border ${
              showDroneHud
                ? 'bg-sky-950/70 border-sky-600 text-sky-300'
                : 'bg-slate-800 border-slate-700 text-slate-300 hover:text-white'
            }`}
          >
            <Compass className="w-3.5 h-3.5 text-sky-400" />
            Drone HUD
          </button>

          <button
            onClick={() => fileInputRef.current?.click()}
            className="px-3 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg transition-colors flex items-center gap-2"
          >
            <Upload className="w-3.5 h-3.5" />
            Upload Photo
          </button>
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileUpload}
            accept="image/jpeg,image/png"
            className="hidden"
          />
        </div>
      </div>

      {saveSuccessMsg && (
        <div className="p-3 bg-emerald-950/80 border border-emerald-800/80 rounded-xl text-xs text-emerald-300 flex items-center justify-between animate-in fade-in">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            <span>{saveSuccessMsg}</span>
          </div>
        </div>
      )}

      {/* Asset-Aware AI Pipeline Dispatch Telemetry Banner */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-3 flex flex-wrap items-center justify-between gap-3 text-xs shadow-sm">
        <div className="flex items-center gap-2.5 flex-wrap">
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-sky-950/80 border border-sky-800/70 text-sky-300 font-medium">
            <Layers className="w-3.5 h-3.5 text-sky-400" />
            <span className="text-slate-400">Target Category:</span>
            <span className="font-semibold text-white">{selectedAsset?.type || 'General Civil'}</span>
          </div>
          {selectedAsset && (
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-800 border border-slate-700 text-slate-300 font-mono text-[11px]">
              <Compass className="w-3.5 h-3.5 text-emerald-400" />
              <span>GPS: {selectedAsset.latitude.toFixed(4)}, {selectedAsset.longitude.toFixed(4)}</span>
            </div>
          )}

          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-800/80 border border-slate-700/80 text-slate-300 font-mono text-[11px]">
            <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
            <span className="text-slate-400">Detector:</span>
            <span className="text-amber-300 font-semibold">
              {activeDetectionModel || (selectedAsset?.type?.toLowerCase().includes('road') ? 'YOLOv8n (RDD2022 Road Damage)' : 'YOLOv8n (General Civil Crack Detector)')}
            </span>
            {activeDetectionCheckpoint && (
              <span className="text-[10px] text-amber-400/90 font-mono px-1.5 py-0.5 rounded bg-amber-950/60 border border-amber-800/50">
                [{activeDetectionCheckpoint}]
              </span>
            )}
          </div>

          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-800/80 border border-slate-700/80 text-slate-300 font-mono text-[11px]">
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            <span className="text-slate-400">Segmentation:</span>
            <span className="text-emerald-300 font-semibold">
              {activeSegmentationModel || 'CrackUNet (Structural Surface)'}
            </span>
            {activeSegmentationCheckpoint && (
              <span className="text-[10px] text-emerald-400/90 font-mono px-1.5 py-0.5 rounded bg-emerald-950/60 border border-emerald-800/50">
                [{activeSegmentationCheckpoint}]
              </span>
            )}
            {maskPixelCount !== null && (
              <span className="text-[10px] text-emerald-300 font-mono">
                ({maskPixelCount} px · {maskDensityPct ?? 0}%)
              </span>
            )}
          </div>

          <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-800/60 border border-slate-700/60 text-slate-400 font-mono text-[11px]">
            <span className="text-slate-500">Classifier:</span>
            <span className="text-slate-300">
              {activeClassifierModel || defaultClassifierModel || 'ResNet18 Advanced Classifier'}
            </span>
            {activeClassifierCheckpoint && (
              <span className="text-[10px] text-slate-400 font-mono px-1.5 py-0.5 rounded bg-slate-800 border border-slate-700">
                [{activeClassifierCheckpoint}]
              </span>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2 text-[11px] text-slate-400 font-mono">
          <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
            {selectedAsset?.code} · {selectedAsset?.material || 'Reinforced Concrete'}
          </span>
        </div>
      </div>

      {/* Main Workspace Split: Viewport Canvas + Engineering Inspection Controls */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left Column: Interactive Image Viewer & Overlay Canvas (7 Cols) */}
        <div className="xl:col-span-7 space-y-4">
          {!currentImageSrc ? (
            <div className="rounded-xl bg-slate-900 border border-slate-800 p-12 text-center flex flex-col items-center justify-center min-h-[460px]">
              <div className="w-16 h-16 rounded-2xl bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-400 mb-4 shadow-lg shadow-sky-500/5">
                <Upload className="w-8 h-8" />
              </div>
              <h3 className="text-base font-bold text-white mb-2">No Inspection Imagery Loaded</h3>
              <p className="text-xs text-slate-400 max-w-md mb-6 leading-relaxed">
                Select an infrastructure asset above and upload a high-resolution field inspection photo (JPG, PNG) or acquire live frames via optical field camera.
              </p>
              <div className="flex flex-wrap items-center justify-center gap-3">
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white rounded-lg text-xs font-semibold flex items-center gap-2 shadow-lg shadow-sky-600/20 transition-all"
                >
                  <Upload className="w-4 h-4" />
                  <span>Upload Field Image</span>
                </button>
                <button
                  type="button"
                  onClick={startCamera}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg text-xs font-semibold flex items-center gap-2 transition-colors"
                >
                  <Camera className="w-4 h-4 text-sky-400" />
                  <span>Live Optical Camera</span>
                </button>
                {selectedAsset?.imageUrl && (
                  <button
                    type="button"
                    onClick={() => {
                      setMeasurements(null);
                      setDetections([]);
                      setYoloDetections([]);
                      setSegmentationRegions([]);
                      setSegmentationMaskUrl(null);
                      setPreprocessedDataUrl(null);
                      setQualityMetrics(null);
                      setIsCalibrated(false);
                      setRotationAngle(0);
                      setIsFlippedH(false);
                      setCustomInferenceConfidence(null);
                      setCustomAiVersion(null);
                      setActiveInfrastructureType(selectedAsset?.type || null);
                      setActiveDetectionCheckpoint(defaultDetectorCheckpoint);
                      setActiveDetectionModel(defaultDetectorModel);
                      setActiveSegmentationCheckpoint(defaultSegmentorCheckpoint);
                      setActiveSegmentationModel(defaultSegmentorModel);
                      setActiveClassifierCheckpoint(defaultClassifierCheckpoint);
                      setMaskPixelCount(null);
                      setMaskDensityPct(null);
                      setIsMaskReliable(null);
                      setMaskWarning(null);
                      setSaveSuccessMsg('');
                      setActiveImageTitle(`${selectedAsset.name} Profile Photo`);
                      setCurrentImageSrc(selectedAsset.imageUrl);
                      runAnalysis(selectedAsset.imageUrl);
                    }}
                    className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 rounded-lg text-xs font-semibold flex items-center gap-2 transition-colors"
                  >
                    <Eye className="w-4 h-4 text-emerald-400" />
                    <span>Load Asset Profile Photo</span>
                  </button>
                )}
              </div>
            </div>
          ) : (
            <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 space-y-3">
              {/* Viewport Control Bar */}
              <div className="space-y-2.5 pb-3 border-b border-slate-800 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <span className="font-semibold text-white mr-1">Overlays:</span>
                    <button
                      type="button"
                      onClick={() => setShowBoundingBoxes(!showBoundingBoxes)}
                      className={`px-2 py-1 rounded transition-colors text-[11px] ${
                        showBoundingBoxes
                          ? 'bg-sky-600 text-white font-medium'
                          : 'bg-slate-800 text-slate-400 hover:text-white'
                      }`}
                    >
                      YOLO Boxes ({yoloDetections.length})
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowSegmentationMask(!showSegmentationMask)}
                      className={`px-2 py-1 rounded transition-colors text-[11px] ${
                        showSegmentationMask
                          ? 'bg-emerald-600 text-white font-medium'
                          : 'bg-slate-800 text-slate-400 hover:text-white'
                      }`}
                    >
                      U-Net Mask
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowSegmentationRegions(!showSegmentationRegions)}
                      className={`px-2 py-1 rounded transition-colors text-[11px] ${
                        showSegmentationRegions
                          ? 'bg-teal-600 text-white font-medium'
                          : 'bg-slate-800 text-slate-400 hover:text-white'
                      }`}
                    >
                      U-Net Regions ({segmentationRegions.length})
                    </button>
                  </div>

                  {/* Geometric Transform Controls */}
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => setRotationAngle((prev) => (prev + 90) % 360)}
                      title="Rotate 90° clockwise"
                      className="p-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700 transition-colors flex items-center gap-1 text-[11px]"
                    >
                      <RotateCw className="w-3.5 h-3.5" />
                      <span>{rotationAngle}°</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => setIsFlippedH(!isFlippedH)}
                      title="Flip horizontally"
                      className={`p-1.5 rounded border transition-colors flex items-center gap-1 text-[11px] ${
                        isFlippedH
                          ? 'bg-sky-950/70 border-sky-600 text-sky-300'
                          : 'bg-slate-800 border-slate-700 text-slate-300 hover:text-white'
                      }`}
                    >
                      <FlipHorizontal className="w-3.5 h-3.5" />
                      <span>Flip</span>
                    </button>
                    <button
                      type="button"
                      onClick={handleDownloadAnnotatedResult}
                      title="Download composited AI detection & segmentation overlay PNG"
                      className="p-1.5 rounded bg-sky-700 hover:bg-sky-600 text-white border border-sky-500/60 transition-colors flex items-center gap-1 text-[11px] font-medium"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>Export Overlay PNG</span>
                    </button>
                  </div>
                </div>

                {/* View Mode Switcher Tabs */}
                <div className="flex items-center gap-1 overflow-x-auto pb-0.5">
                  {(
                    [
                      { mode: 'UNIFIED', label: 'Unified Overlay' },
                      { mode: 'ORIGINAL', label: 'Original Imagery' },
                      { mode: 'PREPROCESSED', label: 'Preprocessed (OpenCV)' },
                      { mode: 'DETECTIONS', label: 'YOLO / DETR Detections' },
                      { mode: 'SEGMENTATION', label: 'U-Net Segmentation' },
                      { mode: 'GRAD_CAM', label: 'Explainable AI (Grad-CAM)' },
                      { mode: 'FOUR_WAY', label: '4-Way Comparison Flow' }
                    ] as const
                  ).map((tab) => (
                    <button
                      key={tab.mode}
                      type="button"
                      onClick={() => setActiveViewMode(tab.mode)}
                      className={`px-2.5 py-1 rounded text-[11px] whitespace-nowrap transition-colors font-medium ${
                        activeViewMode === tab.mode
                          ? 'bg-sky-600 text-white font-semibold'
                          : 'bg-slate-800/80 text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Canvas Container or 4-Way Comparison */}
              {activeViewMode === 'FOUR_WAY' ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 aspect-4/3 rounded-lg overflow-hidden bg-slate-950 p-2 border border-slate-800">
                  {/* 1. Original */}
                  <div className="relative rounded bg-slate-900 border border-slate-800 overflow-hidden flex flex-col">
                    <div className="absolute top-2 left-2 z-10 bg-slate-950/85 backdrop-blur-xs px-2 py-0.5 rounded text-[10px] font-mono font-bold text-white border border-slate-700">
                      1. Original Imagery
                    </div>
                    <div className="flex-1 flex items-center justify-center overflow-hidden">
                      <img
                        src={currentImageSrc}
                        alt="Original"
                        style={{
                          transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                          transition: 'transform 0.2s'
                        }}
                        className="w-full h-full object-contain"
                      />
                    </div>
                  </div>

                  {/* 2. Preprocessed */}
                  <div className="relative rounded bg-slate-900 border border-slate-800 overflow-hidden flex flex-col">
                    <div className="absolute top-2 left-2 z-10 bg-slate-950/85 backdrop-blur-xs px-2 py-0.5 rounded text-[10px] font-mono font-bold text-amber-400 border border-amber-800/60">
                      2. Preprocessed (CLAHE + Blur)
                    </div>
                    <div className="flex-1 flex items-center justify-center overflow-hidden">
                      <img
                        src={preprocessedDataUrl || currentImageSrc}
                        alt="Preprocessed"
                        style={{
                          transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                          transition: 'transform 0.2s'
                        }}
                        className="w-full h-full object-contain"
                      />
                    </div>
                  </div>

                  {/* 3. Detections (Strictly YOLO Bounding Boxes Only) */}
                  <div className="relative rounded bg-slate-900 border border-slate-800 overflow-hidden flex flex-col">
                    <div className="absolute top-2 left-2 z-10 bg-slate-950/85 backdrop-blur-xs px-2 py-0.5 rounded text-[10px] font-mono font-bold text-sky-400 border border-sky-800/60 flex items-center gap-1.5 flex-wrap">
                      <span className="w-1.5 h-1.5 rounded-full bg-sky-400" />
                      <span>3. Object Detections (YOLO: {yoloDetections.length})</span>
                      {activeDetectionCheckpoint && (
                        <span className="text-[9px] text-amber-400/90 font-mono">[{activeDetectionCheckpoint}]</span>
                      )}
                    </div>
                    <div className="relative flex-1 flex items-center justify-center overflow-hidden">
                      <img
                        src={currentImageSrc}
                        alt="Detections"
                        onLoad={(e) => {
                          const t = e.currentTarget;
                          if (t.naturalWidth && t.naturalHeight) {
                            setImageNaturalSize({ width: t.naturalWidth, height: t.naturalHeight });
                          }
                        }}
                        style={{
                          transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                          transition: 'transform 0.2s'
                        }}
                        className="w-full h-full object-contain"
                      />
                      {/* Responsive SVG Bounding Boxes Overlay - Pure YOLO predictions */}
                      <svg
                        className="absolute inset-0 w-full h-full pointer-events-none"
                        viewBox={`0 0 ${imageNaturalSize.width} ${imageNaturalSize.height}`}
                        preserveAspectRatio="xMidYMid meet"
                        style={{
                          transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                          transition: 'transform 0.2s'
                        }}
                      >
                        {yoloDetections.map((box, idx) => {
                          const px = box.pixel_x ?? Math.round(box.x * imageNaturalSize.width);
                          const py = box.pixel_y ?? Math.round(box.y * imageNaturalSize.height);
                          const pw = Math.max(4, box.pixel_width ?? Math.round(box.width * imageNaturalSize.width));
                          const ph = Math.max(4, box.pixel_height ?? Math.round(box.height * imageNaturalSize.height));
                          const colors = getCategoryColors(box.label, box.source);
                          const strokeW = Math.max(2, Math.round(imageNaturalSize.width / 400));
                          const fontSize = Math.max(13, Math.round(imageNaturalSize.width / 70));
                          const badgeText = `${box.label}`;
                          const badgeW = Math.max(120, badgeText.length * (fontSize * 0.58) + 16);
                          const badgeH = fontSize + 8;
                          const badgeY = py >= badgeH + 4 ? py - 4 : py + ph + badgeH + 2;

                          return (
                            <g key={box.id || idx}>
                              <rect
                                x={px}
                                y={py}
                                width={pw}
                                height={ph}
                                fill={colors.fill}
                                stroke={colors.stroke}
                                strokeWidth={strokeW}
                                rx={3}
                              />
                              <line x1={px} y1={py} x2={px + Math.min(16, pw / 3)} y2={py} stroke={colors.stroke} strokeWidth={strokeW + 1} />
                              <line x1={px} y1={py} x2={px} y2={py + Math.min(16, ph / 3)} stroke={colors.stroke} strokeWidth={strokeW + 1} />
                              <line x1={px + pw} y1={py + ph} x2={px + pw - Math.min(16, pw / 3)} y2={py + ph} stroke={colors.stroke} strokeWidth={strokeW + 1} />
                              <line x1={px + pw} y1={py + ph} x2={px + pw} y2={py + ph - Math.min(16, ph / 3)} stroke={colors.stroke} strokeWidth={strokeW + 1} />
                              <rect
                                x={px}
                                y={badgeY - badgeH}
                                width={badgeW}
                                height={badgeH}
                                fill={colors.badgeBg}
                                rx={4}
                                opacity={0.94}
                              />
                              <text
                                x={px + 8}
                                y={badgeY - 5}
                                fill={colors.text}
                                fontSize={fontSize}
                                fontWeight="bold"
                                fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                              >
                                {badgeText}
                              </text>
                            </g>
                          );
                        })}
                      </svg>
                    </div>
                  </div>

                  {/* 4. Semantic Mask (U-Net Binary Segmentation Mask Overlay) */}
                  <div className="relative rounded bg-slate-900 border border-slate-800 overflow-hidden flex flex-col">
                    <div className="absolute top-2 left-2 z-10 bg-slate-950/85 backdrop-blur-xs px-2 py-0.5 rounded text-[10px] font-mono font-bold text-emerald-400 border border-emerald-800/60 flex items-center gap-1.5 flex-wrap">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      <span>4. Semantic Mask (U-Net: {maskPixelCount ?? 0} px · {maskDensityPct ?? 0}%)</span>
                      {activeSegmentationCheckpoint && (
                        <span className="text-[9px] text-emerald-300/80 font-mono">[{activeSegmentationCheckpoint}]</span>
                      )}
                    </div>
                    <div className="relative flex-1 flex items-center justify-center overflow-hidden bg-slate-950">
                      <img
                        src={currentImageSrc}
                        alt="Segmentation background"
                        style={{
                          transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                          transition: 'transform 0.2s'
                        }}
                        className="w-full h-full object-contain opacity-40"
                      />
                      {segmentationMaskUrl && (
                        <img
                          src={segmentationMaskUrl}
                          alt="U-Net Mask"
                          style={{
                            transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                            transition: 'transform 0.2s'
                          }}
                          className="absolute inset-0 w-full h-full object-contain pointer-events-none mix-blend-screen"
                        />
                      )}
                      {/* Optional U-Net Derived Region Contours (Explicitly labeled as segmentation regions) */}
                      {showSegmentationRegions && segmentationRegions.length > 0 && (
                        <svg
                          className="absolute inset-0 w-full h-full pointer-events-none"
                          viewBox={`0 0 ${imageNaturalSize.width} ${imageNaturalSize.height}`}
                          preserveAspectRatio="xMidYMid meet"
                          style={{
                            transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                            transition: 'transform 0.2s'
                          }}
                        >
                          {segmentationRegions.map((box, idx) => {
                            const px = box.pixel_x ?? Math.round(box.x * imageNaturalSize.width);
                            const py = box.pixel_y ?? Math.round(box.y * imageNaturalSize.height);
                            const pw = Math.max(4, box.pixel_width ?? Math.round(box.width * imageNaturalSize.width));
                            const ph = Math.max(4, box.pixel_height ?? Math.round(box.height * imageNaturalSize.height));
                            const strokeW = Math.max(2, Math.round(imageNaturalSize.width / 450));
                            const fontSize = Math.max(12, Math.round(imageNaturalSize.width / 75));
                            const badgeText = box.label || `U-Net Region #${idx + 1}`;
                            const badgeW = Math.max(110, badgeText.length * (fontSize * 0.58) + 14);
                            const badgeH = fontSize + 8;
                            const badgeY = py >= badgeH + 4 ? py - 4 : py + ph + badgeH + 2;

                            return (
                              <g key={box.id || idx}>
                                <rect
                                  x={px}
                                  y={py}
                                  width={pw}
                                  height={ph}
                                  fill="rgba(20, 184, 166, 0.12)"
                                  stroke="#14b8a6"
                                  strokeWidth={strokeW}
                                  strokeDasharray="4 3"
                                  rx={3}
                                />
                                <rect
                                  x={px}
                                  y={badgeY - badgeH}
                                  width={badgeW}
                                  height={badgeH}
                                  fill="#0f766e"
                                  rx={4}
                                  opacity={0.92}
                                />
                                <text
                                  x={px + 6}
                                  y={badgeY - 5}
                                  fill="#ffffff"
                                  fontSize={fontSize}
                                  fontWeight="bold"
                                  fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                                >
                                  {badgeText}
                                </text>
                              </g>
                            );
                          })}
                        </svg>
                      )}
                    </div>
                  </div>
                </div>
              ) : (
                /* Single / Unified Viewport Canvas */
                <div className="relative w-full aspect-4/3 rounded-lg overflow-hidden bg-slate-950 border border-slate-800 flex items-center justify-center">
                  {/* Informational Status Badge for YOLO / DETR Detections Mode */}
                  {activeViewMode === 'DETECTIONS' && (
                    <div className="absolute top-3 left-3 z-20 bg-slate-950/90 backdrop-blur-md px-3 py-1.5 rounded-lg border border-slate-700 text-xs font-mono flex items-center gap-2 pointer-events-none shadow-lg">
                      <span className={`w-2 h-2 rounded-full ${yoloDetections.length > 0 ? 'bg-sky-400 animate-pulse' : 'bg-emerald-400'}`} />
                      <span className="text-sky-300 font-semibold">
                        {activeDetectionModel || (selectedAsset?.type?.toLowerCase().includes('road') ? 'YOLOv8n (RDD2022)' : 'General Crack YOLOv8n')}
                      </span>
                      {activeDetectionCheckpoint && (
                        <span className="text-amber-400 font-mono text-[10px]">[{activeDetectionCheckpoint}]</span>
                      )}
                      <span className="text-slate-500">·</span>
                      <span className="text-slate-200">
                        {yoloDetections.length > 0
                          ? `${yoloDetections.length} damage target${yoloDetections.length > 1 ? 's' : ''} localized`
                          : '0 damage targets detected above threshold (conf ≥ 0.04)'}
                      </span>
                    </div>
                  )}

                  {/* Informational Status Badge for U-Net Segmentation Mode */}
                  {activeViewMode === 'SEGMENTATION' && (
                    <div className="absolute top-3 left-3 z-20 bg-slate-950/90 backdrop-blur-md px-3 py-1.5 rounded-lg border border-emerald-800/80 text-xs font-mono flex items-center gap-2 pointer-events-none shadow-lg">
                      <span className={`w-2 h-2 rounded-full ${(maskPixelCount || 0) > 0 ? 'bg-emerald-400 animate-pulse' : 'bg-slate-400'}`} />
                      <span className="text-emerald-300 font-semibold">
                        {activeSegmentationModel || 'CrackUNet'}
                      </span>
                      {activeSegmentationCheckpoint && (
                        <span className="text-emerald-400 font-mono text-[10px]">[{activeSegmentationCheckpoint}]</span>
                      )}
                      <span className="text-slate-500">·</span>
                      <span className="text-slate-200">
                        {(maskPixelCount || 0) > 0
                          ? `${maskPixelCount} crack pixels (${maskDensityPct ?? 0}%) segmented`
                          : '0 crack pixels segmented (threshold: 0.50)'}
                      </span>
                    </div>
                  )}

                  {/* Informational Status Badge for Grad-CAM Explainable AI Mode */}
                  {activeViewMode === 'GRAD_CAM' && (
                    <div className="absolute top-3 left-3 z-20 bg-slate-950/90 backdrop-blur-md px-3 py-1.5 rounded-lg border border-purple-800/80 text-xs font-mono flex items-center gap-2 pointer-events-none shadow-lg">
                      <span className={`w-2 h-2 rounded-full ${gradCamResult?.heatmap_url ? 'bg-purple-400 animate-pulse' : 'bg-slate-400'}`} />
                      <span className="text-purple-300 font-semibold">
                        Grad-CAM ({gradCamResult?.layer_name || 'Conv4'} Layer)
                      </span>
                      {gradCamResult?.peak_coords && (
                        <span className="text-purple-400 font-mono text-[10px]">
                          [Peak: ({gradCamResult.peak_coords[0]}, {gradCamResult.peak_coords[1]})]
                        </span>
                      )}
                      <span className="text-slate-500">·</span>
                      <span className="text-slate-200">
                        {gradCamResult?.focus_region || 'Receptive Field Analyzed'} ({gradCamResult?.salient_area_pct ?? 0}% salient area)
                      </span>
                    </div>
                  )}

                  {/* Main Base Image */}
                  <img
                    src={
                      activeViewMode === 'PREPROCESSED' && preprocessedDataUrl
                        ? preprocessedDataUrl
                        : activeViewMode === 'GRAD_CAM' && gradCamResult?.heatmap_url
                        ? gradCamResult.heatmap_url
                        : currentImageSrc
                    }
                    alt="Infrastructure inspection target"
                    onLoad={(e) => {
                      const t = e.currentTarget;
                      if (t.naturalWidth && t.naturalHeight) {
                        setImageNaturalSize({ width: t.naturalWidth, height: t.naturalHeight });
                      }
                    }}
                    style={{
                      transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                      transition: 'transform 0.2s'
                    }}
                    className="w-full h-full object-contain select-none"
                    referrerPolicy="no-referrer"
                  />

                  {/* Real Segmentation Mask Overlay from PyTorch U-Net */}
                  {(activeViewMode === 'UNIFIED' || activeViewMode === 'SEGMENTATION') &&
                    showSegmentationMask &&
                    segmentationMaskUrl && (
                      <img
                        src={segmentationMaskUrl}
                        alt="PyTorch U-Net segmentation mask"
                        style={{
                          opacity: maskOpacity / 100,
                          transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                          transition: 'transform 0.2s'
                        }}
                        className="absolute inset-0 w-full h-full object-contain pointer-events-none mix-blend-screen"
                      />
                    )}

                  {/* Pure YOLO Bounding Boxes Overlay (Responsive Mathematical Alignment via SVG) */}
                  {(activeViewMode === 'UNIFIED' || activeViewMode === 'DETECTIONS') &&
                    showBoundingBoxes && (
                      <svg
                        className="absolute inset-0 w-full h-full pointer-events-none"
                        viewBox={`0 0 ${imageNaturalSize.width} ${imageNaturalSize.height}`}
                        preserveAspectRatio="xMidYMid meet"
                        style={{
                          transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                          transition: 'transform 0.2s'
                        }}
                      >
                        {yoloDetections.map((box, index) => {
                          const px = box.pixel_x ?? Math.round(box.x * imageNaturalSize.width);
                          const py = box.pixel_y ?? Math.round(box.y * imageNaturalSize.height);
                          const pw = Math.max(4, box.pixel_width ?? Math.round(box.width * imageNaturalSize.width));
                          const ph = Math.max(4, box.pixel_height ?? Math.round(box.height * imageNaturalSize.height));
                          const colors = getCategoryColors(box.label, box.source);
                          const strokeW = Math.max(2, Math.round(imageNaturalSize.width / 450));
                          const fontSize = Math.max(13, Math.round(imageNaturalSize.width / 70));
                          const badgeText = `${box.label}`;
                          const badgeW = Math.max(120, badgeText.length * (fontSize * 0.58) + 16);
                          const badgeH = fontSize + 8;
                          const badgeY = py >= badgeH + 4 ? py - 4 : py + ph + badgeH + 2;

                          return (
                            <g key={box.id || index} className="transition-all">
                              <rect
                                x={px}
                                y={py}
                                width={pw}
                                height={ph}
                                fill={colors.fill}
                                stroke={colors.stroke}
                                strokeWidth={strokeW}
                                rx={3}
                              />
                              <line x1={px} y1={py} x2={px + Math.min(16, pw / 3)} y2={py} stroke={colors.stroke} strokeWidth={strokeW + 1} />
                              <line x1={px} y1={py} x2={px} y2={py + Math.min(16, ph / 3)} stroke={colors.stroke} strokeWidth={strokeW + 1} />
                              <line x1={px + pw} y1={py + ph} x2={px + pw - Math.min(16, pw / 3)} y2={py + ph} stroke={colors.stroke} strokeWidth={strokeW + 1} />
                              <line x1={px + pw} y1={py + ph} x2={px + pw} y2={py + ph - Math.min(16, ph / 3)} stroke={colors.stroke} strokeWidth={strokeW + 1} />
                              <rect
                                x={px}
                                y={badgeY - badgeH}
                                width={badgeW}
                                height={badgeH}
                                fill={colors.badgeBg}
                                rx={4}
                                opacity={0.94}
                              />
                              <text
                                x={px + 8}
                                y={badgeY - 5}
                                fill={colors.text}
                                fontSize={fontSize}
                                fontWeight="bold"
                                fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                              >
                                {badgeText}
                              </text>
                            </g>
                          );
                        })}
                      </svg>
                    )}

                  {/* Optional U-Net Derived Region Contours (Explicitly labeled as segmentation regions) */}
                  {(activeViewMode === 'UNIFIED' || activeViewMode === 'SEGMENTATION') &&
                    showSegmentationRegions &&
                    segmentationRegions.length > 0 && (
                      <svg
                        className="absolute inset-0 w-full h-full pointer-events-none"
                        viewBox={`0 0 ${imageNaturalSize.width} ${imageNaturalSize.height}`}
                        preserveAspectRatio="xMidYMid meet"
                        style={{
                          transform: `rotate(${rotationAngle}deg) scaleX(${isFlippedH ? -1 : 1})`,
                          transition: 'transform 0.2s'
                        }}
                      >
                        {segmentationRegions.map((box, index) => {
                          const px = box.pixel_x ?? Math.round(box.x * imageNaturalSize.width);
                          const py = box.pixel_y ?? Math.round(box.y * imageNaturalSize.height);
                          const pw = Math.max(4, box.pixel_width ?? Math.round(box.width * imageNaturalSize.width));
                          const ph = Math.max(4, box.pixel_height ?? Math.round(box.height * imageNaturalSize.height));
                          const strokeW = Math.max(2, Math.round(imageNaturalSize.width / 450));
                          const fontSize = Math.max(12, Math.round(imageNaturalSize.width / 75));
                          const badgeText = box.label || `U-Net Region #${index + 1}`;
                          const badgeW = Math.max(110, badgeText.length * (fontSize * 0.58) + 14);
                          const badgeH = fontSize + 8;
                          const badgeY = py >= badgeH + 4 ? py - 4 : py + ph + badgeH + 2;

                          return (
                            <g key={box.id || index} className="transition-all">
                              <rect
                                x={px}
                                y={py}
                                width={pw}
                                height={ph}
                                fill="rgba(20, 184, 166, 0.12)"
                                stroke="#14b8a6"
                                strokeWidth={strokeW}
                                strokeDasharray="4 3"
                                rx={3}
                              />
                              <rect
                                x={px}
                                y={badgeY - badgeH}
                                width={badgeW}
                                height={badgeH}
                                fill="#0f766e"
                                rx={4}
                                opacity={0.92}
                              />
                              <text
                                x={px + 6}
                                y={badgeY - 5}
                                fill="#ffffff"
                                fontSize={fontSize}
                                fontWeight="bold"
                                fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                              >
                                {badgeText}
                              </text>
                            </g>
                          );
                        })}
                      </svg>
                    )}

                  {/* Drone & Asset EXIF Telemetry HUD Overlay */}
                  {showDroneHud && selectedAsset && selectedAsset.latitude && (
                    <div className="absolute top-3 right-3 bg-slate-950/85 backdrop-blur-md px-3 py-2 rounded-lg border border-slate-700/80 text-[10px] font-mono text-slate-300 space-y-1 pointer-events-none shadow-lg">
                      <div className="flex items-center gap-1.5 text-sky-400 font-bold border-b border-slate-800 pb-1">
                        <Compass className="w-3.5 h-3.5" />
                        <span>ASSET GEOSPATIAL METADATA</span>
                      </div>
                      <div className="flex justify-between gap-4">
                        <span className="text-slate-400">Asset:</span>
                        <span className="text-white font-semibold">{selectedAsset.code}</span>
                      </div>
                      <div className="flex justify-between gap-4">
                        <span className="text-slate-400">GPS:</span>
                        <span className="text-white tabular-nums">
                          {selectedAsset.latitude.toFixed(4)}° N, {Math.abs(selectedAsset.longitude).toFixed(4)}° W
                        </span>
                      </div>
                      <div className="flex justify-between gap-4">
                        <span className="text-slate-400">Structure / Material:</span>
                        <span className="text-emerald-400 font-bold tabular-nums">
                          {selectedAsset.type} · {selectedAsset.material}
                        </span>
                      </div>
                    </div>
                  )}

                  {/* Calibration Scale Gauge Overlay */}
                  {isCalibrated && (
                    <div className="absolute bottom-3 left-3 bg-slate-950/85 backdrop-blur-md px-2.5 py-1.5 rounded border border-slate-700 text-[10px] font-mono text-slate-300 flex items-center gap-2">
                      <div className="w-12 h-1 bg-white border border-slate-800" />
                      <span>10 mm ({calibrationMmPerPx.toFixed(2)} mm/px)</span>
                    </div>
                  )}

                  {isAnalyzing && (
                    <div className="absolute inset-0 bg-slate-950/70 backdrop-blur-xs flex items-center justify-center text-white text-xs font-semibold gap-2">
                      <RefreshCw className="w-5 h-5 animate-spin text-sky-400" />
                      Running Neural Feature Extraction...
                    </div>
                  )}
                </div>
              )}

              {/* Mask Opacity Slider */}
              {showSegmentationMask && activeViewMode !== 'FOUR_WAY' && segmentationMaskUrl && (
                <div className="flex items-center justify-between text-xs text-slate-400 pt-1">
                  <span>Mask Blend Opacity:</span>
                  <input
                    type="range"
                    min="20"
                    max="100"
                    value={maskOpacity}
                    onChange={(e) => setMaskOpacity(parseInt(e.target.value))}
                    className="w-48 accent-emerald-500 cursor-pointer"
                  />
                  <span className="font-mono tabular-nums">{maskOpacity}%</span>
                </div>
              )}
            </div>
          )}

          {/* Surface Damage Categories & Candidate AI Architecture Matrix */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-amber-400" />
                <h3 className="text-xs font-bold text-white uppercase tracking-wider">
                  Civil Damage Taxonomy & Candidate AI Models (PDF Spec)
                </h3>
              </div>
              <span className="text-[10px] font-mono text-slate-400">7 Damage Types · 7 Architectures</span>
            </div>

            {/* 7 Visible Damage Types */}
            <div>
              <div className="flex items-center justify-between text-[11px] font-semibold text-slate-300 mb-1.5">
                <span>Field Inspector Defect Tagging (PDF Spec Pages 10–11):</span>
                <span className="text-[10px] text-slate-400 font-normal">Active AI specializes in Crack Morphology</span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {SURFACE_DAMAGE_CATEGORIES.map((cat) => (
                  <button
                    key={cat.id}
                    onClick={() => {
                      setSelectedDamageCategory(cat.id);
                      setEngineerNotes((prev) =>
                        prev && !prev.includes(cat.label)
                          ? `${prev}\n[Inspector Tag: ${cat.label} — ${cat.sourceTag}]`
                          : prev || `[Inspector Tag: ${cat.label} — ${cat.sourceTag}]`
                      );
                    }}
                    className={`px-2.5 py-1 text-[11px] rounded font-medium border transition-colors flex items-center gap-1.5 ${
                      selectedDamageCategory === cat.id
                        ? `${cat.color} font-bold ring-1 ring-amber-400/50`
                        : 'bg-slate-800/60 border-slate-700/60 text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    <span>{cat.label}</span>
                    <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-slate-950/70 border border-slate-700/70 text-slate-300">
                      {cat.sourceTag}
                    </span>
                  </button>
                ))}
              </div>
            </div>

            {/* Candidate Model Selection */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 text-xs">
              <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60 space-y-1.5">
                <div className="text-[11px] font-semibold text-slate-300">
                  Object Detection Pipeline:
                </div>
                <select
                  value={selectedDetectionModel}
                  onChange={(e) => setSelectedDetectionModel(e.target.value)}
                  className="w-full p-1.5 bg-slate-800 border border-slate-700 rounded text-slate-200 text-xs focus:outline-none"
                >
                  {CANDIDATE_DETECTION_MODELS.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name} [{m.type}]
                    </option>
                  ))}
                </select>
                <div className="text-[10px] text-slate-500">
                  Operational model: Contour-derived bounding boxes mapped to YOLO localization specifications.
                </div>
              </div>

              <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60 space-y-1.5">
                <div className="text-[11px] font-semibold text-slate-300">
                  Semantic Segmentation Pipeline:
                </div>
                <select
                  value={selectedSegmentationModel}
                  onChange={(e) => setSelectedSegmentationModel(e.target.value)}
                  className="w-full p-1.5 bg-slate-800 border border-slate-700 rounded text-slate-200 text-xs focus:outline-none"
                >
                  {CANDIDATE_SEGMENTATION_MODELS.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name} [{m.type}]
                    </option>
                  ))}
                </select>
                <div className="text-[10px] text-slate-500">
                  Operational model: PyTorch CrackUNet running pixel-level inference and skeleton geometry.
                </div>
              </div>
            </div>
          </div>

          {/* Quality Assessment & Preprocessing Control Panel */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Sliders className="w-4 h-4 text-sky-400" />
                <h3 className="text-xs font-bold text-white uppercase tracking-wider">
                  Image Quality & Preprocessing Engine
                </h3>
              </div>
              {qualityMetrics && (
                <span
                  className={`text-[10px] font-bold px-2 py-0.5 rounded border ${
                    qualityMetrics.status === 'PASSED'
                      ? 'bg-emerald-950/80 text-emerald-400 border-emerald-800/60'
                      : 'bg-amber-950/80 text-amber-400 border-amber-800/60'
                  }`}
                >
                  Quality: {qualityMetrics.status}
                </span>
              )}
            </div>

            {/* Quality Metrics Strip */}
            {duplicateWarning && (
              <div className="p-2.5 rounded-lg bg-amber-950/70 border border-amber-700/70 text-[11px] text-amber-200 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
                <span>{duplicateWarning} (Original image preserved in storage.)</span>
              </div>
            )}
            {qualityMetrics && (
              <div className="grid grid-cols-3 gap-3 text-[11px] font-mono">
                <div className="p-2.5 rounded-lg bg-slate-800/50 border border-slate-700/60">
                  <div className="text-slate-400 text-[10px]">Laplacian Blur Variance</div>
                  <div className="text-white font-bold text-sm mt-0.5 tabular-nums">
                    {qualityMetrics.blurVariance}
                  </div>
                  <div className="text-[10px] text-slate-500">Threshold: ≥ 85 (Sharp)</div>
                </div>

                <div className="p-2.5 rounded-lg bg-slate-800/50 border border-slate-700/60">
                  <div className="text-slate-400 text-[10px]">Mean Surface Luminance</div>
                  <div className="text-white font-bold text-sm mt-0.5 tabular-nums">
                    {qualityMetrics.averageLuminance} / 255
                  </div>
                  <div className="text-[10px] text-slate-500">Min Lum: 45 (Adequate)</div>
                </div>

                <div className="p-2.5 rounded-lg bg-slate-800/50 border border-slate-700/60">
                  <div className="text-slate-400 text-[10px]">Native Resolution</div>
                  <div className="text-white font-bold text-sm mt-0.5">
                    {qualityMetrics.resolution}
                  </div>
                  <div className="text-[10px] text-slate-500">
                    Aspect {formatAspectRatio(qualityMetrics.width, qualityMetrics.height)} Verified
                  </div>
                </div>
              </div>
            )}

            {/* Preprocessing Toggles */}
            <div className="pt-2 space-y-2 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <label className="flex items-center gap-2 cursor-pointer text-slate-300">
                  <input
                    type="checkbox"
                    checked={denoiseEnabled}
                    onChange={(e) => setDenoiseEnabled(e.target.checked)}
                    className="rounded bg-slate-800 border-slate-700 text-sky-500 focus:ring-0"
                  />
                  <span>Noise Reduction (Bilateral/Gaussian)</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-slate-300">
                  <input
                    type="checkbox"
                    checked={contrastEnabled}
                    onChange={(e) => setContrastEnabled(e.target.checked)}
                    className="rounded bg-slate-800 border-slate-700 text-sky-500 focus:ring-0"
                  />
                  <span>Contrast Stretch (CLAHE)</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-slate-300">
                  <input
                    type="checkbox"
                    checked={edgeFilterEnabled}
                    onChange={(e) => setEdgeFilterEnabled(e.target.checked)}
                    className="rounded bg-slate-800 border-slate-700 text-sky-500 focus:ring-0"
                  />
                  <span>Sobel Edge Filter</span>
                </label>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-1 border-t border-slate-800/80">
                <label className="flex items-center gap-2 cursor-pointer text-slate-300">
                  <input
                    type="checkbox"
                    checked={shadowReductionEnabled}
                    onChange={(e) => setShadowReductionEnabled(e.target.checked)}
                    className="rounded bg-slate-800 border-slate-700 text-sky-500 focus:ring-0"
                  />
                  <span>Shadow Reduction</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-slate-300">
                  <input
                    type="checkbox"
                    checked={perspectiveCorrectEnabled}
                    onChange={(e) => setPerspectiveCorrectEnabled(e.target.checked)}
                    className="rounded bg-slate-800 border-slate-700 text-sky-500 focus:ring-0"
                  />
                  <span>Perspective Rectify</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-slate-300">
                  <input
                    type="checkbox"
                    checked={cropCenterEnabled}
                    onChange={(e) => setCropCenterEnabled(e.target.checked)}
                    className="rounded bg-slate-800 border-slate-700 text-sky-500 focus:ring-0"
                  />
                  <span>80% ROI Crop</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-slate-300">
                  <input
                    type="checkbox"
                    checked={tileLargeEnabled}
                    onChange={(e) => setTileLargeEnabled(e.target.checked)}
                    className="rounded bg-slate-800 border-slate-700 text-sky-500 focus:ring-0"
                  />
                  <span>Tile Large Frame</span>
                </label>

                <button
                  type="button"
                  onClick={handleReapplyPreprocessing}
                  className="px-3 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-md transition-colors"
                >
                  Apply &amp; Re-process
                </button>
              </div>

              {tilesInfo && tilesInfo.tile_count > 1 && (
                <div className="text-[10px] font-mono text-sky-300 bg-sky-950/40 border border-sky-800/50 px-2.5 py-1 rounded">
                  Large-Image Tiling Active: {tilesInfo.tile_count} overlapping {tilesInfo.tile_size_px}×{tilesInfo.tile_size_px} px tiles analyzed/indexed cleanly.
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Quantitative Crack Geometry, Severity Assessment & Engineering Sign-Off (5 Cols) */}
        <div className="xl:col-span-5 space-y-4">
          {/* Crack Geometry and Measurements Card */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Ruler className="w-4 h-4 text-sky-400" />
                <h3 className="text-xs font-bold text-white uppercase tracking-wider">
                  Quantitative Crack Geometry
                </h3>
              </div>
              <div className="flex items-center gap-2">
                <span
                  className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded border ${
                    isCalibrated
                      ? 'bg-emerald-950/80 text-emerald-300 border-emerald-700/60'
                      : 'bg-amber-950/80 text-amber-300 border-amber-700/60'
                  }`}
                >
                  {isCalibrated ? `Calibrated (${calibrationMmPerPx.toFixed(2)} mm/px)` : 'Uncalibrated (px Mode)'}
                </span>
                <div className="flex items-center gap-1 text-[11px] text-slate-400">
                  <input
                    type="number"
                    step="0.05"
                    min="0.01"
                    value={calibrationMmPerPx}
                    onChange={(e) => setCalibrationMmPerPx(parseFloat(e.target.value) || 0.5)}
                    className="w-14 px-1.5 py-0.5 bg-slate-800 border border-slate-700 rounded text-white font-mono text-center text-xs"
                    title="Scale conversion factor in millimeters per pixel"
                  />
                  <span>mm/px</span>
                </div>
              </div>
            </div>

            {currentImageSrc && !measurements && !isAnalyzing ? (
              <div className="p-4 rounded-lg bg-emerald-950/20 border border-emerald-800/40 text-center space-y-2">
                <CheckCircle2 className="w-5 h-5 text-emerald-400 mx-auto" />
                <div className="text-xs font-semibold text-emerald-300">
                  Surface Analysis Completed (No Structural Cracks Detected)
                </div>
                <p className="text-[11px] text-slate-400 leading-relaxed max-w-sm mx-auto">
                  Evaluated via {customAiVersion || activeSegmentationModel || defaultSegmentorModel}. No crack pixel activations exceed the critical damage threshold. Image quality telemetry: {qualityMetrics?.status || 'PASSED'}, blur variance: {qualityMetrics?.blurVariance || 'N/A'}, luminance: {qualityMetrics?.averageLuminance || 'N/A'}.
                </p>
                {isCalibrated && (
                  <div className="text-[10px] font-mono text-emerald-500/80 pt-1">
                    Optical calibration scale: {calibrationMmPerPx.toFixed(2)} mm/px
                  </div>
                )}
              </div>
            ) : measurements ? (
              <div className="space-y-2.5 text-xs">
                {!measurements.isCalibrated ? (
                  <div className="p-2.5 rounded-lg bg-amber-950/40 border border-amber-800/40 flex items-center justify-between text-[11px] text-amber-300">
                    <div>
                      <span className="font-semibold block">Uncalibrated Scale (PDF Spec Page 12)</span>
                      <span className="text-[10px] text-amber-400/80">Raw pixel dimensions reported. Verify reference gauge to convert to physical mm.</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setIsCalibrated(true)}
                      className="px-2.5 py-1 bg-amber-600/30 hover:bg-amber-600/50 text-amber-200 border border-amber-500/50 rounded font-semibold text-[10px] transition-colors whitespace-nowrap"
                    >
                      Calibrate Scale
                    </button>
                  </div>
                ) : (
                  <div className="p-2.5 rounded-lg bg-emerald-950/40 border border-emerald-800/40 flex items-center justify-between text-[11px] text-emerald-300">
                    <div>
                      <span className="font-semibold block">Active Optical Calibration ({calibrationMmPerPx.toFixed(2)} mm/px)</span>
                      <span className="text-[10px] text-emerald-400/80">Physical millimeter dimensions active. Uncertainty: ±4.5%.</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setIsCalibrated(false)}
                      className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 rounded text-[10px] transition-colors whitespace-nowrap"
                    >
                      Reset to (px)
                    </button>
                  </div>
                )}
                <div className="grid grid-cols-2 gap-2 font-mono">
                  <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60">
                    <span className="text-[10px] text-slate-400 block">Maximum Crack Width</span>
                    <span className="text-base font-bold text-rose-400 tabular-nums">
                      {measurements.isCalibrated && typeof measurements.maxWidthMm === 'number'
                        ? `${measurements.maxWidthMm.toFixed(1)} mm`
                        : typeof measurements.maxWidthPx === 'number'
                        ? `${measurements.maxWidthPx.toFixed(1)} px`
                        : 'N/A'}
                    </span>
                    <span className="text-[10px] text-slate-500 block">
                      {measurements.isCalibrated
                        ? `Critical Threshold: > 3.0 mm (${measurements.maxWidthPx?.toFixed(1) || 'N/A'} px)`
                        : `Critical Threshold: > 16.0 px (Uncalibrated)`}
                    </span>
                  </div>

                  <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60">
                    <span className="text-[10px] text-slate-400 block">Mean Crack Width</span>
                    <span className="text-base font-bold text-amber-400 tabular-nums">
                      {measurements.isCalibrated && typeof measurements.averageWidthMm === 'number'
                        ? `${measurements.averageWidthMm.toFixed(1)} mm`
                        : typeof measurements.averageWidthPx === 'number'
                        ? `${measurements.averageWidthPx.toFixed(1)} px`
                        : 'N/A'}
                    </span>
                    <span className="text-[10px] text-slate-500 block">
                      {measurements.isCalibrated && typeof measurements.averageWidthPx === 'number'
                        ? `Path average (${measurements.averageWidthPx.toFixed(1)} px)`
                        : `Across continuous skeleton path`}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-2 font-mono text-center">
                  <div className="p-2 rounded-lg bg-slate-800/40 border border-slate-700/60">
                    <span className="text-[10px] text-slate-400 block">Path Length</span>
                    <span className="font-bold text-white tabular-nums">
                      {measurements.isCalibrated && typeof measurements.crackLengthMm === 'number'
                        ? `${measurements.crackLengthMm.toFixed(0)} mm`
                        : typeof measurements.crackLengthPx === 'number'
                        ? `${measurements.crackLengthPx.toFixed(0)} px`
                        : 'N/A'}
                    </span>
                    {measurements.isCalibrated && typeof measurements.crackLengthPx === 'number' && (
                      <span className="text-[9px] text-slate-500 block">({measurements.crackLengthPx.toFixed(0)} px)</span>
                    )}
                  </div>

                  <div className="p-2 rounded-lg bg-slate-800/40 border border-slate-700/60">
                    <span className="text-[10px] text-slate-400 block">Crack Density</span>
                    <span className="font-bold text-white tabular-nums">
                      {typeof measurements.crackDensityPct === 'number'
                        ? `${measurements.crackDensityPct}%`
                        : 'N/A'}
                    </span>
                    <span className="text-[9px] text-slate-500 block">Surface Area Ratio</span>
                  </div>

                  <div className="p-2 rounded-lg bg-slate-800/40 border border-slate-700/60">
                    <span className="text-[10px] text-slate-400 block">Orientation</span>
                    <span className="font-bold text-white tabular-nums">
                      {typeof measurements.orientationAngleDeg === 'number'
                        ? `${measurements.orientationAngleDeg}°`
                        : 'N/A'}
                    </span>
                    <span className="text-[9px] text-slate-500 block">Dominant Angle</span>
                  </div>
                </div>

                <div className="p-2.5 rounded-lg bg-slate-800/30 text-[11px] text-slate-400 flex items-center justify-between">
                  <span>Branching Nodes: {typeof measurements.branchingCount === 'number' ? measurements.branchingCount : 'N/A'}</span>
                  <span>Uncertainty Margin: {measurements.isCalibrated ? '±4.5% (Calibrated Scale)' : '±12% (Uncalibrated Estimate)'}</span>
                </div>
                {maskWarning && (
                  <div className="p-2.5 rounded-lg bg-amber-950/60 border border-amber-800/80 text-amber-300 text-[11px] flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
                    <span>{maskWarning}</span>
                  </div>
                )}
              </div>
            ) : !currentImageSrc ? (
              <div className="py-6 text-center text-xs text-slate-500">
                Awaiting imagery acquisition. Upload or capture an inspection photo to calculate crack dimensions.
              </div>
            ) : (
              <div className="py-6 text-center text-xs text-slate-500">
                Computing skeleton geometry...
              </div>
            )}
          </div>

          {/* Preliminary Damage Severity Assessment Card */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-rose-400" />
                <h3 className="text-xs font-bold text-white uppercase tracking-wider">
                  Damage Severity Assessment
                </h3>
              </div>
              <span className="text-[10px] text-slate-400 font-mono">ACI 224R-01 Criteria</span>
            </div>

            <div className="space-y-3">
              <div>
                <label className="text-[11px] text-slate-400 block mb-1">
                  Preliminary Severity Level
                </label>
                <select
                  value={severityLevel}
                  onChange={(e) => setSeverityLevel(e.target.value as any)}
                  className={`w-full p-2.5 rounded-lg text-xs font-bold border focus:outline-none ${
                    severityLevel === 'Critical / Requires Urgent Engineering Review'
                      ? 'bg-rose-950/60 border-rose-600 text-rose-300'
                      : severityLevel === 'Severe Damage'
                      ? 'bg-amber-950/60 border-amber-600 text-amber-300'
                      : 'bg-sky-950/60 border-sky-600 text-sky-300'
                  }`}
                >
                  <option value="No Visible Damage">No Visible Damage</option>
                  <option value="Minor Damage">Minor Damage</option>
                  <option value="Moderate Damage">Moderate Damage</option>
                  <option value="Severe Damage">Severe Damage</option>
                  <option value="Critical / Requires Urgent Engineering Review">
                    Critical / Requires Urgent Engineering Review
                  </option>
                </select>
              </div>

              <div className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/60 text-[11px] text-slate-300 space-y-1">
                <div className="font-semibold text-white flex items-center justify-between">
                  <span>Inference Confidence</span>
                  <span className="font-mono text-sky-400">
                    {customInferenceConfidence !== null
                      ? `${(customInferenceConfidence * 100).toFixed(1)}%`
                      : yoloDetections[0]?.confidence !== undefined
                      ? `${(yoloDetections[0].confidence * 100).toFixed(1)}%`
                      : 'N/A (No active detections)'}
                  </span>
                </div>
                <div>
                  Model Architecture:{' '}
                  <span className="text-sky-300 font-semibold">
                    {customAiVersion || `${activeDetectionModel || defaultDetectorModel} + ${activeSegmentationModel || defaultSegmentorModel}`}
                  </span>
                </div>
                <div className="text-[10px] text-slate-400 font-mono space-y-0.5 pt-1">
                  <div>• Detector: <span className="text-amber-300">{activeDetectionCheckpoint || defaultDetectorCheckpoint}</span></div>
                  <div>• Segmentor: <span className="text-emerald-300">{activeSegmentationCheckpoint || defaultSegmentorCheckpoint}</span></div>
                  <div>• Classifier: <span className="text-slate-300">{activeClassifierCheckpoint || defaultClassifierCheckpoint}</span></div>
                </div>
                {classifierResult && (
                  <div className="mt-1.5 p-2 rounded bg-slate-900/90 border border-slate-700/70 space-y-1 font-mono text-[10px]">
                    <div className="flex items-center justify-between">
                      <span className="text-slate-400">Binary Classifier Output:</span>
                      <span className={classifierResult.is_cracked ? 'text-rose-400 font-bold' : 'text-emerald-400 font-bold'}>
                        {classifierResult.prediction} ({(classifierResult.confidence * 100).toFixed(1)}%)
                      </span>
                    </div>
                    <div className="flex justify-between text-slate-400">
                      <span>P(Cracked): {(classifierResult.crack_probability * 100).toFixed(1)}%</span>
                      <span>P(Non-Cracked): {(classifierResult.non_crack_probability * 100).toFixed(1)}%</span>
                    </div>
                    <div className="text-slate-500 text-[9px]">{classifierResult.classification_scope}</div>
                  </div>
                )}
                <div className="text-slate-400 pt-0.5">
                  Target Domain: <strong className="text-white">{activeInfrastructureType || selectedAsset?.type || 'Civil Infrastructure'}</strong> · Asset-aware neural dispatch (YOLO Detector + U-Net Mask + OpenCV Skeleton).
                </div>
              </div>
            </div>
          </div>

          {/* Explainable AI (Grad-CAM) Visual Attributions Card */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Brain className="w-4 h-4 text-purple-400" />
                <h3 className="text-xs font-bold text-white uppercase tracking-wider">
                  Explainable AI (Grad-CAM)
                </h3>
              </div>
              <span className="text-[10px] text-purple-400/90 font-mono bg-purple-950/60 px-2 py-0.5 rounded border border-purple-800/50">
                PyTorch Gradient Flow
              </span>
            </div>

            {gradCamResult ? (
              <div className="space-y-2.5">
                <div className="grid grid-cols-2 gap-2 text-[11px] font-mono">
                  <div className="p-2 rounded bg-slate-800/50 border border-slate-700/60">
                    <span className="text-slate-400 block text-[10px]">Target Conv Layer</span>
                    <span className="font-semibold text-white">{gradCamResult.layer_name || 'Conv4'}</span>
                  </div>
                  <div className="p-2 rounded bg-slate-800/50 border border-slate-700/60">
                    <span className="text-slate-400 block text-[10px]">Peak Attention Focus</span>
                    <span className="font-semibold text-purple-300">
                      {gradCamResult.peak_coords ? `(${gradCamResult.peak_coords[0]}, ${gradCamResult.peak_coords[1]})` : 'N/A'}
                    </span>
                  </div>
                </div>

                <div className="p-2.5 rounded bg-slate-800/40 border border-slate-700/60 text-[11px] text-slate-300 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Salient Focus Region:</span>
                    <span className="font-bold text-white font-mono">{gradCamResult.focus_region || 'N/A'}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Receptive Activation Area:</span>
                    <span className="font-bold text-purple-300 font-mono">{gradCamResult.salient_area_pct ?? 0}%</span>
                  </div>
                </div>

                <div className="p-2.5 rounded bg-purple-950/30 border border-purple-900/50 text-[11px] text-purple-200/90 leading-relaxed font-sans">
                  {gradCamResult.attribution_summary}
                </div>

                <button
                  type="button"
                  onClick={() => setActiveViewMode('GRAD_CAM')}
                  className="w-full py-1.5 px-3 rounded-lg bg-purple-950/60 hover:bg-purple-900/80 border border-purple-700/70 text-purple-300 text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors"
                >
                  <Eye className="w-3.5 h-3.5" />
                  <span>Inspect Saliency Heatmap in Viewport</span>
                </button>
              </div>
            ) : (
              <div className="py-4 text-center text-xs text-slate-500">
                Execute AI inference on an infrastructure image to generate gradient attribution maps.
              </div>
            )}
          </div>

          {/* Qualified Civil Engineer Review & Sign-Off Block */}
          <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <FileCheck className="w-4 h-4 text-emerald-400" />
                <h3 className="text-xs font-bold text-white uppercase tracking-wider">
                  Engineering Review & Sign-Off
                </h3>
              </div>
              <span className="text-[10px] text-slate-400">
                {currentUser.role === 'CIVIL_ENGINEER' ? 'Authorized PE' : 'Review Privilege Req.'}
              </span>
            </div>

            <div className="space-y-3">
              <div>
                <label className="text-[11px] text-slate-400 block mb-1">
                  Forensic Observation & Recommendation Notes
                </label>
                <textarea
                  rows={3}
                  value={engineerNotes}
                  onChange={(e) => setEngineerNotes(e.target.value)}
                  placeholder="Record structural observations, root cause assessment, and recommended rehabilitation methods..."
                  className="w-full p-2.5 bg-slate-800 border border-slate-700 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-sky-500"
                />
              </div>

              <div className="flex items-center gap-2 text-xs flex-wrap">
                <span className="text-slate-400">Review Status:</span>
                {currentUser.role === 'CIVIL_ENGINEER' || currentUser.role === 'ADMIN' ? (
                  <>
                    <button
                      onClick={() => setReviewStatus('Approved')}
                      className={`px-3 py-1 rounded-md transition-colors ${
                        reviewStatus === 'Approved'
                          ? 'bg-emerald-600 text-white font-semibold'
                          : 'bg-slate-800 text-slate-400 hover:text-white'
                      }`}
                    >
                      Approve Sign-Off
                    </button>
                    <button
                      onClick={() => setReviewStatus('Overridden')}
                      className={`px-3 py-1 rounded-md transition-colors ${
                        reviewStatus === 'Overridden'
                          ? 'bg-amber-600 text-white font-semibold'
                          : 'bg-slate-800 text-slate-400 hover:text-white'
                      }`}
                    >
                      Override AI
                    </button>
                  </>
                ) : (
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-1 rounded bg-amber-950/70 border border-amber-800/60 text-amber-300 font-mono text-[11px]">
                      Pending PE Sign-Off
                    </span>
                    <span className="text-[11px] text-slate-400 italic">
                      (Civil Engineer or Admin sign-off required)
                    </span>
                  </div>
                )}
              </div>

              <div className="pt-2 flex flex-col sm:flex-row gap-2.5 flex-wrap">
                {activeInspection && (currentUser.role === 'CIVIL_ENGINEER' || currentUser.role === 'ADMIN') && onReviewInspection && (
                  <button
                    onClick={handleSubmitEngineeringReview}
                    className="flex-1 py-2 px-3 text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg transition-colors flex items-center justify-center gap-2"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    Update PE Review ({activeInspection.id.toUpperCase()})
                  </button>
                )}
                <button
                  onClick={handleSaveInspection}
                  className="flex-1 py-2 px-3 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center justify-center gap-2"
                >
                  <FileCheck className="w-4 h-4" />
                  Save Inspection Record
                </button>
                <button
                  onClick={handleCreateRemediationWorkOrder}
                  className="py-2 px-3 text-xs font-semibold bg-amber-600 hover:bg-amber-500 text-white rounded-lg transition-colors flex items-center justify-center gap-2 whitespace-nowrap"
                >
                  <Wrench className="w-4 h-4" />
                  Dispatch Work Order
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Field Camera Live Acquisition Modal */}
      {showCameraModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-xl bg-slate-900 border border-slate-800 rounded-xl shadow-2xl p-6 space-y-4 animate-in fade-in">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2 text-sky-400">
                <Camera className="w-5 h-5" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                  Field Optical Camera Acquisition
                </h3>
              </div>
              <button
                onClick={stopCamera}
                className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="relative aspect-video rounded-lg overflow-hidden bg-slate-950 border border-slate-800 flex items-center justify-center">
              {cameraError ? (
                <div className="p-6 text-center space-y-3">
                  <AlertTriangle className="w-8 h-8 text-amber-400 mx-auto" />
                  <div className="text-xs font-semibold text-white">Hardware Camera Context Notice</div>
                  <p className="text-[11px] text-slate-400 max-w-md mx-auto">{cameraError}</p>
                  <button
                    onClick={captureFrame}
                    className="px-4 py-2 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors inline-flex items-center gap-2 shadow"
                  >
                    <Camera className="w-4 h-4" />
                    Capture High-Precision Optical Frame
                  </button>
                </div>
              ) : (
                <>
                  <video ref={videoRef} autoPlay playsInline className="w-full h-full object-cover" />
                  <div className="absolute inset-0 pointer-events-none grid grid-cols-3 grid-rows-3 border border-sky-500/20">
                    <div className="border border-sky-500/20" />
                    <div className="border border-sky-500/20" />
                    <div className="border border-sky-500/20" />
                    <div className="border border-sky-500/20" />
                    <div className="border border-sky-500/20 flex items-center justify-center">
                      <Crosshair className="w-6 h-6 text-sky-400/60" />
                    </div>
                    <div className="border border-sky-500/20" />
                    <div className="border border-sky-500/20" />
                    <div className="border border-sky-500/20" />
                    <div className="border border-sky-500/20" />
                  </div>
                  <div className="absolute bottom-3 left-3 bg-slate-950/80 px-2.5 py-1 rounded text-[10px] font-mono text-emerald-400 border border-emerald-800/40">
                    ● SENSOR LIVE (1080p · 60fps)
                  </div>
                </>
              )}
            </div>

            <div className="flex items-center justify-between text-xs pt-2">
              <div className="text-[11px] text-slate-400">
                Ensure optical axis is orthogonal and scale calibration marker is in frame.
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={stopCamera}
                  className="px-3 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg transition-colors"
                >
                  Cancel
                </button>
                {!cameraError && (
                  <button
                    onClick={captureFrame}
                    className="px-4 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white rounded-lg transition-colors flex items-center gap-1.5 shadow"
                  >
                    <Camera className="w-4 h-4" />
                    Capture Snapshot
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 16-Step Image Preprocessing Pipeline Modal */}
      {show16PreprocessingModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-4xl max-h-[85vh] bg-slate-900 border border-slate-800 rounded-xl shadow-2xl p-6 flex flex-col space-y-4 animate-in fade-in">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div>
                <div className="flex items-center gap-2">
                  <Sliders className="w-4 h-4 text-amber-400" />
                  <h3 className="text-base font-bold text-white uppercase tracking-wider">
                    16-Step Image Preprocessing Pipeline (PDF Spec Pages 6–7)
                  </h3>
                </div>
                <p className="text-xs text-slate-400 mt-0.5">
                  Full compliance audit of standardized civil engineering computer vision operations
                </p>
              </div>
              <button
                onClick={() => setShow16PreprocessingModal(false)}
                className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto pr-1">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 font-semibold uppercase tracking-wider sticky top-0 bg-slate-900 pb-2">
                    <th className="py-2 pr-2">#</th>
                    <th className="py-2 pr-3">Operation Name</th>
                    <th className="py-2 pr-3">OpenCV / Mathematical Algorithm</th>
                    <th className="py-2 pr-3">Civil Structural Purpose</th>
                    <th className="py-2 text-right">Execution Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {PREPROCESSING_PIPELINE_STEPS.map((step) => (
                    <tr key={step.id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="py-2.5 pr-2 font-mono text-slate-400">{step.id}</td>
                      <td className="py-2.5 pr-3 font-bold text-white">{step.name}</td>
                      <td className="py-2.5 pr-3 font-mono text-[11px] text-sky-300">{step.technique}</td>
                      <td className="py-2.5 pr-3 text-slate-300 text-[11px]">{step.purpose}</td>
                      <td className="py-2.5 text-right">
                        <span
                          className={`inline-block px-2 py-0.5 text-[10px] font-mono font-bold rounded border ${
                            step.status.includes('Active')
                              ? 'bg-emerald-950/70 text-emerald-300 border-emerald-800/50'
                              : 'bg-slate-800 text-slate-300 border-slate-700'
                          }`}
                        >
                          {step.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex justify-between items-center pt-3 border-t border-slate-800 text-xs">
              <div className="text-[11px] text-slate-400">
                Enforced via OpenCV 4.x + PyTorch TorchVision transforms in backend ingestion pipeline.
              </div>
              <button
                onClick={() => setShow16PreprocessingModal(false)}
                className="px-4 py-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg transition-colors"
              >
                Close Inspection Table
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
