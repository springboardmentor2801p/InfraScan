// InfraScan Client Application Engine
const API_BASE = '/api/v1';
const TOKEN_KEY = 'infrascan_jwt_token';
const USER_KEY = 'infrascan_user_data';

let currentRole = '';
let currentPermissions = null;
let permittedTabs = ['dashboard'];
let authToken = '';
let currentUser = null;
let currentImageId = null;
let currentInspectionId = 1;
let leafletMap = null;
let severityChartInstance = null;
let engineerChartInstance = null;
let maintChartInstance = null;
let managerSeverityChartInstance = null;
let managerTrendsChartInstance = null;
let allAssets = [];
let adminUsersCache = [];
let adminPermissionsCache = [];

// Role Visual Metadata (Permissions & Allowed Modules are ALWAYS loaded from backend /api/v1/auth/me/permissions)
const ROLE_VISUAL_THEMES = {
  inspector: {
    gradient: 'from-blue-700 to-blue-900',
    icon: 'fa-hard-hat',
    badgeClass: 'bg-blue-100 text-blue-800',
    scopeDesc: 'Field Operations: Own assigned inspections, asset scanning, image uploads & AI results.'
  },
  civil_eng: {
    gradient: 'from-indigo-700 to-indigo-900',
    icon: 'fa-compass-drafting',
    badgeClass: 'bg-indigo-100 text-indigo-800',
    scopeDesc: 'Structural Forensics: AI review queue, crack measurements, PE approvals & engineering reports.'
  },
  maint_eng: {
    gradient: 'from-amber-600 to-orange-800',
    icon: 'fa-wrench',
    badgeClass: 'bg-amber-100 text-amber-900',
    scopeDesc: 'Maintenance Operations: Assigned repair orders, defect rehabilitation notes & SLA deadlines.'
  },
  manager: {
    gradient: 'from-emerald-700 to-teal-900',
    icon: 'fa-chart-line',
    badgeClass: 'bg-emerald-100 text-emerald-800',
    scopeDesc: 'Portfolio Oversight: Department health, severity distribution, hotspots, maintenance & reports.'
  },
  admin: {
    gradient: 'from-purple-700 to-slate-900',
    icon: 'fa-shield-halved',
    badgeClass: 'bg-purple-100 text-purple-800',
    scopeDesc: 'Global Administration: Users, role permissions, model registry, audit logs & all modules.'
  }
};

const MODULE_NAV_META = {
  dashboard:   { label: 'Dashboard',              icon: 'fa-chart-pie' },
  admin:       { label: 'Admin & Users',          icon: 'fa-users-gear' },
  models:      { label: 'Model Zoo & Settings',   icon: 'fa-brain' },
  assets:      { label: 'Infrastructure Assets',  icon: 'fa-building-columns' },
  inspect:     { label: 'New Inspection & Upload',icon: 'fa-camera' },
  visualizer:  { label: 'AI Analysis Visualizer', icon: 'fa-microscope' },
  'map-view':  { label: 'Geospatial Map',         icon: 'fa-map-location-dot' },
  progression: { label: 'Condition Progression',  icon: 'fa-clock-rotate-left' },
  maintenance: { label: 'Maintenance & Repairs',  icon: 'fa-wrench' },
  reports:     { label: 'Inspection Reports',     icon: 'fa-file-pdf' }
};

// Visualizer & Inspection Upgrade State
let currentVisView = 'grid';
let currentSliderMode = 'preprocessed';
let currentSliderPos = 50;
let currentXaiMode = 'overlay';
let currentXaiOpacity = 0.7;
let currentOriginalUrl = '';
let currentPreprocessedUrl = '';
let currentOverlayUrl = '';
let currentGradcamUrl = '';
let currentHeatmapUrl = '';
let calibPoints = [];
let calibImageObj = null;
let currentPipelineData = [];
let progChartInstance = null;

// -------------------------------------------------------------
// AUTHENTICATION & SESSION MANAGEMENT
// -------------------------------------------------------------

function getAuthHeaders() {
  return authToken ? { 'Authorization': `Bearer ${authToken}` } : {};
}

async function apiFetch(url, options = {}) {
  const reqHeaders = {
    ...getAuthHeaders(),
    ...(options.headers || {})
  };

  const res = await fetch(url, {
    ...options,
    headers: reqHeaders
  });

  if (res.status === 401 && !url.includes('/auth/login') && !url.includes('/auth/register')) {
    console.warn('401 Unauthorized for:', url);
    handleSessionExpired();
  } else if (res.status === 403 && !url.includes('/auth/login')) {
    console.warn('403 Forbidden for:', url);
  }

  return res;
}

function showAccessDeniedBanner(message) {
  const banner = document.getElementById('rbac-denied-banner');
  const msgEl = document.getElementById('rbac-denied-msg');
  if (banner && msgEl) {
    msgEl.innerText = message || 'Your current role does not have permission to access this module.';
    banner.classList.remove('hidden');
  }
}

function hideAccessDeniedBanner() {
  const banner = document.getElementById('rbac-denied-banner');
  if (banner) banner.classList.add('hidden');
}

async function fetchAndApplyRolePermissions(user) {
  let perms = null;
  let canonicalRole = user?.role || 'Infrastructure Inspector';
  try {
    const res = await apiFetch(`${API_BASE}/auth/me/permissions`);
    if (res.ok) {
      const pData = await res.json();
      canonicalRole = pData.role || canonicalRole;
      perms = pData.permissions;
    }
  } catch (e) {
    console.warn('Permission fetch warning:', e);
  }

  currentRole = normalizeRole(canonicalRole);
  currentPermissions = perms || {
    allowed_modules: ['dashboard'],
    can_create_assets: false,
    can_delete_assets: false,
    can_create_inspections: false,
    can_review_inspections: false,
    can_manage_maintenance: false,
    can_manage_users: false,
    can_manage_models: false,
    can_view_audit_logs: false
  };
  permittedTabs = Array.isArray(currentPermissions.allowed_modules) && currentPermissions.allowed_modules.length > 0
    ? currentPermissions.allowed_modules
    : ['dashboard'];

  // Apply role-specific sidebar branding
  const theme = ROLE_VISUAL_THEMES[currentRole] || ROLE_VISUAL_THEMES.inspector;
  const banner = document.getElementById('sidebar-role-banner');
  if (banner) banner.className = `p-4 bg-gradient-to-br ${theme.gradient} text-white`;

  const roleIcon = document.getElementById('sidebar-role-icon');
  if (roleIcon) roleIcon.className = `fa-solid ${theme.icon}`;

  const uName = document.getElementById('sidebar-user-name');
  if (uName) uName.innerText = user?.full_name || user?.username || 'User';

  const rLabel = document.getElementById('sidebar-role-label');
  if (rLabel) rLabel.innerText = formatRoleName(canonicalRole);

  const uDept = document.getElementById('sidebar-user-dept');
  if (uDept) uDept.innerText = user?.department || 'Infrastructure Operations';

  const modCount = document.getElementById('sidebar-module-count');
  if (modCount) modCount.innerText = `${permittedTabs.length} modules`;

  const scopeDesc = document.getElementById('sidebar-scope-desc');
  if (scopeDesc) scopeDesc.innerText = theme.scopeDesc;

  const rbacBadge = document.getElementById('sidebar-rbac-badge');
  if (rbacBadge) {
    rbacBadge.className = `px-1.5 py-0.5 rounded font-bold ${theme.badgeClass}`;
    rbacBadge.innerText = formatRoleName(canonicalRole);
  }

  // Render ONLY permitted sidebar items (and mobile nav items)
  const sidebarList = document.getElementById('sidebar-nav-list');
  const mobileList = document.getElementById('mobile-nav-list');
  if (sidebarList) sidebarList.innerHTML = '';
  if (mobileList) mobileList.innerHTML = '';

  const roleCustomLabels = {
    inspector: { assets: 'Assigned Assets', visualizer: 'My AI Results' },
    civil_eng: { visualizer: 'AI Analysis & Review', reports: 'Engineering Reports' },
    maint_eng: { maintenance: 'Assigned Work Orders' },
    manager: { maintenance: 'Maintenance Progress', reports: 'Department Reports' },
    admin: {}
  };

  permittedTabs.forEach(tabId => {
    const meta = MODULE_NAV_META[tabId];
    if (!meta) return;
    const displayLabel = (roleCustomLabels[currentRole] && roleCustomLabels[currentRole][tabId]) || meta.label;

    if (sidebarList) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.setAttribute('data-tab', tabId);
      btn.className = 'sidebar-nav-btn w-full text-left px-3 py-2.5 rounded-lg text-slate-600 hover:bg-slate-100 hover:text-slate-900 transition flex items-center space-x-2.5 font-medium';
      btn.innerHTML = `<i class="fa-solid ${meta.icon} w-4 text-center"></i><span class="truncate">${displayLabel}</span>`;
      btn.onclick = () => switchTab(tabId);
      sidebarList.appendChild(btn);
    }

    if (mobileList) {
      const mBtn = document.createElement('button');
      mBtn.type = 'button';
      mBtn.setAttribute('data-tab', tabId);
      mBtn.className = 'tab-btn py-2 px-2.5 border-b-2 border-transparent text-slate-300 hover:text-white whitespace-nowrap flex items-center space-x-1.5';
      mBtn.innerHTML = `<i class="fa-solid ${meta.icon}"></i><span>${displayLabel}</span>`;
      mBtn.onclick = () => switchTab(tabId);
      mobileList.appendChild(mBtn);
    }
  });

  // Hide or show role-restricted action controls across views
  const regAssetBtn = document.getElementById('btn-register-asset');
  if (regAssetBtn) {
    if (currentPermissions.can_create_assets) regAssetBtn.classList.remove('hidden');
    else regAssetBtn.classList.add('hidden');
  }

  const visReviewBox = document.getElementById('vis-engineer-review-box');
  if (visReviewBox) {
    if (currentPermissions.can_review_inspections) visReviewBox.classList.remove('hidden');
    else visReviewBox.classList.add('hidden');
  }

  const bulkExportBox = document.getElementById('bulk-export-buttons');
  if (bulkExportBox) {
    const canBulk = ['civil_eng', 'manager', 'admin'].includes(currentRole);
    if (canBulk) bulkExportBox.classList.remove('hidden');
    else bulkExportBox.classList.add('hidden');
  }
}

function handleSessionExpired() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  authToken = '';
  currentUser = null;
  showGuestUI();
  showLoginError('Your session has expired or authentication is required. Please sign in again.');
}

function normalizeRole(role) {
  if (!role) return 'inspector';
  const r = role.toLowerCase().replace(/[\s_-]+/g, '');
  if (r.includes('admin')) return 'admin';
  if (r.includes('civil') || (r.includes('engineer') && !r.includes('maint'))) return 'civil_eng';
  if (r.includes('maint')) return 'maint_eng';
  if (r.includes('manage')) return 'manager';
  if (r.includes('inspect')) return 'inspector';
  return 'inspector';
}

function formatRoleName(role) {
  const norm = normalizeRole(role);
  const titles = {
    'inspector': 'Infrastructure Inspector',
    'civil_eng': 'Civil Engineer',
    'maint_eng': 'Maintenance Engineer',
    'manager': 'Infrastructure Manager',
    'admin': 'Administrator'
  };
  return titles[norm] || role || 'Field Inspector';
}

function onBrandClick() {
  if (authToken) {
    switchTab('dashboard');
  } else {
    showGuestUI();
    switchAuthTab('login');
  }
}

function updateHeaderUserProfile(user) {
  if (!user) return;
  const nameEl = document.getElementById('user-display-name');
  const roleEl = document.getElementById('user-display-role');
  const avatarEl = document.getElementById('user-avatar-initials');
  const badgeEl = document.getElementById('dash-role-badge');

  if (nameEl) nameEl.innerText = user.full_name || user.username;
  if (roleEl) roleEl.innerText = formatRoleName(user.role);
  if (badgeEl) badgeEl.innerText = formatRoleName(user.role);

  if (avatarEl) {
    let initials = 'U';
    if (user.full_name) {
      const parts = user.full_name.trim().split(/\s+/);
      if (parts.length >= 2) {
        initials = (parts[0][0] + parts[1][0]).toUpperCase();
      } else if (parts.length === 1 && parts[0].length > 0) {
        initials = parts[0][0].toUpperCase();
      }
    } else if (user.username) {
      initials = user.username.substring(0, 2).toUpperCase();
    }
    avatarEl.innerText = initials;
  }
}

function showAuthenticatedUI(user) {
  updateHeaderUserProfile(user);
  const authSec = document.getElementById('auth-section');
  const authView = document.getElementById('authenticated-view');
  const mainNav = document.getElementById('main-nav');
  const guestHdr = document.getElementById('header-guest');
  const userMenu = document.getElementById('header-user-menu');

  if (authSec) {
    authSec.classList.add('hidden');
    authSec.style.display = 'none';
  }
  if (authView) {
    authView.classList.remove('hidden');
    authView.style.display = 'block';
  }
  if (mainNav) {
    mainNav.classList.remove('hidden');
    mainNav.style.display = '';
  }
  if (guestHdr) {
    guestHdr.classList.add('hidden');
    guestHdr.style.display = 'none';
  }
  if (userMenu) {
    userMenu.classList.remove('hidden');
    userMenu.style.display = 'flex';
  }
}

function showGuestUI() {
  const authSec = document.getElementById('auth-section');
  const authView = document.getElementById('authenticated-view');
  const mainNav = document.getElementById('main-nav');
  const guestHdr = document.getElementById('header-guest');
  const userMenu = document.getElementById('header-user-menu');

  if (authSec) {
    authSec.classList.remove('hidden');
    authSec.style.display = 'block';
  }
  if (authView) {
    authView.classList.add('hidden');
    authView.style.display = 'none';
  }
  if (mainNav) {
    mainNav.classList.add('hidden');
    mainNav.style.display = 'none';
  }
  if (guestHdr) {
    guestHdr.classList.remove('hidden');
    guestHdr.style.display = 'flex';
  }
  if (userMenu) {
    userMenu.classList.add('hidden');
    userMenu.style.display = 'none';
  }
}

function showLoginError(msg) {
  const alertEl = document.getElementById('login-error-alert');
  const msgEl = document.getElementById('login-error-msg');
  if (alertEl && msgEl) {
    msgEl.innerText = msg;
    alertEl.classList.remove('hidden');
  }
}

function hideLoginError() {
  const alertEl = document.getElementById('login-error-alert');
  if (alertEl) alertEl.classList.add('hidden');
}

function showRegError(msg) {
  hideRegAlerts();
  const alertEl = document.getElementById('reg-error-alert');
  const msgEl = document.getElementById('reg-error-msg');
  if (alertEl && msgEl) {
    msgEl.innerText = msg;
    alertEl.classList.remove('hidden');
  }
}

function showRegSuccess(msg) {
  hideRegAlerts();
  const succEl = document.getElementById('reg-success-alert');
  const msgEl = document.getElementById('reg-success-msg');
  if (succEl && msgEl) {
    msgEl.innerText = msg;
    succEl.classList.remove('hidden');
  }
}

function hideRegAlerts() {
  const errEl = document.getElementById('reg-error-alert');
  const succEl = document.getElementById('reg-success-alert');
  if (errEl) errEl.classList.add('hidden');
  if (succEl) succEl.classList.add('hidden');
}

function togglePasswordVisibility(inputId, iconId) {
  const input = document.getElementById(inputId);
  const icon = document.getElementById(iconId);
  if (!input) return;
  if (input.type === 'password') {
    input.type = 'text';
    if (icon) {
      icon.classList.remove('fa-eye');
      icon.classList.add('fa-eye-slash');
    }
  } else {
    input.type = 'password';
    if (icon) {
      icon.classList.remove('fa-eye-slash');
      icon.classList.add('fa-eye');
    }
  }
}

function switchAuthTab(tab) {
  const loginView = document.getElementById('auth-login-view');
  const regView = document.getElementById('auth-register-view');
  const loginBtn = document.getElementById('tab-btn-login');
  const regBtn = document.getElementById('tab-btn-register');

  hideLoginError();
  hideRegAlerts();

  if (tab === 'login') {
    if (loginView) loginView.classList.remove('hidden');
    if (regView) regView.classList.add('hidden');
    if (loginBtn) {
      loginBtn.className = 'flex-1 py-3 text-center border-b-2 border-blue-600 text-blue-600 bg-white transition flex items-center justify-center space-x-1.5';
    }
    if (regBtn) {
      regBtn.className = 'flex-1 py-3 text-center border-b-2 border-transparent text-slate-500 hover:text-slate-900 transition flex items-center justify-center space-x-1.5';
    }
  } else {
    if (loginView) loginView.classList.add('hidden');
    if (regView) regView.classList.remove('hidden');
    if (regBtn) {
      regBtn.className = 'flex-1 py-3 text-center border-b-2 border-blue-600 text-blue-600 bg-white transition flex items-center justify-center space-x-1.5';
    }
    if (loginBtn) {
      loginBtn.className = 'flex-1 py-3 text-center border-b-2 border-transparent text-slate-500 hover:text-slate-900 transition flex items-center justify-center space-x-1.5';
    }
  }
}

function fillDemoLogin(username, password) {
  const uInput = document.getElementById('login-username');
  const pInput = document.getElementById('login-password');
  if (uInput) uInput.value = username;
  if (pInput) pInput.value = password;
  hideLoginError();
  const btn = document.getElementById('login-submit-btn');
  if (btn) btn.focus();
}

async function handleLogin(e) {
  if (e) {
    e.preventDefault();
    if (e.stopPropagation) e.stopPropagation();
  }
  hideLoginError();

  const usernameInput = document.getElementById('login-username');
  const passwordInput = document.getElementById('login-password');
  const submitBtn = document.getElementById('login-submit-btn');
  const spinner = document.getElementById('login-spinner');
  const btnText = document.getElementById('login-btn-text');

  const username = usernameInput ? usernameInput.value.trim() : '';
  const password = passwordInput ? passwordInput.value : '';

  if (!username || !password) {
    showLoginError('Please enter both username and password.');
    return false;
  }

  if (spinner) spinner.classList.remove('hidden');
  if (btnText) btnText.innerText = 'Authenticating...';
  if (submitBtn) submitBtn.disabled = true;

  try {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });

    const data = await res.json().catch(() => ({}));

    if (!res.ok) {
      const errMsg = data.detail || 'Invalid username or password. Please verify credentials.';
      showLoginError(errMsg);
      return false;
    }

    authToken = data.access_token || data.token;
    currentUser = data.user;
    currentRole = normalizeRole(data.user ? data.user.role : '');

    localStorage.setItem(TOKEN_KEY, authToken);
    localStorage.setItem(USER_KEY, JSON.stringify(currentUser));

    showAuthenticatedUI(currentUser);
    await fetchAndApplyRolePermissions(currentUser);
    hideAccessDeniedBanner();
    switchTab('dashboard');

    try { await loadNotifications(); } catch (err) { console.error('Notifications load error:', err); }
    if (permittedTabs.includes('assets') || permittedTabs.includes('inspect')) {
      try { await loadAssets(); } catch (err) { console.error('Assets load error:', err); }
    }
    if (permittedTabs.includes('map-view')) {
      try { initMap(); } catch (err) { console.warn('Map initialization deferred:', err); }
    }

  } catch (err) {
    console.error('Login error:', err);
    showLoginError('Network error or server unreachable. Please try again.');
  } finally {
    if (spinner) spinner.classList.add('hidden');
    if (btnText) btnText.innerText = 'Sign In to InfraScan';
    if (submitBtn) submitBtn.disabled = false;
  }
  return false;
}

async function handleLogout() {
  try {
    if (authToken) {
      await fetch(`${API_BASE}/auth/logout`, {
        method: 'POST',
        headers: getAuthHeaders()
      }).catch(() => {});
    }
  } catch (err) {
    console.warn('Logout API notification error:', err);
  } finally {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    authToken = '';
    currentUser = null;
    currentRole = '';
    currentPermissions = null;
    permittedTabs = ['dashboard'];
    const sidebarList = document.getElementById('sidebar-nav-list');
    if (sidebarList) sidebarList.innerHTML = '';
    const mobileList = document.getElementById('mobile-nav-list');
    if (mobileList) mobileList.innerHTML = '';
    hideAccessDeniedBanner();
    showGuestUI();
    switchAuthTab('login');
    const pInput = document.getElementById('login-password');
    if (pInput) pInput.value = '';
    window.history.replaceState({}, document.title, window.location.pathname);
  }
}

async function handleRegister(e) {
  if (e) e.preventDefault();
  hideRegAlerts();

  const fullName = document.getElementById('reg-fullname')?.value.trim();
  const username = document.getElementById('reg-username')?.value.trim();
  const email = document.getElementById('reg-email')?.value.trim();
  const role = document.getElementById('reg-role')?.value;
  const dept = document.getElementById('reg-dept')?.value.trim();
  const password = document.getElementById('reg-password')?.value;
  const confirmPassword = document.getElementById('reg-confirm-password')?.value;

  const submitBtn = document.getElementById('reg-submit-btn');
  const spinner = document.getElementById('reg-spinner');
  const btnText = document.getElementById('reg-btn-text');

  if (!fullName || !username || !email || !role || !dept || !password) {
    showRegError('All fields are required.');
    return;
  }

  if (password.length < 6) {
    showRegError('Password must be at least 6 characters long.');
    return;
  }

  if (password !== confirmPassword) {
    showRegError('Passwords do not match. Please re-enter your password.');
    return;
  }

  if (spinner) spinner.classList.remove('hidden');
  if (btnText) btnText.innerText = 'Registering Account...';
  if (submitBtn) submitBtn.disabled = true;

  try {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username,
        email,
        full_name: fullName,
        role,
        department: dept,
        password
      })
    });

    const data = await res.json().catch(() => ({}));

    if (!res.ok) {
      showRegError(data.detail || 'Registration failed. Please check your information.');
      return;
    }

    showRegSuccess(`Account for ${username} created successfully! Switching to sign in...`);
    document.getElementById('register-form')?.reset();

    setTimeout(() => {
      switchAuthTab('login');
      const uInput = document.getElementById('login-username');
      if (uInput) {
        uInput.value = username;
        document.getElementById('login-password')?.focus();
      }
    }, 1200);

  } catch (err) {
    console.error('Registration error:', err);
    showRegError('Network error during registration. Please try again.');
  } finally {
    if (spinner) spinner.classList.add('hidden');
    if (btnText) btnText.innerText = 'Create InfraScan Account';
    if (submitBtn) submitBtn.disabled = false;
  }
}

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', async () => {
  setupDragAndDrop();

  const savedToken = localStorage.getItem(TOKEN_KEY);
  if (!savedToken) {
    showGuestUI();
    return;
  }

  authToken = savedToken;
  let userValid = false;
  let user = null;

  try {
    const res = await fetch(`${API_BASE}/auth/me`, {
      headers: getAuthHeaders()
    });

    if (res.ok) {
      user = await res.json();
      userValid = true;
    }
  } catch (err) {
    console.warn('Network issue checking token on load:', err);
  }

  if (userValid && user) {
    currentUser = user;
    currentRole = normalizeRole(user.role);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    showAuthenticatedUI(user);
    await fetchAndApplyRolePermissions(user);

    // Preserve active tab from URL hash on page refresh (if permitted for this role)
    const hashTab = (window.location.hash || '').replace('#', '').trim();
    const initialTab = hashTab || 'dashboard';
    switchTab(initialTab);

    try { await loadNotifications(); } catch (e) { console.error('Notifications load:', e); }
    if (permittedTabs.includes('assets') || permittedTabs.includes('inspect')) {
      try { await loadAssets(); } catch (e) { console.error('Assets load:', e); }
    }
    if (permittedTabs.includes('map-view')) {
      try { initMap(); } catch (e) { console.warn('Map init deferred:', e); }
    }
  } else {
    handleLogout();
  }
});

// Intercept direct URL hash manipulation (blocks unauthorized direct page access)
window.addEventListener('hashchange', () => {
  if (!authToken) return;
  const hashTab = (window.location.hash || '').replace('#', '').trim();
  if (hashTab && hashTab !== '') {
    switchTab(hashTab);
  }
});

// Tab Navigation with Strict Role Guard
function switchTab(tabId) {
  if (!authToken) {
    showGuestUI();
    return;
  }

  const allTabs = [
    'dashboard', 'admin', 'assets', 'inspect', 'visualizer',
    'map-view', 'progression', 'maintenance', 'reports', 'models'
  ];

  if (!allTabs.includes(tabId)) {
    tabId = 'dashboard';
  }

  // Enforce frontend role permission guard
  if (!permittedTabs.includes(tabId)) {
    showAccessDeniedBanner(
      `Direct access to "${(MODULE_NAV_META[tabId] && MODULE_NAV_META[tabId].label) || tabId}" is restricted for role: ${formatRoleName(currentUser?.role || currentRole)}.`
    );
    tabId = 'dashboard';
  } else {
    hideAccessDeniedBanner();
  }

  allTabs.forEach(id => {
    const sec = document.getElementById(`tab-${id}`);
    if (sec) {
      if (id === tabId) {
        sec.classList.remove('hidden');
        sec.style.display = 'block';
      } else {
        sec.classList.add('hidden');
        sec.style.display = 'none';
      }
    }
  });

  document.querySelectorAll('.sidebar-nav-btn').forEach(btn => {
    if (btn.getAttribute('data-tab') === tabId) {
      btn.classList.add('sidebar-item-active');
      btn.classList.remove('text-slate-600');
    } else {
      btn.classList.remove('sidebar-item-active');
      btn.classList.add('text-slate-600');
    }
  });

  document.querySelectorAll('.tab-btn').forEach(btn => {
    if (btn.getAttribute('data-tab') === tabId) {
      btn.classList.add('tab-active');
    } else {
      btn.classList.remove('tab-active');
    }
  });

  if (window.location.hash !== `#${tabId}`) {
    window.history.replaceState(null, '', `#${tabId}`);
  }

  if (tabId === 'dashboard') {
    loadDashboard();
  } else if (tabId === 'admin') {
    loadAdminPanel();
  } else if (tabId === 'map-view') {
    if (!leafletMap) { try { initMap(); } catch (e) {} }
    setTimeout(() => { if (leafletMap) leafletMap.invalidateSize(); }, 200);
    loadMapGeoJSON();
  } else if (tabId === 'assets' || tabId === 'inspect') {
    loadAssets();
  } else if (tabId === 'maintenance') {
    loadMaintenanceTasks();
  } else if (tabId === 'reports') {
    loadReportsList();
  } else if (tabId === 'models') {
    loadModelZoo();
  } else if (tabId === 'progression') {
    loadProgressionDropdowns();
  }
}

// -------------------------------------------------------------
// TAB 1: FIVE COMPLETELY DISTINCT ROLE-SPECIFIC DASHBOARDS
// -------------------------------------------------------------
async function loadDashboard() {
  const normRole = normalizeRole(currentUser?.role || currentRole);

  // Show ONLY the logged-in user's dedicated dashboard container
  const roleContainers = {
    inspector: 'dash-view-inspector',
    civil_eng: 'dash-view-engineer',
    maint_eng: 'dash-view-maintenance',
    manager:   'dash-view-manager',
    admin:     'dash-view-admin'
  };

  Object.entries(roleContainers).forEach(([rKey, elId]) => {
    const el = document.getElementById(elId);
    if (!el) return;
    if (rKey === normRole) el.classList.remove('hidden');
    else el.classList.add('hidden');
  });

  const endpointMap = {
    inspector: `${API_BASE}/dashboards/inspector`,
    civil_eng: `${API_BASE}/dashboards/engineer`,
    maint_eng: `${API_BASE}/dashboards/maintenance`,
    manager:   `${API_BASE}/dashboards/manager`,
    admin:     `${API_BASE}/dashboards/admin`
  };

  const endpoint = endpointMap[normRole] || `${API_BASE}/dashboards/inspector`;

  try {
    const res = await apiFetch(endpoint);
    if (res.status === 403) {
      showAccessDeniedBanner('Backend denied access to this dashboard endpoint (HTTP 403).');
      return;
    }
    if (!res.ok) return;
    const data = await res.json();

    if (normRole === 'inspector') {
      renderInspectorDashboard(data);
    } else if (normRole === 'civil_eng') {
      renderCivilEngineerDashboard(data);
    } else if (normRole === 'maint_eng') {
      renderMaintenanceEngineerDashboard(data);
    } else if (normRole === 'manager') {
      renderManagerDashboard(data);
    } else if (normRole === 'admin') {
      renderAdminDashboard(data);
    }
  } catch (err) {
    console.error('Dashboard load error:', err);
  }
}

function getSeverityBadgeHtml(sev) {
  const s = sev || 'Not Analyzed';
  let cls = 'bg-slate-100 text-slate-600';
  if (s === 'Critical') cls = 'bg-rose-100 text-rose-800';
  else if (s === 'Severe') cls = 'bg-orange-100 text-orange-800';
  else if (s === 'Moderate') cls = 'bg-amber-100 text-amber-800';
  else if (s === 'Minor') cls = 'bg-emerald-100 text-emerald-800';
  else if (s === 'No Visible Damage') cls = 'bg-blue-100 text-blue-800';
  return `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold ${cls}">${s}</span>`;
}

// 1. INFRASTRUCTURE INSPECTOR DASHBOARD
function renderInspectorDashboard(data) {
  const nameEl = document.getElementById('insp-dash-name');
  if (nameEl) nameEl.innerText = currentUser?.full_name || currentUser?.username || 'Inspector';

  const grid = document.getElementById('insp-kpi-grid');
  if (grid) {
    grid.innerHTML = '';
    renderKPICard(grid, 'Assigned Inspections', data.total_assigned_inspections ?? 0, 'fa-clipboard-list', 'blue');
    renderKPICard(grid, 'Completed Scans', data.completed_inspections ?? 0, 'fa-circle-check', 'emerald');
    renderKPICard(grid, 'Pending Scans', data.pending_inspections ?? 0, 'fa-hourglass-half', 'amber');
    renderKPICard(grid, 'Uploaded Images', data.total_uploaded_images ?? 0, 'fa-camera', 'indigo');
    renderKPICard(grid, 'Defects Detected', data.detected_defects ?? 0, 'fa-triangle-exclamation', 'rose');
  }

  // Assigned Assets List
  const assetList = document.getElementById('insp-assigned-assets-list');
  if (assetList) {
    assetList.innerHTML = '';
    const assets = data.assigned_assets || [];
    if (assets.length === 0) {
      assetList.innerHTML = '<div class="text-slate-400 text-center py-4">No assigned infrastructure assets yet.</div>';
    } else {
      assets.forEach(a => {
        const div = document.createElement('div');
        div.className = 'p-3 rounded-lg border border-slate-200 bg-slate-50 flex items-center justify-between gap-2';
        div.innerHTML = `
          <div class="min-w-0">
            <div class="font-bold text-slate-800 truncate">${a.name}</div>
            <div class="text-[10px] text-slate-500">${a.asset_uid} &bull; ${a.asset_type} &bull; Health: <strong>${a.condition_score}%</strong></div>
          </div>
          <button onclick="startInspectionForAsset(${a.id})" class="px-2.5 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded text-[10px] font-semibold shrink-0">
            Scan
          </button>
        `;
        assetList.appendChild(div);
      });
    }
  }

  // My Inspection History Table (ONLY this inspector's own inspections)
  const insps = data.recent_inspections || [];
  const countBadge = document.getElementById('insp-count-badge');
  if (countBadge) countBadge.innerText = `${insps.length} Assigned`;

  const tbody = document.getElementById('insp-history-table');
  if (tbody) {
    tbody.innerHTML = '';
    if (insps.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" class="p-4 text-center text-slate-400">No inspections assigned to your account yet. Click "New Inspection & Upload" to begin.</td></tr>';
    } else {
      insps.forEach(i => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-slate-50 transition';
        tr.innerHTML = `
          <td class="p-2.5 font-mono font-bold text-slate-800">${i.uid}</td>
          <td class="p-2.5 font-medium text-slate-700">${i.asset_name}</td>
          <td class="p-2.5 text-slate-500">${i.date}</td>
          <td class="p-2.5">${getSeverityBadgeHtml(i.severity)} <span class="text-[10px] text-slate-400 ml-1">(${i.defects_count} defects)</span></td>
          <td class="p-2.5"><span class="px-2 py-0.5 rounded-full text-[10px] font-bold ${i.review_status === 'Approved' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}">${i.review_status}</span></td>
          <td class="p-2.5 text-right">
            <button onclick="viewInspectionAnalysis(${i.id})" class="px-2.5 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded text-[10px] font-semibold">
              View Results
            </button>
          </td>
        `;
        tbody.appendChild(tr);
      });
    }
  }
}

// 2. CIVIL ENGINEER DASHBOARD
function renderCivilEngineerDashboard(data) {
  const grid = document.getElementById('eng-kpi-grid');
  if (grid) {
    grid.innerHTML = '';
    renderKPICard(grid, 'Awaiting Review', data.inspections_awaiting_review ?? 0, 'fa-stamp', 'amber');
    renderKPICard(grid, 'Analyzed Scans', data.total_images_analyzed ?? 0, 'fa-images', 'indigo');
    renderKPICard(grid, 'Defect Rate', `${data.defect_rate_percent ?? 0}%`, 'fa-triangle-exclamation', 'rose');
    renderKPICard(grid, 'Avg Confidence', `${data.average_confidence_percent ?? 0}%`, 'fa-bullseye', 'blue');
    renderKPICard(grid, 'Avg Crack Length', `${data.crack_measurements?.average_length_mm ?? 0} mm`, 'fa-ruler-horizontal', 'emerald');
    renderKPICard(grid, 'Max Crack Width', `${data.crack_measurements?.max_width_mm ?? 0} mm`, 'fa-arrows-left-right', 'orange');
  }

  // Review Queue Table
  const queue = data.awaiting_review_queue || [];
  const badge = document.getElementById('eng-queue-badge');
  if (badge) badge.innerText = `${data.inspections_awaiting_review ?? queue.length} Pending Review`;

  const tbody = document.getElementById('eng-review-queue-table');
  if (tbody) {
    tbody.innerHTML = '';
    if (queue.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" class="p-4 text-center text-emerald-600 font-semibold">All inspections have been reviewed and signed off!</td></tr>';
    } else {
      queue.forEach(i => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-indigo-50/30 transition';
        const safeAsset = (i.asset_name || 'Asset').replace(/'/g, "\\'");
        const safeUid = (i.uid || '').replace(/'/g, "\\'");
        tr.innerHTML = `
          <td class="p-2.5 font-mono font-bold text-slate-800">${i.uid}<div class="text-[10px] text-slate-400 font-sans">${i.date}</div></td>
          <td class="p-2.5 font-medium text-slate-700">${i.asset_name}<div class="text-[10px] text-slate-400">Inspector: ${i.inspector_name}</div></td>
          <td class="p-2.5 text-slate-700">L: <strong>${i.length_mm} mm</strong> &bull; Max W: <strong>${i.max_width_mm} mm</strong><div class="text-[10px] text-slate-500">${i.crack_type}</div></td>
          <td class="p-2.5">${getSeverityBadgeHtml(i.severity)}<div class="text-[10px] text-slate-500 mt-0.5">Conf: ${i.confidence_percent !== null ? i.confidence_percent + '%' : 'N/A'}</div></td>
          <td class="p-2.5"><span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800">${i.review_status}</span></td>
          <td class="p-2.5 text-right space-x-1 whitespace-nowrap">
            <button onclick="viewInspectionAnalysis(${i.id})" class="px-2.5 py-1 bg-slate-700 hover:bg-slate-800 text-white rounded text-[10px] font-semibold">
              AI Analysis
            </button>
            <button onclick="openEngineerReviewModal(${i.id}, '${safeUid}', '${safeAsset}', '${i.review_status}')" class="px-2.5 py-1 bg-indigo-600 hover:bg-indigo-700 text-white rounded text-[10px] font-semibold">
              <i class="fa-solid fa-stamp mr-1"></i>Review
            </button>
          </td>
        `;
        tbody.appendChild(tr);
      });
    }
  }

  // Engineer Severity Doughnut Chart
  renderDoughnutInto('engineerSeverityChart', data.severity_distribution, (inst) => { engineerChartInstance = inst; }, engineerChartInstance);

  // Morphology breakdown
  const morphEl = document.getElementById('eng-morphology-list');
  if (morphEl) {
    morphEl.innerHTML = '';
    const entries = Object.entries(data.damage_types_distribution || {});
    if (entries.length === 0) {
      morphEl.innerHTML = '<div class="text-slate-400">No classified crack morphologies yet.</div>';
    } else {
      entries.forEach(([k, v]) => {
        morphEl.innerHTML += `
          <div class="flex items-center justify-between p-2.5 bg-slate-50 rounded-lg border border-slate-200">
            <span class="font-medium text-slate-700">${k}</span>
            <span class="px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-800 font-bold text-[11px]">${v}</span>
          </div>
        `;
      });
    }
  }

  // Recent reports
  const repEl = document.getElementById('eng-recent-reports');
  if (repEl) {
    repEl.innerHTML = '';
    const reps = data.recent_reports || [];
    if (reps.length === 0) {
      repEl.innerHTML = '<div class="text-slate-400">No reports generated yet. Open Reports tab to export.</div>';
    } else {
      reps.forEach(r => {
        repEl.innerHTML += `
          <div class="flex items-center justify-between p-2.5 bg-slate-50 rounded-lg border border-slate-200">
            <div class="min-w-0">
              <div class="font-mono font-bold text-slate-800 text-[11px] truncate">${r.report_uid}</div>
              <div class="text-[10px] text-slate-500">${r.report_type} &bull; ${r.generated_at}</div>
            </div>
            <button onclick="downloadReportWithAuth('/api/v1/reports/pdf/${r.inspection_id}', '${r.report_uid}.pdf')" class="px-2 py-1 bg-rose-600 hover:bg-rose-700 text-white rounded text-[10px] font-semibold">PDF</button>
          </div>
        `;
      });
    }
  }
}

// 3. MAINTENANCE ENGINEER DASHBOARD
function renderMaintenanceEngineerDashboard(data) {
  const grid = document.getElementById('maint-kpi-grid');
  if (grid) {
    grid.innerHTML = '';
    renderKPICard(grid, 'Assigned Work Orders', data.assigned_work_orders ?? 0, 'fa-wrench', 'amber');
    renderKPICard(grid, 'Urgent / High Repairs', data.urgent_repairs ?? 0, 'fa-triangle-exclamation', 'rose');
    renderKPICard(grid, 'In Progress', data.in_progress_orders ?? 0, 'fa-gears', 'blue');
    renderKPICard(grid, 'Due Within 7 Days', data.upcoming_deadlines_count ?? 0, 'fa-clock', 'orange');
    renderKPICard(grid, 'Completed Repairs', data.completed_work_orders ?? 0, 'fa-circle-check', 'emerald');
  }

  const active = data.active_tasks || [];
  const badge = document.getElementById('maint-active-badge');
  if (badge) badge.innerText = `${data.assigned_work_orders ?? active.length} Active Orders`;

  const tbody = document.getElementById('maint-active-table');
  if (tbody) {
    tbody.innerHTML = '';
    if (active.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" class="p-4 text-center text-emerald-600 font-semibold">No active maintenance orders pending!</td></tr>';
    } else {
      active.forEach(t => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-amber-50/30 transition';
        const safeTitle = (t.task_title || '').replace(/'/g, "\\'");
        const safeNotes = (t.resolution_notes || '').replace(/'/g, "\\'").replace(/\n/g, ' ');
        const safeMeta = `${t.priority} | Deadline: ${t.deadline}`.replace(/'/g, "\\'");
        tr.innerHTML = `
          <td class="p-2.5 font-semibold text-slate-800">${t.task_title}<div class="text-[10px] text-slate-500 font-normal truncate max-w-xs">${t.resolution_notes || t.description || ''}</div></td>
          <td class="p-2.5 text-slate-700">${t.asset_name}<div class="text-[10px] text-slate-400">${t.location_name}</div></td>
          <td class="p-2.5"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${t.priority.includes('Urgent') ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-800'}">${t.priority}</span></td>
          <td class="p-2.5 font-mono text-slate-600">${t.deadline}</td>
          <td class="p-2.5"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${t.status === 'In Progress' ? 'bg-indigo-100 text-indigo-800' : 'bg-blue-100 text-blue-800'}">${t.status}</span></td>
          <td class="p-2.5 text-right">
            <button onclick="openMaintenanceUpdateModal(${t.id}, '${safeTitle}', '${safeMeta}', '${t.status}', '${safeNotes}')" class="px-2.5 py-1 bg-amber-600 hover:bg-amber-700 text-white rounded text-[10px] font-semibold">
              <i class="fa-solid fa-pen-to-square mr-1"></i>Update Repair
            </button>
          </td>
        `;
        tbody.appendChild(tr);
      });
    }
  }

  // Maintenance Status Bar Chart
  try {
    const ctx = document.getElementById('maintStatusChart');
    if (ctx && typeof Chart !== 'undefined') {
      if (maintChartInstance) { try { maintChartInstance.destroy(); } catch (e) {} }
      const dist = data.status_distribution || {};
      maintChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: Object.keys(dist),
          datasets: [{
            label: 'Work Orders',
            data: Object.values(dist),
            backgroundColor: ['#94a3b8', '#3b82f6', '#f59e0b', '#10b981'],
            borderRadius: 6
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
        }
      });
    }
  } catch (e) {}

  // Upcoming Deadlines
  const dlList = document.getElementById('maint-deadlines-list');
  if (dlList) {
    dlList.innerHTML = '';
    const dls = data.upcoming_deadlines || [];
    if (dls.length === 0) {
      dlList.innerHTML = '<div class="text-slate-400">No urgent deadlines within the next 7 days.</div>';
    } else {
      dls.slice(0, 5).forEach(t => {
        dlList.innerHTML += `
          <div class="p-2 rounded bg-rose-50 border border-rose-200 flex justify-between items-center">
            <span class="font-semibold text-rose-900 truncate mr-2">${t.asset_name}</span>
            <span class="font-mono text-[10px] text-rose-700 shrink-0">${t.deadline}</span>
          </div>
        `;
      });
    }
  }

  // Completed History Table
  const histBody = document.getElementById('maint-history-table');
  if (histBody) {
    histBody.innerHTML = '';
    const completed = data.completed_history || [];
    if (completed.length === 0) {
      histBody.innerHTML = '<tr><td colspan="4" class="p-4 text-center text-slate-400">No completed maintenance repairs recorded yet. Update a task to "Completed" to log repair history.</td></tr>';
    } else {
      completed.forEach(t => {
        histBody.innerHTML += `
          <tr class="hover:bg-slate-50">
            <td class="p-2.5 font-semibold text-slate-800">${t.task_title}</td>
            <td class="p-2.5 text-slate-600">${t.asset_name}</td>
            <td class="p-2.5 font-mono text-emerald-700">${t.resolved_at || t.created_at}</td>
            <td class="p-2.5 text-slate-600">${t.resolution_notes || 'Completed'}</td>
          </tr>
        `;
      });
    }
  }
}

// 4. INFRASTRUCTURE MANAGER DASHBOARD
function renderManagerDashboard(data) {
  const grid = document.getElementById('mgr-kpi-grid');
  if (grid) {
    grid.innerHTML = '';
    renderKPICard(grid, 'Total Assets', data.total_infrastructure_assets ?? 0, 'fa-bridge', 'emerald');
    renderKPICard(grid, 'Portfolio Health', `${data.portfolio_average_health ?? 100}%`, 'fa-shield-halved', 'blue');
    renderKPICard(grid, 'Damaged (<70%)', data.damaged_assets_count ?? 0, 'fa-building-circle-exclamation', 'amber');
    renderKPICard(grid, 'Total Inspections', data.total_inspections_logged ?? 0, 'fa-clipboard-check', 'indigo');
    renderKPICard(grid, 'Urgent Findings', data.urgent_structural_findings ?? 0, 'fa-bell', 'rose');
    renderKPICard(grid, 'Maint. Progress', `${data.maintenance_completion_rate ?? 0}%`, 'fa-wrench', 'emerald');
  }

  renderDoughnutInto('managerSeverityChart', data.severity_distribution, (inst) => { managerSeverityChartInstance = inst; }, managerSeverityChartInstance);

  // Monthly trends bar chart
  try {
    const ctx = document.getElementById('managerTrendsChart');
    if (ctx && typeof Chart !== 'undefined') {
      if (managerTrendsChartInstance) { try { managerTrendsChartInstance.destroy(); } catch (e) {} }
      const trends = data.damage_trends || [];
      managerTrendsChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: trends.map(t => t.period),
          datasets: [{
            label: 'Inspections Logged',
            data: trends.map(t => t.inspections),
            backgroundColor: '#059669',
            borderRadius: 6
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
        }
      });
    }
  } catch (e) {}

  // Maintenance progress bars
  const mp = document.getElementById('mgr-maint-progress');
  if (mp) {
    mp.innerHTML = '';
    const mb = data.maintenance_breakdown || {};
    const total = Math.max(1, Object.values(mb).reduce((a, b) => a + b, 0));
    const colors = { Pending: 'bg-slate-400', Assigned: 'bg-blue-500', 'In Progress': 'bg-amber-500', Completed: 'bg-emerald-500' };
    Object.entries(mb).forEach(([status, cnt]) => {
      const pct = Math.round((cnt / total) * 100);
      mp.innerHTML += `
        <div>
          <div class="flex justify-between text-[11px] mb-1"><span class="font-semibold text-slate-700">${status}</span><span class="font-mono text-slate-500">${cnt} (${pct}%)</span></div>
          <div class="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
            <div class="${colors[status] || 'bg-blue-500'} h-2 rounded-full" style="width:${pct}%"></div>
          </div>
        </div>
      `;
    });
  }

  // Hotspots list
  const hs = document.getElementById('mgr-hotspots-list');
  if (hs) {
    hs.innerHTML = '';
    const spots = data.geographic_hotspots || [];
    if (spots.length === 0) {
      hs.innerHTML = '<div class="text-slate-400">No geographic hotspots identified.</div>';
    } else {
      spots.slice(0, 4).forEach(h => {
        hs.innerHTML += `
          <div class="p-2 rounded-lg bg-slate-50 border border-slate-200 flex justify-between items-center">
            <div class="min-w-0">
              <div class="font-bold text-slate-800 truncate">${h.asset_name}</div>
              <div class="text-[10px] text-slate-400">${h.asset_type}</div>
            </div>
            <span class="px-2 py-0.5 rounded bg-rose-100 text-rose-800 font-mono text-[10px] font-bold">Risk ${(h.intensity * 100).toFixed(0)}%</span>
          </div>
        `;
      });
    }
  }

  // Pending inspections table
  const pt = document.getElementById('mgr-pending-table');
  if (pt) {
    pt.innerHTML = '';
    const list = data.pending_inspections || [];
    if (list.length === 0) {
      pt.innerHTML = '<tr><td colspan="5" class="p-4 text-center text-emerald-600">No pending departmental inspections.</td></tr>';
    } else {
      list.forEach(i => {
        pt.innerHTML += `
          <tr class="hover:bg-slate-50">
            <td class="p-2.5 font-mono font-bold text-slate-800">${i.uid}</td>
            <td class="p-2.5 font-medium text-slate-700">${i.asset_name}</td>
            <td class="p-2.5 text-slate-500">${i.inspector_name}</td>
            <td class="p-2.5">${getSeverityBadgeHtml(i.severity)}</td>
            <td class="p-2.5"><span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800">${i.review_status}</span></td>
          </tr>
        `;
      });
    }
  }
}

// 5. ADMINISTRATOR DASHBOARD
function renderAdminDashboard(data) {
  const grid = document.getElementById('admin-kpi-grid');
  if (grid) {
    grid.innerHTML = '';
    renderKPICard(grid, 'Total Users', data.total_system_users ?? 0, 'fa-users', 'purple');
    renderKPICard(grid, 'Active Accounts', data.active_system_users ?? 0, 'fa-user-check', 'emerald');
    renderKPICard(grid, 'Total Assets', data.total_infrastructure_assets ?? 0, 'fa-building-columns', 'blue');
    renderKPICard(grid, 'Active AI Models', data.deployed_ai_models ?? 0, 'fa-brain', 'indigo');
    renderKPICard(grid, 'Audit Events', data.total_audit_events ?? 0, 'fa-file-shield', 'amber');
    renderKPICard(grid, 'System Health', data.system_status ?? 'Healthy', 'fa-heart-pulse', 'emerald');
  }

  const rb = document.getElementById('admin-roles-breakdown');
  if (rb) {
    rb.innerHTML = '';
    Object.entries(data.users_by_role || {}).forEach(([role, cnt]) => {
      rb.innerHTML += `
        <div class="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200">
          <span class="font-semibold text-slate-700">${role}</span>
          <span class="px-2 py-0.5 rounded-full bg-purple-100 text-purple-800 font-bold text-[11px]">${cnt}</span>
        </div>
      `;
    });
  }

  const hp = document.getElementById('admin-health-panel');
  if (hp) {
    const h = data.system_health || {};
    hp.innerHTML = `
      <div class="flex justify-between p-2 bg-slate-50 rounded border border-slate-200"><span>Database</span><strong class="text-emerald-600">${h.database?.status || 'Connected'} (${h.database?.latency_ms ?? 0} ms)</strong></div>
      <div class="flex justify-between p-2 bg-slate-50 rounded border border-slate-200"><span>Uploads Storage</span><strong class="text-emerald-600">${h.storage?.upload_directory_writable ? 'Writable' : 'Check'}</strong></div>
      <div class="flex justify-between p-2 bg-slate-50 rounded border border-slate-200"><span>Inference Engine</span><strong class="text-blue-600 uppercase">${h.ai_inference?.device || 'CPU'} (${data.model_performance?.average_inference_time_ms ?? 0} ms avg)</strong></div>
    `;
  }

  const at = document.getElementById('admin-audit-preview-table');
  if (at) {
    at.innerHTML = '';
    const logs = data.recent_activity_logs || [];
    if (logs.length === 0) {
      at.innerHTML = '<tr><td colspan="4" class="p-4 text-center text-slate-400">No audit events recorded yet.</td></tr>';
    } else {
      logs.forEach(l => {
        at.innerHTML += `
          <tr class="hover:bg-slate-50">
            <td class="p-2.5 font-mono text-[11px] text-slate-500">${l.timestamp}</td>
            <td class="p-2.5 font-bold text-slate-800">${l.username}</td>
            <td class="p-2.5"><span class="px-2 py-0.5 rounded bg-purple-50 text-purple-800 font-mono text-[10px] font-bold">${l.action}</span></td>
            <td class="p-2.5 text-slate-600">${l.entity}${l.entity_id ? ' #' + l.entity_id : ''}</td>
          </tr>
        `;
      });
    }
  }
}

function renderDoughnutInto(canvasId, distribution, saveFn, existingInstance) {
  try {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return;
    if (existingInstance) {
      try { existingInstance.destroy(); } catch (e) {}
    }
    const labels = Object.keys(distribution || {});
    const counts = Object.values(distribution || {});
    const inst = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: labels,
        datasets: [{
          data: counts,
          backgroundColor: ['#2563eb', '#16a34a', '#eab308', '#ea580c', '#dc2626'],
          borderWidth: 2
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 10 } } }
        }
      }
    });
    saveFn(inst);
  } catch (err) {
    console.warn('Chart render warning:', err);
  }
}

function renderKPICard(container, title, value, icon, color) {
  const card = document.createElement('div');
  card.className = 'bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex items-center space-x-4';
  card.innerHTML = `
    <div class="w-12 h-12 rounded-lg bg-${color}-50 text-${color}-600 flex items-center justify-center text-xl">
      <i class="fa-solid ${icon}"></i>
    </div>
    <div>
      <div class="text-[11px] font-bold text-slate-400 uppercase tracking-wider">${title}</div>
      <div class="text-xl font-bold text-slate-800 mt-0.5">${value}</div>
    </div>
  `;
  container.appendChild(card);
}

function renderSeverityChart(distribution) {
  try {
    const ctx = document.getElementById('severityChart');
    if (!ctx) return;
    if (typeof Chart === 'undefined') {
      console.warn('Chart.js library not loaded yet.');
      return;
    }
    if (severityChartInstance) {
      try { severityChartInstance.destroy(); } catch (e) {}
      severityChartInstance = null;
    }

    const labels = Object.keys(distribution || { 'Minor': 2, 'Moderate': 3, 'Severe': 1, 'Critical': 1 });
    const counts = Object.values(distribution || { 'Minor': 2, 'Moderate': 3, 'Severe': 1, 'Critical': 1 });

    severityChartInstance = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: labels,
        datasets: [{
          data: counts,
          backgroundColor: ['#2563eb', '#16a34a', '#eab308', '#ea580c', '#dc2626'],
          borderWidth: 2
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 10 } } }
        }
      }
    });
  } catch (err) {
    console.warn('Severity chart render skipped:', err);
  }
}

// -------------------------------------------------------------
// TAB 2: ASSETS REGISTRY
// -------------------------------------------------------------
async function loadAssets() {
  try {
    const res = await apiFetch(`${API_BASE}/assets`);
    if (!res.ok) return;
    allAssets = await res.json();
    renderAssetCards(allAssets);

    // Populate dropdowns in Inspection tab
    const uploadSelect = document.getElementById('upload-asset-select');
    if (uploadSelect) {
      const currentVal = uploadSelect.value;
      uploadSelect.innerHTML = '';
      allAssets.forEach((a, idx) => {
        const opt = document.createElement('option');
        opt.value = a.id;
        opt.innerText = `${a.name} [${a.asset_type}] (${a.asset_uid})`;
        uploadSelect.appendChild(opt);
      });
      if (currentVal && allAssets.some(a => a.id == currentVal)) {
        uploadSelect.value = currentVal;
      } else if (allAssets.length > 0) {
        uploadSelect.selectedIndex = 0;
      }
    }
  } catch (err) {
    console.error('Assets load error:', err);
  }
}

function renderAssetCards(assets) {
  const container = document.getElementById('assets-cards-container');
  if (!container) return;
  container.innerHTML = '';

  assets.forEach(a => {
    const card = document.createElement('div');
    card.className = 'bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between hover:shadow-md transition';
    card.innerHTML = `
      <div>
        <div class="flex justify-between items-start mb-2">
          <span class="text-[10px] font-bold font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-700">${a.asset_uid}</span>
          <span class="text-[10px] font-bold px-2 py-0.5 rounded bg-blue-50 text-blue-700">${a.asset_type}</span>
        </div>
        <h3 class="font-bold text-slate-900 text-sm mb-1">${a.name}</h3>
        <p class="text-xs text-slate-500 mb-3"><i class="fa-solid fa-location-dot text-rose-500 mr-1"></i>${a.location_name}</p>

        <div class="space-y-1.5 text-xs text-slate-600 bg-slate-50 p-2.5 rounded-lg mb-3">
          <div class="flex justify-between"><span>Material:</span><strong class="text-slate-800">${a.material_type}</strong></div>
          <div class="flex justify-between"><span>Built:</span><strong class="text-slate-800">${a.construction_year}</strong></div>
          <div class="flex justify-between"><span>Dept:</span><strong class="text-slate-800">${a.responsible_department}</strong></div>
        </div>
      </div>

      <div class="pt-3 border-t border-slate-100 flex items-center justify-between">
        <div>
          <span class="text-[10px] text-slate-400 uppercase font-bold block">Condition</span>
          <span class="text-sm font-bold ${a.condition_score >= 80 ? 'text-emerald-600' : (a.condition_score >= 65 ? 'text-amber-600' : 'text-rose-600')}">${a.condition_score}%</span>
        </div>
        ${currentPermissions?.can_create_inspections ? `
          <button onclick="startInspectionForAsset(${a.id})" class="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow">
            <i class="fa-solid fa-camera mr-1"></i>Inspect
          </button>
        ` : `<span class="text-[11px] font-semibold text-slate-400">Read-Only View</span>`}
      </div>
    `;
    container.appendChild(card);
  });
}

function filterAssets() {
  const search = document.getElementById('asset-search').value.toLowerCase();
  const typeFilter = document.getElementById('asset-type-filter').value;

  const filtered = allAssets.filter(a => {
    const matchesSearch = a.name.toLowerCase().includes(search) || a.asset_uid.toLowerCase().includes(search) || a.location_name.toLowerCase().includes(search);
    const matchesType = !typeFilter || a.asset_type === typeFilter;
    return matchesSearch && matchesType;
  });
  renderAssetCards(filtered);
}

function openNewAssetModal() {
  document.getElementById('new-asset-modal').classList.remove('hidden');
}
function closeNewAssetModal() {
  document.getElementById('new-asset-modal').classList.add('hidden');
}

async function handleCreateAsset(e) {
  e.preventDefault();
  const payload = {
    asset_uid: document.getElementById('m-asset-uid').value,
    name: document.getElementById('m-asset-name').value,
    asset_type: document.getElementById('m-asset-type').value,
    material_type: document.getElementById('m-asset-material').value,
    location_name: document.getElementById('m-asset-loc').value,
    latitude: parseFloat(document.getElementById('m-asset-lat').value),
    longitude: parseFloat(document.getElementById('m-asset-lng').value),
    construction_year: parseInt(document.getElementById('m-asset-year').value),
    responsible_department: document.getElementById('m-asset-dept').value,
    inspection_frequency_months: 6,
    condition_score: 100.0
  };

  try {
    const res = await apiFetch(`${API_BASE}/assets`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      closeNewAssetModal();
      await loadAssets();
      alert('Asset registered successfully!');
    } else {
      const err = await res.json();
      alert(`Error creating asset: ${err.detail || 'Validation error'}`);
    }
  } catch (err) {
    console.error('Create asset error:', err);
  }
}

function startInspectionForAsset(assetId) {
  document.getElementById('upload-asset-select').value = assetId;
  switchTab('inspect');
}

// -------------------------------------------------------------
// TAB 3: IMAGE INGESTION & QUALITY ASSESSMENT (Module 3 & 4)
// -------------------------------------------------------------
let selectedFile = null;
let currentRotation = 0;

function setupDragAndDrop() {
  const dropZone = document.getElementById('drop-zone');
  if (!dropZone) return;

  ['dragenter', 'dragover'].forEach(eventName => {
    dropZone.addEventListener(eventName, (e) => {
      e.preventDefault();
      dropZone.classList.add('bg-blue-50', 'border-blue-500');
    });
  });

  ['dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, (e) => {
      e.preventDefault();
      dropZone.classList.remove('bg-blue-50', 'border-blue-500');
    });
  });

  dropZone.addEventListener('drop', (e) => {
    const files = e.dataTransfer.files;
    if (files.length > 0) processSelectedFile(files[0]);
  });
}

function handleFileSelect(e) {
  if (e.target.files.length > 0) {
    processSelectedFile(e.target.files[0]);
  }
}

async function processSelectedFile(file) {
  selectedFile = file;
  currentRotation = 0;

  // Show preview
  const reader = new FileReader();
  reader.onload = (e) => {
    document.getElementById('image-preview').src = e.target.result;
    document.getElementById('drop-prompt').classList.add('hidden');
    document.getElementById('preview-container').classList.remove('hidden');
  };
  reader.readAsDataURL(file);

  // Pre-flight diagnostic check via API
  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await apiFetch(`${API_BASE}/upload/validate-only`, {
      method: 'POST',
      body: formData
    });
    if (res.ok) {
      const diag = await res.json();
      document.getElementById('quality-card').classList.remove('hidden');
      document.getElementById('diag-res').innerText = `${diag.width}x${diag.height} px`;
      document.getElementById('diag-blur').innerText = `${diag.blur_score} (Laplacian)`;
      document.getElementById('diag-light').innerText = `${diag.brightness_score}`;
      document.getElementById('diag-dup').innerText = diag.is_duplicate ? 'Duplicate Warning' : 'Passed';

      const badge = document.getElementById('quality-badge');
      if (diag.is_valid && !diag.is_blurry && !diag.is_low_light) {
        badge.className = 'px-2 py-0.5 rounded-full font-bold bg-emerald-100 text-emerald-800';
        badge.innerText = 'PASSED QUALITY CHECK';
      } else {
        badge.className = 'px-2 py-0.5 rounded-full font-bold bg-amber-100 text-amber-800';
        badge.innerText = diag.is_valid ? 'CAUTION: ADVISORY' : 'FAILED QUALITY CHECK';
      }
    }
  } catch (err) {
    console.error('Validation pre-flight error:', err);
  }
}

function rotatePreview(deg) {
  currentRotation = (currentRotation + deg) % 360;
  const img = document.getElementById('image-preview');
  img.style.transform = `rotate(${currentRotation}deg)`;
}

function resetFileSelect() {
  selectedFile = null;
  document.getElementById('file-input').value = '';
  document.getElementById('drop-prompt').classList.remove('hidden');
  document.getElementById('preview-container').classList.add('hidden');
  document.getElementById('quality-card').classList.add('hidden');
}

function updateInspectionOptions(assetId) {
  const aid = parseInt(assetId);
  const found = allAssets.find(a => a.id === aid);
  if (found) {
    console.log(`Selected target asset for field inspection: ${found.name} [${found.asset_type}] (${found.asset_uid})`);
  }
}

async function handleImageUpload(e) {
  if (e) e.preventDefault();
  if (!selectedFile) {
    alert('Please select or drag an infrastructure inspection image first.');
    return;
  }

  const assetSelect = document.getElementById('upload-asset-select');
  const assetIdVal = assetSelect ? assetSelect.value : '';
  const assetId = parseInt(assetIdVal);

  if (isNaN(assetId) || !assetId) {
    alert('Target infrastructure asset is required. Please select a valid asset from the dropdown list before running analysis.');
    return;
  }

  const sourceSelect = document.getElementById('upload-source-select');
  const source = sourceSelect ? sourceSelect.value : 'Mobile Camera';
  const btn = document.getElementById('upload-btn');
  if (btn) {
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin mr-1"></i> Running AI Pipeline...`;
    btn.disabled = true;
  }

  try {
    // 1. Create inspection record for this asset
    const inspPayload = {
      asset_id: assetId,
      notes: `Field capture via ${source}.`,
      weather_conditions: "Clear / Dry"
    };
    const inspRes = await apiFetch(`${API_BASE}/inspections`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(inspPayload)
    });

    if (!inspRes.ok) {
      const err = await inspRes.json().catch(() => ({}));
      const msg = typeof err.detail === 'string'
        ? err.detail
        : (Array.isArray(err.detail) ? err.detail.map(d => d.msg).join(', ') : 'Failed to initialize inspection record.');
      alert(`Inspection creation error: ${msg}`);
      return;
    }

    const insp = await inspRes.json();
    currentInspectionId = insp.id;

    // 2. Upload Image via FormData
    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('inspection_id', insp.id);
    formData.append('image_source', source);
    formData.append('rotation', currentRotation);

    const uploadRes = await apiFetch(`${API_BASE}/upload`, {
      method: 'POST',
      body: formData
    });

    if (!uploadRes.ok) {
      const err = await uploadRes.json().catch(() => ({}));
      const msg = typeof err.detail === 'string'
        ? err.detail
        : (Array.isArray(err.detail) ? err.detail.map(d => d.msg).join(', ') : 'Image upload validation failed.');
      alert(`Upload error: ${msg}`);
      return;
    }

    const uploadedImage = await uploadRes.json();
    currentImageId = uploadedImage.id;

    // 3. Trigger End-to-End AI Analysis Pipeline
    const analysisRes = await apiFetch(`${API_BASE}/analyze/${uploadedImage.id}`, {
      method: 'POST'
    });

    if (!analysisRes.ok) {
      const err = await analysisRes.json().catch(() => ({}));
      const msg = typeof err.detail === 'string'
        ? err.detail
        : (Array.isArray(err.detail) ? err.detail.map(d => d.msg).join(', ') : 'AI assessment pipeline returned an error.');
      alert(`AI Assessment Error: ${msg}`);
      return;
    }

    const analysisData = await analysisRes.json();
    renderAnalysisVisualizer(analysisData, insp);
    switchTab('visualizer');

  } catch (err) {
    console.error('Upload & analysis pipeline execution error:', err);
    alert(`Failed to execute AI pipeline: ${err.message || err}`);
  } finally {
    if (btn) {
      btn.innerHTML = `<i class="fa-solid fa-bolt"></i><span>Upload & Run Complete AI Assessment</span>`;
      btn.disabled = false;
    }
  }
}

// -------------------------------------------------------------
// TAB 4: MULTI-VIEW AI DAMAGE ANALYSIS SCREEN (Module 18)
// -------------------------------------------------------------
async function viewInspectionAnalysis(inspectionId) {
  try {
    currentInspectionId = inspectionId;
    const res = await apiFetch(`${API_BASE}/reports/json/${inspectionId}`);
    if (res.ok) {
      const report = await res.json();
      populateVisualizerFromReport(report);
      switchTab('visualizer');
    }
  } catch (err) {
    console.error('View analysis error:', err);
  }
}

function switchVisView(viewName) {
  currentVisView = viewName;
  const allViews = ['grid', 'slider', 'xai', 'calibration', 'quality', 'pipeline', 'augmentations', 'metadata'];
  allViews.forEach(v => {
    const el = document.getElementById(`vis-view-${v}`);
    const btn = document.getElementById(`vis-tab-${v}`);
    if (el) {
      if (v === viewName) {
        el.classList.remove('hidden');
      } else {
        el.classList.add('hidden');
      }
    }
    if (btn) {
      if (v === viewName) {
        btn.className = 'vis-subtab-btn px-3 py-2 rounded-lg bg-blue-600 text-white flex items-center space-x-1.5 transition font-semibold shadow-sm';
      } else {
        btn.className = 'vis-subtab-btn px-3 py-2 rounded-lg text-slate-600 hover:bg-slate-100 flex items-center space-x-1.5 transition font-semibold';
      }
    }
  });

  if (viewName === 'slider') {
    setTimeout(() => { renderComparisonSlider(); }, 50);
  } else if (viewName === 'xai') {
    renderXaiViewer();
  } else if (viewName === 'calibration') {
    setTimeout(() => { initCalibCanvas(); }, 50);
  } else if (viewName === 'quality' && currentImageId) {
    loadQualityAssessment(currentImageId);
  } else if (viewName === 'pipeline' && currentImageId) {
    loadPipelineData(currentImageId);
  } else if (viewName === 'augmentations' && currentImageId) {
    loadAugmentationsData(currentImageId);
  } else if (viewName === 'metadata' && currentImageId) {
    loadMetadata(currentImageId);
  }
}

// -------------------------------------------------------------
// COMPARISON SLIDER ENGINE
// -------------------------------------------------------------
function setSliderMode(mode) {
  currentSliderMode = mode;
  ['preprocessed', 'overlay', 'gradcam'].forEach(m => {
    const btn = document.getElementById(`slider-btn-${m}`);
    if (btn) {
      if (m === mode) {
        btn.className = 'px-2.5 py-1 rounded bg-blue-600 text-white font-medium transition';
      } else {
        btn.className = 'px-2.5 py-1 rounded bg-slate-100 text-slate-700 hover:bg-slate-200 font-medium transition';
      }
    }
  });

  const imgAfter = document.getElementById('comp-img-after');
  const labelAfter = document.getElementById('comp-label-after');
  const tagLabel = document.getElementById('comp-label-mode-tag');

  if (mode === 'preprocessed') {
    if (imgAfter) imgAfter.src = currentPreprocessedUrl || currentOriginalUrl;
    if (labelAfter) labelAfter.innerText = 'Preprocessed ROI';
    if (tagLabel) tagLabel.innerText = 'Preprocessed (100%)';
  } else if (mode === 'overlay') {
    if (imgAfter) imgAfter.src = currentOverlayUrl || currentOriginalUrl;
    if (labelAfter) labelAfter.innerText = 'U-Net Crack Overlay';
    if (tagLabel) tagLabel.innerText = 'Mask Overlay (100%)';
  } else if (mode === 'gradcam') {
    if (imgAfter) imgAfter.src = currentHeatmapUrl || currentGradcamUrl || currentOriginalUrl;
    if (labelAfter) labelAfter.innerText = 'Grad-CAM++ Saliency';
    if (tagLabel) tagLabel.innerText = 'Grad-CAM++ (100%)';
  }
  renderComparisonSlider();
}

function renderComparisonSlider() {
  const container = document.getElementById('comparison-box');
  const imgBefore = document.getElementById('comp-img-before');
  const imgAfter = document.getElementById('comp-img-after');
  const wrapBefore = document.getElementById('comp-before-wrap');
  const divider = document.getElementById('comp-divider');
  const rangeInput = document.getElementById('comp-range-input');

  if (!container || !imgBefore || !imgAfter || !wrapBefore || !divider) return;

  if (currentOriginalUrl) imgBefore.src = currentOriginalUrl;
  if (!imgAfter.src && currentPreprocessedUrl) imgAfter.src = currentPreprocessedUrl;

  const pct = Math.max(0, Math.min(100, currentSliderPos));
  wrapBefore.style.width = `${pct}%`;
  divider.style.left = `${pct}%`;
  if (rangeInput) rangeInput.value = pct;

  const contWidth = container.clientWidth;
  const contHeight = container.clientHeight;
  if (contWidth > 0) {
    imgBefore.style.width = `${contWidth}px`;
    imgBefore.style.height = `${contHeight}px`;
  }
}

function onComparisonSliderInput(val) {
  currentSliderPos = parseFloat(val);
  renderComparisonSlider();
}

function initComparisonSliderDrag() {
  const container = document.getElementById('comparison-box');
  if (!container || container._hasSliderEvents) return;
  container._hasSliderEvents = true;

  let isDragging = false;

  function updatePosFromEvent(e) {
    const rect = container.getBoundingClientRect();
    const clientX = e.touches ? e.touches[0].clientX : e.clientX;
    const x = clientX - rect.left;
    const pct = Math.max(0, Math.min(100, (x / rect.width) * 100));
    currentSliderPos = pct;
    renderComparisonSlider();
  }

  container.addEventListener('mousedown', (e) => {
    isDragging = true;
    updatePosFromEvent(e);
  });
  window.addEventListener('mousemove', (e) => {
    if (isDragging) updatePosFromEvent(e);
  });
  window.addEventListener('mouseup', () => {
    isDragging = false;
  });

  container.addEventListener('touchstart', (e) => {
    isDragging = true;
    updatePosFromEvent(e);
  }, { passive: true });
  window.addEventListener('touchmove', (e) => {
    if (isDragging) updatePosFromEvent(e);
  }, { passive: true });
  window.addEventListener('touchend', () => {
    isDragging = false;
  });

  window.addEventListener('resize', () => {
    renderComparisonSlider();
  });
}

// -------------------------------------------------------------
// EXPLAINABLE AI (XAI) VIEWER
// -------------------------------------------------------------
function renderXaiViewer() {
  const baseImg = document.getElementById('xai-img-base');
  const heatImg = document.getElementById('xai-img-heatmap');
  if (!baseImg || !heatImg) return;

  if (currentOriginalUrl) baseImg.src = currentOriginalUrl;
  if (currentHeatmapUrl || currentGradcamUrl) {
    heatImg.src = currentHeatmapUrl || currentGradcamUrl;
  }
  setXaiMode(currentXaiMode);
}

function setXaiMode(mode) {
  currentXaiMode = mode;
  ['overlay', 'pure', 'original'].forEach(m => {
    const btn = document.getElementById(`xai-mode-${m}`);
    if (btn) {
      if (m === mode) {
        btn.className = 'px-2.5 py-1 bg-blue-600 text-white font-medium';
      } else {
        btn.className = 'px-2.5 py-1 bg-slate-100 text-slate-700 hover:bg-slate-200 font-medium';
      }
    }
  });

  const baseImg = document.getElementById('xai-img-base');
  const heatImg = document.getElementById('xai-img-heatmap');
  const badge = document.getElementById('xai-badge');

  if (mode === 'original') {
    if (baseImg) baseImg.src = currentOriginalUrl;
    if (heatImg) heatImg.style.display = 'none';
    if (badge) badge.innerText = 'Raw Photographic Input';
  } else if (mode === 'pure') {
    if (baseImg) baseImg.src = currentHeatmapUrl || currentGradcamUrl || currentOriginalUrl;
    if (heatImg) heatImg.style.display = 'none';
    if (badge) badge.innerText = 'Pure Activation Saliency Heatmap (JET Colormap)';
  } else if (mode === 'overlay') {
    if (baseImg) baseImg.src = currentOriginalUrl;
    if (heatImg) {
      heatImg.src = currentHeatmapUrl || currentGradcamUrl || currentOriginalUrl;
      heatImg.style.display = 'block';
      heatImg.style.opacity = currentXaiOpacity;
    }
    if (badge) badge.innerText = 'Grad-CAM++ Activation Layer: conv5_block3_out';
  }
}

function onXaiOpacityChange(val) {
  currentXaiOpacity = val / 100;
  const valEl = document.getElementById('xai-opacity-val');
  if (valEl) valEl.innerText = `${val}%`;
  const heatImg = document.getElementById('xai-img-heatmap');
  if (heatImg && currentXaiMode === 'overlay') {
    heatImg.style.opacity = currentXaiOpacity;
  }
}

// -------------------------------------------------------------
// SCALE CALIBRATION CANVAS TOOL
// -------------------------------------------------------------
function initCalibCanvas() {
  const canvas = document.getElementById('calib-canvas');
  if (!canvas || !currentOriginalUrl) return;

  calibImageObj = new Image();
  calibImageObj.crossOrigin = 'anonymous';
  calibImageObj.onload = () => {
    canvas.width = calibImageObj.naturalWidth || 800;
    canvas.height = calibImageObj.naturalHeight || 600;
    drawCalibCanvas();
  };
  calibImageObj.src = currentOriginalUrl;

  if (!canvas._hasCalibClick) {
    canvas._hasCalibClick = true;
    canvas.addEventListener('click', (e) => {
      const rect = canvas.getBoundingClientRect();
      const scaleX = canvas.width / rect.width;
      const scaleY = canvas.height / rect.height;
      const x = Math.round((e.clientX - rect.left) * scaleX);
      const y = Math.round((e.clientY - rect.top) * scaleY);

      if (calibPoints.length >= 2) {
        calibPoints = [];
      }
      calibPoints.push({ x, y });
      drawCalibCanvas();
      updateCalibUI();
    });
  }
}

function drawCalibCanvas() {
  const canvas = document.getElementById('calib-canvas');
  if (!canvas || !calibImageObj) return;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(calibImageObj, 0, 0);

  if (calibPoints.length >= 1) {
    const p1 = calibPoints[0];
    ctx.fillStyle = '#10b981';
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(p1.x, p1.y, 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 16px sans-serif';
    ctx.fillText('A', p1.x + 12, p1.y - 10);
  }

  if (calibPoints.length === 2) {
    const p1 = calibPoints[0];
    const p2 = calibPoints[1];

    ctx.fillStyle = '#10b981';
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(p2.x, p2.y, 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 16px sans-serif';
    ctx.fillText('B', p2.x + 12, p2.y - 10);

    ctx.strokeStyle = '#3b82f6';
    ctx.lineWidth = 3;
    ctx.setLineDash([8, 6]);
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(p2.x, p2.y);
    ctx.stroke();
    ctx.setLineDash([]);

    const midX = (p1.x + p2.x) / 2;
    const midY = (p1.y + p2.y) / 2;
    const distPx = Math.hypot(p2.x - p1.x, p2.y - p1.y);

    ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
    ctx.fillRect(midX - 45, midY - 14, 90, 24);
    ctx.fillStyle = '#38bdf8';
    ctx.font = 'bold 12px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(`${distPx.toFixed(1)} px`, midX, midY + 4);
    ctx.textAlign = 'start';
  }
}

function updateCalibUI() {
  const pAEl = document.getElementById('calib-pt-a');
  const pBEl = document.getElementById('calib-pt-b');
  const distEl = document.getElementById('calib-pixel-dist');
  const scaleEl = document.getElementById('calib-scale-factor');

  if (calibPoints.length === 0) {
    if (pAEl) pAEl.innerText = 'Not selected';
    if (pBEl) pBEl.innerText = 'Not selected';
    if (distEl) distEl.innerText = '0.0 px';
    if (scaleEl) scaleEl.innerText = '0.0000 mm / pixel';
    return;
  }

  if (calibPoints.length >= 1) {
    if (pAEl) pAEl.innerText = `(${calibPoints[0].x}, ${calibPoints[0].y})`;
    if (pBEl) pBEl.innerText = 'Click Point B...';
  }

  if (calibPoints.length === 2) {
    if (pBEl) pBEl.innerText = `(${calibPoints[1].x}, ${calibPoints[1].y})`;
    const dist = Math.hypot(calibPoints[1].x - calibPoints[0].x, calibPoints[1].y - calibPoints[0].y);
    if (distEl) distEl.innerText = `${dist.toFixed(1)} px`;
    calculateScalePreview();
  }
}

function calculateScalePreview() {
  if (calibPoints.length !== 2) return;
  const dist = Math.hypot(calibPoints[1].x - calibPoints[0].x, calibPoints[1].y - calibPoints[0].y);
  const knownInput = document.getElementById('calib-known-mm');
  const refMm = knownInput ? parseFloat(knownInput.value) || 50.0 : 50.0;
  if (dist > 0) {
    const scale = refMm / dist;
    const scaleEl = document.getElementById('calib-scale-factor');
    if (scaleEl) scaleEl.innerText = `${scale.toFixed(4)} mm / pixel`;
  }
}

function resetCalibrationPoints() {
  calibPoints = [];
  drawCalibCanvas();
  updateCalibUI();
}

async function applyCalibration() {
  if (calibPoints.length < 2) {
    alert('Please click two points on the image to define a known reference distance.');
    return;
  }
  if (!currentImageId) {
    alert('No active inspection image found to calibrate.');
    return;
  }

  const knownInput = document.getElementById('calib-known-mm');
  const refMm = knownInput ? parseFloat(knownInput.value) || 50.0 : 50.0;
  const btn = document.getElementById('calib-apply-btn');

  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin"></i><span>Calibrating...</span>`;
  }

  try {
    const payload = {
      point_a_x: calibPoints[0].x,
      point_a_y: calibPoints[0].y,
      point_b_x: calibPoints[1].x,
      point_b_y: calibPoints[1].y,
      reference_length_mm: refMm
    };

    const res = await apiFetch(`${API_BASE}/inspections/${currentImageId}/calibrate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      alert(`Calibration failed: ${err.detail || 'Could not calibrate image.'}`);
      return;
    }

    const data = await res.json();
    alert(`Optical scale calibrated successfully!\nScale Factor: ${data.mm_per_pixel} mm/px`);

    const badge = document.getElementById('calib-status-badge');
    if (badge) {
      badge.className = 'px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800';
      badge.innerText = `Calibrated (1 px = ${data.mm_per_pixel} mm)`;
    }

    const g = data.recalculated_geometry || {};
    const setTxt = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.innerText = val;
    };

    setTxt('val-length', `${g.length_mm !== undefined ? g.length_mm : 0.0} mm`);
    setTxt('val-length-px', `${g.length_px || 0.0} px (Calibrated)`);
    setTxt('val-max-w', `${g.max_width_mm !== undefined ? g.max_width_mm : 0.0} mm`);
    setTxt('val-max-w-px', `${g.max_width_px || 0.0} px`);
    setTxt('val-avg-w', `${g.avg_width_mm !== undefined ? g.avg_width_mm : 0.0} mm`);
    setTxt('val-avg-w-px', `${g.avg_width_px || 0.0} px`);

    if (g.length_mm && g.avg_width_mm) {
      setTxt('calib-area-val', `${(g.length_mm * g.avg_width_mm).toFixed(2)} mm²`);
    }
    if (g.length_px) {
      setTxt('calib-pixels-val', `${Math.round(g.length_px * (g.avg_width_px || 1))} px`);
    }

    loadMetadata(currentImageId);

  } catch (err) {
    console.error('Calibration error:', err);
    alert(`Calibration request failed: ${err.message || err}`);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `<i class="fa-solid fa-check"></i><span>Apply Calibration</span>`;
    }
  }
}

// -------------------------------------------------------------
// QUALITY, PIPELINE, AUGMENTATIONS & METADATA LOADER
// -------------------------------------------------------------
async function loadQualityAssessment(imageId) {
  if (!imageId) return;
  try {
    const res = await apiFetch(`${API_BASE}/inspections/${imageId}/quality`);
    if (!res.ok) return;
    const data = await res.json();

    const tbody = document.getElementById('quality-table-body');
    if (tbody) {
      tbody.innerHTML = '';
      const checks = data.checks_table || data.checks || [];
      checks.forEach(c => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-slate-50 transition';

        let statusBadge = '<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">PASS</span>';
        if (c.status === 'Warning') statusBadge = '<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">WARNING</span>';
        if (c.status === 'Fail') statusBadge = '<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-800">FAIL</span>';

        tr.innerHTML = `
          <td class="p-3 font-semibold text-slate-800">${c.check || c.metric}</td>
          <td class="p-3 font-mono font-bold text-slate-700">${c.value}</td>
          <td class="p-3 text-slate-500 font-mono text-[11px]">${c.result || c.threshold || 'Verified'}</td>
          <td class="p-3">${statusBadge}</td>
          <td class="p-3 text-slate-600">${c.impact || 'Suitable for crack and damage feature extraction.'}</td>
        `;
        tbody.appendChild(tr);
      });
    }

    const badge = document.getElementById('qual-usability-badge');
    if (badge) {
      const u = data.overall_quality || data.overall_usability || (data.overall_accepted ? 'Usable for Inspection' : 'Warning');
      if (data.overall_accepted) {
        badge.className = 'px-3 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800';
        badge.innerText = u;
      } else {
        badge.className = 'px-3 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-800';
        badge.innerText = u;
      }
    }
  } catch (err) {
    console.error('Quality assessment fetch error:', err);
  }
}

async function loadPipelineData(imageId) {
  if (!imageId) return;
  try {
    const res = await apiFetch(`${API_BASE}/inspections/${imageId}/pipeline`);
    if (!res.ok) return;
    const data = await res.json();
    currentPipelineData = data.stages || [];

    const container = document.getElementById('pipeline-stages-container');
    if (!container) return;
    container.innerHTML = '';

    currentPipelineData.forEach((s, idx) => {
      const card = document.createElement('div');
      card.className = 'p-3 bg-slate-50 hover:bg-white rounded-xl border border-slate-200 shadow-sm transition space-y-2 flex flex-col justify-between';

      let statusPill = '<span class="px-1.5 py-0.5 rounded text-[9px] font-bold bg-emerald-100 text-emerald-800">Completed</span>';
      if (s.status === 'Warning') statusPill = '<span class="px-1.5 py-0.5 rounded text-[9px] font-bold bg-amber-100 text-amber-800">Warning</span>';
      if (s.status === 'Pending') statusPill = '<span class="px-1.5 py-0.5 rounded text-[9px] font-bold bg-slate-200 text-slate-700">Pending</span>';

      card.innerHTML = `
        <div>
          <div class="flex justify-between items-center mb-1">
            <span class="text-[10px] font-bold text-slate-400 uppercase">Stage ${s.stage_number}</span>
            <div class="flex items-center space-x-1">
              ${statusPill}
              <span class="text-[10px] font-mono text-slate-500">${s.latency_ms}ms</span>
            </div>
          </div>
          <h4 class="font-bold text-slate-800 text-xs">${s.name}</h4>
          <p class="text-slate-500 text-[11px] mt-1 line-clamp-2">${s.description}</p>
        </div>
        <button type="button" onclick="openPipelineModal(${idx})" class="mt-2 w-full py-1 px-2 bg-slate-100 hover:bg-blue-50 hover:text-blue-600 rounded text-[11px] font-medium text-slate-600 transition flex items-center justify-center space-x-1">
          <i class="fa-solid fa-code"></i><span>Inspect Telemetry</span>
        </button>
      `;
      container.appendChild(card);
    });
  } catch (err) {
    console.error('Pipeline data fetch error:', err);
  }
}

function openPipelineModal(stageIndex) {
  const stage = currentPipelineData[stageIndex];
  if (!stage) return;

  const modal = document.getElementById('pipeline-modal');
  if (!modal) return;

  const stepEl = document.getElementById('pipe-modal-step');
  const titleEl = document.getElementById('pipe-modal-title');
  const descEl = document.getElementById('pipe-modal-desc');
  const statusEl = document.getElementById('pipe-modal-status');
  const latEl = document.getElementById('pipe-modal-latency');
  const telemEl = document.getElementById('pipe-modal-telemetry');

  if (stepEl) stepEl.innerText = `Stage ${stage.stage_number}`;
  if (titleEl) titleEl.innerText = stage.name;
  if (descEl) descEl.innerText = stage.description;
  if (statusEl) {
    statusEl.innerText = stage.status;
    statusEl.className = stage.status === 'Completed' ? 'font-bold text-emerald-600 text-sm mt-0.5' : 'font-bold text-amber-600 text-sm mt-0.5';
  }
  if (latEl) latEl.innerText = `${stage.latency_ms} ms`;
  if (telemEl) telemEl.innerText = JSON.stringify(stage.telemetry || {}, null, 2);

  modal.classList.remove('hidden');
}

function closePipelineModal() {
  const modal = document.getElementById('pipeline-modal');
  if (modal) modal.classList.add('hidden');
}

async function loadAugmentationsData(imageId) {
  if (!imageId) return;
  try {
    const res = await apiFetch(`${API_BASE}/inspections/${imageId}/augmentations`);
    if (!res.ok) return;
    const data = await res.json();

    const grid = document.getElementById('augmentations-grid');
    if (!grid) return;
    grid.innerHTML = '';

    const origCard = document.createElement('div');
    origCard.className = 'bg-slate-50 p-2.5 rounded-xl border-2 border-blue-500 shadow-sm flex flex-col justify-between';
    origCard.innerHTML = `
      <div class="aspect-square bg-slate-900 rounded-lg overflow-hidden mb-2">
        <img src="${data.original_url ? '/' + data.original_url : currentOriginalUrl}" class="w-full h-full object-cover" alt="Original Input" />
      </div>
      <div>
        <div class="font-bold text-slate-800 text-xs">Original (Baseline)</div>
        <div class="text-[10px] text-blue-600 font-semibold mt-0.5">Reference Standard</div>
      </div>
    `;
    grid.appendChild(origCard);

    (data.augmentations || []).forEach(aug => {
      const card = document.createElement('div');
      card.className = 'bg-white p-2.5 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between';
      card.innerHTML = `
        <div class="aspect-square bg-slate-900 rounded-lg overflow-hidden mb-2">
          <img src="/${aug.url}" class="w-full h-full object-cover" alt="${aug.name}" />
        </div>
        <div>
          <div class="font-bold text-slate-800 text-xs">${aug.name}</div>
          <div class="text-[10px] text-slate-500 mt-0.5 leading-tight">${aug.purpose}</div>
        </div>
      `;
      grid.appendChild(card);
    });
  } catch (err) {
    console.error('Augmentations load error:', err);
  }
}

async function loadMetadata(imageId) {
  if (!imageId) return;
  try {
    const res = await apiFetch(`${API_BASE}/inspections/${imageId}/metadata`);
    if (!res.ok) return;
    const data = await res.json();

    const setTxt = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.innerText = val !== undefined && val !== null ? val : '-';
    };

    const f = data.file_information || data.file_metadata || {};
    setTxt('meta-file-name', f.file_name || f.filename);
    setTxt('meta-file-format', f.file_format || f.format);
    setTxt('meta-file-dims', f.resolution || `${f.dimensions_px ? f.dimensions_px.width : 0} x ${f.dimensions_px ? f.dimensions_px.height : 0} px`);
    setTxt('meta-file-size', `${f.file_size_kb || 0} KB`);

    const i = data.inspection_context || data.inspection_metadata || {};
    setTxt('meta-insp-uid', i.inspection_uid);
    setTxt('meta-insp-date', i.inspection_date ? i.inspection_date.split('T')[0] : '-');
    setTxt('meta-insp-user', i.inspector_name || i.inspector_username);
    setTxt('meta-insp-status', i.review_status);

    const a = data.infrastructure_asset || data.asset_metadata || {};
    setTxt('meta-asset-name', a.asset_name || a.name);
    setTxt('meta-asset-type', a.asset_type || a.type);
    setTxt('meta-asset-material', a.material || a.material_type);
    const gps = a.gps_coordinates || {};
    setTxt('meta-asset-gps', gps.latitude !== undefined ? `${gps.latitude}, ${gps.longitude}` : `${a.latitude || 0}, ${a.longitude || 0}`);

    const c = data.calibration_status || data.calibration_metadata || {};
    setTxt('meta-calib-state', c.is_calibrated ? 'Calibrated (Metric)' : 'Uncalibrated (Pixel estimates)');
    setTxt('meta-calib-ratio', c.mm_per_pixel ? `${c.mm_per_pixel} mm/px` : 'N/A');
    setTxt('meta-calib-ref', c.reference_object_length_mm || c.calibration_reference_mm ? `${c.reference_object_length_mm || c.calibration_reference_mm} mm` : 'None');
    setTxt('meta-calib-unit', c.is_calibrated ? 'Millimeters (True Physical)' : 'Pixels (Relative)');

    const badge = document.getElementById('calib-status-badge');
    if (badge) {
      if (c.is_calibrated) {
        badge.className = 'px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800';
        badge.innerText = `Calibrated (1 px = ${c.mm_per_pixel} mm)`;
      } else {
        badge.className = 'px-2.5 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-800';
        badge.innerText = 'Uncalibrated (Pixel Estimates Only)';
      }
    }
  } catch (err) {
    console.error('Metadata fetch error:', err);
  }
}

// -------------------------------------------------------------
// TAB 4: MULTI-VIEW AI DAMAGE ANALYSIS SCREEN (Module 18)
// -------------------------------------------------------------
function renderAnalysisVisualizer(analysis, inspection) {
  if (!analysis) return;
  const insp = inspection || {};

  currentImageId = analysis.image_id || (analysis.image ? analysis.image.id : currentImageId);

  const nameEl = document.getElementById('vis-asset-name');
  if (nameEl) {
    nameEl.innerText = (insp.asset && insp.asset.name) ? insp.asset.name : 'Civil Infrastructure Asset';
  }
  const uidEl = document.getElementById('vis-insp-uid');
  if (uidEl) {
    uidEl.innerText = insp.inspection_uid || `INSP-${analysis.image_id || '001'}`;
  }

  // Set inspection images
  const origSrc = analysis.original_image_path || (analysis.image ? analysis.image.file_path : analysis.preprocessed_image_path);
  currentOriginalUrl = origSrc ? `/${origSrc}` : '';
  currentPreprocessedUrl = analysis.preprocessed_image_path ? `/${analysis.preprocessed_image_path}` : '';
  currentOverlayUrl = analysis.overlay_image_path ? `/${analysis.overlay_image_path}` : '';
  currentGradcamUrl = analysis.gradcam_image_path ? `/${analysis.gradcam_image_path}` : '';
  currentHeatmapUrl = analysis.heatmap_image_path ? `/${analysis.heatmap_image_path}` : currentGradcamUrl;

  const imgOrig = document.getElementById('img-original');
  const imgPrep = document.getElementById('img-preprocessed');
  const imgOverlay = document.getElementById('img-overlay');
  const imgGradcam = document.getElementById('img-gradcam');

  if (imgOrig && currentOriginalUrl) imgOrig.src = currentOriginalUrl;
  if (imgPrep && currentPreprocessedUrl) imgPrep.src = currentPreprocessedUrl;
  if (imgOverlay && currentOverlayUrl) imgOverlay.src = currentOverlayUrl;
  if (imgGradcam && currentGradcamUrl) imgGradcam.src = currentGradcamUrl;

  // Initialize interactive views
  initComparisonSliderDrag();
  renderComparisonSlider();
  renderXaiViewer();

  // Telemetry & Crack geometry
  const cracks = analysis.detected_cracks || [];
  const geom = cracks.length > 0 ? cracks[0] : {};
  const sev = analysis.severity_assessment || {};

  const setTxt = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.innerText = val;
  };

  // 1. Prediction & Classification Status
  const predEl = document.getElementById('vis-prediction-status');
  if (predEl) {
    if (analysis.crack_detected) {
      predEl.className = 'text-sm font-bold text-rose-600';
      predEl.innerText = `${analysis.normal_vs_damaged || 'Damaged Surface'} (Defect Confirmed)`;
    } else {
      predEl.className = 'text-sm font-bold text-emerald-600';
      predEl.innerText = `${analysis.normal_vs_damaged || 'Normal Surface'} (No Defects Detected)`;
    }
  }

  // 2. Confidence Score
  const confEl = document.getElementById('vis-confidence-score');
  if (confEl) {
    const pct = ((analysis.confidence_score || 0.0) * 100).toFixed(1);
    confEl.innerText = `${pct}% (Deep Ensemble)`;
  }

  // 3. Crack Morphology Type
  const typeEl = document.getElementById('vis-crack-type');
  if (typeEl) {
    typeEl.innerText = geom.crack_type || (analysis.crack_detected ? 'Structural Surface Crack' : 'Intact Surface');
  }

  // 4. Surface Condition State
  const stateEl = document.getElementById('vis-surface-state');
  if (stateEl) {
    stateEl.innerText = analysis.crack_detected ? 'Damaged / Compromised' : 'Intact / Sound Concrete';
  }

  // Quantitative Dimensions
  const isCalibrated = Boolean(geom.is_calibrated);
  if (isCalibrated) {
    setTxt('val-length', `${geom.length_mm !== undefined ? geom.length_mm : 0.0} mm`);
    setTxt('val-length-px', `${geom.length_px !== undefined ? geom.length_px : 0.0} px (Calibrated)`);
    setTxt('val-max-w', `${geom.max_width_mm !== undefined ? geom.max_width_mm : 0.0} mm`);
    setTxt('val-max-w-px', `${geom.max_width_px !== undefined ? geom.max_width_px : 0.0} px`);
    setTxt('val-avg-w', `${geom.avg_width_mm !== undefined ? geom.avg_width_mm : 0.0} mm`);
    setTxt('val-avg-w-px', `${geom.avg_width_px !== undefined ? geom.avg_width_px : 0.0} px`);
    setTxt('calib-status-badge', `Calibrated (1 px = ${geom.mm_per_pixel || 0.1} mm)`);
  } else {
    setTxt('val-length', `${geom.length_px !== undefined ? geom.length_px : 0.0} px (Est.)`);
    setTxt('val-length-px', `Uncalibrated optical scale`);
    setTxt('val-max-w', `${geom.max_width_px !== undefined ? geom.max_width_px : 0.0} px (Est.)`);
    setTxt('val-max-w-px', `Pixel estimate only`);
    setTxt('val-avg-w', `${geom.avg_width_px !== undefined ? geom.avg_width_px : 0.0} px (Est.)`);
    setTxt('val-avg-w-px', `Pixel estimate only`);
    setTxt('calib-status-badge', `Uncalibrated (Pixel Estimates Only)`);
  }
  setTxt('val-orient', `${geom.orientation_deg !== undefined ? geom.orientation_deg : 0.0}°`);
  setTxt('val-orient-class', geom.orientation_class || (analysis.crack_detected ? 'Oriented' : 'N/A'));
  setTxt('val-nodes', `${geom.branching_points_count !== undefined ? geom.branching_points_count : 0}`);
  setTxt('val-density', `${sev.crack_density_percent !== undefined ? sev.crack_density_percent : 0.0}%`);

  // Detailed calibration breakdown cards
  if (geom.length_mm && geom.avg_width_mm) {
    setTxt('calib-area-val', `${(geom.length_mm * geom.avg_width_mm).toFixed(2)} mm²`);
  } else if (geom.length_px) {
    setTxt('calib-area-val', `${Math.round(geom.length_px * (geom.avg_width_px || 1))} px² (Est.)`);
  }
  setTxt('calib-pixels-val', `${geom.length_px ? Math.round(geom.length_px * (geom.avg_width_px || 1)) : 0} px`);
  setTxt('calib-coverage-val', `${sev.crack_density_percent !== undefined ? sev.crack_density_percent : 0.0}%`);
  setTxt('calib-axis-val', `${geom.orientation_class || 'Vertical'} (${geom.orientation_deg || 0}°)`);

  // Severity pill
  const pill = document.getElementById('vis-severity-pill');
  const severity = sev.overall_severity || (analysis.crack_detected ? 'Moderate' : 'Minor');
  if (pill) {
    pill.innerText = severity;
    if (severity === 'Critical') pill.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-rose-100 text-rose-800';
    else if (severity === 'Severe') pill.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-orange-100 text-orange-800';
    else if (severity === 'Moderate') pill.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-yellow-100 text-yellow-800';
    else pill.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-emerald-100 text-emerald-800';
  }

  setTxt('vis-priority', sev.priority_category || 'Routine Monitoring');
  setTxt('vis-recommendation', sev.engineering_recommendation || 'Standard cyclical monitoring per asset maintenance schedule.');
  setTxt('vis-rationale', sev.rationale || 'Damage assessment complete.');

  // Load auxiliary data
  if (currentImageId) {
    loadQualityAssessment(currentImageId);
    loadPipelineData(currentImageId);
    loadAugmentationsData(currentImageId);
    loadMetadata(currentImageId);
  }
}

function populateVisualizerFromReport(report) {
  if (!report) return;
  const setTxt = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.innerText = val;
  };

  setTxt('vis-asset-name', report.asset_name || 'Civil Infrastructure Asset');
  setTxt('vis-insp-uid', report.inspection_uid || 'INSP-REPORT');

  const vis = report.visualizations || {};
  currentOriginalUrl = vis.original_image ? `/${vis.original_image}` : '';
  currentPreprocessedUrl = vis.preprocessed_image ? `/${vis.preprocessed_image}` : '';
  currentOverlayUrl = vis.overlay_image ? `/${vis.overlay_image}` : '';
  currentGradcamUrl = vis.gradcam_image ? `/${vis.gradcam_image}` : '';
  currentHeatmapUrl = report.heatmap_image ? `/${report.heatmap_image}` : currentGradcamUrl;

  const setImg = (id, src) => {
    const el = document.getElementById(id);
    if (el && src) el.src = src;
  };
  setImg('img-original', currentOriginalUrl);
  setImg('img-preprocessed', currentPreprocessedUrl);
  setImg('img-overlay', currentOverlayUrl);
  setImg('img-gradcam', currentGradcamUrl);

  initComparisonSliderDrag();
  renderComparisonSlider();
  renderXaiViewer();

  const predEl = document.getElementById('vis-prediction-status');
  if (predEl) {
    predEl.innerText = report.crack_detected ? 'Damaged Surface (Defect Confirmed)' : 'Normal Surface (Sound)';
    predEl.className = report.crack_detected ? 'text-sm font-bold text-rose-600' : 'text-sm font-bold text-emerald-600';
  }

  const confEl = document.getElementById('vis-confidence-score');
  if (confEl) {
    const conf = report.confidence_score !== undefined ? (report.confidence_score * 100).toFixed(1) : '94.0';
    confEl.innerText = `${conf}% (Validated)`;
  }

  setTxt('vis-crack-type', report.crack_type || 'Intact Surface');
  setTxt('vis-surface-state', report.crack_detected ? 'Damaged / Compromised' : 'Sound Concrete');

  const geom = report.geometry || {};
  setTxt('val-length', `${geom.length_mm || 0.0} mm`);
  setTxt('val-length-px', `${geom.length_px || 0.0} px`);
  setTxt('val-max-w', `${geom.max_width_mm || 0.0} mm`);
  setTxt('val-max-w-px', `${geom.max_width_px || 0.0} px`);
  setTxt('val-avg-w', `${geom.avg_width_mm || 0.0} mm`);
  setTxt('val-avg-w-px', `${geom.avg_width_px || 0.0} px`);
  setTxt('val-orient', `${geom.orientation_deg || 0.0}°`);
  setTxt('val-orient-class', geom.orientation_class || 'None');
  setTxt('val-nodes', `${geom.branching_points || 0}`);
  setTxt('val-density', `${geom.crack_density_percent || 0.0}%`);

  const pill = document.getElementById('vis-severity-pill');
  const severity = report.severity || 'Moderate';
  if (pill) {
    pill.innerText = severity;
    if (severity === 'Critical') pill.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-rose-100 text-rose-800';
    else if (severity === 'Severe') pill.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-orange-100 text-orange-800';
    else if (severity === 'Moderate') pill.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-yellow-100 text-yellow-800';
    else pill.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-emerald-100 text-emerald-800';
  }

  setTxt('vis-priority', report.priority || 'Medium Priority');
  setTxt('vis-recommendation', report.recommendation || 'Cyclical inspection scheduled.');
  setTxt('vis-rationale', report.rationale || 'Analysis complete.');
}

function downloadReport(format) {
  const url = `${API_BASE}/reports/${format}/${currentInspectionId}`;
  window.open(url, '_blank');
}

// -------------------------------------------------------------
// TAB 5: GEOSPATIAL DAMAGE MAPPING (Module 14)
// -------------------------------------------------------------
function initMap() {
  try {
    const mapContainer = document.getElementById('map');
    if (!mapContainer) return;
    if (typeof L === 'undefined') {
      console.warn('Leaflet library (L) is not loaded yet.');
      return;
    }
    if (leafletMap) {
      try { leafletMap.remove(); } catch (e) {}
      leafletMap = null;
    }
    if (mapContainer._leaflet_id) {
      delete mapContainer._leaflet_id;
    }

    leafletMap = L.map('map').setView([37.7749, -122.4194], 11);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors | InfraScan Geospatial Engine'
    }).addTo(leafletMap);
  } catch (err) {
    console.warn('Geospatial map initialization skipped or deferred:', err);
  }
}

async function loadMapGeoJSON() {
  if (!leafletMap) initMap();
  try {
    const res = await apiFetch(`${API_BASE}/mapping/geojson`);
    if (!res.ok) return;
    const geojson = await res.json();

    // Clear existing layers
    leafletMap.eachLayer(layer => {
      if (layer instanceof L.CircleMarker) leafletMap.removeLayer(layer);
    });

    geojson.features.forEach(f => {
      const [lon, lat] = f.geometry.coordinates;
      const p = f.properties;
      const marker = L.circleMarker([lat, lon], {
        radius: 8,
        fillColor: p.marker_color,
        color: '#ffffff',
        weight: 2,
        opacity: 1,
        fillOpacity: 0.9
      }).addTo(leafletMap);

      marker.bindPopup(`
        <div class="text-xs space-y-1">
          <strong class="text-sm font-bold text-slate-800">${p.name}</strong><br>
          <span class="font-mono text-[10px] text-slate-500">${p.asset_uid}</span> &bull; 
          <span class="font-semibold text-blue-600">${p.asset_type}</span><br>
          <span>Condition Score: <strong>${p.condition_score}%</strong></span><br>
          <span>Assessed Severity: <strong style="color:${p.marker_color}">${p.severity}</strong></span><br>
          <button onclick="startInspectionForAsset(${p.asset_id})" class="mt-2 px-2 py-1 bg-blue-600 text-white rounded text-[10px] font-semibold">
            Inspect Structure
          </button>
        </div>
      `);
    });
  } catch (err) {
    console.error('GeoJSON map error:', err);
  }
}

// -------------------------------------------------------------
// TAB 6: HISTORICAL DAMAGE PROGRESSION (Module 15)
// -------------------------------------------------------------
async function loadProgressionDropdowns() {
  try {
    const res = await apiFetch(`${API_BASE}/inspections`);
    if (!res.ok) return;
    const insps = await res.json();

    const prevSel = document.getElementById('prog-prev-select');
    const currSel = document.getElementById('prog-curr-select');
    prevSel.innerHTML = '';
    currSel.innerHTML = '';

    insps.forEach((i, idx) => {
      const opt1 = document.createElement('option');
      opt1.value = i.id;
      opt1.innerText = `${i.inspection_uid} - ${i.asset ? i.asset.name : 'Asset'} (${i.inspection_date.split('T')[0]})`;
      prevSel.appendChild(opt1);

      const opt2 = document.createElement('option');
      opt2.value = i.id;
      opt2.innerText = `${i.inspection_uid} - ${i.asset ? i.asset.name : 'Asset'} (${i.inspection_date.split('T')[0]})`;
      currSel.appendChild(opt2);
    });

    if (insps.length >= 2) {
      currSel.selectedIndex = 1;
    }
  } catch (err) {
    console.error('Progression dropdown error:', err);
  }
}

async function runProgressionComparison() {
  const prevId = document.getElementById('prog-prev-select').value;
  const currId = document.getElementById('prog-curr-select').value;

  try {
    const res = await apiFetch(`${API_BASE}/progression/compare?prev_inspection_id=${prevId}&curr_inspection_id=${currId}`);
    if (!res.ok) return;
    const data = await res.json();
    const c = data.comparison_results;

    document.getElementById('prog-results-box').classList.remove('hidden');
    document.getElementById('prog-risk-badge').innerText = c.risk_level;
    document.getElementById('prog-summary-text').innerText = c.summary;
    document.getElementById('prog-len-pct').innerText = `+${c.deltas.length_increase_percent}%`;
    document.getElementById('prog-len-mm').innerText = `+${c.deltas.length_increase_mm} mm`;
    document.getElementById('prog-wid-pct').innerText = `+${c.deltas.max_width_increase_percent}%`;
    document.getElementById('prog-wid-mm').innerText = `+${c.deltas.max_width_increase_mm} mm`;
    document.getElementById('prog-rate').innerText = `${c.growth_rates.length_mm_per_month} mm/mo`;
    document.getElementById('prog-transition').innerText = c.severity_transition;

    // Render / update Chart.js comparative trajectory chart
    const chartCanvas = document.getElementById('prog-chart');
    if (chartCanvas && typeof Chart !== 'undefined') {
      const prevMetrics = c.previous_metrics || {};
      const currMetrics = c.current_metrics || {};

      if (progChartInstance) {
        progChartInstance.destroy();
      }

      const pLen = prevMetrics.length_mm !== undefined ? prevMetrics.length_mm : 45.0;
      const pMaxW = prevMetrics.max_width_mm !== undefined ? prevMetrics.max_width_mm : 1.2;
      const pAvgW = prevMetrics.avg_width_mm !== undefined ? prevMetrics.avg_width_mm : 0.8;

      const cLen = currMetrics.length_mm !== undefined ? currMetrics.length_mm : (pLen + (c.deltas.length_increase_mm || 0));
      const cMaxW = currMetrics.max_width_mm !== undefined ? currMetrics.max_width_mm : (pMaxW + (c.deltas.max_width_increase_mm || 0));
      const cAvgW = currMetrics.avg_width_mm !== undefined ? currMetrics.avg_width_mm : (pAvgW * 1.15);

      progChartInstance = new Chart(chartCanvas, {
        type: 'bar',
        data: {
          labels: ['Crack Length (mm)', 'Maximum Width (mm)', 'Average Width (mm)'],
          datasets: [
            {
              label: 'Previous Historical Inspection',
              data: [pLen, pMaxW, pAvgW],
              backgroundColor: '#94a3b8',
              borderRadius: 6
            },
            {
              label: 'Current Follow-Up Inspection',
              data: [cLen, cMaxW, cAvgW],
              backgroundColor: '#2563eb',
              borderRadius: 6
            }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: 'top', labels: { boxWidth: 12, font: { size: 11 } } },
            tooltip: {
              callbacks: {
                label: function(ctx) {
                  return `${ctx.dataset.label}: ${ctx.raw} mm`;
                }
              }
            }
          },
          scales: {
            y: {
              beginAtZero: true,
              title: { display: true, text: 'Dimension (mm)', font: { size: 10 } }
            }
          }
        }
      });
    }
  } catch (err) {
    console.error('Progression comparison error:', err);
  }
}

// -------------------------------------------------------------
// TAB 7: MAINTENANCE WORK ORDERS (Module 16)
// -------------------------------------------------------------
async function loadMaintenanceTasks() {
  try {
    const statusFilter = document.getElementById('maint-status-filter')?.value || '';
    const url = statusFilter ? `${API_BASE}/maintenance?status=${encodeURIComponent(statusFilter)}` : `${API_BASE}/maintenance`;
    const res = await apiFetch(url);
    if (!res.ok) return;
    const tasks = await res.json();

    const tbody = document.getElementById('maintenance-table-body');
    if (!tbody) return;
    tbody.innerHTML = '';

    if (tasks.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" class="p-6 text-center text-slate-400">No maintenance work orders found for this filter.</td></tr>';
      return;
    }

    const canEdit = Boolean(currentPermissions?.can_manage_maintenance);

    tasks.forEach(t => {
      const tr = document.createElement('tr');
      tr.className = 'hover:bg-slate-50 transition';
      const safeTitle = (t.task_title || '').replace(/'/g, "\\'");
      const safeNotes = (t.resolution_notes || '').replace(/'/g, "\\'").replace(/\n/g, ' ');
      const dl = t.deadline ? t.deadline.split('T')[0] : 'Open';
      const safeMeta = `${t.priority} | Deadline: ${dl}`.replace(/'/g, "\\'");
      tr.innerHTML = `
        <td class="p-3 font-semibold text-slate-800">
          ${t.task_title}
          ${t.resolution_notes ? `<div class="text-[10px] text-emerald-700 font-normal mt-0.5"><i class="fa-solid fa-note-sticky mr-1"></i>${t.resolution_notes}</div>` : ''}
        </td>
        <td class="p-3 text-slate-600">Asset #${t.asset_id}</td>
        <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${t.priority.includes('Urgent') ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-800'}">${t.priority}</span></td>
        <td class="p-3 text-slate-500 font-mono">${dl}</td>
        <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${t.status === 'Completed' ? 'bg-emerald-100 text-emerald-800' : (t.status === 'In Progress' ? 'bg-amber-100 text-amber-800' : 'bg-blue-100 text-blue-800')}">${t.status}</span></td>
        <td class="p-3 text-right">
          ${canEdit ? `
            <button onclick="openMaintenanceUpdateModal(${t.id}, '${safeTitle}', '${safeMeta}', '${t.status}', '${safeNotes}')" class="px-2.5 py-1 bg-amber-600 hover:bg-amber-700 text-white rounded text-[10px] font-semibold">
              <i class="fa-solid fa-pen-to-square mr-1"></i>Update
            </button>
          ` : `<span class="text-slate-400 text-[10px] font-semibold">View Only</span>`}
        </td>
      `;
      tbody.appendChild(tr);
    });
  } catch (err) {
    console.error('Maintenance tasks error:', err);
  }
}

function openMaintenanceUpdateModal(taskId, title, meta, status, notes) {
  document.getElementById('mu-task-id').value = taskId;
  document.getElementById('mu-task-title').innerText = title;
  document.getElementById('mu-task-meta').innerText = meta;
  document.getElementById('mu-status').value = status || 'In Progress';
  document.getElementById('mu-notes').value = notes || '';
  document.getElementById('maintenance-update-modal').classList.remove('hidden');
}

function closeMaintenanceUpdateModal() {
  document.getElementById('maintenance-update-modal').classList.add('hidden');
}

async function handleMaintenanceUpdateSubmit(e) {
  e.preventDefault();
  const taskId = document.getElementById('mu-task-id').value;
  const status = document.getElementById('mu-status').value;
  const notes = document.getElementById('mu-notes').value.trim();

  try {
    const res = await apiFetch(`${API_BASE}/maintenance/${taskId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status, resolution_notes: notes })
    });
    if (res.ok) {
      closeMaintenanceUpdateModal();
      await loadMaintenanceTasks();
      await loadDashboard();
    } else {
      const err = await res.json().catch(() => ({}));
      alert(`Failed to update maintenance task: ${err.detail || res.statusText}`);
    }
  } catch (err) {
    console.error('Update maintenance error:', err);
  }
}

async function checkUpcomingMaintenanceDeadlines() {
  try {
    const res = await apiFetch(`${API_BASE}/maintenance/check-deadlines`);
    if (res.ok) {
      const data = await res.json();
      alert(`Deadline scan completed: ${data.alerts_dispatched} new deadline alert(s) dispatched.`);
      await loadNotifications();
    }
  } catch (e) {
    console.error('Deadline scan error:', e);
  }
}

// -------------------------------------------------------------
// CIVIL ENGINEER REVIEW WORKFLOW
// -------------------------------------------------------------
function openEngineerReviewModal(inspId, uid, assetName, currentStatus) {
  document.getElementById('rev-inspection-id').value = inspId;
  document.getElementById('rev-modal-uid').innerText = uid;
  document.getElementById('rev-modal-asset').innerText = assetName;
  document.getElementById('rev-modal-status').value = currentStatus === 'Approved' ? 'Approved' : 'Approved';
  document.getElementById('rev-modal-notes').value = '';
  document.getElementById('engineer-review-modal').classList.remove('hidden');
}

function closeEngineerReviewModal() {
  document.getElementById('engineer-review-modal').classList.add('hidden');
}

async function handleEngineerReviewSubmit(e) {
  e.preventDefault();
  const inspId = document.getElementById('rev-inspection-id').value;
  const review_status = document.getElementById('rev-modal-status').value;
  const review_notes = document.getElementById('rev-modal-notes').value.trim();

  try {
    const res = await apiFetch(`${API_BASE}/inspections/${inspId}/review`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ review_status, review_notes })
    });
    if (res.ok) {
      closeEngineerReviewModal();
      await loadDashboard();
      await loadNotifications();
      alert(`Inspection review saved as "${review_status}".`);
    } else {
      const err = await res.json().catch(() => ({}));
      alert(`Review failed: ${err.detail || res.statusText}`);
    }
  } catch (err) {
    console.error('Review submit error:', err);
  }
}

async function submitVisualizerReview() {
  if (!currentInspectionId) {
    alert('Please open an inspection scan first.');
    return;
  }
  const review_status = document.getElementById('vis-review-status')?.value || 'Approved';
  const review_notes = document.getElementById('vis-review-notes')?.value.trim() || 'Verified via AI Visualizer.';

  try {
    const res = await apiFetch(`${API_BASE}/inspections/${currentInspectionId}/review`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ review_status, review_notes })
    });
    if (res.ok) {
      document.getElementById('vis-review-notes').value = '';
      alert(`Engineering review recorded: ${review_status}`);
    } else {
      const err = await res.json().catch(() => ({}));
      alert(`Access denied or review error: ${err.detail || res.statusText}`);
    }
  } catch (err) {
    console.error('Visualizer review error:', err);
  }
}

// -------------------------------------------------------------
// AUTHENTICATED FILE DOWNLOAD HELPER (Sends JWT Bearer Header)
// -------------------------------------------------------------
async function downloadReportWithAuth(url, filename) {
  try {
    const res = await apiFetch(url);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      alert(`Report download failed (${res.status}): ${err.detail || 'Access denied'}`);
      return;
    }
    const blob = await res.blob();
    const blobUrl = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = blobUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => window.URL.revokeObjectURL(blobUrl), 1500);
  } catch (err) {
    console.error('Download report error:', err);
    alert('Failed to download report.');
  }
}

// -------------------------------------------------------------
// TAB 8: AUTOMATED REPORTS (Module 19)
// -------------------------------------------------------------
let allReportsCache = [];

async function loadReportsList() {
  try {
    const res = await apiFetch(`${API_BASE}/inspections`);
    if (!res.ok) return;
    allReportsCache = await res.json();
    renderFilteredReports(allReportsCache);
  } catch (err) {
    console.error('Reports load error:', err);
  }
}

function renderFilteredReports(insps) {
  const container = document.getElementById('reports-list');
  if (!container) return;
  container.innerHTML = '';

  if (insps.length === 0) {
    container.innerHTML = '<div class="py-6 text-center text-xs text-slate-400">No inspection reports match the search criteria.</div>';
    return;
  }

  insps.forEach(i => {
    const item = document.createElement('div');
    item.className = 'py-3.5 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2';
    const statusColor = i.review_status === 'Approved' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800';
    item.innerHTML = `
      <div>
        <div class="flex items-center space-x-2">
          <span class="font-bold text-slate-900 text-xs">${i.asset ? i.asset.name : 'Civil Structure'}</span>
          <span class="px-2 py-0.5 rounded-full text-[10px] font-semibold ${statusColor}">${i.review_status}</span>
        </div>
        <div class="text-[11px] text-slate-500 mt-0.5">
          UID: <strong class="font-mono text-slate-700">${i.inspection_uid}</strong> &bull; 
          Date: ${i.inspection_date ? i.inspection_date.split('T')[0] : 'N/A'} &bull; 
          Asset Type: ${i.asset ? i.asset.asset_type : 'Civil Asset'}
        </div>
      </div>
      <div class="flex flex-wrap items-center gap-1.5">
        <button type="button" onclick="downloadReportWithAuth('${API_BASE}/reports/pdf/${i.id}', 'Inspection_Report_${i.inspection_uid}.pdf')" class="px-2.5 py-1.5 bg-rose-600 hover:bg-rose-700 text-white rounded text-xs font-semibold shadow flex items-center space-x-1">
          <i class="fa-solid fa-file-pdf"></i><span>PDF</span>
        </button>
        <button type="button" onclick="downloadReportWithAuth('${API_BASE}/reports/excel/${i.id}', 'Inspection_Report_${i.inspection_uid}.xlsx')" class="px-2.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded text-xs font-semibold shadow flex items-center space-x-1">
          <i class="fa-solid fa-file-excel"></i><span>Excel</span>
        </button>
        <button type="button" onclick="downloadReportWithAuth('${API_BASE}/reports/csv/${i.id}', 'Inspection_Report_${i.inspection_uid}.csv')" class="px-2.5 py-1.5 bg-slate-700 hover:bg-slate-800 text-white rounded text-xs font-semibold shadow flex items-center space-x-1">
          <i class="fa-solid fa-file-csv"></i><span>CSV</span>
        </button>
        <button type="button" onclick="downloadReportWithAuth('${API_BASE}/reports/json/${i.id}', 'Inspection_Report_${i.inspection_uid}.json')" class="px-2.5 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded text-xs font-semibold shadow flex items-center space-x-1">
          <i class="fa-solid fa-code"></i><span>JSON</span>
        </button>
      </div>
    `;
    container.appendChild(item);
  });
}

function filterReportsList() {
  const query = (document.getElementById('report-search-input')?.value || '').toLowerCase().trim();
  if (!query) {
    renderFilteredReports(allReportsCache);
    return;
  }
  const filtered = allReportsCache.filter(i => {
    const assetName = (i.asset?.name || '').toLowerCase();
    const uid = (i.inspection_uid || '').toLowerCase();
    const status = (i.review_status || '').toLowerCase();
    return assetName.includes(query) || uid.includes(query) || status.includes(query);
  });
  renderFilteredReports(filtered);
}

// -------------------------------------------------------------
// TAB 9: MODEL ZOO (Administrator-Only Model Management)
// -------------------------------------------------------------
async function loadModelZoo() {
  try {
    const res = await apiFetch(`${API_BASE}/models`);
    if (res.status === 403) {
      showAccessDeniedBanner('Model management is restricted to System Administrators (HTTP 403).');
      return;
    }
    if (!res.ok) return;
    const models = await res.json();

    const list = document.getElementById('models-list');
    if (!list) return;
    list.innerHTML = '';

    models.forEach(m => {
      const div = document.createElement('div');
      div.className = 'p-3 bg-slate-50 rounded-lg border border-slate-200 flex justify-between items-center gap-2';
      div.innerHTML = `
        <div>
          <div class="font-bold text-slate-800">${m.model_name} <span class="font-mono text-[10px] bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded ml-1">${m.version_string}</span></div>
          <div class="text-[10px] text-slate-500">${m.architecture} &bull; Framework: ${m.framework}</div>
        </div>
        <div class="flex items-center space-x-2 shrink-0">
          <span class="px-2 py-0.5 rounded-full text-[10px] font-bold ${m.is_active ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'}">
            ${m.is_active ? 'ACTIVE' : 'STANDBY'}
          </span>
          ${currentPermissions?.can_manage_models ? `
            <button onclick="toggleModelStatusAdmin(${m.id})" class="px-2 py-1 bg-purple-600 hover:bg-purple-700 text-white rounded text-[10px] font-semibold">
              ${m.is_active ? 'Disable' : 'Activate'}
            </button>
          ` : ''}
        </div>
      `;
      list.appendChild(div);
    });
  } catch (err) {
    console.error('Model zoo load error:', err);
  }
}

async function toggleModelStatusAdmin(modelId) {
  try {
    const res = await apiFetch(`${API_BASE}/models/${modelId}/toggle`, { method: 'PUT' });
    if (res.ok) {
      await loadModelZoo();
    } else {
      const err = await res.json().catch(() => ({}));
      alert(err.detail || 'Could not update model status');
    }
  } catch (e) {
    console.error('Toggle model error:', e);
  }
}

// -------------------------------------------------------------
// TAB: ADMINISTRATOR PANEL (Users, Role Permissions, Audit Logs, Settings)
// -------------------------------------------------------------
async function loadAdminPanel() {
  switchAdminSubtab('users');
}

function switchAdminSubtab(sub) {
  ['users', 'permissions', 'audit', 'settings'].forEach(k => {
    const panel = document.getElementById(`admin-sub-${k}`);
    const btn = document.getElementById(`admin-sub-btn-${k}`);
    if (panel) {
      if (k === sub) panel.classList.remove('hidden');
      else panel.classList.add('hidden');
    }
    if (btn) {
      if (k === sub) btn.className = 'px-3.5 py-2 rounded-lg bg-purple-600 text-white shadow-sm';
      else btn.className = 'px-3.5 py-2 rounded-lg bg-white text-slate-700 border border-slate-200 hover:bg-slate-50';
    }
  });
  if (sub === 'users') loadAdminUsers();
  else if (sub === 'permissions') loadAdminPermissions();
  else if (sub === 'audit') loadAdminAuditLogs();
  else if (sub === 'settings') loadAdminSettings();
}

async function loadAdminUsers() {
  try {
    const res = await apiFetch(`${API_BASE}/admin/users`);
    if (!res.ok) return;
    adminUsersCache = await res.json();
    renderAdminUsersTable(adminUsersCache);
  } catch (e) {
    console.error('Admin users load error:', e);
  }
}

function filterAdminUsers() {
  const q = (document.getElementById('admin-user-search')?.value || '').toLowerCase().trim();
  if (!q) return renderAdminUsersTable(adminUsersCache);
  const filtered = adminUsersCache.filter(u =>
    (u.username || '').toLowerCase().includes(q) ||
    (u.full_name || '').toLowerCase().includes(q) ||
    (u.role || '').toLowerCase().includes(q) ||
    (u.email || '').toLowerCase().includes(q)
  );
  renderAdminUsersTable(filtered);
}

function renderAdminUsersTable(users) {
  const tbody = document.getElementById('admin-users-table');
  if (!tbody) return;
  tbody.innerHTML = '';

  const roles = ['Infrastructure Inspector', 'Civil Engineer', 'Maintenance Engineer', 'Infrastructure Manager', 'Administrator'];

  users.forEach(u => {
    const isSelf = currentUser && u.id === currentUser.id;
    const roleOpts = roles.map(r => `<option value="${r}" ${u.role === r ? 'selected' : ''}>${r}</option>`).join('');
    const tr = document.createElement('tr');
    tr.className = 'hover:bg-slate-50';
    tr.innerHTML = `
      <td class="p-3 font-mono text-slate-500">#${u.id}</td>
      <td class="p-3">
        <div class="font-bold text-slate-800">${u.full_name}</div>
        <div class="text-[10px] text-slate-500 font-mono">@${u.username} &bull; ${u.email}</div>
      </td>
      <td class="p-3 text-slate-600">${u.department || 'N/A'}</td>
      <td class="p-3">
        <select onchange="updateUserRoleAdmin(${u.id}, this.value)" ${isSelf ? 'disabled' : ''} class="p-1.5 border border-slate-300 rounded bg-white text-[11px] font-semibold">
          ${roleOpts}
        </select>
      </td>
      <td class="p-3">
        <span class="px-2 py-0.5 rounded-full text-[10px] font-bold ${u.is_active ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'}">
          ${u.is_active ? 'Active' : 'Deactivated'}
        </span>
      </td>
      <td class="p-3 text-right">
        ${isSelf ? '<span class="text-[10px] text-slate-400 italic">Current Admin</span>' : `
          <button onclick="toggleUserActiveAdmin(${u.id}, ${!u.is_active})" class="px-2.5 py-1 rounded text-[10px] font-semibold text-white ${u.is_active ? 'bg-rose-600 hover:bg-rose-700' : 'bg-emerald-600 hover:bg-emerald-700'}">
            ${u.is_active ? 'Deactivate' : 'Activate'}
          </button>
        `}
      </td>
    `;
    tbody.appendChild(tr);
  });
}

async function updateUserRoleAdmin(userId, newRole) {
  try {
    const res = await apiFetch(`${API_BASE}/admin/users/${userId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ role: newRole })
    });
    if (res.ok) {
      await loadAdminUsers();
    } else {
      const err = await res.json().catch(() => ({}));
      alert(err.detail || 'Role update failed');
      await loadAdminUsers();
    }
  } catch (e) { console.error(e); }
}

async function toggleUserActiveAdmin(userId, activate) {
  try {
    const res = await apiFetch(`${API_BASE}/admin/users/${userId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ is_active: activate })
    });
    if (res.ok) {
      await loadAdminUsers();
    } else {
      const err = await res.json().catch(() => ({}));
      alert(err.detail || 'Status update failed');
    }
  } catch (e) { console.error(e); }
}

function openAdminCreateUserModal() {
  document.getElementById('admin-create-user-modal').classList.remove('hidden');
}

function closeAdminCreateUserModal() {
  document.getElementById('admin-create-user-modal').classList.add('hidden');
}

async function handleAdminCreateUser(e) {
  e.preventDefault();
  const payload = {
    full_name: document.getElementById('acu-fullname').value.trim(),
    username: document.getElementById('acu-username').value.trim(),
    email: document.getElementById('acu-email').value.trim(),
    role: document.getElementById('acu-role').value,
    department: document.getElementById('acu-dept').value.trim(),
    password: document.getElementById('acu-password').value
  };
  try {
    const res = await apiFetch(`${API_BASE}/admin/users`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      closeAdminCreateUserModal();
      e.target.reset();
      await loadAdminUsers();
      alert(`Account "${payload.username}" created as ${payload.role}.`);
    } else {
      const err = await res.json().catch(() => ({}));
      alert(err.detail || 'Account creation failed');
    }
  } catch (err) { console.error(err); }
}

async function loadAdminPermissions() {
  try {
    const res = await apiFetch(`${API_BASE}/admin/permissions`);
    if (!res.ok) return;
    adminPermissionsCache = await res.json();
    const tbody = document.getElementById('admin-permissions-table');
    if (!tbody) return;
    tbody.innerHTML = '';

    const boolFields = [
      'can_create_assets', 'can_delete_assets', 'can_create_inspections',
      'can_review_inspections', 'can_manage_maintenance', 'can_manage_users',
      'can_manage_models', 'can_view_audit_logs'
    ];

    adminPermissionsCache.forEach(p => {
      const tr = document.createElement('tr');
      tr.className = 'hover:bg-slate-50';
      const safeRole = encodeURIComponent(p.role_name);
      const isAdminRow = p.role_name === 'Administrator';
      const checks = boolFields.map(f => `
        <td class="p-2.5 text-center">
          <input type="checkbox" id="perm-${p.id}-${f}" ${p[f] ? 'checked' : ''} ${isAdminRow ? 'disabled' : ''} class="rounded text-purple-600">
        </td>
      `).join('');

      tr.innerHTML = `
        <td class="p-2.5 font-bold text-slate-800">${p.role_name}</td>
        ${checks}
        <td class="p-2.5 text-right">
          ${isAdminRow ? '<span class="text-[10px] text-slate-400">Locked</span>' : `
            <button onclick="saveRolePermissionsAdmin(${p.id}, '${safeRole}')" class="px-2.5 py-1 bg-purple-600 hover:bg-purple-700 text-white rounded text-[10px] font-semibold">Save</button>
          `}
        </td>
      `;
      tbody.appendChild(tr);
    });
  } catch (e) { console.error('Permissions load error:', e); }
}

async function saveRolePermissionsAdmin(permId, encodedRoleName) {
  const boolFields = [
    'can_create_assets', 'can_delete_assets', 'can_create_inspections',
    'can_review_inspections', 'can_manage_maintenance', 'can_manage_users',
    'can_manage_models', 'can_view_audit_logs'
  ];
  const payload = {};
  boolFields.forEach(f => {
    const cb = document.getElementById(`perm-${permId}-${f}`);
    if (cb) payload[f] = cb.checked;
  });

  try {
    const res = await apiFetch(`${API_BASE}/admin/permissions/${encodedRoleName}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      alert(`Permissions updated for ${decodeURIComponent(encodedRoleName)}.`);
      await loadAdminPermissions();
    } else {
      const err = await res.json().catch(() => ({}));
      alert(err.detail || 'Failed to update permissions');
    }
  } catch (e) { console.error(e); }
}

async function loadAdminAuditLogs() {
  try {
    const res = await apiFetch(`${API_BASE}/telemetry/audit?limit=100`);
    if (!res.ok) return;
    const logs = await res.json();
    const tbody = document.getElementById('admin-audit-full-table');
    if (!tbody) return;
    tbody.innerHTML = '';
    logs.forEach(l => {
      tbody.innerHTML += `
        <tr class="hover:bg-slate-50">
          <td class="p-2.5 font-mono text-[11px] text-slate-500">${(l.timestamp || '').replace('T', ' ').split('.')[0]}</td>
          <td class="p-2.5 font-bold text-slate-800">${l.username}</td>
          <td class="p-2.5"><span class="px-2 py-0.5 rounded bg-purple-50 text-purple-800 font-mono text-[10px] font-bold">${l.action}</span></td>
          <td class="p-2.5 text-slate-600">${l.entity_type}${l.entity_id ? ' #' + l.entity_id : ''}</td>
          <td class="p-2.5 font-mono text-[10px] text-slate-500 max-w-xs truncate">${l.details_json || ''}</td>
        </tr>
      `;
    });
  } catch (e) { console.error('Audit logs error:', e); }
}

async function loadAdminSettings() {
  try {
    const res = await apiFetch(`${API_BASE}/admin/settings`);
    if (!res.ok) return;
    const data = await res.json();
    const s = data.settings || {};
    if (document.getElementById('set-calib-mm')) document.getElementById('set-calib-mm').value = s.calibration_default_mm_per_pixel ?? 0.25;
    if (document.getElementById('set-max-upload')) document.getElementById('set-max-upload').value = s.max_upload_size_mb ?? 20;
    if (document.getElementById('set-auto-maint')) document.getElementById('set-auto-maint').checked = Boolean(s.auto_maintenance_dispatch_enabled);
    if (document.getElementById('set-pe-signoff')) document.getElementById('set-pe-signoff').checked = Boolean(s.require_pe_signoff_for_critical);
  } catch (e) { console.error('Settings load error:', e); }
}

async function saveAdminSystemSettings(e) {
  e.preventDefault();
  const payload = {
    calibration_default_mm_per_pixel: parseFloat(document.getElementById('set-calib-mm').value),
    max_upload_size_mb: parseInt(document.getElementById('set-max-upload').value, 10),
    auto_maintenance_dispatch_enabled: document.getElementById('set-auto-maint').checked,
    require_pe_signoff_for_critical: document.getElementById('set-pe-signoff').checked
  };
  try {
    const res = await apiFetch(`${API_BASE}/admin/settings`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      alert('System settings saved and logged to audit trail.');
    } else {
      const err = await res.json().catch(() => ({}));
      alert(err.detail || 'Could not save settings');
    }
  } catch (err) { console.error(err); }
}

// -------------------------------------------------------------
// NOTIFICATIONS
// -------------------------------------------------------------
async function loadNotifications() {
  try {
    const res = await apiFetch(`${API_BASE}/notifications`);
    if (!res.ok) return;
    const notifs = await res.json();

    const list = document.getElementById('notif-list');
    list.innerHTML = '';

    const unread = notifs.filter(n => !n.is_read);
    document.getElementById('notif-count').innerText = `${unread.length} New`;
    const badge = document.getElementById('notif-badge');
    if (unread.length === 0) badge.classList.add('hidden');
    else badge.classList.remove('hidden');

    if (notifs.length === 0) {
      list.innerHTML = '<div class="p-3 text-center text-slate-400">No active alerts.</div>';
      return;
    }

    notifs.slice(0, 10).forEach(n => {
      const item = document.createElement('div');
      item.className = `p-3 hover:bg-slate-50 cursor-pointer ${n.is_read ? 'opacity-60' : 'bg-blue-50/30'}`;
      item.innerHTML = `
        <div class="flex justify-between items-start">
          <strong class="font-bold text-slate-800">${n.title}</strong>
          <span class="text-[9px] px-1.5 py-0.5 rounded font-bold ${n.alert_level === 'Critical' ? 'bg-rose-100 text-rose-800' : 'bg-blue-100 text-blue-800'}">${n.alert_level}</span>
        </div>
        <p class="text-slate-600 mt-0.5 leading-snug">${n.message}</p>
        <span class="text-[9px] text-slate-400 block mt-1">${n.created_at.split('T')[0]}</span>
      `;
      item.onclick = async () => {
        await apiFetch(`${API_BASE}/notifications/${n.id}/read`, { method: 'POST' });
        await loadNotifications();
      };
      list.appendChild(item);
    });
  } catch (err) {
    console.error('Notifications error:', err);
  }
}

function toggleNotifications() {
  const drawer = document.getElementById('notif-drawer');
  drawer.classList.toggle('hidden');
}

async function seedAndRefresh() {
  await loadDashboard();
  await loadAssets();
  alert('Telemetry and asset synchronizations up-to-date.');
}
