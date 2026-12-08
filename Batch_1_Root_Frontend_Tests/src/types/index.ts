export type UserRole = 
  | 'CIVIL_ENGINEER' 
  | 'INSPECTOR' 
  | 'MAINTENANCE_ENGINEER' 
  | 'MANAGER' 
  | 'ADMIN';

export const ROLE_LABELS: Record<UserRole, string> = {
  CIVIL_ENGINEER: 'Civil Engineer',
  INSPECTOR: 'Infrastructure Inspector',
  MAINTENANCE_ENGINEER: 'Maintenance Engineer',
  MANAGER: 'Infrastructure Manager',
  ADMIN: 'Administrator'
};

export const ROLE_ALLOWED_TABS: Record<UserRole, string[]> = {
  CIVIL_ENGINEER: ['dashboard', 'assets', 'inspection', 'map', 'progression', 'analytics', 'maintenance', 'models', 'reports'],
  INSPECTOR: ['dashboard', 'assets', 'inspection', 'map', 'progression', 'reports'],
  MAINTENANCE_ENGINEER: ['dashboard', 'assets', 'map', 'maintenance', 'reports'],
  MANAGER: ['dashboard', 'assets', 'map', 'progression', 'analytics', 'maintenance', 'reports'],
  ADMIN: ['dashboard', 'assets', 'inspection', 'map', 'progression', 'analytics', 'maintenance', 'models', 'reports', 'audit']
};

export function canAccessTab(role: UserRole | string | undefined, tab: string): boolean {
  if (!role) return tab === 'dashboard';
  const normalized = role.toUpperCase().replace(/\s+/g, '_') as UserRole;
  const allowed = ROLE_ALLOWED_TABS[normalized] || ['dashboard'];
  return allowed.includes(tab);
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  department: string;
  licenseNumber?: string;
  avatar: string;
}

export type InfrastructureType = 
  | 'Bridges' 
  | 'Buildings' 
  | 'Roads' 
  | 'Tunnels' 
  | 'Dams' 
  | 'Concrete structures' 
  | 'Retaining walls' 
  | 'Industrial structures';

export type MaterialType = 
  | 'Reinforced Concrete' 
  | 'Pre-stressed Concrete' 
  | 'Steel-Concrete Composite' 
  | 'Masonry' 
  | 'Asphalt Composite';

export type ConditionRating = 
  | 'Good' 
  | 'Fair' 
  | 'Poor' 
  | 'Critical' 
  | 'Under Maintenance';

export interface InfrastructureAsset {
  id: string;
  code: string;
  name: string;
  type: InfrastructureType;
  locationName: string;
  latitude: number;
  longitude: number;
  constructionYear: number;
  material: MaterialType;
  department: string;
  inspectionFrequencyMonths: number;
  lastInspectedDate: string;
  nextInspectionDue: string;
  currentCondition: ConditionRating;
  healthIndex: number; // 0 - 100
  imageUrl: string;
  description: string;
  criticalityTier: 'Tier 1 - Critical' | 'Tier 2 - Major' | 'Tier 3 - Secondary';
  createdAt: string;
  updatedAt: string;
}

export type InspectionStatus = 
  | 'Pending' 
  | 'In-Progress' 
  | 'Completed' 
  | 'Review-Required';

export type DamageSeverityLevel = 
  | 'No Visible Damage' 
  | 'Minor Damage' 
  | 'Moderate Damage' 
  | 'Severe Damage' 
  | 'Critical / Requires Urgent Engineering Review';

export type MaintenancePriority = 
  | 'Routine Monitoring' 
  | 'Low Priority' 
  | 'Medium Priority' 
  | 'High Priority' 
  | 'Urgent Engineering Review';

export type CrackType = 
  | 'Longitudinal' 
  | 'Transverse' 
  | 'Diagonal' 
  | 'Vertical' 
  | 'Horizontal' 
  | 'Alligator/Map' 
  | 'Hairline' 
  | 'Random/Irregular';

export type SurfaceDamageType = 
  | 'Concrete spalling' 
  | 'Surface corrosion' 
  | 'Exposed reinforcement' 
  | 'Potholes' 
  | 'Surface deformation' 
  | 'Delamination indicators' 
  | 'Water leakage / staining' 
  | 'Surface deterioration' 
  | 'Material erosion';

export interface BoundingBox {
  x: number; // 0 to 1 normalized horizontal position
  y: number; // 0 to 1 normalized vertical position
  width: number; // 0 to 1 normalized width
  height: number; // 0 to 1 normalized height
  label: string;
  confidence: number;
  id?: string;
  pixel_x?: number;
  pixel_y?: number;
  pixel_width?: number;
  pixel_height?: number;
  orig_width?: number;
  orig_height?: number;
  class_id?: number;
  class_name?: string;
  source?: string;
  crackType?: CrackType;
  surfaceDamageType?: SurfaceDamageType;
}

export interface CrackMeasurement {
  crackLengthPx?: number;
  crackLengthMm?: number;
  averageWidthPx?: number;
  averageWidthMm?: number;
  maxWidthPx?: number;
  maxWidthMm?: number;
  crackAreaPx?: number;
  crackDensityPct?: number; // (Crack Area / Total Surface Area) * 100
  orientationAngleDeg?: number;
  branchingCount?: number;
  isCalibrated: boolean;
  calibrationScaleMmPerPx?: number;
  uncertaintyEstimatePct?: number;
}

export interface ImageQualityMetrics {
  resolution: string;
  width: number;
  height: number;
  blurVariance: number;
  isBlurry: boolean;
  averageLuminance: number;
  isLowLight: boolean;
  formatValid: boolean;
  status: 'PASSED' | 'WARNING' | 'FAILED';
  summaryNotes: string;
}

export interface PreprocessingStatus {
  noiseReductionApplied: boolean;
  contrastEnhanced: boolean;
  normalized: boolean;
  edgeFilterApplied: boolean;
  roiExtracted: boolean;
  processedCanvasDataUrl?: string;
}

export interface XAIMapData {
  gradCamOverlayUrl?: string;
  attentionHeatmapPct: number;
  topContributingFeature: string;
  saliencyConfidence: number;
}

export interface InspectionImageRecord {
  id: string;
  inspectionId: string;
  assetId: string;
  title: string;
  structuralComponent: string;
  originalUrl: string;
  preprocessedUrl?: string;
  timestamp: string;
  quality: ImageQualityMetrics;
  preprocessing: PreprocessingStatus;
  detections: BoundingBox[];
  measurements?: CrackMeasurement;
  preliminarySeverity: DamageSeverityLevel;
  primaryCrackType?: CrackType;
  primarySurfaceDamage?: SurfaceDamageType;
  modelConfidence?: number;
  modelVersion?: string;
  xai?: XAIMapData;
}

export interface InspectionRecord {
  id: string;
  assetId: string;
  assetName: string;
  inspectorId: string;
  inspectorName: string;
  inspectionDate: string;
  status: InspectionStatus;
  notes: string;
  weatherCondition: string;
  images: InspectionImageRecord[];
  overallSeverity: DamageSeverityLevel;
  maintenancePriority: MaintenancePriority;
  engineerReviewStatus: 'Pending Review' | 'Approved' | 'Overridden' | 'Flagged For Retest';
  engineerReviewNotes?: string;
  reviewedBy?: string;
  reviewedAt?: string;
  gpsLatitude?: number;
  gpsLongitude?: number;
  dueDate?: string;
  assignedBy?: string;
  createdAt: string;
  updatedAt: string;
}

export type WorkOrderStatus = 
  | 'Open' 
  | 'Scheduled' 
  | 'In Progress' 
  | 'Repaired' 
  | 'Verified';

export interface MaintenanceTask {
  id: string;
  code: string;
  inspectionId: string;
  assetId: string;
  assetName: string;
  title: string;
  description: string;
  priority: MaintenancePriority;
  status: WorkOrderStatus;
  assignedToName: string;
  assignedToRole: string;
  targetDeadline: string;
  recommendedAction: string;
  estimatedCostUsd: number;
  actualCostUsd?: number;
  materialsUsed?: string;
  equipmentUsed?: string;
  repairPhotoUrl?: string;
  repairNotes?: string;
  createdDate: string;
  completedDate?: string;
  engineerSignOff: boolean;
}

export interface AIModelRecord {
  id: string;
  numericId?: number;
  name: string;
  version: string;
  architecture: string;
  task: 'Object Detection' | 'Semantic Segmentation' | 'Classification' | 'Multi-Model Pipeline';
  trainingDataset: string;
  mAP50: number;
  diceScore: number;
  f1Score: number;
  inferenceTimeMs: number;
  status: 'Active' | 'Candidate' | 'Archived' | 'Production' | 'Validated';
  description: string;
}

export interface DatasetRecord {
  id: string;
  name: string;
  domain: string;
  totalImages: number;
  defectClasses: string[];
  splitRatio: string;
  annotationType: string;
  license: string;
  suitability: string;
}

export interface AuditLogEntry {
  id: string;
  timestamp: string;
  userId: string;
  userName: string;
  userRole: UserRole;
  action: string;
  entityType: 'Asset' | 'Inspection' | 'Review' | 'WorkOrder' | 'Model' | 'Security';
  entityId: string;
  details: string;
}

export interface NotificationItem {
  id: string;
  timestamp: string;
  title: string;
  message: string;
  type: 'info' | 'warning' | 'critical' | 'success';
  read: boolean;
  linkTab?: string;
}
