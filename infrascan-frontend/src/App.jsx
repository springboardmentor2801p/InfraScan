import React, { useState, useEffect, useCallback } from "react";
import "./App.css";
import { AppShell } from "./components/layout";
import { OverviewCommandCenter } from "./components/overview";
import { InspectionWorkspace } from "./components/inspection";
import { DamageMapWorkstation } from "./components/map";
import { MaintenanceWorkstation } from "./components/maintenance";
import { AlertCenterWorkstation } from "./components/alerts";
import { PublicLandingPage } from "./components/landing";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");

const GOOGLE_CLIENT_ID = "453088678617-lva7fvm9mjdk413dvdiv4loasgc9bi49.apps.googleusercontent.com";

const VALID_TABS = ["overview", "inspection", "map", "maintenance", "alerts", "assets"];

function getInitialTabFromHash() {
  const raw = window.location.hash.replace(/^#\/?/, "").trim();
  return VALID_TABS.includes(raw) ? raw : "overview";
}

const ROLE_DEFINITIONS = [
  { id: "Administrator", title: "Administrator", icon: "🛡️" },
  { id: "Infrastructure Manager", title: "Infrastructure Manager", icon: "🏢" },
  { id: "Field Inspector", title: "Field Inspector", icon: "🔍" },
  { id: "Civil Engineer", title: "Civil Engineer", icon: "📐" }
];

const PRESET_ACCOUNTS = [
  { label: "Admin", email: "admin@infrascan.com" },
  { label: "Inspector", email: "inspector@infrascan.com" },
  { label: "Civil Engineer", email: "civil@infrascan.com" },
  { label: "Manager", email: "manager@infrascan.com" }
];

function App() {
  const [theme, setTheme] = useState(localStorage.getItem("infrascan_theme") || "dark");
  const [token, setToken] = useState(localStorage.getItem("infrascan_token") || "");
  const [currentUser, setCurrentUser] = useState(null);

  // Authentication State
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [authMode, setAuthMode] = useState("signin");
  const [registerStep, setRegisterStep] = useState("select_role");
  const [selectedRole, setSelectedRole] = useState(null);
  const [authNotice, setAuthNotice] = useState("");

  // Sign In inputs
  const [loginIdentifier, setLoginIdentifier] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  // Register inputs
  const [regEmail, setRegEmail] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regUsername, setRegUsername] = useState("");
  const [regCountry, setRegCountry] = useState("India");
  const [isAuthSubmitting, setIsAuthSubmitting] = useState(false);

  // Primary Navigation (synchronized with URL hash & browser history)
  const [activeTab, setActiveTabState] = useState(getInitialTabFromHash);
  const [assets, setAssets] = useState([]);
  const [selectedAsset, setSelectedAsset] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState(null);

  // Inspection Workspace States
  const [inspectionResult, setInspectionResult] = useState(null);
  const [activeCanvasLayer, setActiveCanvasLayer] = useState("overlay");
  const [selectedDefectIndex, setSelectedDefectIndex] = useState(null);
  const [inspectionAuditStatus, setInspectionAuditStatus] = useState("Awaiting Review");

  // AI Models Registry Status
  const [aiModelsStatus, setAiModelsStatus] = useState(null);

  // Longitudinal History & Overview Recent Activity States
  const [assetHistory, setAssetHistory] = useState(null);
  const [showHistoryModal, setShowHistoryModal] = useState(false);
  const [deltaComparison, setDeltaComparison] = useState(null);
  const [recentInspections, setRecentInspections] = useState([]);
  const [isLoadingInspections, setIsLoadingInspections] = useState(false);
  const [lastRefreshedAt, setLastRefreshedAt] = useState(null);

  // Real-Time Notifications & Alerts States
  const [notificationsData, setNotificationsData] = useState({
    total_alerts: 0,
    unread_count: 0,
    critical_unread_count: 0,
    alerts: []
  });
  const [liveAlertBanner, setLiveAlertBanner] = useState(null);

  // Maintenance & Fleet Telemetry
  const [maintenanceData, setMaintenanceData] = useState(null);
  const [maintenanceFilterAsset, setMaintenanceFilterAsset] = useState("");
  const [isLoadingAnalytics, setIsLoadingAnalytics] = useState(false);
  const [systemStats, setSystemStats] = useState({
    assets: 0,
    images: 0,
    db: "Connected",
    aiModelsActive: 6,
    computeDevice: "CPU"
  });

  // Asset Registration Inputs
  const [newCode, setNewCode] = useState("");
  const [newName, setNewName] = useState("");
  const [newType, setNewType] = useState("Bridge");
  const [newLat, setNewLat] = useState("12.9716");
  const [newLng, setNewLng] = useState("77.5946");
  const [newAddress, setNewAddress] = useState("");

  const setActiveTab = useCallback((nextTab) => {
    const resolved = VALID_TABS.includes(nextTab) ? nextTab : "overview";
    setActiveTabState(resolved);
    if (window.location.hash !== `#${resolved}`) {
      window.history.pushState({ tab: resolved }, "", `#${resolved}`);
    }
  }, []);

  // Listen to browser Back / Forward navigation
  useEffect(() => {
    if (!window.location.hash) {
      window.history.replaceState({ tab: activeTab }, "", `#${activeTab}`);
    }
    const handleHashOrPop = () => {
      const target = getInitialTabFromHash();
      setActiveTabState(target);
    };
    window.addEventListener("popstate", handleHashOrPop);
    window.addEventListener("hashchange", handleHashOrPop);
    return () => {
      window.removeEventListener("popstate", handleHashOrPop);
      window.removeEventListener("hashchange", handleHashOrPop);
    };
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("infrascan_theme", theme);
  }, [theme]);

  const loadTelemetry = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/health`);
      const data = await res.json();
      setSystemStats({
        assets: data.assets_monitored || 0,
        images: data.images_stored || 0,
        db: data.database || "Connected",
        aiModelsActive: data.ai_models_active || 6,
        computeDevice: data.compute_device || "CPU"
      });
    } catch (e) {
      console.error("Telemetry fetch error:", e);
    }
  }, []);

  const loadAiModelsStatus = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/ai/models-status`);
      if (res.ok) {
        const data = await res.json();
        setAiModelsStatus(data);
      }
    } catch (e) {
      console.error("AI models status fetch error:", e);
    }
  }, []);

  const loadAssets = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/assets`);
      const data = await res.json();
      setAssets(data);
      setSelectedAsset((prev) => (prev || (data.length > 0 ? data[0].asset_id : "")));
      return data;
    } catch (e) {
      console.error("Asset load error:", e);
      return [];
    }
  }, []);

  const loadRecentInspectionsAcrossAssets = useCallback(async (assetList) => {
    setIsLoadingInspections(true);
    try {
      const responses = await Promise.all(
        assetList.slice(0, 12).map(async (asset) => {
          try {
            const res = await fetch(`${API_BASE}/api/assets/${asset.asset_id}/inspections-history`);
            if (!res.ok) return [];
            const data = await res.json();
            return (data.timeline || []).map((item) => ({
              ...item,
              asset_id: asset.asset_id,
              asset_name: asset.name,
              asset_code: asset.asset_code
            }));
          } catch {
            return [];
          }
        })
      );
      const merged = responses
        .flat()
        .sort((a, b) => String(b.scheduled_date || "").localeCompare(String(a.scheduled_date || "")));
      setRecentInspections(merged);
    } finally {
      setIsLoadingInspections(false);
    }
  }, []);

  const loadNotifications = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/notifications`);
      if (res.ok) {
        const data = await res.json();
        setNotificationsData(data);
      }
    } catch (e) {
      console.error("Notifications fetch error:", e);
    }
  }, []);

  const loadMaintenanceAnalytics = useCallback(async () => {
    setIsLoadingAnalytics(true);
    try {
      const res = await fetch(`${API_BASE}/api/analytics/maintenance-priorities`);
      if (res.ok) {
        const data = await res.json();
        if (data && data.fleet_summary) {
          setMaintenanceData(data);
        }
      }
    } catch (e) {
      console.error("Failed to load maintenance analytics:", e);
    } finally {
      setIsLoadingAnalytics(false);
    }
  }, []);

  const refreshOverviewTelemetry = useCallback(async () => {
    loadTelemetry();
    loadMaintenanceAnalytics();
    loadNotifications();
    loadAiModelsStatus();
    const loadedAssets = await loadAssets();
    if (Array.isArray(loadedAssets) && loadedAssets.length > 0) {
      await loadRecentInspectionsAcrossAssets(loadedAssets);
    }
    setLastRefreshedAt(new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }));
  }, [
    loadTelemetry,
    loadMaintenanceAnalytics,
    loadNotifications,
    loadAiModelsStatus,
    loadAssets,
    loadRecentInspectionsAcrossAssets
  ]);

  useEffect(() => {
    refreshOverviewTelemetry();

    const interval = setInterval(() => {
      loadNotifications();
    }, 20000);
    return () => clearInterval(interval);
  }, [refreshOverviewTelemetry, loadNotifications]);

  // Keep selected asset's longitudinal timeline synchronized across modules
  useEffect(() => {
    if (!selectedAsset) {
      setAssetHistory(null);
      return;
    }
    let cancelled = false;
    fetch(`${API_BASE}/api/assets/${selectedAsset}/inspections-history`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!cancelled && data) {
          setAssetHistory(data);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [selectedAsset]);

  const handleLogout = useCallback(() => {
    localStorage.removeItem("infrascan_token");
    setToken("");
    setCurrentUser(null);
    setInspectionResult(null);
    setUploadError(null);
    setActiveTab("overview");
  }, [setActiveTab]);

  useEffect(() => {
    if (token) {
      fetch(`${API_BASE}/api/auth/me`, {
        headers: { Authorization: `Bearer ${token}` }
      })
        .then((res) => {
          if (!res.ok) throw new Error("Session invalid");
          return res.json();
        })
        .then((user) => {
          setCurrentUser(user);
          setShowAuthModal(false);
        })
        .catch(() => handleLogout());
    } else {
      setCurrentUser(null);
      if (activeTab === "assets") {
        setActiveTab("overview");
      }
    }
  }, [token, activeTab, setActiveTab, handleLogout]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  };

  const loadAssetHistoricalTimeline = async (assetId) => {
    try {
      const res = await fetch(`${API_BASE}/api/assets/${assetId}/inspections-history`);
      if (res.ok) {
        const data = await res.json();
        setAssetHistory(data);
        setDeltaComparison(null);
        setShowHistoryModal(true);
      }
    } catch (err) {
      console.error("Historical timeline fetch error:", err);
    }
  };

  const handlePersistAuditStatus = async (newStatus, customNotes = null) => {
    if (!inspectionResult?.inspection_id) {
      throw new Error("No active inspection session to update.");
    }
    if (!token) {
      openSignInModal();
      throw new Error("Authentication required.");
    }

    const res = await fetch(
      `${API_BASE}/api/inspections/${inspectionResult.inspection_id}/status`,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          status: newStatus,
          engineer_notes: customNotes || "Verified via InfraScan Engineering HUD"
        })
      }
    );

    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      throw new Error(errBody.detail || "Failed to persist audit status");
    }

    setInspectionAuditStatus(newStatus.replace(/_/g, " "));
    await refreshOverviewTelemetry();
  };

  const handleCompareLatestTwoAudits = async (timeline) => {
    if (!timeline || timeline.length < 2) return;

    const followupId = timeline[0].inspection_id;
    const baselineId = timeline[1].inspection_id;

    try {
      const res = await fetch(
        `${API_BASE}/api/inspections/compare/${baselineId}/${followupId}`
      );

      if (!res.ok) throw new Error("Failed to compare inspection audits");

      const data = await res.json();
      setDeltaComparison(data);
    } catch (err) {
      console.error("Comparison error:", err);
      alert(err.message);
    }
  };

  const triggerGoogleSignIn = () => {
    if (!window.google || !window.google.accounts || !window.google.accounts.oauth2) {
      alert("Google Identity Services script is still loading. Please check your internet connection.");
      return;
    }

    setIsAuthSubmitting(true);
    setAuthNotice("");

    const client = window.google.accounts.oauth2.initTokenClient({
      client_id: GOOGLE_CLIENT_ID,
      scope: "email profile openid",
      callback: async (tokenResponse) => {
        if (tokenResponse && tokenResponse.access_token) {
          try {
            const res = await fetch(`${API_BASE}/api/auth/google`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                access_token: tokenResponse.access_token,
                role: selectedRole?.id || "Civil Engineer"
              })
            });

            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Google authentication failed.");

            localStorage.setItem("infrascan_token", data.access_token);
            setToken(data.access_token);
            setCurrentUser(data);
            setShowAuthModal(false);
            refreshOverviewTelemetry();
          } catch (err) {
            setAuthNotice(err.message);
          } finally {
            setIsAuthSubmitting(false);
          }
        } else {
          setIsAuthSubmitting(false);
        }
      },
      error_callback: () => {
        setIsAuthSubmitting(false);
        setAuthNotice("Google sign-in popup closed or cancelled.");
      }
    });

    client.requestAccessToken();
  };

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setIsAuthSubmitting(true);
    setAuthNotice("");

    try {
      const res = await fetch(`${API_BASE}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          login_identifier: loginIdentifier,
          password: loginPassword
        })
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Authentication failed.");

      localStorage.setItem("infrascan_token", data.access_token);
      setToken(data.access_token);
      setCurrentUser(data);
      setShowAuthModal(false);
      refreshOverviewTelemetry();
    } catch (err) {
      setAuthNotice(err.message);
    } finally {
      setIsAuthSubmitting(false);
    }
  };

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setIsAuthSubmitting(true);
    setAuthNotice("");

    try {
      const res = await fetch(`${API_BASE}/api/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: regEmail,
          password: regPassword,
          username: regUsername,
          full_name: regUsername,
          role: selectedRole?.id || "Civil Engineer",
          country: regCountry,
          department: "Civil Infrastructure Assessment"
        })
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Registration failed.");

      localStorage.setItem("infrascan_token", data.access_token);
      setToken(data.access_token);
      setCurrentUser(data);
      setShowAuthModal(false);
      refreshOverviewTelemetry();
    } catch (err) {
      setAuthNotice(err.message);
    } finally {
      setIsAuthSubmitting(false);
    }
  };

  const openRegisterFlow = () => {
    setAuthMode("register");
    setRegisterStep("select_role");
    setSelectedRole(null);
    setAuthNotice("");
    setShowAuthModal(true);
  };

  const openSignInModal = () => {
    setAuthMode("signin");
    setAuthNotice("");
    setShowAuthModal(true);
  };

  const handleRoleSelected = (role) => {
    setSelectedRole(role);
    setRegisterStep("fill_form");
  };

  const handleSelectNavigationTab = (tabId) => {
    if (tabId === "overview") {
      setActiveTab("overview");
      refreshOverviewTelemetry();
    } else if (tabId === "maintenance") {
      setMaintenanceFilterAsset("");
      setActiveTab("maintenance");
      loadMaintenanceAnalytics();
    } else if (tabId === "alerts") {
      setActiveTab("alerts");
      loadNotifications();
    } else {
      setActiveTab(tabId);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!currentUser) {
      openSignInModal();
      return;
    }
    if (!selectedAsset || !selectedFile) {
      setUploadError("Please select an infrastructure asset and a capture file before executing analysis.");
      return;
    }

    setIsUploading(true);
    setUploadError(null);
    setLiveAlertBanner(null);
    const formData = new FormData();
    formData.append("file", selectedFile);

    const isVideoFile =
      selectedFile.type.startsWith("video/") ||
      /\.(mp4|mov|avi|mkv)$/i.test(selectedFile.name);
    const endpoint = isVideoFile
      ? `${API_BASE}/api/inspections/${selectedAsset}/upload-video`
      : `${API_BASE}/api/inspections/${selectedAsset}/upload-image`;

    try {
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: formData
      });

      const result = await res.json();
      if (!res.ok) throw new Error(result.detail || "Inspection upload and analysis failed.");
      setInspectionResult(result);
      setActiveCanvasLayer("overlay");
      setSelectedDefectIndex(null);
      setInspectionAuditStatus("Awaiting Review");

      if (result.triggered_alerts && result.triggered_alerts.length > 0) {
        setLiveAlertBanner(result.triggered_alerts[0]);
      }

      refreshOverviewTelemetry();
    } catch (err) {
      setUploadError(err.message || "Analysis request failed.");
    } finally {
      setIsUploading(false);
    }
  };

  const handleCreateAsset = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch(`${API_BASE}/api/assets`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          asset_code: newCode,
          name: newName,
          asset_type: newType,
          latitude: parseFloat(newLat),
          longitude: parseFloat(newLng),
          address_text: newAddress
        })
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Asset creation failed");
      alert("Asset registered in PostGIS!");
      setNewCode("");
      setNewName("");
      setNewAddress("");
      refreshOverviewTelemetry();
    } catch (err) {
      alert(err.message);
    }
  };

  const canManageAssets =
    Boolean(currentUser) &&
    ["Infrastructure_Manager", "Administrator"].includes(currentUser.role);

  const shellNavItems = [
    { id: "overview", label: "Overview" },
    { id: "inspection", label: "Inspections & CV" },
    { id: "map", label: "Damage Map" },
    { id: "maintenance", label: "Maintenance" },
    { id: "alerts", label: "Alert Center" },
    {
      id: "assets",
      label: "Assets",
      visible: canManageAssets,
      icon: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <path d="M3 21h18M5 21V7l8-4v18M19 21V11l-6-4" />
        </svg>
      )
    }
  ];

  const shellUser = currentUser
    ? {
        ...currentUser,
        role: currentUser.role ? currentUser.role.replace(/_/g, " ") : "Operator",
        division: currentUser.department || null
      }
    : null;

  const isAuthenticatedSession = Boolean(token || currentUser);

  return (
    <>
      {!isAuthenticatedSession ? (
        <PublicLandingPage
          onSignIn={openSignInModal}
          onRegister={openRegisterFlow}
        />
      ) : (
      <AppShell
        logoSrc="/logo.png"
        user={shellUser}
        activeTab={activeTab}
        onSelectTab={handleSelectNavigationTab}
        navItems={shellNavItems}
        alerts={notificationsData.alerts || []}
        unreadAlertsCount={notificationsData.unread_count || 0}
        onOpenAlerts={() => handleSelectNavigationTab("alerts")}
        darkMode={theme === "dark"}
        onToggleTheme={toggleTheme}
        onSignIn={openSignInModal}
        onRegister={openRegisterFlow}
        onLogout={handleLogout}
        pipelineVersion={aiModelsStatus?.pipeline_version || "v4.4.0-roi-calibrated"}
        computeDevice={aiModelsStatus?.compute_device || systemStats.computeDevice || "CPU"}
      >
        {/* LIVE STRUCTURAL HAZARD TOAST BANNER */}
        {liveAlertBanner && (
          <div style={{
            background: liveAlertBanner.severity === "Critical" ? "rgba(220, 38, 38, 0.16)" : "rgba(245, 158, 11, 0.16)",
            border: `1px solid ${liveAlertBanner.severity === "Critical" ? "#ef4444" : "#f59e0b"}`,
            borderLeft: `4px solid ${liveAlertBanner.severity === "Critical" ? "#ef4444" : "#f59e0b"}`,
            borderRadius: "var(--radius-md)",
            padding: "10px 16px",
            marginBottom: "18px",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "12px",
            flexWrap: "wrap"
          }}>
            <div style={{ fontSize: "12.5px", color: "var(--text-main)" }}>
              <strong style={{ color: liveAlertBanner.severity === "Critical" ? "#ef4444" : "#f59e0b", marginRight: "8px" }}>
                🚨 AUTOMATED ALERT DISPATCHED:
              </strong>
              <strong>{liveAlertBanner.title}</strong> — {liveAlertBanner.message}
            </div>
            <div style={{ display: "flex", gap: "8px" }}>
              <button
                type="button"
                className="theme-pill-btn"
                style={{ fontSize: "11px", padding: "3px 10px" }}
                onClick={() => handleSelectNavigationTab("alerts")}
              >
                Open Alert Center
              </button>
              <button
                type="button"
                className="theme-pill-btn"
                style={{ fontSize: "11px", padding: "3px 8px" }}
                onClick={() => setLiveAlertBanner(null)}
              >
                ✕
              </button>
            </div>
          </div>
        )}

        {/* TAB 1: OVERVIEW COMMAND CENTRE (MILESTONE 1C) */}
        {activeTab === "overview" && (
          <OverviewCommandCenter
            currentUser={currentUser}
            systemStats={systemStats}
            maintenanceData={maintenanceData}
            isLoadingAnalytics={isLoadingAnalytics}
            aiModelsStatus={aiModelsStatus}
            notificationsData={notificationsData}
            assets={assets}
            recentInspections={recentInspections}
            isLoadingInspections={isLoadingInspections}
            lastRefreshedAt={lastRefreshedAt}
            onRefreshAll={refreshOverviewTelemetry}
            onNewInspection={() => setActiveTab("inspection")}
            onExportFleetPdf={() => window.open(`${API_BASE}/api/analytics/export-fleet-report`, "_blank")}
            onOpenAlerts={() => handleSelectNavigationTab("alerts")}
            onNavigateTab={handleSelectNavigationTab}
            onInspectAsset={(assetId) => {
              setSelectedAsset(assetId);
              setActiveTab("inspection");
            }}
            onOpenAssetHistory={(assetId) => loadAssetHistoricalTimeline(assetId)}
          />
        )}

        {/* TAB 2: INSPECTION WORKSPACE ARCHITECTURE (MILESTONES 2A–2D) */}
        {activeTab === "inspection" && (
          <InspectionWorkspace
            apiBase={API_BASE}
            currentUser={currentUser}
            assets={assets}
            selectedAsset={selectedAsset}
            onSelectAsset={(assetId) => setSelectedAsset(assetId)}
            selectedFile={selectedFile}
            onSelectFile={(file) => {
              setSelectedFile(file);
              setUploadError(null);
            }}
            isUploading={isUploading}
            uploadError={uploadError}
            onSubmitCapture={handleUpload}
            inspectionResult={inspectionResult}
            assetHistory={assetHistory}
            activeCanvasLayer={activeCanvasLayer}
            onSelectCanvasLayer={setActiveCanvasLayer}
            selectedDefectIndex={selectedDefectIndex}
            onSelectDefectIndex={setSelectedDefectIndex}
            onSelectKeyframe={(kf) => {
              setSelectedDefectIndex(null);
              setInspectionResult((prev) => ({
                ...prev,
                dimensions: kf.dimensions,
                detections_count: kf.detections_count,
                detections: kf.detections,
                segmentation: kf.segmentation,
                crack_geometry: kf.crack_geometry,
                condition_assessment: kf.condition_assessment,
                pipeline_telemetry: kf.pipeline_telemetry || prev.pipeline_telemetry,
                urls: { ...prev.urls, ...kf.urls }
              }));
            }}
            inspectionAuditStatus={inspectionAuditStatus}
            aiModelsStatus={aiModelsStatus}
            onOpenHistory={(assetId) => loadAssetHistoricalTimeline(assetId)}
            onApproveAssessment={(notes) =>
              handlePersistAuditStatus("Approved_&_Verified", notes)
            }
            onAssignWorkOrder={(notes) =>
              handlePersistAuditStatus("Maintenance_Scheduled", notes)
            }
            onDownloadPdfReport={() => {
              if (!inspectionResult?.inspection_id) return;
              window.open(
                `${API_BASE}/api/inspections/${inspectionResult.inspection_id}/export-report`,
                "_blank"
              );
            }}
            onOpenSignIn={openSignInModal}
            onOpenRegister={openRegisterFlow}
          />
        )}

        {/* TAB 3: DAMAGE MAP & GEOSPATIAL WORKSTATION (MILESTONE 3) */}
        {activeTab === "map" && (
          <DamageMapWorkstation
            apiBase={API_BASE}
            currentUser={currentUser}
            assets={assets}
            maintenanceData={maintenanceData}
            recentInspections={recentInspections}
            onSelectInspectionAsset={(assetId) => {
              setSelectedAsset(assetId);
              setActiveTab("inspection");
            }}
            onSelectMaintenanceAsset={(assetId) => {
              setSelectedAsset(assetId);
              setMaintenanceFilterAsset(assetId);
              setActiveTab("maintenance");
              loadMaintenanceAnalytics();
            }}
            onOpenAssetHistory={(assetId) => loadAssetHistoricalTimeline(assetId)}
          />
        )}

        {/* TAB 4: MAINTENANCE INTELLIGENCE & PRIORITIZATION WORKSTATION (MILESTONE 4) */}
        {activeTab === "maintenance" && (
          <MaintenanceWorkstation
            currentUser={currentUser}
            assets={assets}
            maintenanceData={maintenanceData}
            recentInspections={recentInspections}
            isLoadingAnalytics={isLoadingAnalytics}
            initialFilterAssetId={maintenanceFilterAsset}
            onClearInitialFilterAsset={() => setMaintenanceFilterAsset("")}
            onRefreshAnalytics={refreshOverviewTelemetry}
            onPersistInspectionStatus={async (inspectionId, newStatus, notes) => {
              const res = await fetch(`${API_BASE}/api/inspections/${inspectionId}/status`, {
                method: "PATCH",
                headers: {
                  "Content-Type": "application/json",
                  Authorization: `Bearer ${token}`
                },
                body: JSON.stringify({
                  status: newStatus,
                  engineer_notes: notes
                })
              });
              if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.detail || "Failed to update maintenance status");
              }
              if (inspectionResult?.inspection_id === inspectionId) {
                setInspectionAuditStatus(newStatus.replace(/_/g, " "));
              }
              await refreshOverviewTelemetry();
            }}
            onExportFleetPdf={() => window.open(`${API_BASE}/api/analytics/export-fleet-report`, "_blank")}
            onExportInspectionPdf={(inspectionId) =>
              window.open(`${API_BASE}/api/inspections/${inspectionId}/export-report`, "_blank")
            }
            onNavigateInspection={(assetId) => {
              setSelectedAsset(assetId);
              setActiveTab("inspection");
            }}
            onNavigateMap={(assetId) => {
              if (assetId) setSelectedAsset(assetId);
              setActiveTab("map");
            }}
            onOpenAssetHistory={(assetId) => loadAssetHistoricalTimeline(assetId)}
          />
        )}

        {/* TAB 5: ALERT CENTER & NOTIFICATION INTELLIGENCE WORKSTATION (MILESTONE 5) */}
        {activeTab === "alerts" && (
          <AlertCenterWorkstation
            currentUser={currentUser}
            notificationsData={notificationsData}
            assets={assets}
            maintenanceData={maintenanceData}
            recentInspections={recentInspections}
            lastSyncedAt={lastRefreshedAt}
            onRefreshNotifications={async () => {
              await loadNotifications();
              setLastRefreshedAt(
                new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })
              );
            }}
            onAcknowledgeAlert={async (alertId) => {
              if (!token) {
                openSignInModal();
                return;
              }
              const res = await fetch(`${API_BASE}/api/notifications/acknowledge/${alertId}`, {
                method: "POST",
                headers: { Authorization: `Bearer ${token}` }
              });
              if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.detail || "Failed to acknowledge alert.");
              }
              await loadNotifications();
            }}
            onAcknowledgeAllAlerts={async () => {
              if (!token) {
                openSignInModal();
                return;
              }
              const res = await fetch(`${API_BASE}/api/notifications/acknowledge-all`, {
                method: "POST",
                headers: { Authorization: `Bearer ${token}` }
              });
              if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.detail || "Failed to acknowledge all alerts.");
              }
              await loadNotifications();
            }}
            onDispatchBroadcastAlert={async (payload) => {
              if (!token) {
                openSignInModal();
                return;
              }
              const res = await fetch(`${API_BASE}/api/notifications/broadcast`, {
                method: "POST",
                headers: {
                  "Content-Type": "application/json",
                  Authorization: `Bearer ${token}`
                },
                body: JSON.stringify(payload)
              });
              if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.detail || "Failed to dispatch advisory.");
              }
              await loadNotifications();
            }}
            onNavigateInspection={(assetId) => {
              setSelectedAsset(assetId);
              setActiveTab("inspection");
            }}
            onNavigateMap={(assetId) => {
              if (assetId) setSelectedAsset(assetId);
              setActiveTab("map");
            }}
            onNavigateMaintenance={(assetId) => {
              setSelectedAsset(assetId);
              setMaintenanceFilterAsset(assetId);
              setActiveTab("maintenance");
              loadMaintenanceAnalytics();
            }}
            onOpenAssetHistory={(assetId) => loadAssetHistoricalTimeline(assetId)}
          />
        )}

        {/* TAB 6: REGISTER ASSET (Role-Restricted) */}
        {activeTab === "assets" && canManageAssets && (
          <div className="backlit-card" style={{ maxWidth: "760px", margin: "0 auto" }}>
            <div className="card-heading-bar">
              <span>🏗️ Register New Infrastructure Asset</span>
            </div>
            <form onSubmit={handleCreateAsset}>
              <div className="form-unit">
                <label>Asset Code</label>
                <input
                  type="text"
                  className="input-styled"
                  placeholder="e.g., BR-DEL-04"
                  value={newCode}
                  onChange={(e) => setNewCode(e.target.value)}
                  required
                />
              </div>
              <div className="form-unit">
                <label>Asset Name</label>
                <input
                  type="text"
                  className="input-styled"
                  placeholder="e.g., Yamuna Cable-Stayed Bridge"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  required
                />
              </div>
              <div className="form-unit">
                <label>Infrastructure Category</label>
                <select
                  className="input-styled"
                  value={newType}
                  onChange={(e) => setNewType(e.target.value)}
                >
                  <option value="Bridge">Bridge</option>
                  <option value="Road">Road</option>
                  <option value="Tunnel">Tunnel</option>
                  <option value="Building">Building</option>
                  <option value="Retaining_Wall">Retaining_Wall</option>
                </select>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "16px" }}>
                <div className="form-unit">
                  <label>Latitude (WGS84)</label>
                  <input
                    type="number"
                    step="0.0001"
                    className="input-styled"
                    value={newLat}
                    onChange={(e) => setNewLat(e.target.value)}
                  />
                </div>
                <div className="form-unit">
                  <label>Longitude (WGS84)</label>
                  <input
                    type="number"
                    step="0.0001"
                    className="input-styled"
                    value={newLng}
                    onChange={(e) => setNewLng(e.target.value)}
                  />
                </div>
              </div>
              <div className="form-unit">
                <label>Address / Geo-Reference</label>
                <input
                  type="text"
                  className="input-styled"
                  placeholder="e.g., Ring Road Bypass, Delhi"
                  value={newAddress}
                  onChange={(e) => setNewAddress(e.target.value)}
                />
              </div>
              <button type="submit" className="btn-commit">
                Commit Asset to PostGIS
              </button>
            </form>
          </div>
        )}
      </AppShell>
      )}

      {/* HISTORICAL AUDIT MODAL */}
      {showHistoryModal && assetHistory && (
        <div className="modal-scrim" onClick={() => setShowHistoryModal(false)}>
          <div className="modal-box-rounded" style={{ maxWidth: "680px" }} onClick={(e) => e.stopPropagation()}>
            <button
              className="modal-close-round"
              onClick={() => setShowHistoryModal(false)}
            >
              ✕
            </button>

            <div style={{ borderBottom: "1px solid var(--border-subtle)", paddingBottom: "12px", marginBottom: "16px" }}>
              <h2 style={{ fontSize: "18px", fontWeight: "800", margin: 0 }}>
                🕒 Longitudinal Inspection History
              </h2>
              <div style={{ fontSize: "12px", color: "var(--text-dim)", marginTop: "4px" }}>
                Asset: <strong>{assets.find(a => a.asset_id === assetHistory.asset_id)?.name || assetHistory.asset_id}</strong> • Audits: {assetHistory.total_inspections}
              </div>
            </div>

            {assetHistory.timeline && assetHistory.timeline.length >= 2 && (
              <div style={{
                marginBottom: "12px",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "12px",
                flexWrap: "wrap",
                background: "var(--bg-surface)",
                padding: "10px 14px",
                borderRadius: "var(--radius-md)",
                border: "1px solid var(--border-subtle)"
              }}>
                <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                  {deltaComparison
                    ? `Trajectory: ${deltaComparison.trajectory_status} (ΔPCI: ${deltaComparison.pci_delta > 0 ? "+" : ""}${deltaComparison.pci_delta})`
                    : "Compare longitudinal degradation between latest two sessions:"}
                </span>
                <button
                  type="button"
                  className="btn-auth-trigger"
                  style={{ fontSize: "11px", padding: "4px 10px" }}
                  onClick={() => handleCompareLatestTwoAudits(assetHistory.timeline)}
                >
                  📊 Run Delta Analysis
                </button>
              </div>
            )}

            {assetHistory.timeline && assetHistory.timeline.length > 0 ? (
              <div style={{ display: "flex", flexDirection: "column", gap: "10px", maxHeight: "380px", overflowY: "auto" }}>
                {assetHistory.timeline.map((audit, idx) => (
                  <div
                    key={audit.inspection_id}
                    style={{
                      background: "var(--bg-card)",
                      border: "1px solid var(--border-subtle)",
                      borderRadius: "var(--radius-md)",
                      padding: "12px 16px",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center"
                    }}
                  >
                    <div>
                      <strong style={{ fontSize: "13px", color: "var(--text-main)" }}>
                        Session #{assetHistory.timeline.length - idx} ({audit.scheduled_date})
                      </strong>
                      <div style={{ fontSize: "12px", color: "var(--text-muted)", marginTop: "2px" }}>
                        Action: <strong>{audit.recommended_action}</strong>
                      </div>
                      <div style={{ fontSize: "11px", color: "var(--text-dim)" }}>
                        Defects: {audit.total_defects} • Worst: {audit.highest_severity}
                      </div>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                      <div style={{ textAlign: "right" }}>
                        <div style={{ fontSize: "18px", fontWeight: "900", color: audit.condition_score < 40 ? "var(--status-critical)" : audit.condition_score < 70 ? "var(--status-fair)" : "var(--status-good)" }}>
                          {audit.condition_score} / 100
                        </div>
                        <div style={{ fontSize: "11px", color: "var(--text-dim)" }}>{audit.structural_rating}</div>
                      </div>
                      <button
                        type="button"
                        className="theme-pill-btn"
                        style={{ fontSize: "11px", padding: "5px 10px" }}
                        onClick={() => window.open(`${API_BASE}/api/inspections/${audit.inspection_id}/export-report`, "_blank")}
                      >
                        📄 PDF
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ padding: "30px", textAlign: "center", color: "var(--text-muted)" }}>
                No prior inspection sessions recorded for this asset.
              </div>
            )}
          </div>
        </div>
      )}

      {/* MODE-ADAPTIVE ROUNDED AUTHENTICATION MODALS */}
      {showAuthModal && (
        <div className="modal-scrim" onClick={() => setShowAuthModal(false)}>
          <div className="modal-box-rounded" onClick={(e) => e.stopPropagation()}>
            <button
              className="modal-close-round"
              onClick={() => setShowAuthModal(false)}
            >
              ✕
            </button>

            {authMode === "register" && registerStep === "select_role" && (
              <div>
                <div className="modal-head-center">
                  <img src="/logo.png" alt="InfraScan Logo" className="modal-brand-logo" onError={(e) => { e.target.style.display = "none"; }} />
                  <h2>Select Operational Role</h2>
                  <p style={{ fontSize: "12.5px", color: "var(--text-dim)", marginTop: "4px" }}>
                    Choose your primary capacity in the infrastructure lifecycle.
                  </p>
                </div>

                <div className="role-select-grid">
                  {ROLE_DEFINITIONS.map((r) => (
                    <div
                      key={r.id}
                      className="role-choice-card"
                      onClick={() => handleRoleSelected(r)}
                    >
                      <span className="role-choice-icon">{r.icon}</span>
                      <span className="role-choice-title">{r.title}</span>
                    </div>
                  ))}
                </div>

                <div style={{ marginTop: "24px", textAlign: "center", fontSize: "12.5px", color: "var(--text-muted)" }}>
                  Already have an account?{" "}
                  <span
                    style={{ color: "var(--accent-teal-bright)", fontWeight: "700", cursor: "pointer" }}
                    onClick={() => { setAuthMode("signin"); setAuthNotice(""); }}
                  >
                    Sign in &rarr;
                  </span>
                </div>
              </div>
            )}

            {authMode === "register" && registerStep === "fill_form" && (
              <div>
                <div className="modal-head-center">
                  <img src="/logo.png" alt="InfraScan Logo" className="modal-brand-logo" onError={(e) => { e.target.style.display = "none"; }} />
                  <h2>Let's get started 👊</h2>
                  <span style={{ fontSize: "12px", color: "var(--accent-teal-bright)", marginTop: "4px", fontWeight: "700" }}>
                    Role: {selectedRole?.title}
                  </span>
                </div>

                {authNotice && (
                  <div style={{ background: "#450a0a", color: "#fca5a5", border: "1px solid #b91c1c", borderRadius: "var(--radius-sm)", padding: "10px", fontSize: "12px", marginBottom: "14px" }}>
                    {authNotice}
                  </div>
                )}

                <button
                  type="button"
                  className="btn-google-social"
                  onClick={triggerGoogleSignIn}
                  disabled={isAuthSubmitting}
                >
                  <svg width="18" height="18" viewBox="0 0 24 24">
                    <path fill="#4285F4" d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.66-5.17 3.66-9.17z"/>
                    <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.1-6.72-4.93H1.25v3.15C3.26 21.36 7.33 24 12 24z"/>
                    <path fill="#FBBC05" d="M5.28 14.27c-.25-.72-.38-1.49-.38-2.27s.13-1.55.38-2.27V6.58H1.25C.45 8.18 0 9.99 0 12s.45 3.82 1.25 5.42l4.03-3.15z"/>
                    <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.33 0 3.26 2.64 1.25 6.58l4.03 3.15c.95-2.83 3.6-4.98 6.72-4.98z"/>
                  </svg>
                  Continue with Google
                </button>

                <div className="divider-or-text">or</div>

                <form onSubmit={handleRegisterSubmit}>
                  <div className="form-unit">
                    <label>Email*</label>
                    <input
                      type="email"
                      className="input-styled"
                      placeholder="Email"
                      value={regEmail}
                      onChange={(e) => setRegEmail(e.target.value)}
                      required
                    />
                  </div>

                  <div className="form-unit">
                    <label>Password*</label>
                    <input
                      type="password"
                      className="input-styled"
                      placeholder="Password"
                      value={regPassword}
                      onChange={(e) => setRegPassword(e.target.value)}
                      required
                    />
                  </div>

                  <div className="form-unit">
                    <label>Username*</label>
                    <input
                      type="text"
                      className="input-styled"
                      placeholder="Username"
                      value={regUsername}
                      onChange={(e) => setRegUsername(e.target.value)}
                      required
                    />
                  </div>

                  <div className="form-unit">
                    <label>Your Country/Region*</label>
                    <select
                      className="input-styled"
                      value={regCountry}
                      onChange={(e) => setRegCountry(e.target.value)}
                    >
                      <option value="India">India</option>
                      <option value="United States">United States</option>
                      <option value="United Kingdom">United Kingdom</option>
                      <option value="Germany">Germany</option>
                      <option value="Japan">Japan</option>
                    </select>
                  </div>

                  <button
                    type="submit"
                    className="btn-green-submit"
                    disabled={isAuthSubmitting}
                  >
                    {isAuthSubmitting ? "Creating Account..." : "Create account >"}
                  </button>
                </form>

                <div style={{ marginTop: "16px", display: "flex", justifyContent: "space-between", fontSize: "12px" }}>
                  <span
                    style={{ color: "var(--text-dim)", cursor: "pointer" }}
                    onClick={() => setRegisterStep("select_role")}
                  >
                    &larr; Change Role
                  </span>
                  <span
                    style={{ color: "var(--accent-teal-bright)", fontWeight: "700", cursor: "pointer" }}
                    onClick={() => { setAuthMode("signin"); setAuthNotice(""); }}
                  >
                    Already have an account? Sign in
                  </span>
                </div>
              </div>
            )}

            {authMode === "signin" && (
              <div>
                <div className="modal-head-center">
                  <img src="/logo.png" alt="InfraScan Logo" className="modal-brand-logo" onError={(e) => { e.target.style.display = "none"; }} />
                  <h2>Sign in to InfraScan</h2>
                  <p style={{ fontSize: "12.5px", color: "var(--text-dim)", marginTop: "4px" }}>
                    Access your structural intelligence workstation.
                  </p>
                </div>

                {authNotice && (
                  <div style={{ background: "#450a0a", color: "#fca5a5", border: "1px solid #b91c1c", borderRadius: "var(--radius-sm)", padding: "10px", fontSize: "12px", marginBottom: "14px" }}>
                    {authNotice}
                  </div>
                )}

                <button
                  type="button"
                  className="btn-google-social"
                  onClick={triggerGoogleSignIn}
                  disabled={isAuthSubmitting}
                >
                  <svg width="18" height="18" viewBox="0 0 24 24">
                    <path fill="#4285F4" d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.66-5.17 3.66-9.17z"/>
                    <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.1-6.72-4.93H1.25v3.15C3.26 21.36 7.33 24 12 24z"/>
                    <path fill="#FBBC05" d="M5.28 14.27c-.25-.72-.38-1.49-.38-2.27s.13-1.55.38-2.27V6.58H1.25C.45 8.18 0 9.99 0 12s.45 3.82 1.25 5.42l4.03-3.15z"/>
                    <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.33 0 3.26 2.64 1.25 6.58l4.03 3.15c.95-2.83 3.6-4.98 6.72-4.98z"/>
                  </svg>
                  Continue with Google
                </button>

                <div className="divider-or-text">or</div>

                <form onSubmit={handleLoginSubmit}>
                  <div className="form-unit">
                    <label>Username or email address*</label>
                    <input
                      type="text"
                      className="input-styled"
                      placeholder="Username or email address"
                      value={loginIdentifier}
                      onChange={(e) => setLoginIdentifier(e.target.value)}
                      required
                    />
                  </div>

                  <div className="form-unit">
                    <label>Password*</label>
                    <input
                      type="password"
                      className="input-styled"
                      placeholder="Password"
                      value={loginPassword}
                      onChange={(e) => setLoginPassword(e.target.value)}
                      required
                    />
                  </div>

                  <button
                    type="submit"
                    className="btn-green-submit"
                    disabled={isAuthSubmitting}
                  >
                    {isAuthSubmitting ? "Signing in..." : "Sign in >"}
                  </button>
                </form>

                <div style={{ marginTop: "20px", paddingTop: "14px", borderTop: "1px solid var(--modal-divider)" }}>
                  <div style={{ fontSize: "11px", color: "var(--text-dim)", marginBottom: "6px" }}>
                    Quick Fill Pre-Seeded Accounts:
                  </div>
                  <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                    {PRESET_ACCOUNTS.map((acc) => (
                      <button
                        type="button"
                        key={acc.label}
                        className="theme-pill-btn"
                        style={{ fontSize: "10.5px", padding: "4px 10px" }}
                        onClick={() => {
                          setLoginIdentifier(acc.email);
                          setLoginPassword("Password@123");
                        }}
                      >
                        {acc.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div style={{ marginTop: "16px", textAlign: "center", fontSize: "12px", color: "var(--text-muted)" }}>
                  New to InfraScan?{" "}
                  <span
                    style={{ color: "var(--accent-teal-bright)", fontWeight: "700", cursor: "pointer" }}
                    onClick={openRegisterFlow}
                  >
                    Create an account &rarr;
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}

export default App;

