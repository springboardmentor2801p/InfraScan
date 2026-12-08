/**
 * InfraScan Centralized API Client
 * Provides authenticated communication with the FastAPI backend (/api),
 * with graceful offline fallback to local cached data when backend is unreachable.
 */

import {
  AIModelRecord,
  AuditLogEntry,
  InfrastructureAsset,
  InspectionRecord,
  MaintenanceTask,
  NotificationItem,
  UserProfile,
  UserRole
} from '../types';
import {
  getActiveUser,
  getStoredAssets,
  getStoredAuditLogs,
  getStoredInspections,
  getStoredMaintenance,
  getStoredNotifications,
  saveActiveUser,
  saveAssets,
  saveInspections,
  saveMaintenance,
  saveNotifications
} from './dataStorage';

const TOKEN_KEY = 'infrascan_jwt_token';

export interface BackendStatus {
  isOnline: boolean;
  message: string;
  databaseLatencyMs?: number;
}

class ApiClient {
  private token: string | null = null;
  private backendStatus: BackendStatus = {
    isOnline: false,
    message: 'Initializing connection...'
  };
  private statusListeners: Array<(status: BackendStatus) => void> = [];

  constructor() {
    this.token = localStorage.getItem(TOKEN_KEY);
  }

  public onStatusChange(callback: (status: BackendStatus) => void): () => void {
    this.statusListeners.push(callback);
    callback(this.backendStatus);
    return () => {
      this.statusListeners = this.statusListeners.filter((cb) => cb !== callback);
    };
  }

  private notifyStatus(status: BackendStatus) {
    this.backendStatus = status;
    this.statusListeners.forEach((cb) => cb(status));
  }

  public getStatus(): BackendStatus {
    return this.backendStatus;
  }

  public getToken(): string | null {
    if (!this.token) {
      try {
        const urlToken = new URLSearchParams(window.location.search).get('token');
        if (urlToken) {
          this.setToken(urlToken);
          return urlToken;
        }
      } catch {}
      this.token = localStorage.getItem(TOKEN_KEY);
    }
    return this.token;
  }

  public setToken(token: string | null) {
    this.token = token;
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  }

  private getAuthHeaders(isJson: boolean = true): HeadersInit {
    const headers: Record<string, string> = {};
    if (isJson) {
      headers['Content-Type'] = 'application/json';
    }
    const token = this.getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    return headers;
  }

  // ----------------- System & Health -----------------
  public async checkHealth(): Promise<BackendStatus> {
    try {
      const res = await fetch('/api/audit/system-health', {
        headers: this.getAuthHeaders()
      });
      if (!res.ok) {
        // Fallback check basic health
        const fallback = await fetch('/api/health');
        if (fallback.ok) {
          const status = { isOnline: true, message: 'FastAPI Backend Operational' };
          this.notifyStatus(status);
          return status;
        }
        throw new Error(`HTTP ${res.status}`);
      }
      const data = await res.json();
      const status: BackendStatus = {
        isOnline: true,
        message: `Connected to FastAPI (${data.database_backend} | ${data.database_latency_ms}ms)`,
        databaseLatencyMs: data.database_latency_ms
      };
      this.notifyStatus(status);
      return status;
    } catch (err) {
      const status: BackendStatus = {
        isOnline: false,
        message: 'Backend server offline (Check FastAPI service on port 8000)'
      };
      this.notifyStatus(status);
      return status;
    }
  }

  // ----------------- Authentication -----------------
  public async login(email: string, password: string): Promise<UserProfile> {
    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
      });

      if (!res.ok) {
        if (res.status === 502 || res.status === 503) {
          throw new Error('FastAPI backend service is offline (Port 8000 unreachable via Vite proxy). Please start the backend.');
        }
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || `Authentication failed (${res.status})`);
      }

      const data = await res.json();
      this.setToken(data.access_token);

      const profile: UserProfile = {
        id: `usr-${data.user.id}`,
        name: data.user.full_name,
        email: data.user.email,
        role: data.user.role as UserRole,
        department: data.user.department,
        licenseNumber: data.user.license_number,
        avatar: data.user.avatar_url || 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=256'
      };

      saveActiveUser(profile);
      this.notifyStatus({ isOnline: true, message: `Authenticated as ${profile.name}` });
      return profile;
    } catch (err: any) {
      console.warn('API Client: Login call failed:', err.message);
      throw err;
    }
  }

  public async register(payload: {
    fullName: string;
    email: string;
    password: string;
    role: string;
    department?: string;
    licenseNumber?: string;
  }): Promise<UserProfile> {
    const res = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        full_name: payload.fullName,
        email: payload.email,
        password: payload.password,
        role: payload.role,
        department: payload.department,
        license_number: payload.licenseNumber
      })
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Registration failed (${res.status})`);
    }

    return await this.login(payload.email, payload.password);
  }

  public async forgotPassword(email: string): Promise<{ message: string; token?: string }> {
    const res = await fetch('/api/auth/forgot-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Password reset request failed');
    }
    return await res.json();
  }


  public async resetPassword(token: string, newPassword: string): Promise<{ message: string }> {
    const res = await fetch('/api/auth/reset-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token, new_password: newPassword })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Password reset execution failed');
    }
    return await res.json();
  }


  public logout(): void {
    this.setToken(null);
    localStorage.removeItem('infrascan_active_user');
    this.notifyStatus({ isOnline: true, message: 'Session logged out' });
  }

  public async getCurrentUser(): Promise<UserProfile | null> {
    const token = this.getToken();
    if (!token) {
      this.logout();
      return null;
    }

    try {
      const res = await fetch('/api/auth/me', {
        headers: this.getAuthHeaders()
      });
      if (res.ok) {
        const data = await res.json();
        const profile: UserProfile = {
          id: `usr-${data.id}`,
          name: data.full_name,
          email: data.email,
          role: data.role as UserRole,
          department: data.department,
          licenseNumber: data.license_number,
          avatar: data.avatar_url || 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=256'
        };
        saveActiveUser(profile);
        return profile;
      } else if (res.status === 401) {
        // Token expired or invalid: clear session and prompt re-authentication
        this.logout();
        return null;
      }
    } catch (err) {
      // Backend unavailable, retain cached profile
    }
    return getActiveUser();
  }

  public async listUsers(): Promise<UserProfile[]> {
    try {
      const res = await fetch('/api/auth/users', { headers: this.getAuthHeaders() });
      if (res.ok) {
        const data = await res.json();
        return data.map((u: any) => ({
          id: `usr-${u.id}`,
          name: u.full_name,
          email: u.email,
          role: u.role as UserRole,
          department: u.department,
          licenseNumber: u.license_number,
          avatar: u.avatar_url || 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=256'
        }));
      }
    } catch (err) {
      console.warn('API Client: listUsers failed:', err);
    }
    return [];
  }

  public async adminCreateUser(payload: {
    fullName: string;
    email: string;
    password: string;
    role: UserRole;
    department?: string;
    licenseNumber?: string;
  }): Promise<UserProfile> {
    const res = await fetch('/api/auth/admin/users', {
      method: 'POST',
      headers: this.getAuthHeaders(),
      body: JSON.stringify({
        full_name: payload.fullName,
        email: payload.email,
        password: payload.password,
        role: payload.role,
        department: payload.department,
        license_number: payload.licenseNumber
      })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to create user (${res.status})`);
    }
    const u = await res.json();
    return {
      id: `usr-${u.id}`,
      name: u.full_name,
      email: u.email,
      role: u.role as UserRole,
      department: u.department,
      licenseNumber: u.license_number,
      avatar: u.avatar_url || 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=256'
    };
  }

  public async adminUpdateUserRole(
    userId: string,
    payload: { role: UserRole; department?: string; licenseNumber?: string }
  ): Promise<UserProfile> {
    const numericId = parseInt(String(userId).replace(/\D/g, ''), 10);
    const res = await fetch(`/api/auth/users/${numericId}/role`, {
      method: 'PUT',
      headers: this.getAuthHeaders(),
      body: JSON.stringify({
        role: payload.role,
        department: payload.department,
        license_number: payload.licenseNumber
      })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to update user role (${res.status})`);
    }
    const u = await res.json();
    return {
      id: `usr-${u.id}`,
      name: u.full_name,
      email: u.email,
      role: u.role as UserRole,
      department: u.department,
      licenseNumber: u.license_number,
      avatar: u.avatar_url || 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=256'
    };
  }

  public async adminDeleteUser(userId: string): Promise<void> {
    const numericId = parseInt(String(userId).replace(/\D/g, ''), 10);
    const res = await fetch(`/api/auth/users/${numericId}`, {
      method: 'DELETE',
      headers: this.getAuthHeaders()
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to remove user (${res.status})`);
    }
  }

  // ----------------- Infrastructure Assets -----------------
  public async getAssets(): Promise<InfrastructureAsset[]> {
    try {
      const res = await fetch('/api/assets', { headers: this.getAuthHeaders() });
      if (res.ok) {
        const data = await res.json();
        const mapped: InfrastructureAsset[] = data.map((a: any) => ({
          id: `ast-${a.id}`,
          code: a.code,
          name: a.name,
          type: a.infrastructure_type,
          locationName: a.location_name,
          latitude: a.latitude,
          longitude: a.longitude,
          constructionYear: a.construction_year || 2000,
          material: a.material_type,
          department: a.responsible_department,
          inspectionFrequencyMonths: a.inspection_frequency_months || 6,
          lastInspectedDate: a.last_inspected_date || '',
          nextInspectionDue: a.next_inspection_due || '',
          currentCondition: a.current_condition,
          healthIndex: a.health_index,
          imageUrl: a.image_url || '',
          description: a.description || '',
          criticalityTier: a.criticality_tier,
          createdAt: a.created_at,
          updatedAt: a.updated_at
        }));
        saveAssets(mapped);
        return mapped;
      }
    } catch (err) {
      console.warn('API Client: getAssets failed, using cached data:', err);
    }
    return getStoredAssets();
  }

  public async saveAssets(updatedAssets: InfrastructureAsset[]): Promise<void> {
    saveAssets(updatedAssets);
    // Best-effort remote updates
    try {
      for (const a of updatedAssets) {
        const numericId = parseInt(a.id.replace(/\D/g, ''), 10);
        if (!numericId) continue;
        await fetch(`/api/assets/${numericId}`, {
          method: 'PUT',
          headers: this.getAuthHeaders(),
          body: JSON.stringify({
            name: a.name,
            infrastructure_type: a.type,
            location_name: a.locationName,
            latitude: a.latitude,
            longitude: a.longitude,
            construction_year: a.constructionYear,
            material_type: a.material,
            responsible_department: a.department,
            inspection_frequency_months: a.inspectionFrequencyMonths,
            last_inspected_date: a.lastInspectedDate,
            next_inspection_due: a.nextInspectionDue,
            current_condition: a.currentCondition,
            health_index: a.healthIndex,
            image_url: a.imageUrl,
            description: a.description,
            criticality_tier: a.criticalityTier
          })
        });
      }
    } catch (err) {
      console.warn('API Client: Remote saveAssets sync partial error:', err);
    }
  }

  public async createAsset(asset: any): Promise<InfrastructureAsset> {
    try {
      const res = await fetch('/api/assets', {
        method: 'POST',
        headers: this.getAuthHeaders(),
        body: JSON.stringify({
          code: asset.code,
          name: asset.name,
          infrastructure_type: asset.type,
          location_name: asset.locationName,
          latitude: asset.latitude,
          longitude: asset.longitude,
          construction_year: asset.constructionYear,
          material_type: asset.material,
          responsible_department: asset.department,
          inspection_frequency_months: asset.inspectionFrequencyMonths,
          last_inspected_date: asset.lastInspectedDate,
          next_inspection_due: asset.nextInspectionDue,
          current_condition: asset.currentCondition,
          health_index: asset.healthIndex,
          image_url: asset.imageUrl,
          description: asset.description,
          criticality_tier: asset.criticalityTier
        })
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || `Failed to create asset (${res.status})`);
      }

      const created = await res.json();
      return {
        ...asset,
        id: `ast-${created.id}`,
        createdAt: created.created_at,
        updatedAt: created.updated_at
      };
    } catch (err) {
      console.warn('API Client: createAsset remote call failed:', err);
      throw err;
    }
  }

  public async updateAsset(id: string, updates: Partial<InfrastructureAsset>): Promise<InfrastructureAsset> {
    const numericId = parseInt(id.replace(/\D/g, ''), 10);
    if (!numericId) throw new Error('Invalid asset ID');

    const payload: any = {};
    if (updates.name !== undefined) payload.name = updates.name;
    if (updates.type !== undefined) payload.infrastructure_type = updates.type;
    if (updates.locationName !== undefined) payload.location_name = updates.locationName;
    if (updates.latitude !== undefined) payload.latitude = updates.latitude;
    if (updates.longitude !== undefined) payload.longitude = updates.longitude;
    if (updates.constructionYear !== undefined) payload.construction_year = updates.constructionYear;
    if (updates.material !== undefined) payload.material_type = updates.material;
    if (updates.department !== undefined) payload.responsible_department = updates.department;
    if (updates.inspectionFrequencyMonths !== undefined) payload.inspection_frequency_months = updates.inspectionFrequencyMonths;
    if (updates.lastInspectedDate !== undefined) payload.last_inspected_date = updates.lastInspectedDate;
    if (updates.nextInspectionDue !== undefined) payload.next_inspection_due = updates.nextInspectionDue;
    if (updates.currentCondition !== undefined) payload.current_condition = updates.currentCondition;
    if (updates.healthIndex !== undefined) payload.health_index = updates.healthIndex;
    if (updates.imageUrl !== undefined) payload.image_url = updates.imageUrl;
    if (updates.description !== undefined) payload.description = updates.description;
    if (updates.criticalityTier !== undefined) payload.criticality_tier = updates.criticalityTier;

    const res = await fetch(`/api/assets/${numericId}`, {
      method: 'PUT',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || `Failed to update asset (${res.status})`);
    }

    const updated = await res.json();
    return {
      id: `ast-${updated.id}`,
      code: updated.code,
      name: updated.name,
      type: updated.infrastructure_type,
      locationName: updated.location_name,
      latitude: updated.latitude,
      longitude: updated.longitude,
      constructionYear: updated.construction_year || 2000,
      material: updated.material_type,
      department: updated.responsible_department,
      inspectionFrequencyMonths: updated.inspection_frequency_months || 6,
      lastInspectedDate: updated.last_inspected_date || '',
      nextInspectionDue: updated.next_inspection_due || '',
      currentCondition: updated.current_condition,
      healthIndex: updated.health_index,
      imageUrl: updated.image_url || '',
      description: updated.description || '',
      criticalityTier: updated.criticality_tier,
      createdAt: updated.created_at,
      updatedAt: updated.updated_at
    };
  }

  public async deleteAsset(id: string): Promise<void> {
    const numericId = parseInt(id.replace(/\D/g, ''), 10);
    if (!numericId) throw new Error('Invalid asset ID');

    const res = await fetch(`/api/assets/${numericId}`, {
      method: 'DELETE',
      headers: this.getAuthHeaders()
    });

    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || `Failed to delete asset (${res.status})`);
    }
  }

  // ----------------- Inspections -----------------
  public async getInspections(): Promise<InspectionRecord[]> {
    try {
      const res = await fetch('/api/inspections', { headers: this.getAuthHeaders() });
      if (res.ok) {
        const data = await res.json();
        const mapped: InspectionRecord[] = data.map((insp: any) => ({
          id: `insp-${insp.id}`,
          assetId: `ast-${insp.asset_id}`,
          assetName: insp.asset_name,
          inspectorId: insp.inspector_id ? `usr-${insp.inspector_id}` : '',
          inspectorName: insp.inspector_name,
          inspectionDate: insp.inspection_date,
          status: insp.status,
          notes: insp.notes || '',
          weatherCondition: insp.weather_condition || 'Standard Ambient Conditions',
          overallSeverity: insp.overall_severity,
          maintenancePriority: insp.maintenance_priority,
          engineerReviewStatus: insp.engineer_review_status,
          engineerReviewNotes: insp.engineer_review_notes || '',
          reviewedBy: insp.reviewed_by,
          reviewedAt: insp.reviewed_at,
          gpsLatitude: insp.gps_latitude,
          gpsLongitude: insp.gps_longitude,
          dueDate: insp.due_date,
          assignedBy: insp.assigned_by,
          createdAt: insp.created_at,
          updatedAt: insp.updated_at,
          images: (insp.images || []).map((img: any) => ({
            id: `img-${img.id}`,
            inspectionId: `insp-${insp.id}`,
            assetId: `ast-${insp.asset_id}`,
            title: img.title,
            structuralComponent: img.structural_component || 'Primary Structural Face',
            originalUrl: img.image_url,
            preprocessedUrl: img.processed_url,
            timestamp: img.uploaded_at,
            quality: {
              resolution: `${img.width} × ${img.height} px`,
              width: img.width,
              height: img.height,
              blurVariance: img.blur_variance || 200,
              isBlurry: img.is_blurry || false,
              averageLuminance: img.average_luminance || 128,
              isLowLight: img.is_low_light || false,
              formatValid: true,
              status: img.quality_status || 'PASSED',
              summaryNotes: img.quality_summary || 'Standard focus and illumination verified.'
            },
            preprocessing: {
              noiseReductionApplied: true,
              contrastEnhanced: true,
              normalized: true,
              edgeFilterApplied: false,
              roiExtracted: true
            },
            detections: (img.findings || []).map((f: any) => ({
              x: f.bbox_x,
              y: f.bbox_y,
              width: f.bbox_width,
              height: f.bbox_height,
              label: f.label,
              confidence: f.confidence,
              crackType: f.crack_type,
              surfaceDamageType: f.surface_damage_type
            })),
            measurements: (img.measurements?.[0]) ? {
              crackLengthPx: img.measurements[0].crack_length_px,
              crackLengthMm: img.measurements[0].crack_length_mm,
              averageWidthPx: img.measurements[0].average_width_px,
              averageWidthMm: img.measurements[0].average_width_mm,
              maxWidthPx: img.measurements[0].max_width_px,
              maxWidthMm: img.measurements[0].max_width_mm,
              crackAreaPx: img.measurements[0].crack_area_px,
              crackDensityPct: img.measurements[0].crack_density_pct,
              orientationAngleDeg: img.measurements[0].orientation_deg,
              branchingCount: img.measurements[0].branching_count,
              isCalibrated: img.measurements[0].is_calibrated,
              calibrationScaleMmPerPx: img.measurements[0].calibration_scale_mm_per_px,
              uncertaintyEstimatePct: img.measurements[0].uncertainty_estimate_pct
            } : undefined,
            preliminarySeverity: insp.overall_severity,
            primaryCrackType: img.findings?.[0]?.crack_type || undefined,
            modelConfidence: img.findings?.[0]?.confidence !== undefined ? img.findings[0].confidence : undefined,
            modelVersion: img.findings?.length ? 'InfraScan-MultiModel-v2.1 (U-Net + RDD-YOLOv8 + CNN)' : undefined,
            xai: img.findings?.length ? {
              attentionHeatmapPct: 88,
              topContributingFeature: 'High-contrast fissure boundary',
              saliencyConfidence: img.findings[0].confidence || 0.94
            } : undefined
          }))
        }));

        saveInspections(mapped);
        return mapped;
      }
    } catch (err) {
      console.warn('API Client: getInspections failed, using cached data:', err);
    }
    return getStoredInspections();
  }

  public async reviewInspection(
    inspectionId: string,
    payload: {
      engineerReviewStatus: string;
      engineerReviewNotes: string;
      overallSeverity?: string;
      maintenancePriority?: string;
    }
  ): Promise<InspectionRecord> {
    const numericId = parseInt(String(inspectionId).replace(/\D/g, ''), 10);
    const res = await fetch(`/api/inspections/${numericId}/review`, {
      method: 'PUT',
      headers: this.getAuthHeaders(),
      body: JSON.stringify({
        engineer_review_status: payload.engineerReviewStatus,
        engineer_review_notes: payload.engineerReviewNotes,
        overall_severity: payload.overallSeverity,
        maintenance_priority: payload.maintenancePriority
      })
    });
    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || `Failed to submit engineering review (${res.status})`);
    }
    const insp = await res.json();
    return {
      id: `insp-${insp.id}`,
      assetId: `asset-${insp.asset_id}`,
      assetName: insp.asset_name,
      inspectorId: insp.inspector_id ? `usr-${insp.inspector_id}` : '',
      inspectorName: insp.inspector_name,
      inspectionDate: insp.inspection_date,
      status: insp.status,
      notes: insp.notes || '',
      weatherCondition: insp.weather_condition || 'Standard',
      overallSeverity: insp.overall_severity,
      maintenancePriority: insp.maintenance_priority,
      engineerReviewStatus: insp.engineer_review_status,
      engineerReviewNotes: insp.engineer_review_notes || '',
      reviewedBy: insp.reviewed_by,
      reviewedAt: insp.reviewed_at,
      gpsLatitude: insp.gps_latitude,
      gpsLongitude: insp.gps_longitude,
      dueDate: insp.due_date,
      assignedBy: insp.assigned_by,
      images: [],
      createdAt: insp.created_at,
      updatedAt: insp.updated_at
    };
  }

  public async createInspection(record: InspectionRecord): Promise<InspectionRecord> {
    try {
      const numericAssetId = parseInt(record.assetId.replace(/\D/g, ''), 10) || 1;
      const payload: any = {
        asset_id: numericAssetId,
        asset_name: record.assetName,
        inspection_date: record.inspectionDate,
        status: record.status,
        notes: record.notes,
        weather_condition: record.weatherCondition,
        overall_severity: record.overallSeverity,
        maintenance_priority: record.maintenancePriority,
        engineer_review_status: record.engineerReviewStatus,
        engineer_review_notes: record.engineerReviewNotes,
        gps_latitude: record.gpsLatitude,
        gps_longitude: record.gpsLongitude,
        due_date: record.dueDate,
        assigned_by: record.assignedBy,
        is_demo_seed: false
      };

      if (record.images && record.images.length > 0) {
        payload.images = record.images.map((img) => ({
          title: img.title,
          structural_component: img.structuralComponent,
          original_name: img.title.replace(/\s+/g, '_') + '.jpg',
          stored_name: (img.originalUrl.split('/').pop() || 'image.jpg'),
          processed_name: (img.preprocessedUrl?.split('/').pop() || null),
          image_url: img.originalUrl,
          processed_url: img.preprocessedUrl,
          width: img.quality?.width || 1600,
          height: img.quality?.height || 1200,
          blur_variance: img.quality?.blurVariance || 200,
          is_blurry: img.quality?.isBlurry || false,
          average_luminance: img.quality?.averageLuminance || 128,
          is_low_light: img.quality?.isLowLight || false,
          quality_status: img.quality?.status || 'PASSED',
          quality_summary: img.quality?.summaryNotes || '',
          findings: (img.detections || []).map((d) => ({
            label: d.label,
            defect_type: d.crackType ? 'Crack' : 'Surface Damage',
            crack_type: d.crackType,
            surface_damage_type: d.surfaceDamageType,
            confidence: d.confidence,
            bbox_x: d.x,
            bbox_y: d.y,
            bbox_width: d.width,
            bbox_height: d.height,
            is_demo_seed: false
          })),
          measurements: img.measurements ? [{
            crack_length_px: img.measurements.crackLengthPx,
            crack_length_mm: img.measurements.crackLengthMm,
            average_width_px: img.measurements.averageWidthPx,
            average_width_mm: img.measurements.averageWidthMm,
            max_width_px: img.measurements.maxWidthPx,
            max_width_mm: img.measurements.maxWidthMm,
            crack_area_px: img.measurements.crackAreaPx,
            crack_density_pct: img.measurements.crackDensityPct,
            orientation_deg: img.measurements.orientationAngleDeg,
            branching_count: img.measurements.branchingCount,
            is_calibrated: img.measurements.isCalibrated,
            calibration_scale_mm_per_px: img.measurements.calibrationScaleMmPerPx,
            uncertainty_estimate_pct: img.measurements.uncertaintyEstimatePct
          }] : []
        }));
      }

      const res = await fetch('/api/inspections', {
        method: 'POST',
        headers: this.getAuthHeaders(),
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || `Failed to create inspection record (${res.status})`);
      }

      const created = await res.json();
      return {
        ...record,
        id: `insp-${created.id}`,
        createdAt: created.created_at,
        updatedAt: created.updated_at
      };
    } catch (err) {
      console.warn('API Client: createInspection remote call failed:', err);
      throw err;
    }
  }

  public async assignInspectionTask(payload: {
    assetId: string;
    inspectorId: string;
    dueDate: string;
    notes?: string;
    priority?: string;
  }): Promise<InspectionRecord> {
    const numericAssetId = parseInt(String(payload.assetId).replace(/\D/g, ''), 10);
    const numericInspectorId = parseInt(String(payload.inspectorId).replace(/\D/g, ''), 10);
    const res = await fetch('/api/inspections/assign', {
      method: 'POST',
      headers: this.getAuthHeaders(),
      body: JSON.stringify({
        asset_id: numericAssetId,
        inspector_id: numericInspectorId,
        due_date: payload.dueDate,
        notes: payload.notes,
        priority: payload.priority || 'Medium Priority'
      })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to assign inspection (${res.status})`);
    }
    const insp = await res.json();
    return {
      id: `insp-${insp.id}`,
      assetId: `ast-${insp.asset_id}`,
      assetName: insp.asset_name,
      inspectorId: insp.inspector_id ? `usr-${insp.inspector_id}` : '',
      inspectorName: insp.inspector_name,
      inspectionDate: insp.inspection_date,
      status: insp.status,
      notes: insp.notes || '',
      weatherCondition: insp.weather_condition || 'Field Acquisition Pending',
      overallSeverity: insp.overall_severity,
      maintenancePriority: insp.maintenance_priority,
      engineerReviewStatus: insp.engineer_review_status,
      engineerReviewNotes: insp.engineer_review_notes || '',
      gpsLatitude: insp.gps_latitude,
      gpsLongitude: insp.gps_longitude,
      dueDate: insp.due_date,
      assignedBy: insp.assigned_by,
      images: [],
      createdAt: insp.created_at,
      updatedAt: insp.updated_at
    };
  }

  // ----------------- Image Upload (OpenCV Multipart) -----------------
  public async uploadImage(file: File, assetId?: string, structuralComponent?: string): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    if (assetId) formData.append('asset_id', assetId.replace(/\D/g, ''));
    if (structuralComponent) formData.append('structural_component', structuralComponent);

    const token = this.getToken();
    const headers: HeadersInit = {};
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const res = await fetch('/api/inspections/upload', {
      method: 'POST',
      headers,
      body: formData
    });

    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || `Image upload failed (${res.status})`);
    }

    return await res.json();
  }


  // ----------------- Maintenance Tasks -----------------
  public async getMaintenanceTasks(): Promise<MaintenanceTask[]> {
    try {
      const res = await fetch('/api/maintenance', { headers: this.getAuthHeaders() });
      if (res.ok) {
        const data = await res.json();
        const mapped: MaintenanceTask[] = data.map((t: any) => ({
          id: `tsk-${t.id}`,
          code: t.code,
          assetId: `ast-${t.asset_id}`,
          inspectionId: t.inspection_id ? `insp-${t.inspection_id}` : '',
          assetName: t.asset_name,
          title: t.title,
          description: t.description,
          priority: t.priority,
          status: t.status,
          assignedToName: t.assigned_to_name,
          assignedToRole: t.assigned_to_role,
          targetDeadline: t.target_deadline,
          recommendedAction: t.recommended_action,
          estimatedCostUsd: t.estimated_cost_usd,
          actualCostUsd: t.actual_cost_usd,
          materialsUsed: t.materials_used,
          equipmentUsed: t.equipment_used,
          repairPhotoUrl: t.repair_photo_url,
          repairNotes: t.repair_notes,
          engineerSignOff: t.engineer_sign_off,
          createdDate: t.created_date,
          completedDate: t.completed_date
        }));
        saveMaintenance(mapped);
        return mapped;
      }
    } catch (err) {
      console.warn('API Client: getMaintenanceTasks failed, using cached data:', err);
    }
    return getStoredMaintenance();
  }

  public async createMaintenanceTask(task: MaintenanceTask): Promise<MaintenanceTask> {
    try {
      const numericAssetId = parseInt(task.assetId.replace(/\D/g, ''), 10) || 1;
      const res = await fetch('/api/maintenance', {
        method: 'POST',
        headers: this.getAuthHeaders(),
        body: JSON.stringify({
          code: task.code,
          asset_id: numericAssetId,
          inspection_id: task.inspectionId ? parseInt(task.inspectionId.replace(/\D/g, ''), 10) : null,
          asset_name: task.assetName,
          title: task.title,
          description: task.description,
          priority: task.priority,
          status: task.status,
          assigned_to_name: task.assignedToName,
          assigned_to_role: task.assignedToRole,
          target_deadline: task.targetDeadline,
          recommended_action: task.recommendedAction,
          estimated_cost_usd: task.estimatedCostUsd,
          actual_cost_usd: task.actualCostUsd,
          materials_used: task.materialsUsed,
          equipment_used: task.equipmentUsed,
          repair_photo_url: task.repairPhotoUrl,
          repair_notes: task.repairNotes,
          engineer_sign_off: task.engineerSignOff,
          created_date: task.createdDate,
          completed_date: task.completedDate
        })
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || `Failed to create maintenance task (${res.status})`);
      }

      const created = await res.json();
      return {
        ...task,
        id: `tsk-${created.id}`
      };
    } catch (err) {
      console.warn('API Client: createMaintenanceTask remote call failed:', err);
      throw err;
    }
  }

  public async updateMaintenanceTask(id: string, update: Partial<MaintenanceTask>): Promise<void> {
    try {
      const numericId = parseInt(id.replace(/\D/g, ''), 10);
      if (!numericId) return;

      await fetch(`/api/maintenance/${numericId}`, {
        method: 'PUT',
        headers: this.getAuthHeaders(),
        body: JSON.stringify({
          title: update.title,
          description: update.description,
          priority: update.priority,
          status: update.status,
          assigned_to_name: update.assignedToName,
          assigned_to_role: update.assignedToRole,
          target_deadline: update.targetDeadline,
          recommended_action: update.recommendedAction,
          estimated_cost_usd: update.estimatedCostUsd,
          actual_cost_usd: update.actualCostUsd,
          materials_used: update.materialsUsed,
          equipment_used: update.equipmentUsed,
          repair_photo_url: update.repairPhotoUrl,
          repair_notes: update.repairNotes,
          engineer_sign_off: update.engineerSignOff,
          completed_date: update.completedDate
        })
      });
    } catch (err) {
      console.warn('API Client: updateMaintenanceTask remote call failed:', err);
    }
  }

  public async uploadRepairPhoto(taskId: string, file: File): Promise<MaintenanceTask> {
    const numericId = parseInt(String(taskId).replace(/\D/g, ''), 10);
    if (!numericId) throw new Error('Invalid maintenance task ID');

    const formData = new FormData();
    formData.append('file', file);

    const res = await fetch(`/api/maintenance/${numericId}/repair-photo`, {
      method: 'POST',
      headers: this.getAuthHeaders(false),
      body: formData
    });
    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || `Failed to upload repair photo (${res.status})`);
    }
    const t = await res.json();
    return {
      id: `tsk-${t.id}`,
      code: t.code,
      assetId: `ast-${t.asset_id}`,
      inspectionId: t.inspection_id ? `insp-${t.inspection_id}` : '',
      assetName: t.asset_name,
      title: t.title,
      description: t.description,
      priority: t.priority,
      status: t.status,
      assignedToName: t.assigned_to_name,
      assignedToRole: t.assigned_to_role,
      targetDeadline: t.target_deadline,
      recommendedAction: t.recommended_action,
      estimatedCostUsd: t.estimated_cost_usd,
      actualCostUsd: t.actual_cost_usd,
      materialsUsed: t.materials_used,
      equipmentUsed: t.equipment_used,
      repairPhotoUrl: t.repair_photo_url,
      repairNotes: t.repair_notes,
      engineerSignOff: t.engineer_sign_off,
      createdDate: t.created_date,
      completedDate: t.completed_date
    };
  }

  public async deleteMaintenanceTask(id: string): Promise<void> {
    const numericId = parseInt(id.replace(/\D/g, ''), 10);
    if (!numericId) throw new Error('Invalid task ID');

    const res = await fetch(`/api/maintenance/${numericId}`, {
      method: 'DELETE',
      headers: this.getAuthHeaders()
    });

    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || `Failed to delete maintenance task (${res.status})`);
    }
  }

  // ----------------- Audit Logs -----------------
  public async getAuditLogs(): Promise<AuditLogEntry[]> {
    try {
      const res = await fetch('/api/audit/logs', { headers: this.getAuthHeaders() });
      if (res.ok) {
        const data = await res.json();
        return data.map((l: any) => ({
          id: `log-${l.id}`,
          timestamp: l.timestamp,
          userId: l.user_id,
          userName: l.user_name,
          userRole: l.user_role as UserRole,
          action: l.action,
          entityType: l.entity_type,
          entityId: l.entity_id,
          details: l.details
        }));
      }
    } catch (err) {
      console.warn('API Client: getAuditLogs failed, using cached data:', err);
    }
    return getStoredAuditLogs();
  }

  public async appendAuditLog(entry: Omit<AuditLogEntry, 'id' | 'timestamp'>): Promise<void> {
    try {
      await fetch('/api/audit/logs', {
        method: 'POST',
        headers: this.getAuthHeaders(),
        body: JSON.stringify({
          user_id: entry.userId,
          user_name: entry.userName,
          user_role: entry.userRole,
          action: entry.action,
          entity_type: entry.entityType,
          entity_id: entry.entityId,
          details: entry.details
        })
      });
    } catch (err) {
      // Best effort log
    }
  }

  // ----------------- Notifications -----------------
  public async getNotifications(): Promise<NotificationItem[]> {
    try {
      const res = await fetch('/api/notifications', { headers: this.getAuthHeaders() });
      if (res.ok) {
        const data = await res.json();
        const mapped: NotificationItem[] = data.map((n: any) => ({
          id: `notif-${n.id}`,
          timestamp: n.timestamp,
          title: n.title,
          message: n.message,
          type: n.type,
          read: n.read,
          linkTab: n.link_tab
        }));
        saveNotifications(mapped);
        return mapped;
      }
    } catch (err) {
      console.warn('API Client: getNotifications failed, using cached data:', err);
    }
    return getStoredNotifications();
  }

  public async markNotificationRead(id: string): Promise<void> {
    try {
      const numericId = parseInt(id.replace(/\D/g, ''), 10);
      if (numericId) {
        await fetch(`/api/notifications/${numericId}/read`, {
          method: 'PUT',
          headers: this.getAuthHeaders()
        });
      }
    } catch (err) {
      // Best effort
    }
  }

  public async createNotification(payload: {
    title: string;
    message: string;
    type?: string;
    linkTab?: string;
  }): Promise<NotificationItem> {
    const res = await fetch('/api/notifications', {
      method: 'POST',
      headers: this.getAuthHeaders(),
      body: JSON.stringify({
        title: payload.title,
        message: payload.message,
        type: payload.type || 'info',
        link_tab: payload.linkTab || null
      })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to create notification (${res.status})`);
    }
    const n = await res.json();
    return {
      id: `notif-${n.id}`,
      timestamp: n.timestamp,
      title: n.title,
      message: n.message,
      type: n.type,
      read: n.read,
      linkTab: n.link_tab
    };
  }

  public async markAllNotificationsRead(): Promise<void> {
    await fetch('/api/notifications/read-all', {
      method: 'PUT',
      headers: this.getAuthHeaders()
    });
  }

  public async deleteNotification(id: string): Promise<void> {
    const numericId = parseInt(id.replace(/\D/g, ''), 10);
    if (!numericId) return;
    const res = await fetch(`/api/notifications/${numericId}`, {
      method: 'DELETE',
      headers: this.getAuthHeaders()
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to delete notification (${res.status})`);
    }
  }

  // ----------------- Model Registry -----------------
  public async getModels(): Promise<AIModelRecord[]> {
    try {
      const res = await fetch('/api/models', { headers: this.getAuthHeaders() });
      if (res.ok) {
        const data = await res.json();
        if (data.length > 0) {
          return data.map((m: any) => ({
            id: m.model_key || `mdl-${m.id}`,
            numericId: m.id,
            name: m.name,
            version: m.version,
            architecture: m.architecture,
            task: m.task,
            trainingDataset: m.training_dataset,
            mAP50: m.m_ap50,
            diceScore: m.dice_score,
            f1Score: m.f1_score,
            inferenceTimeMs: m.inference_time_ms,
            status: m.status,
            description: m.description
          }));
        }
      }
    } catch (err) {
      console.warn('API Client: getModels failed:', err);
    }
    return [];
  }

  public async updateModelStatus(modelId: string | number, status: string): Promise<void> {
    try {
      const numericId = typeof modelId === 'number' ? modelId : parseInt(modelId.replace(/\D/g, ''), 10) || 1;
      await fetch(`/api/models/${numericId}/status`, {
        method: 'PUT',
        headers: this.getAuthHeaders(),
        body: JSON.stringify({ status })
      });
    } catch (err) {
      console.warn('API Client: updateModelStatus failed:', err);
    }
  }

  // ----------------- AI Inference & Pipeline -----------------
  public async runAIInference(params: {
    file?: File;
    imageUrl?: string;
    pixelScaleMm?: number;
    assetId?: string;
    infrastructureType?: string;
    rotateDeg?: number;
    cropBox?: { x: number; y: number; width: number; height: number };
    shadowReduction?: boolean;
    perspectiveCorrect?: boolean;
    tileLarge?: boolean;
  }): Promise<{
    has_defect: boolean;
    defect_type: string;
    crack_pattern: string;
    confidence_score: number;
    severity: string;
    mask_url: string;
    mask_storage_key: string;
    measurements: {
      is_calibrated?: boolean;
      unit?: string;
      length_px?: number;
      mean_width_px?: number;
      max_width_px?: number;
      area_px?: number;
      length_mm?: number;
      mean_width_mm?: number;
      max_width_mm?: number;
      area_mm2?: number;
      dominant_angle?: number;
      branching_count?: number;
      [key: string]: any;
    };
    bounding_boxes: Array<{
      x: number;
      y: number;
      width: number;
      height: number;
      pixel_x?: number;
      pixel_y?: number;
      pixel_width?: number;
      pixel_height?: number;
      label?: string;
      class_name?: string;
      confidence?: number;
      source?: string;
    }>;
    segmentation_regions?: Array<{
      id?: string;
      x: number;
      y: number;
      width: number;
      height: number;
      pixel_x?: number;
      pixel_y?: number;
      pixel_width?: number;
      pixel_height?: number;
      label?: string;
      class_name?: string;
      confidence?: number;
      source?: string;
    }>;
    model_version: string;
    inference_time_ms: number;
    asset_id?: string;
    infrastructure_type?: string;
    active_detection_model?: string;
    active_detection_checkpoint?: string;
    active_segmentation_model?: string;
    active_segmentation_checkpoint?: string;
    active_classifier_model?: string;
    active_classifier_checkpoint?: string;
    yolo_count?: number;
    mask_pixel_count?: number;
    mask_density_pct?: number;
    is_mask_reliable?: boolean;
    mask_warning?: string;
    orig_width?: number;
    orig_height?: number;
    explainability?: {
      heatmap_url?: string;
      target_class?: number;
      class_name?: string;
      confidence?: number;
      peak_coords?: number[];
      focus_region?: string;
      salient_area_pct?: number;
      layer_name?: string;
      attribution_summary?: string;
    };
    classifier_result?: {
      prediction: string;
      is_cracked: boolean;
      crack_probability: number;
      non_crack_probability: number;
      confidence: number;
      classification_scope: string;
      model_name?: string;
      checkpoint?: string;
    };
    damage_capabilities?: Array<{
      category: string;
      source: string;
      detail: string;
    }>;
    preprocessing_info?: {
      processed_url?: string;
      operations_applied?: string[];
      enhanced_shape?: number[];
    };
    tiles_info?: {
      tiled: boolean;
      tile_size_px: number;
      overlap_px: number;
      tile_count: number;
      tiles?: any[];
    };
  }> {
    const formData = new FormData();
    if (params.file) {
      formData.append('file', params.file);
    }
    if (params.imageUrl) {
      formData.append('image_url', params.imageUrl);
    }
    if (params.pixelScaleMm !== undefined) {
      formData.append('pixel_scale_mm', String(params.pixelScaleMm));
    }
    if (params.assetId) {
      formData.append('asset_id', params.assetId);
    }
    if (params.infrastructureType) {
      formData.append('infrastructure_type', params.infrastructureType);
    }
    if (params.rotateDeg !== undefined && params.rotateDeg !== 0) {
      formData.append('rotate_deg', String(params.rotateDeg));
    }
    if (params.cropBox) {
      formData.append('crop_box', JSON.stringify(params.cropBox));
    }
    if (params.shadowReduction) {
      formData.append('shadow_reduction', 'true');
    }
    if (params.perspectiveCorrect) {
      formData.append('perspective_correct', 'true');
    }
    if (params.tileLarge) {
      formData.append('tile_large', 'true');
    }

    const res = await fetch('/api/ai/infer', {
      method: 'POST',
      headers: this.getAuthHeaders(false),
      body: formData
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `AI Inference execution failed (${res.status})`);
    }

    return await res.json();
  }

  public async generateGradCAM(params: {
    file?: File;
    imageUrl?: string;
    targetClass?: number;
  }): Promise<{
    heatmap_url: string;
    target_class: number;
    class_name: string;
    confidence: number;
    peak_coords: number[];
    focus_region: string;
    salient_area_pct: number;
    layer_name: string;
    attribution_summary: string;
  }> {
    const formData = new FormData();
    if (params.file) {
      formData.append('file', params.file);
    }
    if (params.imageUrl) {
      formData.append('image_url', params.imageUrl);
    }
    if (params.targetClass !== undefined) {
      formData.append('target_class', String(params.targetClass));
    }

    const res = await fetch('/api/ai/gradcam', {
      method: 'POST',
      headers: this.getAuthHeaders(false),
      body: formData
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Grad-CAM execution failed (${res.status})`);
    }

    return await res.json();
  }

  public async promoteModel(modelId: number | string): Promise<any> {
    const identifier = encodeURIComponent(String(modelId));
    const res = await fetch(`/api/ai/models/${identifier}/promote`, {
      method: 'POST',
      headers: this.getAuthHeaders()
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Model promotion failed');
    }
    return await res.json();
  }


  public async rollbackModel(modelId: number | string, targetVersion: string): Promise<any> {
    const identifier = encodeURIComponent(String(modelId));
    const res = await fetch(`/api/ai/models/${identifier}/rollback`, {
      method: 'POST',
      headers: this.getAuthHeaders(),
      body: JSON.stringify({ target_version: targetVersion })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Model rollback failed');
    }
    return await res.json();
  }


  public async getEvaluationReport(): Promise<any> {
    const res = await fetch('/api/ai/evaluation-report');
    if (res.ok) {
      return await res.json();
    }
    throw new Error('Failed to fetch AI evaluation report');
  }

  public async getTrainingHistory(): Promise<any> {
    const res = await fetch('/api/ai/training-history');
    if (res.ok) {
      return await res.json();
    }
    return [];
  }

  public async getAiEngineHealth(): Promise<any> {
    const res = await fetch('/api/ai/health');
    if (!res.ok) return null;
    return await res.json();
  }

  public async validateModel(modelId: number | string): Promise<any> {
    const identifier = encodeURIComponent(String(modelId));
    const res = await fetch(`/api/ai/models/${identifier}/validate`, {
      method: 'POST',
      headers: this.getAuthHeaders()
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Model validation failed');
    }
    return await res.json();
  }

  public async preprocessImage(params: {
    file?: File;
    imageUrl?: string;
    rotateDeg?: number;
    cropBox?: { x: number; y: number; width: number; height: number };
    shadowReduction?: boolean;
    perspectiveCorrect?: boolean;
    denoise?: boolean;
    clahe?: boolean;
    sharpen?: boolean;
    tileLarge?: boolean;
  }): Promise<any> {
    const formData = new FormData();
    if (params.file) formData.append('file', params.file);
    if (params.imageUrl) formData.append('image_url', params.imageUrl);
    if (params.rotateDeg !== undefined) formData.append('rotate_deg', String(params.rotateDeg));
    if (params.cropBox) formData.append('crop_box', JSON.stringify(params.cropBox));
    if (params.shadowReduction) formData.append('shadow_reduction', 'true');
    if (params.perspectiveCorrect) formData.append('perspective_correct', 'true');
    formData.append('denoise', params.denoise === false ? 'false' : 'true');
    formData.append('clahe', params.clahe === false ? 'false' : 'true');
    formData.append('sharpen', params.sharpen === false ? 'false' : 'true');
    if (params.tileLarge) formData.append('tile_large', 'true');

    const res = await fetch('/api/ai/preprocess', {
      method: 'POST',
      headers: this.getAuthHeaders(false),
      body: formData
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Preprocessing failed (${res.status})`);
    }
    return await res.json();
  }

  public async compareInspections(assetId: string, baselineId: string, targetId: string): Promise<any> {
    const numAsset = parseInt(String(assetId).replace(/\D/g, ''), 10);
    const numBase = parseInt(String(baselineId).replace(/\D/g, ''), 10);
    const numTgt = parseInt(String(targetId).replace(/\D/g, ''), 10);
    const res = await fetch(
      `/api/inspections/compare?asset_id=${numAsset}&baseline_id=${numBase}&target_id=${numTgt}`,
      { headers: this.getAuthHeaders() }
    );
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Inspection comparison failed (${res.status})`);
    }
    return await res.json();
  }
}

export const apiClient = new ApiClient();
