import {
  AIModelRecord,
  AuditLogEntry,
  DatasetRecord,
  InfrastructureAsset,
  InspectionRecord,
  MaintenanceTask,
  NotificationItem,
  UserProfile
} from '../types';

export const STORAGE_KEYS = {
  ASSETS: 'infrascan_assets_store',
  INSPECTIONS: 'infrascan_inspections_store',
  MAINTENANCE: 'infrascan_maintenance_store',
  LOGS: 'infrascan_logs_store',
  NOTIFICATIONS: 'infrascan_notifications_store',
  ACTIVE_USER: 'infrascan_active_user'
};

export const DATASETS: DatasetRecord[] = [
  {
    id: 'ds-sdnet',
    name: 'SDNET2018 Concrete Classification Dataset',
    domain: 'Concrete Bridge Decks, Walls & Pavements',
    totalImages: 56092,
    defectClasses: ['Cracked (8,484)', 'Non-cracked (47,608)'],
    splitRatio: '39,252 Train / 8,408 Val / 8,417 Test (15 duplicate pairs excluded)',
    annotationType: 'Folder-level Binary Classification (No Pixel Masks)',
    license: 'CC BY 4.0 (Utah State University)',
    suitability: 'Concrete crack presence triage (4-Stage CNN & ResNet18 v3.0.1)'
  },
  {
    id: 'ds-crackseg',
    name: 'CrackSeg Multi-Source Segmentation Benchmark',
    domain: 'Civil Concrete & Asphalt Surfaces (12 Academic Benchmarks)',
    totalImages: 11298,
    defectClasses: ['Crack Pixels (Binary Foreground)', 'Background Substrate'],
    splitRatio: '8,063 Clean Train / 1,422 Val / 1,695 Test (72 leaked copies excluded)',
    annotationType: 'Pixel-level Binary Masks (448x448 JPEG, Threshold T=128)',
    license: 'Open Academic Research (CFD, Crack500, DeepCrack, etc.)',
    suitability: 'Primary U-Net pixel-level crack segmentation and YOLOv8 crack localization'
  },
  {
    id: 'ds-ccss',
    name: 'CCSS Road-Crack Segmentation Dataset',
    domain: 'High-Fidelity Road & Pavement Surfaces',
    totalImages: 1128,
    defectClasses: ['Crack Foreground (0.86% pixels)', 'Defect-Free Negatives (27 imgs)'],
    splitRatio: '721 Train / 181 Val / 226 Test (Zero cross-split leakage)',
    annotationType: 'Pixel-wise Binary Segmentation Masks (512x512 JPEG)',
    license: 'Open Academic Research',
    suitability: 'Thin road crack boundary segmentation benchmarking (CCSS CrackUNet)'
  },
  {
    id: 'ds-rdd2022',
    name: 'RDD2022 Global Road Damage Dataset',
    domain: 'Roadway & Highway Pavements (6 Countries)',
    totalImages: 38385,
    defectClasses: ['Longitudinal Crack (D00)', 'Transverse Crack (D10)', 'Alligator Crack (D20)', 'Pothole (D40)', 'Other Corruption (D44)'],
    splitRatio: 'Official Train / Val / 5,758 Held-out Test Images',
    annotationType: 'YOLO Bounding Boxes (5 Road Distress Classes)',
    license: 'CC BY-SA 4.0 (Global Road Damage Detection Challenge)',
    suitability: 'Asset-aware road distress detection strictly routed to Roads domain'
  }
];

export function getStoredAssets(): InfrastructureAsset[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.ASSETS);
    if (!raw) return [];
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

export function saveAssets(assets: InfrastructureAsset[]): void {
  localStorage.setItem(STORAGE_KEYS.ASSETS, JSON.stringify(assets));
}

export function getStoredInspections(): InspectionRecord[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.INSPECTIONS);
    if (!raw) return [];
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

export function saveInspections(inspections: InspectionRecord[]): void {
  localStorage.setItem(STORAGE_KEYS.INSPECTIONS, JSON.stringify(inspections));
}

export function getStoredMaintenance(): MaintenanceTask[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.MAINTENANCE);
    if (!raw) return [];
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

export function saveMaintenance(tasks: MaintenanceTask[]): void {
  localStorage.setItem(STORAGE_KEYS.MAINTENANCE, JSON.stringify(tasks));
}

export function getStoredAuditLogs(): AuditLogEntry[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.LOGS);
    if (!raw) return [];
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

export function appendAuditLog(entry: Omit<AuditLogEntry, 'id' | 'timestamp'>): void {
  const logs = getStoredAuditLogs();
  const newEntry: AuditLogEntry = {
    id: `log-${Date.now()}`,
    timestamp: new Date().toISOString(),
    ...entry
  };
  logs.unshift(newEntry);
  localStorage.setItem(STORAGE_KEYS.LOGS, JSON.stringify(logs.slice(0, 100)));
}

export function getStoredNotifications(): NotificationItem[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.NOTIFICATIONS);
    if (!raw) return [];
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

export function saveNotifications(items: NotificationItem[]): void {
  localStorage.setItem(STORAGE_KEYS.NOTIFICATIONS, JSON.stringify(items));
}

export function getActiveUser(): UserProfile | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.ACTIVE_USER);
    if (!raw) return null;
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function saveActiveUser(user: UserProfile | null): void {
  if (user) {
    localStorage.setItem(STORAGE_KEYS.ACTIVE_USER, JSON.stringify(user));
  } else {
    localStorage.removeItem(STORAGE_KEYS.ACTIVE_USER);
  }
}
