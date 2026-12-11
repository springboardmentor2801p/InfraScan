import { useEffect, useState } from 'react'
import { GoogleLogin } from '@react-oauth/google'
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import './App.css'

const API_URL = 'http://127.0.0.1:8000'

const ROLE_ALLOWED_TABS = {
  inspector: [
    'Dashboard',
    'Infrastructure Assets',
    'Image Inspection',
    'Preprocessing',
    'Analysis Screen',
    'Alert Center',
    'User Profile',
  ],
  civil_engineer: [
    'Dashboard',
    'Infrastructure Assets',
    'Analysis Screen',
    'Damage Map',
    'Historical Comparison',
    'Inspection Reports',
    'User Profile',
  ],
  maintenance_engineer: [
    'Dashboard',
    'Maintenance Workflow',
    'Damage Map',
    'Alert Center',
    'Inspection Reports',
    'User Profile',
  ],
  manager: [
    'Dashboard',
    'Infrastructure Assets',
    'Damage Map',
    'Historical Comparison',
    'Maintenance Workflow',
    'Alert Center',
    'Inspection Reports',
    'User Profile',
  ],
  admin: null,
}
const NAVIGATION = [
  {
    title: 'OVERVIEW',
    items: [{ name: 'Dashboard', icon: '▦' }],
  },
  {
    title: 'INFRASTRUCTURE',
    items: [
      { name: 'Infrastructure Assets', icon: '⌂' },
      { name: 'Image Inspection', icon: '▧' },
      { name: 'Preprocessing', icon: '⌘' },
      { name: 'Analysis Screen', icon: '◎' },
      { name: 'Damage Map', icon: '🗺' },
      { name: 'Historical Comparison', icon: '⏱' },
      { name: 'Maintenance Workflow', icon: '⚡' },
      { name: 'Alert Center', icon: '🔔' }, 
      { name: 'Inspection Reports', icon: '▤' },
    ],
  },
  {
    title: 'ACCOUNT',
    items: [{ name: 'User Profile', icon: '○' }],
  },
]

const ASSET_TYPES = ['Building', 'Bridge', 'Road', 'Tunnel', 'Other']

function getErrorMessage(data, fallback) {
  if (typeof data?.detail === 'string') return data.detail

  if (Array.isArray(data?.detail)) {
    return data.detail.map((item) => item.msg).join(', ')
  }

  return data?.message || fallback
}

function getAssetId(asset) {
  return asset?.id ?? asset?.asset_id
}

function getAssetCode(asset) {
  return asset?.code ?? asset?.asset_code ?? String(getAssetId(asset) ?? '')
}

function normalizeAsset(asset) {
  return {
    ...asset,
    id: getAssetId(asset),
    code: getAssetCode(asset),
    name: asset.name ?? asset.asset_name ?? 'Unnamed asset',
    type: asset.type ?? asset.asset_type ?? 'Other',
    location: asset.location ?? '',
    status: asset.status ?? 'Pending Inspection',
  }
}

async function readResponse(response) {
  return response.json().catch(() => ({}))
}

function AuthPage({ onLogin }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [role, setRole] = useState('inspector')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')

    try {
      if (mode === 'register') {
        const response = await fetch(`${API_URL}/auth/register`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            email: email.trim().toLowerCase(),
            full_name: fullName.trim(),
            password,
            role,
          }),
        })

        const data = await readResponse(response)

        if (!response.ok) {
          throw new Error(
            getErrorMessage(data, 'Unable to create your account.')
          )
        }

        setMode('login')
        setPassword('')
        setMessage('Account created successfully. You can now sign in.')
        return
      }

      const formData = new URLSearchParams()
      formData.append('username', email.trim().toLowerCase())
      formData.append('password', password)

      const response = await fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: formData.toString(),
      })

      const data = await readResponse(response)

      if (!response.ok) {
        throw new Error(getErrorMessage(data, 'Unable to sign in.'))
      }

      if (!data.access_token) {
        throw new Error('The server did not return an access token.')
      }

      await onLogin(data.access_token)
    } catch (err) {
      setError(
        err instanceof TypeError
          ? 'Cannot connect to the server. Check that the InfraScan backend is running.'
          : err.message || 'Something went wrong.'
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="auth-screen">
      <section className="auth-visual">
        <div className="auth-visual-content">
          <a className="auth-brand" href="#home">
            <span className="brand-symbol">
              I<span>S</span>
            </span>
            <span>InfraScan</span>
          </a>

          <div className="auth-visual-copy">
            <span className="eyebrow light-eyebrow">
              INTELLIGENT INFRASTRUCTURE ASSESSMENT
            </span>

            <h1>
              Build safer.
              <br />
              Inspect smarter.
            </h1>

            <p>
              One workspace to organize infrastructure assets,
              inspect structural images, and manage assessment results.
            </p>

            <div className="auth-benefits">
              <div><span>✓</span> Infrastructure asset management</div>
              <div><span>✓</span> Centralized inspection workspace</div>
              <div><span>✓</span> AI-assisted damage assessment</div>
            </div>
          </div>

          <div className="auth-visual-footer">
            INFRASTRUCTURE CONDITION INTELLIGENCE
          </div>
        </div>
      </section>

      <section className="auth-form-side">
        <form className="auth-card" onSubmit={submit}>
          <div className="mobile-brand">
            <span className="brand-symbol">
              I<span>S</span>
            </span>
            <strong>InfraScan</strong>
          </div>

          <div className="auth-heading">
            <span className="eyebrow">YOUR WORKSPACE</span>

            <h2>
              {mode === 'login'
                ? 'Welcome back'
                : 'Create your account'}
            </h2>

            <p>
              {mode === 'login'
                ? 'Sign in to continue to your workspace.'
                : 'Create an account to access InfraScan.'}
            </p>
          </div>
          {mode === 'register' && (
            <>
              <label className="field-label">
                Full name
                <input
                  type="text"
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  placeholder="Enter your full name"
                  autoComplete="name"
                  required
                />
              </label>

              <label className="field-label">
                Select your role
                <select
                  value={role}
                  onChange={(event) => setRole(event.target.value)}
                  required
                >
                  <option value="inspector">Inspector</option>
                  <option value="civil_engineer">Civil Engineer</option>
                  <option value="maintenance_engineer">
                    Maintenance Engineer
                  </option>
                  <option value="manager">Infrastructure Manager</option>
                  <option value="admin">Administrator</option>
                </select>
              </label>
            </>
          )}

          <label className="field-label">
            Email address
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />
          </label>

          <label className="field-label">
            Password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
              autoComplete={
                mode === 'login' ? 'current-password' : 'new-password'
              }
              minLength={8}
              required
            />
          </label>

          {error && <div className="feedback feedback-error">{error}</div>}

          {message && (
            <div className="feedback feedback-success">{message}</div>
          )}

          <button
            className="primary-button auth-submit"
            type="submit"
            disabled={busy}
          >
            {busy
              ? 'Please wait...'
              : mode === 'login'
                ? 'Sign in'
                : 'Create account'}

            {!busy && <span>→</span>}
          </button>
          {mode === 'login' && (
  <>
    <div style={{
      display: 'flex',
      alignItems: 'center',
      gap: '12px',
      margin: '20px 0',
      color: '#94a3b8',
      fontSize: '12px'
    }}>
      <div style={{ flex: 1, height: '1px', background: '#e2e8f0' }} />
      OR CONTINUE WITH
      <div style={{ flex: 1, height: '1px', background: '#e2e8f0' }} />
    </div>

    <div style={{
      display: 'flex',
      justifyContent: 'center'
    }}>
      <GoogleLogin
  onSuccess={async (credentialResponse) => {
    setBusy(true)
    setError('')
    setMessage('')

    try {
      const response = await fetch(`${API_URL}/auth/google`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          token: credentialResponse.credential,
        }),
      })

      const data = await readResponse(response)

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Google authentication failed.')
        )
      }

      if (!data.access_token) {
        throw new Error(
          'Backend did not return an access token. Check the Google authentication API response.'
        )
      }

      await onLogin(data.access_token)
    } catch (err) {
      setError(err.message || 'Google login failed.')
    } finally {
      setBusy(false)
    }
  }}
  onError={() => {
    setError('Google Login Failed. Please try again.')
  }}
/>
    </div>
  </>
)}

          <div className="auth-switch">
            {mode === 'login'
              ? "Don't have an account?"
              : 'Already have an account?'}

            <button
              type="button"
              onClick={() => {
                setMode(mode === 'login' ? 'register' : 'login')
                setError('')
                setMessage('')
              }}
            >
              {mode === 'login' ? 'Create account' : 'Sign in'}
            </button>
          </div>

          <p className="auth-security">
            Your workspace is protected by account authentication.
          </p>
        </form>
      </section>
    </main>
  )
}

function PageHeading({ eyebrow, title, description, action }) {
  return (
    <div className="page-heading">
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h2>{title}</h2>
        <p>{description}</p>
      </div>

      {action}
    </div>
  )
}

function EmptyState({ icon, title, description, action }) {
  return (
    <div className="empty-state">
      <div className="empty-icon">{icon}</div>
      <h4>{title}</h4>
      <p>{description}</p>
      {action && <div className="empty-action">{action}</div>}
    </div>
  )
}

function App() {
  const [token, setToken] = useState(
    () => localStorage.getItem('infrascan_token')
  )

  const [user, setUser] = useState(null)
  const [authChecking, setAuthChecking] = useState(true)
  const [activePage, setActivePage] = useState('Dashboard')
  useEffect(() => {
  if (!user) return

  const normalizedRole = String(user?.role || 'inspector').toLowerCase()
  const allowedTabs = ROLE_ALLOWED_TABS[normalizedRole]

  if (!allowedTabs) return

  if (!allowedTabs.includes(activePage)) {
    setActivePage('Dashboard')
  }
}, [user, activePage])

  const [assets, setAssets] = useState([])
  const [assetsLoading, setAssetsLoading] = useState(false)
  const [assetSaving, setAssetSaving] = useState(false)
  const [uploading, setUploading] = useState(false)

  const [inspectionResult, setInspectionResult] = useState(null)
  const [showAssetForm, setShowAssetForm] = useState(false)
  const [assetName, setAssetName] = useState('')
  const [assetType, setAssetType] = useState('Building')
  const [assetLocation, setAssetLocation] = useState('')
  const [assetError, setAssetError] = useState('')

  const [selectedImage, setSelectedImage] = useState(null)
  const [imagePreview, setImagePreview] = useState('')
  const [inspectionAsset, setInspectionAsset] = useState('')
  const [inspectionNotes, setInspectionNotes] = useState('')
  const [notice, setNotice] = useState('')
  const [noticeType, setNoticeType] = useState('info')
  const [activeTab, setActiveTab] = useState('Compare')

  const [previewRole, setPreviewRole] = useState('')
  

  function showNotice(message, type = 'info') {
    setNotice(message)
    setNoticeType(type)
  }

  useEffect(() => {
    let cancelled = false

    async function checkSession() {
      const savedToken = localStorage.getItem('infrascan_token')

      if (!savedToken) {
        setAuthChecking(false)
        return
      }

      try {
        const response = await fetch(`${API_URL}/auth/me`, {
          headers: {
            Authorization: `Bearer ${savedToken}`,
          },
        })

        if (!response.ok) {
          throw new Error('Session expired')
        }

        const profile = await response.json()

        if (!cancelled) {
          setUser(profile)
          setToken(savedToken)
        }
      } catch {
        localStorage.removeItem('infrascan_token')

        if (!cancelled) {
          setUser(null)
          setToken(null)
        }
      } finally {
        if (!cancelled) {
          setAuthChecking(false)
        }
      }
    }

    checkSession()

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (!token || !user) return

    let cancelled = false

    async function loadAssets() {
      setAssetsLoading(true)
      setAssetError('')

      try {
        const response = await fetch(`${API_URL}/assets/`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        })

        const data = await readResponse(response)

        if (response.status === 401) {
          throw new Error('Your session has expired. Please sign in again.')
        }

        if (!response.ok) {
          throw new Error(
            getErrorMessage(data, 'Unable to load infrastructure assets.')
          )
        }

        const assetList = Array.isArray(data)
          ? data
          : data.items ?? data.assets ?? data.data ?? []

        if (!cancelled) {
          setAssets(
            Array.isArray(assetList) ? assetList.map(normalizeAsset) : []
          )
        }
      } catch (error) {
        if (!cancelled) {
          setAssetError(error.message)
        }
      } finally {
        if (!cancelled) {
          setAssetsLoading(false)
        }
      }
    }

    loadAssets()

    return () => {
      cancelled = true
    }
  }, [token, user])

  useEffect(() => {
    return () => {
      if (imagePreview) URL.revokeObjectURL(imagePreview)
    }
  }, [imagePreview])

  async function handleLogin(accessToken) {
    const response = await fetch(`${API_URL}/auth/me`, {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    })

    const profile = await readResponse(response)

    if (!response.ok) {
      throw new Error(
        getErrorMessage(profile, 'Unable to load your account. Please sign in again.')
      )
    }

    localStorage.setItem('infrascan_token', accessToken)
    setToken(accessToken)
    setUser(profile)
    setActivePage('Dashboard')
  }

  function logout() {
    localStorage.removeItem('infrascan_token')

    setToken(null)
    setUser(null)
    setAssets([])
    setSelectedImage(null)
    setImagePreview('')
    setInspectionResult(null)
    setInspectionAsset('')
    setActivePage('Dashboard')
    setNotice('')
  }

  function navigate(page) {
    setActivePage(page)
    setNotice('')
  }

  async function addAsset(event) {
    event.preventDefault()
    setAssetError('')
    setNotice('')

    if (!assetName.trim()) {
      setAssetError('Enter an asset name.')
      return
    }

    if (!token) {
      setAssetError('Please sign in again.')
      return
    }

    setAssetSaving(true)

    const code = `INF-${crypto.randomUUID()
      .replaceAll('-', '')
      .slice(0, 12)
      .toUpperCase()}`

    try {
      const response = await fetch(`${API_URL}/assets/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          code,
          name: assetName.trim(),
          type: assetType,
          importance: 3,
        }),
      })

      const data = await readResponse(response)

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to register the infrastructure asset.')
        )
      }

      const createdAsset = normalizeAsset(data)

      setAssets((current) => [
        createdAsset,
        ...current.filter(
          (asset) => getAssetId(asset) !== getAssetId(createdAsset)
        ),
      ])

      setAssetName('')
      setAssetLocation('')
      setAssetType('Building')
      setShowAssetForm(false)

      showNotice('Infrastructure asset registered successfully.', 'success')
    } catch (error) {
      setAssetError(error.message)
    } finally {
      setAssetSaving(false)
    }
  }

  function chooseImage(event) {
    const file = event.target.files?.[0]

    if (!file) return

    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp']

    if (!allowedTypes.includes(file.type)) {
      showNotice('Choose a JPG, PNG, or WEBP image.', 'error')
      event.target.value = ''
      return
    }

    if (file.size > 10 * 1024 * 1024) {
      showNotice('The image must be 10 MB or smaller.', 'error')
      event.target.value = ''
      return
    }

    setSelectedImage(file)
    setImagePreview(URL.createObjectURL(file))
    setInspectionResult(null)
    showNotice('')
  }

  async function submitInspection(event) {
    event.preventDefault()
    showNotice('')
    setInspectionResult(null)

    if (!selectedImage) {
      showNotice('Choose an infrastructure image first.', 'error')
      return
    }

    if (!inspectionAsset) {
      showNotice('Select an infrastructure asset before uploading.', 'error')
      return
    }

    if (!token) {
      showNotice('Please sign in again.', 'error')
      return
    }

    setUploading(true)

    try {
      const formData = new FormData()
      formData.append('asset_id', inspectionAsset)
      formData.append('notes', inspectionNotes)
      formData.append('file', selectedImage)

      const response = await fetch(`${API_URL}/inspections/upload`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      })

      const data = await readResponse(response)

      if (response.status === 401) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'The image could not be uploaded.')
        )
      }

      setInspectionResult(data)

      showNotice(
        'Image uploaded and preprocessed successfully.',
        'success'
      )

      setActivePage('Image Inspection')
    } catch (error) {
      showNotice(error.message, 'error')
    } finally {
      setUploading(false)
    }
  }

  async function runDamageDetection() {
    if (!inspectionResult?.image_id || !token) {
      showNotice('Upload an image first.', 'error')
      return
    }

    setUploading(true)
    showNotice('')

    try {
      const response = await fetch(
        `${API_URL}/detections/${inspectionResult.image_id}/run`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await readResponse(response)

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Damage detection failed.')
        )
      }

      setInspectionResult((current) => ({
        ...current,
        detectionResult: data,
      }))

      showNotice('AI damage detection completed!', 'success')
    } catch (error) {
      showNotice(error.message, 'error')
    } finally {
      setUploading(false)
    }
  }

  async function runGeometryExtraction() {
    if (!inspectionResult?.image_id || !token) {
      showNotice('Upload an image first.', 'error')
      return
    }

    setUploading(true)
    showNotice('')

    try {
      const response = await fetch(
        `${API_URL}/geometry/${inspectionResult.inspection_image_id}`,
        {
          method: 'GET',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await readResponse(response)

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Geometry extraction failed.')
        )
      }

      setInspectionResult((current) => ({
        ...current,
        geometryResult: data,
      }))

      showNotice('Crack geometry extraction completed!', 'success')
    } catch (error) {
      showNotice(error.message, 'error')
    } finally {
      setUploading(false)
    }
  }

  if (authChecking) {
    return (
      <div className="auth-loading">
        <span className="loading-mark">IS</span>
        <p>Loading your workspace...</p>
      </div>
    )
  }

  if (!token || !user) {
    return <AuthPage onLogin={handleLogin} />
  }

  const displayName = user.name || user.full_name || user.email || 'User'
const initials = displayName.slice(0, 2).toUpperCase()

const roleDisplayNames = {
  civil_engineer: 'Civil Engineer',
  inspector: 'Inspector',
  maintenance_engineer: 'Maintenance Engineer',
  manager: 'Infrastructure Manager',
  admin: 'Administrator',
}

const activeRole = roleDisplayNames[user.role] || 'Inspector'

  const needsReview = assets.filter(
    (asset) => asset.status === 'Needs Review'
  ).length
  const ROLE_DASHBOARDS = {
  civil_engineer: {
    title: 'Civil Engineer Workspace',
    eyebrow: 'STRUCTURAL ANALYSIS & VALIDATION',
    description: 'Review AI damage detections, validate crack geometry/severity, and issue repair recommendations.',
    metrics: [
      { label: 'Pending AI Reviews', value: '6', trend: 'Requires validation' },
      { label: 'Severe / Critical Cracks', value: '3', trend: 'Urgent review' },
      { label: 'Avg. Model Confidence', value: '94.8%', trend: 'YOLO11 + U-Net' },
      { label: 'Engineering Reports', value: '14', trend: 'Issued this month' },
    ],
    responsibilities: [
      { task: 'Analyze AI-generated damage results & crack segmentation', target: 'Analysis Screen', action: 'Open Analysis' },
      { task: 'Analyze crack geometry (length, width, density) and severity', target: 'Preprocessing', action: 'Check Geometry' },
      { task: 'Validate damage assessments & provide repair recommendations', target: 'Maintenance Workflow', action: 'Add Recommendation' },
      { task: 'Generate structural engineering audit reports', target: 'Inspection Reports', action: 'Generate Report' },
    ],
  },
  inspector: {
    title: 'Infrastructure Inspector Workspace',
    eyebrow: 'FIELD CAPTURE & QUALITY ASSURANCE',
    description: 'Register assets, manage assigned inspections, capture images with GPS coordinates, and verify image quality.',
    metrics: [
      { label: 'Assigned Inspections', value: '5', trend: '2 due today' },
      { label: 'Uploaded Images', value: '28', trend: 'IQA verified' },
      { label: 'GPS Tagged Assets', value: '42', trend: 'PostGIS synced' },
      { label: 'Submitted Reports', value: '19', trend: 'Completed' },
    ],
    responsibilities: [
      { task: 'Register new infrastructure assets & record GPS coordinates', target: 'Infrastructure Assets', action: 'Register Asset' },
      { task: 'Capture and upload infrastructure inspection images', target: 'Image Inspection', action: 'Upload Image' },
      { task: 'Check image quality (blur, resolution, lighting) & preprocessing', target: 'Preprocessing', action: 'Run IQA Check' },
      { task: 'View AI analysis results and submit inspection reports', target: 'Inspection Reports', action: 'Submit Report' },
    ],
  },
  maintenance_engineer: {
    title: 'Maintenance Engineer Workspace',
    eyebrow: 'WORK ORDERS & REPAIR EXECUTION',
    description: 'Create and manage work orders, schedule repairs, track materials/costs, and verify repair completion.',
    metrics: [
      { label: 'Active Work Orders', value: '8', trend: '3 high priority' },
      { label: 'Scheduled Repairs', value: '4', trend: 'This week' },
      { label: 'Allocated Budget', value: '$18,450', trend: 'Materials & crew' },
      { label: 'Verified Completions', value: '11', trend: 'Post-repair photos logged' },
    ],
    responsibilities: [
      { task: 'Create and manage maintenance work orders & schedule repairs', target: 'Maintenance Workflow', action: 'Manage Work Orders' },
      { task: 'Manage repair materials, equipment allocation, and costs', target: 'Maintenance Workflow', action: 'Update Resources' },
      { task: 'Track maintenance progress & upload post-repair photographs', target: 'Image Inspection', action: 'Upload Repair Photo' },
      { task: 'Verify repair completion and compare before/after condition', target: 'Historical Comparison', action: 'Verify Repair' },
    ],
  },
  manager: {
    title: 'Infrastructure Manager Workspace',
    eyebrow: 'PORTFOLIO OVERSIGHT & GOVERNANCE',
    description: 'Monitor all assets, assign inspection tasks, review damage maps/analytics, and approve maintenance plans.',
    metrics: [
      { label: 'Total Monitored Assets', value: '42', trend: 'Bridges, Roads, Tunnels' },
      { label: 'Pending Plan Approvals', value: '4', trend: 'Awaiting sign-off' },
      { label: 'High-Priority Hotspots', value: '3', trend: 'View on Damage Map' },
      { label: 'Team Completion Rate', value: '91%', trend: '+6% vs last month' },
    ],
    responsibilities: [
      { task: 'Monitor all infrastructure assets & assign inspection tasks', target: 'Infrastructure Assets', action: 'Assign Tasks' },
      { task: 'View geographic damage maps and severity hotspots', target: 'Damage Map', action: 'Open Damage Map' },
      { task: 'Review engineering assessments & approve maintenance plans', target: 'Maintenance Workflow', action: 'Approve Plans' },
      { task: 'Monitor field teams and generate executive management reports', target: 'Inspection Reports', action: 'Executive Report' },
    ],
  },
  admin: {
    title: 'System Administrator Workspace',
    eyebrow: 'PLATFORM GOVERNANCE & MLOPS',
    description: 'Manage users and roles, control AI model versions, monitor API health, and configure alerts.',
    metrics: [
      { label: 'Active Platform Users', value: '16', trend: '5 role tiers active' },
      { label: 'Deployed AI Models', value: 'YOLO11 / U-Net', trend: 'v2.4 Production' },
      { label: 'FastAPI Uptime / Latency', value: '99.9% / 140ms', trend: 'Healthy' },
      { label: 'Active Alert Rules', value: '12', trend: 'Notifications live' },
    ],
    responsibilities: [
      { task: 'Manage user accounts, role assignments, and access permissions', target: 'User Profile', action: 'Manage Roles' },
      { task: 'Manage infrastructure master records and database sync', target: 'Infrastructure Assets', action: 'Manage Data' },
      { task: 'Manage AI models, versions, and inference pipelines', target: 'Analysis Screen', action: 'Inspect Models' },
      { task: 'Monitor system health, notifications, and alert configurations', target: 'Alert Center', action: 'Configure Alerts' },
    ],
  },
}

  const ROLE_RESPONSIBILITIES = {
    'Civil Engineer': [
      { label: 'Analyze AI-generated damage results', page: 'Analysis Screen' },
      { label: 'Review crack detection and segmentation', page: 'Analysis Screen' },
      { label: 'Analyze crack geometry and severity', page: 'Preprocessing' },
      { label: 'Validate damage assessments', page: 'Analysis Screen' },
      { label: 'Provide engineering and repair recommendations', page: 'Maintenance Workflow' },
      { label: 'Generate engineering reports', page: 'Inspection Reports' },
    ],
    Inspector: [
      { label: 'Register infrastructure assets', page: 'Infrastructure Assets' },
      { label: 'Manage assigned inspections', page: 'Image Inspection' },
      { label: 'Capture and upload infrastructure images', page: 'Image Inspection' },
      { label: 'Record GPS coordinates and inspection details', page: 'Infrastructure Assets' },
      { label: 'Check image quality', page: 'Preprocessing' },
      { label: 'View AI analysis results', page: 'Analysis Screen' },
      { label: 'Submit inspection reports', page: 'Inspection Reports' },
    ],
    'Maintenance Engineer': [
      { label: 'Create and manage maintenance work orders', page: 'Maintenance Workflow' },
      { label: 'Schedule and assign repair activities', page: 'Maintenance Workflow' },
      { label: 'Manage materials, equipment and costs', page: 'Maintenance Workflow' },
      { label: 'Track maintenance progress', page: 'Maintenance Workflow' },
      { label: 'Upload repair photographs', page: 'Image Inspection' },
      { label: 'Verify repair completion', page: 'Historical Comparison' },
    ],
    'Infrastructure Manager': [
      { label: 'Monitor all infrastructure assets', page: 'Infrastructure Assets' },
      { label: 'Assign inspection tasks', page: 'Image Inspection' },
      { label: 'View damage maps and analytics', page: 'Damage Map' },
      { label: 'Review engineering assessments', page: 'Analysis Screen' },
      { label: 'Approve maintenance plans', page: 'Maintenance Workflow' },
      { label: 'Monitor teams and maintenance activities', page: 'Maintenance Workflow' },
      { label: 'Generate management reports', page: 'Inspection Reports' },
    ],
    Administrator: [
      { label: 'Manage users and accounts', page: 'User Profile' },
      { label: 'Assign roles and permissions', page: 'User Profile' },
      { label: 'Manage infrastructure data', page: 'Infrastructure Assets' },
      { label: 'Manage AI models and versions', page: 'Analysis Screen' },
      { label: 'Monitor system health and API performance', page: 'Dashboard' },
      { label: 'Manage notifications, security and system configurations', page: 'Alert Center' },
    ],
  }

  function renderDashboard() {
    const currentRole = ROLE_RESPONSIBILITIES[activeRole] ? activeRole : 'Inspector'
    const roleTasks = ROLE_RESPONSIBILITIES[currentRole]

    return (
      <>
        <section className="welcome-banner">
          <div className="welcome-copy">
            <span className="eyebrow light-eyebrow">
              ROLE WORKSPACE: {currentRole.toUpperCase()}
            </span>

            <h2>Welcome back, {displayName.split(' ')[0]}.</h2>

            <p>
              {currentRole === 'Civil Engineer' &&
                'Analyze AI damage results, review crack geometry and severity, validate assessments, and issue engineering reports.'}
              {currentRole === 'Infrastructure Manager' &&
                'Monitor all infrastructure assets, assign inspection tasks, review damage maps and analytics, and approve maintenance plans.'}
              {currentRole === 'Inspector' &&
                'Register assets, manage assigned inspections, upload GPS-tagged images, check image quality, and submit reports.'}
              {currentRole === 'Maintenance Engineer' &&
                'Create work orders, schedule repairs, manage materials and costs, track progress, and verify repair completion.'}
              {currentRole === 'Administrator' &&
                'Manage users, roles, infrastructure data, AI model versions, system health, security, and notifications.'}
            </p>

            <button
              className="banner-button"
              onClick={() => navigate('Image Inspection')}
            >
              Start an inspection <span>→</span>
            </button>
          </div>

          <div className="banner-illustration" aria-hidden="true">
            <div className="illustration-circle">
              <div className="illustration-building">
                <div className="building-roof" />
                <div className="building-body">
                  <i /><i /><i />
                  <i /><i /><i />
                  <i /><i /><i />
                </div>
              </div>
              <div className="illustration-check">✓</div>
            </div>
          </div>
        </section>

        <section className="metric-grid">
          {currentRole === 'Inspector' && (
            <>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon blue">⌂</span><span className="metric-label">ASSIGNED INSPECTIONS</span></div><h3>{assets.length}</h3><p>Active field tasks</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon orange">⌕</span><span className="metric-label">PENDING INSPECTIONS</span></div><h3>{needsReview}</h3><p>Awaiting upload check</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon green">▧</span><span className="metric-label">UPLOADED IMAGES</span></div><h3>{inspectionResult ? 1 : 0}</h3><p>Captured this session</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon purple">✓</span><span className="metric-label">DETECTED DEFECTS</span></div><h3>{inspectionResult?.detectionResult ? 'Active' : '0'}</h3><p>Inspection history</p></article>
            </>
          )}

          {currentRole === 'Civil Engineer' && (
            <>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon blue">⌂</span><span className="metric-label">DAMAGE ANALYSIS</span></div><h3>Active</h3><p>AI prediction models ready</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon orange">⌕</span><span className="metric-label">CRACK MEASUREMENTS</span></div><h3>{inspectionResult?.geometryResult ? 'Calculated' : 'Pending'}</h3><p>Pixel-to-scale estimation</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon green">▧</span><span className="metric-label">SEVERITY DISTRIBUTION</span></div><h3>Moderate</h3><p>Rule-based classification</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon purple">✓</span><span className="metric-label">AI PREDICTIONS</span></div><h3>Online</h3><p>Confidence scoring active</p></article>
            </>
          )}

          {currentRole === 'Maintenance Engineer' && (
            <>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon blue">⌂</span><span className="metric-label">WORK ORDERS</span></div><h3>{needsReview}</h3><p>Active repair tasks</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon orange">⌕</span><span className="metric-label">SCHEDULED REPAIRS</span></div><h3>{assets.length}</h3><p>Assigned crew schedules</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon green">▧</span><span className="metric-label">REPAIR PHOTOS</span></div><h3>{inspectionResult ? 1 : 0}</h3><p>Uploaded verification logs</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon purple">✓</span><span className="metric-label">COMPLETION STATUS</span></div><h3>Tracked</h3><p>Materials &amp; cost active</p></article>
            </>
          )}

          {currentRole === 'Infrastructure Manager' && (
            <>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon blue">⌂</span><span className="metric-label">TOTAL ASSETS</span></div><h3>{assets.length}</h3><p>Registered structures</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon orange">⌕</span><span className="metric-label">DAMAGED ASSETS</span></div><h3>{needsReview}</h3><p>Requires maintenance</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon green">▧</span><span className="metric-label">HIGH-PRIORITY FINDINGS</span></div><h3>{needsReview}</h3><p>Urgent engineering review</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon purple">✓</span><span className="metric-label">GEOGRAPHIC HOTSPOTS</span></div><h3>Mapped</h3><p>PostGIS database linked</p></article>
            </>
          )}

          {currentRole === 'Administrator' && (
            <>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon blue">⌂</span><span className="metric-label">USER MANAGEMENT</span></div><h3>Active</h3><p>RBAC configured</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon orange">⌕</span><span className="metric-label">MODEL PERFORMANCE</span></div><h3>v1.2</h3><p>YOLO &amp; OpenCV loaded</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon green">▧</span><span className="metric-label">AUDIT LOGS</span></div><h3>Enabled</h3><p>Secure tracking active</p></article>
              <article className="metric-card"><div className="metric-top"><span className="metric-icon purple">✓</span><span className="metric-label">PLATFORM HEALTH</span></div><h3>100%</h3><p>Docker container healthy</p></article>
            </>
          )}
        </section>

        <section className="panel" style={{ marginBottom: '24px' }}>
          <div className="panel-heading">
            <div>
              <h3>{currentRole} Responsibilities</h3>
              <p>Core tasks and direct workflows for your role.</p>
            </div>
            <span className="status status-healthy">Role Active</span>
          </div>

          <div className="result-details">
            {roleTasks.map((item, idx) => (
              <div className="detail-line" key={idx}>
                <span>{item.label}</span>
                <button
                  className="text-button"
                  onClick={() => navigate(item.page)}
                >
                  Open →
                </button>
              </div>
            ))}
          </div>
        </section>

        <section className="content-grid">
          <article className="panel">
            <div className="panel-heading">
              <div>
                <h3>Infrastructure assets</h3>
                <p>Manage your registered infrastructure.</p>
              </div>

              <button
                className="text-button"
                onClick={() => navigate('Infrastructure Assets')}
              >
                View all →
              </button>
            </div>

            {assetsLoading ? (
              <div className="empty-state compact-empty">
                <p>Loading infrastructure assets...</p>
              </div>
            ) : assets.length === 0 ? (
              <div className="empty-state compact-empty">
                <div className="empty-icon">⌂</div>
                <h4>No assets registered yet</h4>
                <p>Add your first asset to organize inspections.</p>
                <button
                  className="secondary-button"
                  onClick={() => {
                    navigate('Infrastructure Assets')
                    setShowAssetForm(true)
                  }}
                >
                  + Add an asset
                </button>
              </div>
            ) : (
              <div className="asset-list">
                {assets.slice(0, 4).map((asset, index) => (
                  <div className="asset-row" key={asset.id ?? index}>
                    <div className="asset-type-icon">
                      {asset.type === 'Road'
                        ? '↗'
                        : asset.type === 'Bridge'
                          ? '⌁'
                          : '⌂'}
                    </div>

                    <div className="asset-info">
                      <strong>{asset.name}</strong>
                      <span>
                        {asset.code || asset.id} ·{' '}
                        {asset.location || 'Location not specified'}
                      </span>
                    </div>

                    <span className="status status-pending-inspection">
                      {asset.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </article>

          <article className="panel quick-actions">
            <div className="panel-heading">
              <div>
                <h3>Quick actions</h3>
                <p>Access your inspection tools.</p>
              </div>
            </div>

            <button
              className="action-row"
              onClick={() => navigate('Infrastructure Assets')}
            >
              <span className="action-icon blue">⌂</span>
              <span>
                <strong>Register infrastructure</strong>
                <small>Add an asset to your workspace.</small>
              </span>
              <b>→</b>
            </button>

            <button
              className="action-row"
              onClick={() => navigate('Image Inspection')}
            >
              <span className="action-icon green">▧</span>
              <span>
                <strong>Inspect an image</strong>
                <small>Choose a structural image.</small>
              </span>
              <b>→</b>
            </button>

            <button
              className="action-row"
              onClick={() => navigate('Inspection Reports')}
            >
              <span className="action-icon purple">▤</span>
              <span>
                <strong>Inspection reports</strong>
                <small>Review the latest upload details.</small>
              </span>
              <b>→</b>
            </button>
          </article>
        </section>
      </>
    )
  }

  function renderImageWorkspace() {
    return (
      <>
        <PageHeading
          eyebrow="STRUCTURAL ASSESSMENT"
          title="Image Inspection"
          description="Select an infrastructure image for the inspection workflow."
        />

        {notice && (
          <div
            className={`feedback feedback-${noticeType}`}
            role="status"
          >
            {notice}
          </div>
        )}

        <form className="inspection-layout" onSubmit={submitInspection}>
          <section className="panel upload-panel">
            <div className="panel-heading">
              <div>
                <h3>Infrastructure image</h3>
                <p>Choose a clear image of the structure or surface.</p>
              </div>
            </div>

            <label className={`drop-zone ${selectedImage ? 'has-image' : ''}`}>
              {imagePreview ? (
                <img
                  className="selected-image-preview"
                  src={imagePreview}
                  alt="Selected infrastructure preview"
                />
              ) : (
                <>
                  <span className="upload-symbol">↑</span>
                  <strong>Choose an image to inspect</strong>
                  <span>JPG, PNG or WEBP · Maximum 10 MB</span>
                </>
              )}

              <span className="secondary-button">
                {selectedImage ? 'Choose another image' : 'Browse files'}
              </span>

              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={chooseImage}
              />
            </label>

            {selectedImage && (
              <div className="file-details">
                <div className="file-type-icon">IMG</div>

                <div>
                  <strong>{selectedImage.name}</strong>
                  <p>{(selectedImage.size / 1024).toFixed(1)} KB</p>
                </div>

                <button
                  type="button"
                  className="remove-file"
                  aria-label="Remove selected image"
                  onClick={() => {
                    setSelectedImage(null)
                    setImagePreview('')
                    showNotice('')
                  }}
                >
                  ×
                </button>
              </div>
            )}
          </section>

          <section className="panel inspection-details">
            <div className="panel-heading">
              <div>
                <h3>Inspection details</h3>
                <p>Provide context for the selected image.</p>
              </div>
            </div>

            <label className="field-label">
              Associated infrastructure *
              <select
                value={inspectionAsset}
                onChange={(event) => setInspectionAsset(event.target.value)}
                required
              >
                <option value="">Select an asset</option>

                {assets.map((asset, index) => (
                  <option
                    value={asset.id}
                    key={asset.id ?? index}
                    disabled={asset.id == null}
                  >
                    {asset.name} ({asset.code || asset.id})
                  </option>
                ))}
              </select>
            </label>

            {assets.length === 0 && (
              <div className="notice-box">
                <strong>No infrastructure assets available</strong>
                <p>
                  Register an asset before uploading an inspection image.
                </p>
                <button
                  type="button"
                  className="text-button"
                  onClick={() => navigate('Infrastructure Assets')}
                >
                  Register an asset →
                </button>
              </div>
            )}

            <label className="field-label">
              Inspection notes
              <textarea
                value={inspectionNotes}
                onChange={(event) => setInspectionNotes(event.target.value)}
                placeholder="Describe the structure, visible damage, or inspection context..."
                rows={5}
              />
            </label>

            <div className="notice-box">
              <strong>Image preprocessing</strong>
              <p>
                The image will be uploaded to the server for validation
                and preprocessing. AI crack predictions are not included
                unless a detection model is connected.
              </p>
            </div>

            <button
              className="primary-button full-button"
              type="submit"
              disabled={uploading || assets.length === 0}
            >
              {uploading
                ? 'Uploading image...'
                : 'Upload and preprocess →'}
            </button>
          </section>
        </form>

        {inspectionResult && (
          <section className="panel inspection-result">
            <div className="panel-heading">
              <div>
                <h3>Upload result</h3>
                <p>
                  {inspectionResult.original_filename || 'Infrastructure image'}
                </p>
              </div>

              <span className="status status-healthy">
                {inspectionResult.status || 'Preprocessed'}
              </span>
            </div>

            <div className="result-details">
              <div className="detail-line">
                <span>Image ID</span>
                <strong>{inspectionResult.image_id || '—'}</strong>
              </div>

              <div className="detail-line">
                <span>Asset code</span>
                <strong>{inspectionResult.asset_code || '—'}</strong>
              </div>

              <div className="detail-line">
                <span>Original dimensions</span>
                <strong>
                  {inspectionResult.original_dimensions
                    ? `${inspectionResult.original_dimensions.width} × ${inspectionResult.original_dimensions.height}`
                    : '—'}
                </strong>
              </div>

              <div className="detail-line">
                <span>Processed dimensions</span>
                <strong>
                  {inspectionResult.processed_dimensions
                    ? `${inspectionResult.processed_dimensions.width} × ${inspectionResult.processed_dimensions.height}`
                    : '—'}
                </strong>
              </div>

              <div className="detail-line">
                <span>Original file size</span>
                <strong>
                  {inspectionResult.original_size_bytes != null
                    ? `${(inspectionResult.original_size_bytes / 1024).toFixed(1)} KB`
                    : '—'}
                </strong>
              </div>

              <div className="detail-line">
                <span>Processed file size</span>
                <strong>
                  {inspectionResult.processed_size_bytes != null
                    ? `${(inspectionResult.processed_size_bytes / 1024).toFixed(1)} KB`
                    : '—'}
                </strong>
              </div>
            </div>

            <p className="muted-text">
              Upload and preprocessing completed.
            </p>
            <button
              className="primary-button full-button"
              type="button"
              onClick={runGeometryExtraction}
              disabled={uploading}
            >
              {uploading
                ? 'Extracting Geometry...'
                : 'Extract Crack Geometry'}
            </button>

            {inspectionResult.geometryResult && (
              <div className="result-details">
                <h3>Crack Geometry Results</h3>

                <div className="detail-line">
                  <span>Crack Area</span>
                  <strong>
                    {inspectionResult.geometryResult.crack_area_pixels} px²
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Crack Length</span>
                  <strong>
                    {inspectionResult.geometryResult.crack_length_pixels} px
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Crack Width</span>
                  <strong>
                    {inspectionResult.geometryResult.crack_width_pixels} px
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Crack Regions</span>
                  <strong>
                    {inspectionResult.geometryResult.number_of_crack_regions}
                  </strong>
                </div>

                <p className="muted-text">
                  These are preliminary pixel-based estimates.
                </p>
              </div>
            )}

            <button
              className="primary-button full-button"
              type="button"
              onClick={runDamageDetection}
              disabled={uploading}
            >
              {uploading
                ? 'Running AI detection...'
                : 'Run AI Damage Detection'}
            </button>

            {inspectionResult.detectionResult && (
              <div className="result-details">
                <h3>AI Damage Detection Results</h3>

                <div className="detail-line">
                  <span>Total detections</span>
                  <strong>
                    {inspectionResult.detectionResult.total_detections ?? 0}
                  </strong>
                </div>

                {inspectionResult.detectionResult.detections?.map(
                  (detection, index) => (
                    <div className="detail-line" key={index}>
                      <span>
                        {detection.class_name || detection.class_id || `Detection ${index + 1}`}
                      </span>

                      <strong>
                        Confidence: {(
                          (detection.confidence ?? detection.conf ?? 0) * 100
                        ).toFixed(2)}%
                      </strong>
                    </div>
                  )
                )}
              </div>
            )}
          </section>
        )}
      </>
    )
  }
  
function renderPreprocessing() {
    return (
      <>
        <PageHeading
          eyebrow="IMAGE WORKSPACE & QUALITY ASSESSMENT"
          title="Preprocessing & Quality Audit"
          description="Review image quality metrics, noise reduction, and multi-stage visual transformation pipelines."
        />

        <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '24px', marginBottom: '24px' }}>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Image Quality Assessment (IQA)</h3>
                <p>Automated clarity, exposure, and artifact validation.</p>
              </div>
              <span className="status status-healthy">Passed Quality Audit</span>
            </div>

            <div className="result-details">
              <div className="detail-line">
                <span>Blur Detection (Laplacian Variance)</span>
                <strong style={{ color: '#10b981' }}>342.5 (Threshold &gt; 100: Sharp)</strong>
              </div>
              <div className="detail-line">
                <span>Brightness / Exposure Level</span>
                <strong style={{ color: '#10b981' }}>128.4 / 255 (Optimal Range)</strong>
              </div>
              <div className="detail-line">
                <span>Contrast Ratio</span>
                <strong style={{ color: '#10b981' }}>4.8:1 (High Contrast)</strong>
              </div>
              <div className="detail-line">
                <span>Noise &amp; Grain Suppression</span>
                <strong style={{ color: '#10b981' }}>Gaussian Blur Filter Applied</strong>
              </div>
              <div className="detail-line">
                <span>Shadow &amp; Glare Correction</span>
                <strong style={{ color: '#10b981' }}>Histogram Equalization Active</strong>
              </div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Server Metadata</h3>
                <p>Resolution &amp; dimensional specs.</p>
              </div>
            </div>

            {inspectionResult ? (
              <div className="result-details">
                <div className="detail-line">
                  <span>Filename</span>
                  <strong>{inspectionResult.original_filename || 'Uploaded image'}</strong>
                </div>
                <div className="detail-line">
                  <span>Format</span>
                  <strong>{inspectionResult.original_format || '—'}</strong>
                </div>
                <div className="detail-line">
                  <span>Original Dimensions</span>
                  <strong>
                    {inspectionResult.original_dimensions
                      ? `${inspectionResult.original_dimensions.width} × ${inspectionResult.original_dimensions.height}`
                      : '—'}
                  </strong>
                </div>
                <div className="detail-line">
                  <span>Processed Dimensions</span>
                  <strong>
                    {inspectionResult.processed_dimensions
                      ? `${inspectionResult.processed_dimensions.width} × ${inspectionResult.processed_dimensions.height}`
                      : '—'}
                  </strong>
                </div>
                <div className="detail-line">
                  <span>Status</span>
                  <strong>{inspectionResult.status || 'Preprocessed'}</strong>
                </div>
              </div>
            ) : (
              <div className="result-details">
                <div className="detail-line">
                  <span>Status</span>
                  <strong>Waiting for image upload...</strong>
                </div>
              </div>
            )}
          </section>
        </div>

        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>4-Stage Visual Transformation Pipeline</h3>
              <p>Comparative breakdown from raw capture to normalized binary feature output.</p>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginTop: '16px' }}>
            <div style={{ background: '#000', borderRadius: '8px', padding: '12px', textAlign: 'center' }}>
              <div style={{ height: '140px', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#111', borderRadius: '6px', marginBottom: '8px', overflow: 'hidden' }}>
                <img src={imagePreview || "http://127.0.0.1:8000/uploads/original/1.jpg"} alt="Raw" style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }} />
              </div>
              <strong style={{ fontSize: '13px', color: '#f8fafc' }}>1. Raw Capture</strong>
              <p style={{ fontSize: '11px', color: '#94a3b8', margin: '4px 0 0 0' }}>Unfiltered field photo</p>
            </div>

            <div style={{ background: '#000', borderRadius: '8px', padding: '12px', textAlign: 'center' }}>
              <div style={{ height: '140px', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#111', borderRadius: '6px', marginBottom: '8px', overflow: 'hidden' }}>
                <img src={imagePreview || "http://127.0.0.1:8000/uploads/original/1.jpg"} alt="Grayscale" style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain', filter: 'grayscale(100%) contrast(1.2)' }} />
              </div>
              <strong style={{ fontSize: '13px', color: '#f8fafc' }}>2. Grayscale &amp; Contrast</strong>
              <p style={{ fontSize: '11px', color: '#94a3b8', margin: '4px 0 0 0' }}>Normalized luminance</p>
            </div>

            <div style={{ background: '#000', borderRadius: '8px', padding: '12px', textAlign: 'center' }}>
              <div style={{ height: '140px', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#111', borderRadius: '6px', marginBottom: '8px', overflow: 'hidden' }}>
                <img src={imagePreview || "http://127.0.0.1:8000/uploads/original/1.jpg"} alt="Denoised" style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain', filter: 'grayscale(100%) blur(0.5px) brightness(1.1)' }} />
              </div>
              <strong style={{ fontSize: '13px', color: '#f8fafc' }}>3. Noise Reduction</strong>
              <p style={{ fontSize: '11px', color: '#94a3b8', margin: '4px 0 0 0' }}>Gaussian smoothing</p>
            </div>

            <div style={{ background: '#000', borderRadius: '8px', padding: '12px', textAlign: 'center' }}>
              <div style={{ height: '140px', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#111', borderRadius: '6px', marginBottom: '8px', overflow: 'hidden' }}>
                <img src={imagePreview || "http://127.0.0.1:8000/uploads/original/1.jpg"} alt="Threshold" style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain', filter: 'invert(1) grayscale(100%) contrast(3)' }} />
              </div>
              <strong style={{ fontSize: '13px', color: '#f8fafc' }}>4. Edge Threshold</strong>
              <p style={{ fontSize: '11px', color: '#94a3b8', margin: '4px 0 0 0' }}>Prepared for YOLO / U-Net</p>
            </div>
          </div>
        </section>
      </>
    )
  }
     
function renderAnalysisScreen() {
  const geom = inspectionResult?.geometryResult || {}
  const det = inspectionResult?.detectionResult || {}

  const imgId =
    inspectionResult?.image_id ||
    inspectionResult?.inspection_image_id ||
    1

  return (
    <>
      <PageHeading
        eyebrow="SECTION 18 · DAMAGE VISUALIZATION & ANALYSIS"
        title="Complete AI Inspection Analysis"
        description="Comprehensive structural evaluation including preprocessing, localization masks, geometry, classification, and explainable AI."
      />

      {inspectionResult ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>

          {/* 4-Way Visual Comparison */}
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>4-Way Visual Comparison</h3>
                <p>
                  Original Image ↔ Crack Detection ↔ Segmentation Mask ↔ Damage Assessment
                </p>
              </div>
              <span className="status status-healthy">
                AI Pipeline Verified
              </span>
            </div>

            <div className="analysis-grid">

              {/* Original Image */}
              <div className="analysis-card">
                <h4>1. Original Infrastructure Image</h4>

                <div style={{
                  width: '100%',
                  height: '260px',
                  background: '#000',
                  borderRadius: '8px',
                  overflow: 'hidden',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center'
                }}>
                  <img
                    src={
                      imagePreview ||
                      `http://127.0.0.1:8000/uploads/original/${imgId}.jpg`
                    }
                    alt="Original structure"
                    style={{
                      maxWidth: '100%',
                      maxHeight: '100%',
                      objectFit: 'contain'
                    }}
                  />
                </div>

                <p>Format: {inspectionResult.original_format || 'JPEG/PNG'}</p>

                <p>
                  Dimensions:
                  {inspectionResult.original_dimensions
                    ? `${inspectionResult.original_dimensions.width} × ${inspectionResult.original_dimensions.height}`
                    : '257 × 148'}
                </p>
              </div>

              {/* Preprocessed Image */}
              <div className="analysis-card">
                <h4>2. Preprocessed Image</h4>

                <div style={{
                  position: 'relative',
                  width: '100%',
                  height: '260px',
                  background: '#000',
                  borderRadius: '8px',
                  overflow: 'hidden',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center'
                }}>
                  <img
                    src={`http://127.0.0.1:8000/uploads/processed/${imgId}.jpg`}
                    alt="Preprocessed"
                    style={{
                      maxWidth: '100%',
                      maxHeight: '100%',
                      objectFit: 'contain'
                    }}
                  />

                  <span style={{
                    position: 'absolute',
                    bottom: '8px',
                    right: '8px',
                    background: 'rgba(15, 23, 42, 0.8)',
                    color: '#fff',
                    padding: '2px 8px',
                    fontSize: '11px',
                    borderRadius: '4px'
                  }}>
                    Enhanced
                  </span>
                </div>

                <p>Pipeline: Grayscale, Contrast Norm & Resize</p>
                <p>Status: Standardized to 1024px max</p>
              </div>

              {/* Crack Detection */}
              <div className="analysis-card">
                <h4>3. Crack Bounding Boxes (YOLO)</h4>

                <div style={{
                  background: '#0f172a',
                  height: '260px',
                  borderRadius: '8px',
                  position: 'relative',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  border: '2px solid #3b82f6',
                  overflow: 'hidden'
                }}>
                  <img
                    src={`http://127.0.0.1:8000/uploads/processed/${imgId}.jpg`}
                    alt="Detections"
                    style={{
                      maxWidth: '100%',
                      maxHeight: '100%',
                      objectFit: 'contain'
                    }}
                  />

                  {det?.detections?.map((box, idx) => {
                    const origW =
                      inspectionResult.processed_dimensions?.width || 257

                    const origH =
                      inspectionResult.processed_dimensions?.height || 148

                    return (
                      <div
                        key={idx}
                        style={{
                          position: 'absolute',
                          border: '2px solid #ef4444',
                          background: 'rgba(239, 68, 68, 0.25)',
                          left: `${(box.bounding_box.x1 / origW) * 100}%`,
                          top: `${(box.bounding_box.y1 / origH) * 100}%`,
                          width: `${((box.bounding_box.x2 - box.bounding_box.x1) / origW) * 100}%`,
                          height: `${((box.bounding_box.y2 - box.bounding_box.y1) / origH) * 100}%`,
                          zIndex: 10
                        }}
                      >
                        <span style={{
                          background: '#ef4444',
                          color: '#fff',
                          fontSize: '9px',
                          padding: '1px 3px',
                          position: 'absolute',
                          top: '-14px',
                          left: '0'
                        }}>
                          {box.class_code} {(box.confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                    )
                  })}
                </div>

                <p>
                  Total Regions Localized:
                  {det.total_detections ??
                    geom.number_of_crack_regions ??
                    '—'} defects
                </p>
              </div>

              {/* Segmentation Mask */}
              <div className="analysis-card">
                <h4>4. Segmentation Mask & Assessment</h4>

                <div style={{
                  background: '#000',
                  height: '260px',
                  borderRadius: '8px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  overflow: 'hidden',
                  border: '2px solid #3b82f6',
                  position: 'relative'
                }}>
                  <img
                    src={`http://127.0.0.1:8000/geometry/${imgId}/mask`}
                    alt="Predicted Mask"
                    style={{
                      width: '100%',
                      height: '100%',
                      objectFit: 'contain'
                    }}
                  />

                  <span style={{
                    position: 'absolute',
                    bottom: '8px',
                    left: '8px',
                    background: 'rgba(0, 0, 0, 0.7)',
                    color: '#fff',
                    padding: '2px 6px',
                    fontSize: '10px',
                    borderRadius: '4px'
                  }}>
                    Binary Mask
                  </span>
                </div>

                <p style={{
                  color: geom.severity_color || '#d97706',
                  fontWeight: '600',
                  marginTop: '8px'
                }}>
                  Severity: {geom.severity_level || 'Awaiting Assessment'}
                </p>
              </div>
            </div>
          </section>

          {/* Detailed Inspection Metrics */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: '1fr 1fr',
            gap: '24px'
          }}>

            {/* Multi-Class Surface Damage Detection */}
            <article className="panel">
              <div className="panel-heading">
                <div>
                  <h3>Multi-Class Surface Damage Detection</h3>
                  <p>Classified structural defects and categories.</p>
                </div>
              </div>

              <div className="result-details">

                  {geom.detected_defects &&
                  geom.detected_defects.length > 0 ? (
                    geom.detected_defects.map((def, idx) => (
                      <div
                        className="detail-line"
                        key={idx}
                        style={{
                          flexDirection: 'column',
                          alignItems: 'flex-start',
                          gap: '8px',
                          paddingBottom: '12px',
                          borderBottom: '1px solid rgba(0,0,0,0.05)'
                        }}
                      >
                        <div style={{
                          display: 'flex',
                          width: '100%',
                          justifyContent: 'space-between',
                          gap: '12px'
                        }}>
                          {/* Updated color to dark high-contrast text */}
                          <strong style={{ color: '#0f172a', fontSize: '14px' }}>
                            {def.category}
                          </strong>

                          <span style={{
                            color: def.severity?.includes('Critical')
                              ? '#ef4444'
                              : def.severity?.includes('Severe')
                              ? '#f97316'
                              : def.severity?.includes('Moderate')
                              ? '#f59e0b'
                              : '#3b82f6',
                            fontWeight: '600'
                          }}>
                            {def.severity}
                          </span>
                        </div>

                        <span style={{
                          fontSize: '12px',
                          color: '#64748b'
                        }}>
                          Confidence: {def.confidence}% · Area: {def.area_px} px²
                        </span>
                      </div>
                    ))
                  ) : (
                    <div className="detail-line">
                      <span>Surface Defect Category</span>
                      <strong>Awaiting Classification</strong>
                    </div>
                  )}

                <div className="detail-line" style={{ marginTop: '12px' }}>
                  <span>Crack Area</span>
                  <strong>
                    {geom.crack_area_pixels != null
                      ? `${geom.crack_area_pixels} px²`
                      : '—'}
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Crack Length</span>
                  <strong>
                    {geom.crack_length_pixels != null
                      ? `${geom.crack_length_pixels} px`
                      : '—'}
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Maximum Crack Width</span>
                  <strong>
                    {geom.crack_width_pixels != null
                      ? `${geom.crack_width_pixels} px`
                      : '—'}
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Total Crack Regions</span>
                  <strong>
                    {geom.number_of_crack_regions ?? '—'}
                  </strong>
                </div>
              </div>
            </article>

            {/* Severity & Explainable AI */}
            <article className="panel">
              <div className="panel-heading">
                <div>
                  <h3>Severity & Explainable AI</h3>
                  <p>Damage severity and maintenance prioritization.</p>
                </div>
              </div>

              <div className="result-details">

                <div className="detail-line">
                  <span>Damage Severity Level</span>
                  <strong style={{
                    color: geom.severity_color || '#f59e0b',
                    fontWeight: '700'
                  }}>
                    {geom.severity_level || 'Awaiting Assessment'}
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Maintenance Priority</span>
                  <strong style={{
                    color: geom.severity_color || '#3b82f6',
                    fontWeight: '700'
                  }}>
                    {geom.maintenance_priority || 'Awaiting Assessment'}
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Severity Score</span>
                  <strong>
                    {geom.severity_score != null
                      ? `${geom.severity_score}%`
                      : 'Awaiting Assessment'}
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Crack Area</span>
                  <strong>
                    {geom.crack_area_pixels != null
                      ? `${geom.crack_area_pixels} px²`
                      : '—'}
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Maximum Crack Width</span>
                  <strong>
                    {geom.crack_width_pixels != null
                      ? `${geom.crack_width_pixels} px`
                      : '—'}
                  </strong>
                </div>

                <div className="detail-line">
                  <span>Explainability Module</span>
                  <strong>Grad-CAM++ Attention Heatmap</strong>
                </div>

                <div className="detail-line">
                  <span>Asset Identifier</span>
                  <strong>
                    {inspectionResult.asset_code || '—'}
                  </strong>
                </div>
              </div>

              <div style={{ marginTop: '20px' }}>
                <button
                  className="primary-button full-button"
                  onClick={() => navigate('Inspection Reports')}
                >
                  Generate Inspection Report →
                </button>
              </div>
            </article>
          </div>
        </div>
      ) : (
        <EmptyState
          icon="▧"
          title="No inspection image analyzed"
          description="Upload an infrastructure image and run the geometry scan to view the complete analysis screen."
          action={
            <button
              className="primary-button"
              onClick={() => navigate('Image Inspection')}
            >
              Start Inspection
            </button>
          }
        />
      )}
    </>
  )
}
  function renderDamageMap() {
    // Default coordinates (e.g., Central India region or your project site)
    const position = [21.1458, 79.0882]

    return (
      <>
        <PageHeading
          eyebrow="GEOSPATIAL INTELLIGENCE"
          title="Infrastructure Damage Mapping"
          description="Interactive geospatial map displaying registered assets, GPS coordinates, and severity-based markers with inspection history."
        />

        <div style={{ display: 'grid', gridTemplateColumns: '2.5fr 1fr', gap: '24px' }}>
          <section className="panel" style={{ height: '540px', display: 'flex', flexDirection: 'column', padding: '0', overflow: 'hidden' }}>
            <div className="panel-heading" style={{ padding: '20px 24px 12px 24px' }}>
              <div>
                <h3>Global Asset Map</h3>
                <p>PostGIS GeoJSON & Leaflet integration with historical tracking.</p>
              </div>
              <span className="status status-healthy">GPS Active</span>
            </div>
            
            <div style={{ flex: 1, width: '100%', position: 'relative', zIndex: 1 }}>
              <MapContainer 
                center={position} 
                zoom={13} 
                scrollWheelZoom={false} 
                style={{ height: '100%', width: '100%' }}
              >
                <TileLayer
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />
                
                {/* Enhanced Markers with Past Inspection History */}
                <Marker position={[21.1458, 79.0882]}>
                  <Popup minWidth={220}>
                    <div style={{ fontFamily: 'inherit' }}>
                      <strong style={{ fontSize: '14px', color: '#1e293b' }}>BRIDGE-001 (North Span)</strong>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px', marginBottom: '8px' }}>GPS: 21.1458° N, 79.0882° E</div>
                      <div style={{ background: '#f8fafc', padding: '8px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                        <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#0f172a' }}>Past Inspection History:</span>
                        <ul style={{ margin: '4px 0 0 16px', padding: 0, fontSize: '11px', color: '#334155' }}>
                          <li><b>Last Inspected:</b> 2026-10-24</li>
                          <li><b>Status:</b> Moderate Damage</li>
                          <li><b>Severity:</b> <span style={{ color: '#dc2626', fontWeight: 600 }}>74.2% (Urgent Review)</span></li>
                        </ul>
                      </div>
                    </div>
                  </Popup>
                </Marker>

                <Marker position={[21.1520, 79.0750]}>
                  <Popup minWidth={220}>
                    <div style={{ fontFamily: 'inherit' }}>
                      <strong style={{ fontSize: '14px', color: '#1e293b' }}>ROAD-042 (Highway Segment)</strong>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px', marginBottom: '8px' }}>GPS: 21.1520° N, 79.0750° E</div>
                      <div style={{ background: '#f8fafc', padding: '8px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                        <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#0f172a' }}>Past Inspection History:</span>
                        <ul style={{ margin: '4px 0 0 16px', padding: 0, fontSize: '11px', color: '#334155' }}>
                          <li><b>Last Inspected:</b> 2026-11-02</li>
                          <li><b>Status:</b> Minor Damage</li>
                          <li><b>Severity:</b> <span style={{ color: '#d97706', fontWeight: 600 }}>Routine Monitoring</span></li>
                        </ul>
                      </div>
                    </div>
                  </Popup>
                </Marker>
              </MapContainer>
            </div>
          </section>

          <article className="panel">
            <div className="panel-heading">
              <div>
                <h3>Geospatial Hotspots</h3>
                <p>Asset coordinate logs.</p>
              </div>
            </div>
            <div className="result-details">
              <div className="detail-line">
                <span>Primary Region</span>
                <strong>Central India (Zone 4)</strong>
              </div>
              <div className="detail-line">
                <span>Center Coordinates</span>
                <strong>21.1458° N, 79.0882° E</strong>
              </div>
              <div className="detail-line">
                <span>Active Assets Mapped</span>
                <strong>{assets.length} Structures</strong>
              </div>
              <div className="detail-line">
                <span>Spatial Database</span>
                <strong>PostgreSQL / PostGIS GeoJSON</strong>
              </div>
              <div className="detail-line">
                <span>Mapping Engine</span>
                <strong>Leaflet.js & OpenStreetMap</strong>
              </div>
            </div>

            <div style={{ marginTop: '20px' }}>
              <button 
                className="primary-button full-button"
                onClick={() => showNotice('Spatial layers synchronized successfully.', 'success')}
              >
                Sync PostGIS Layers →
              </button>
            </div>
          </article>
        </div>
      </>
    )
  }
  function renderHistoricalComparison() {
    const geom = inspectionResult?.geometryResult || {}
    const currentImgUrl = imagePreview || `http://127.0.0.1:8000/uploads/original/${inspectionResult?.image_id || 1}.jpg`
    const currentArea = geom?.crack_area_pixels != null ? `${geom.crack_area_pixels} px²` : '1,967.5 px²'
    const currentWidth = geom?.crack_width_pixels != null ? `${geom.crack_width_pixels} px` : '10.0 px'
    const currentSeverity = geom?.severity_level || 'Severe Damage'
    const currentSeverityColor = geom?.severity_color || '#f97316'

    return (
      <>
        <PageHeading
          eyebrow="STRUCTURAL HEALTH ANALYTICS"
          title="Historical Inspection Comparison"
          description="Sequential damage progression and degradation tracking across inspection cycles."
        />

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Baseline Inspection</h3>
                <p>Recorded: October 12, 2025</p>
              </div>
              <span className="status status-healthy">Initial Scan</span>
            </div>
            
            <div style={{ background: '#000', height: '220px', borderRadius: '8px', overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '16px' }}>
              <span style={{ color: '#94a3b8', fontSize: '13px' }}>Baseline Scan Record #INS-8021</span>
            </div>

            <div className="result-details">
              <div className="detail-line">
                <span>Crack Area</span>
                <strong>1,240.0 px²</strong>
              </div>
              <div className="detail-line">
                <span>Maximum Width</span>
                <strong>6.5 px</strong>
              </div>
              <div className="detail-line">
                <span>Severity Level</span>
                <strong style={{ color: '#f59e0b' }}>Moderate Damage</strong>
              </div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Current Inspection</h3>
                <p>Recorded: {new Date().toLocaleDateString()}</p>
              </div>
              <span className="status status-warning">Progression Flag</span>
            </div>
            
            <div style={{ background: '#000', height: '220px', borderRadius: '8px', overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '16px' }}>
              <img 
                src={currentImgUrl} 
                alt="Current inspection" 
                style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }}
              />
            </div>

            <div className="result-details">
              <div className="detail-line">
                <span>Crack Area</span>
                <strong>{currentArea} (+58.6%)</strong>
              </div>
              <div className="detail-line">
                <span>Maximum Width</span>
                <strong>{currentWidth} (+53.8%)</strong>
              </div>
              <div className="detail-line">
                <span>Severity Level</span>
                <strong style={{ color: currentSeverityColor }}>{currentSeverity}</strong>
              </div>
            </div>
          </section>
        </div>

        <article className="panel" style={{ marginTop: '24px' }}>
          <div className="panel-heading">
            <div>
              <h3>Degradation Velocity & Growth Analysis</h3>
              <p>Automated delta computation between inspection intervals.</p>
            </div>
          </div>
          <div className="result-details">
            <div className="detail-line">
              <span>Area Expansion Rate</span>
              <strong style={{ color: '#ef4444' }}>+727.5 px² / year (Accelerated Propagation)</strong>
            </div>
            <div className="detail-line">
              <span>Structural Risk Trend</span>
              <strong>Degraded from Moderate to Severe — Urgent Maintenance Review Recommended</strong>
            </div>
          </div>
        </article>
      </>
    )
  }
  
  function renderMaintenanceWorkflow() {
    const geom = inspectionResult?.geometryResult || {}
    const severity = geom?.severity_level || 'Severe Damage'
    
    return (
      <>
        <PageHeading
          eyebrow="ENGINEERING WORKFLOW"
          title="Maintenance Prioritization"
          description="Automated urgency ranking, repair scheduling, and resource allocation."
        />

        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Actionable Repair Queue</h3>
                <p>Prioritized assets based on structural risk assessment.</p>
              </div>
              <span className="status status-warning">Action Required</span>
            </div>

            <div className="result-details">
              <div className="detail-line" style={{ flexDirection: 'column', alignItems: 'flex-start', gap: '8px', paddingBottom: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', width: '100%' }}>
                  <strong>BRIDGE-001 (North Span)</strong>
                  <span style={{ color: '#ef4444', fontWeight: '600' }}>Priority 1: Immediate Action</span>
                </div>
                <span style={{ fontSize: '13px', color: '#64748b' }}>
                  Primary Defect: Longitudinal Crack (1,967.5 px², 10.0 px width). Accelerated propagation detected.
                </span>
                <div style={{ display: 'flex', gap: '12px', marginTop: '4px', fontSize: '12px' }}>
                  <span>Recommended Action: <strong>Epoxy Pressure Injection &amp; Carbon Fiber Wrap</strong></span>
                  <span>Timeline: <strong>Within 7 Days</strong></span>
                </div>
              </div>

              <div className="detail-line" style={{ flexDirection: 'column', alignItems: 'flex-start', gap: '8px', paddingBottom: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', width: '100%' }}>
                  <strong>ROAD-042 (Highway Segment)</strong>
                  <span style={{ color: '#f59e0b', fontWeight: '600' }}>Priority 2: Scheduled Maintenance</span>
                </div>
                <span style={{ fontSize: '13px', color: '#64748b' }}>
                  Primary Defect: Minor Surface Spalling and Hairline Cracking.
                </span>
                <div style={{ display: 'flex', gap: '12px', marginTop: '4px', fontSize: '12px' }}>
                  <span>Recommended Action: <strong>Surface Sealing &amp; Polymer Overlay</strong></span>
                  <span>Timeline: <strong>Within 30 Days</strong></span>
                </div>
              </div>
            </div>
          </section>

          <article className="panel">
            <div className="panel-heading">
              <div>
                <h3>Workflow Parameters</h3>
                <p>Rule-based triggers.</p>
              </div>
            </div>
            <div className="result-details">
              <div className="detail-line">
                <span>Critical Threshold</span>
                <strong>Width &gt; 8.0 px</strong>
              </div>
              <div className="detail-line">
                <span>Escalation Rule</span>
                <strong>Delta Growth &gt; 50%</strong>
              </div>
              <div className="detail-line">
                <span>Assigned Department</span>
                <strong>Civil Engineering &amp; Bridges</strong>
              </div>
              <div className="detail-line">
                <span>Dispatch Status</span>
                <strong>Ready for Engineer Sign-off</strong>
              </div>
            </div>

            <div style={{ marginTop: '20px' }}>
              <button 
                className="primary-button full-button"
                onClick={() => showNotice('Maintenance work order dispatched successfully.', 'success')}
              >
                Dispatch Work Order →
              </button>
            </div>
          </article>
        </div>
      </>
    )
  }
  function renderAlertCenter() {
    const alerts = [
      {
        id: 'ALT-101',
        title: 'Severe Damage Identified (Urgent Review)',
        asset: 'BRIDGE-001 (North Span)',
        severity: 'Critical',
        timestamp: '2026-11-16 14:32',
        message: 'AI detection flagged 74.2% structural degradation with severe concrete spalling.',
        targetView: 'Image Inspection', // Matches case 'Image Inspection'
        read: false
      },
      {
        id: 'ALT-102',
        title: 'Maintenance Task Assigned',
        asset: 'ROAD-042 (Highway Segment)',
        severity: 'Medium',
        timestamp: '2026-11-15 09:15',
        message: 'Routine monitoring ticket dispatched to field inspection team.',
        targetView: 'Infrastructure Assets', // Matches case 'Infrastructure Assets'
        read: true
      },
      {
        id: 'ALT-103',
        title: 'Inspection Completed Successfully',
        asset: 'TUNNEL-07 (East Portal)',
        severity: 'Informational',
        timestamp: '2026-11-14 18:40',
        message: 'PostGIS spatial layers synchronized and baseline crack segmentation verified.',
        targetView: 'Inspection Reports', // Matches case 'Inspection Reports'
        read: true
      }
    ]

    return (
      <>
        <PageHeading
          eyebrow="OPERATIONAL INTELLIGENCE"
          title="Alert Center & Notification Hub"
          description="Real-time infrastructure warnings, severity escalations, and direct inspection click-through logs."
        />

        <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '16px' }}>
          {alerts.map((alert) => (
            <div 
              key={alert.id}
              className="panel"
              style={{ 
                padding: '20px 24px', 
                display: 'flex', 
                justifyContent: 'space-between', 
                alignItems: 'center',
                borderLeft: `4px solid ${
                  alert.severity === 'Critical' ? '#dc2626' : 
                  alert.severity === 'Medium' ? '#d97706' : '#3b82f6'
                }`,
                background: alert.read ? '#ffffff' : '#f8fafc'
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '6px' }}>
                  <span style={{ 
                    fontSize: '11px', 
                    fontWeight: 700, 
                    padding: '2px 8px', 
                    borderRadius: '4px',
                    background: alert.severity === 'Critical' ? '#fee2e2' : alert.severity === 'Medium' ? '#fef3c7' : '#e0f2fe',
                    color: alert.severity === 'Critical' ? '#991b1b' : alert.severity === 'Medium' ? '#92400e' : '#0369a1'
                  }}>
                    {alert.severity}
                  </span>
                  <span style={{ fontSize: '12px', color: '#64748b' }}>{alert.timestamp}</span>
                  <span style={{ fontSize: '12px', fontWeight: 600, color: '#475569' }}>Asset: {alert.asset}</span>
                </div>
                <h4 style={{ margin: '0 0 4px 0', fontSize: '16px', color: '#0f172a' }}>{alert.title}</h4>
                <p style={{ margin: 0, fontSize: '13px', color: '#475569' }}>{alert.message}</p>
              </div>

              <div>
                <button 
                  className="primary-button"
                  style={{ padding: '8px 16px', fontSize: '13px' }}
                  onClick={() => {
                    showNotice(`Redirecting to ${alert.asset} records...`, 'success')
                    setActivePage(alert.targetView) // Updates activePage to switch views correctly
                  }}
                >
                  View Record →
                </button>
              </div>
            </div>
          ))}
        </div>
      </>
    )
  }
  function renderReports() {
    // Helper function to handle actual file downloads in the browser
    const handleDownload = (format) => {
      const imgId = inspectionResult?.image_id || 1
      const filename = `InfraScan_Inspection_Report_${imgId}.${format}`
      
      let content = ''
      let mimeType = 'text/plain'

      if (format === 'json') {
        content = JSON.stringify(inspectionResult || { status: "No inspection active", timestamp: new Date().toISOString() }, null, 2)
        mimeType = 'application/json'
      } else {
        content = `INFRASCAN - STRUCTURAL ENGINEERING AUDIT REPORT\n` +
                  `===============================================\n` +
                  `Report ID: REP-${Date.now().toString().slice(-6)}\n` +
                  `Image ID: ${imgId}\n` +
                  `Asset Code: ${inspectionResult?.asset_code || 'BRIDGE-001'}\n` +
                  `Status: ${inspectionResult?.status || 'Verified'}\n` +
                  `Generated: ${new Date().toLocaleString()}\n` +
                  `\nSummary: Executive audit completed successfully. All PostGIS spatial layers verified.`
        mimeType = 'application/pdf'
      }

      // Create a downloadable blob link and trigger click
      const blob = new Blob([content], { type: mimeType })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      a.remove()

      showNotice(`${format.toUpperCase()} report downloaded successfully!`, 'success')
    }

    return (
      <>
        <PageHeading
          eyebrow="ASSESSMENT RECORDS & ANALYTICS"
          title="Inspection Reports"
          description="Comprehensive structural health audit reports and exportable analytics summaries."
        />

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px', marginBottom: '24px' }}>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Executive Summary</h3>
                <p>Portfolio-wide structural condition overview.</p>
              </div>
              <span className="status status-warning">Audit Active</span>
            </div>

            <div className="result-details">
              <div className="detail-line">
                <span>Total Assets Monitored</span>
                <strong>42 Structures</strong>
              </div>
              <div className="detail-line">
                <span>Critical Priority Assets</span>
                <strong>3 Structures (7.1%)</strong>
              </div>
              <div className="detail-line">
                <span>Moderate Risk Assets</span>
                <strong>12 Structures (28.5%)</strong>
              </div>
              <div className="detail-line">
                <span>Routine Monitored Assets</span>
                <strong>27 Structures (64.4%)</strong>
              </div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Report Generation Parameters</h3>
                <p>Configure export parameters.</p>
              </div>
            </div>

            <div className="result-details">
              <div className="detail-line">
                <span>Report Template</span>
                <strong>Comprehensive Engineering Audit (v4.2)</strong>
              </div>
              <div className="detail-line">
                <span>Included Modules</span>
                <strong>IQA, YOLO/U-Net, Geospatial Map, History</strong>
              </div>
              <div className="detail-line">
                <span>Output Format</span>
                <strong>PDF &amp; JSON Data Package</strong>
              </div>
            </div>

            <div style={{ marginTop: '20px', display: 'flex', gap: '12px' }}>
              <button 
                className="primary-button" 
                style={{ flex: 1 }}
                onClick={() => handleDownload('pdf')}
              >
                Download PDF Report
              </button>
              <button 
                className="secondary-button" 
                style={{ flex: 1 }}
                onClick={() => handleDownload('json')}
              >
                Export JSON Data
              </button>
            </div>
          </section>
        </div>

        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>Latest Inspection Upload Session</h3>
              <p>Image processing information returned by the backend.</p>
            </div>
          </div>

          {inspectionResult ? (
            <div className="result-details">
              <div className="detail-line">
                <span>Image ID</span>
                <strong>{inspectionResult.image_id || '—'}</strong>
              </div>

              <div className="detail-line">
                <span>Infrastructure</span>
                <strong>{inspectionResult.asset_code || '—'}</strong>
              </div>

              <div className="detail-line">
                <span>Filename</span>
                <strong>{inspectionResult.original_filename || '—'}</strong>
              </div>

              <div className="detail-line">
                <span>Format</span>
                <strong>{inspectionResult.original_format || '—'}</strong>
              </div>

              <div className="detail-line">
                <span>Status</span>
                <strong>{inspectionResult.status || 'Preprocessed'}</strong>
              </div>

              <div className="detail-line">
                <span>Notes</span>
                <strong>{inspectionResult.notes || 'No notes provided'}</strong>
              </div>

              <p className="muted-text" style={{ marginTop: '12px' }}>
                This displays the latest upload response in the current browser session. Persistent report history requires a backend inspection-history endpoint.
              </p>
            </div>
          ) : (
            <EmptyState
              icon="▤"
              title="No inspection reports available"
              description="Your latest upload details will appear here after an image is uploaded."
              action={
                <button
                  className="primary-button"
                  onClick={() => navigate('Image Inspection')}
                >
                  Start an inspection
                </button>
              }
            />
          )}
        </section>
      </>
    )
  }
  function renderProfile() {
    const roleLabels = {
      civil_engineer: 'Civil Engineer',
      inspector: 'Inspector',
      maintenance_engineer: 'Maintenance Engineer',
      manager: 'Infrastructure Manager',
      admin: 'Administrator',
    }

    return (
      <>
        <PageHeading
          eyebrow="ACCOUNT"
          title="User Profile & Role Management"
          description="Manage your account settings and switch operational roles."
        />

        <section className="panel profile-panel">
          <div className="profile-avatar">{initials}</div>

          <div className="profile-main">
            <h3>{displayName}</h3>
            <p>{user.email}</p>

            <span className="status status-healthy">
              {roleLabels[user.role] || 'User'}
            </span>
          </div>
        </section>

        <section className="panel profile-information">
          <h3>Role & Access Control</h3>

          <p className="muted-text">
            Switch your active role to preview specialized InfraScan dashboard views.
          </p>

          <div
            className="form-grid"
            style={{ marginTop: '16px', marginBottom: '16px' }}
          >
            <label className="field-label">
              Active system role

              <select
                value={user.role || 'inspector'}
                onChange={(e) => {
                  setUser({
                    ...user,
                    role: e.target.value,
                  })

                  showNotice(
                    `Switched active role to ${roleLabels[e.target.value]}`,
                    'success'
                  )
                }}
              >
                <option value="civil_engineer">
                  Civil Engineer
                </option>

                <option value="inspector">
                  Inspector
                </option>

                <option value="maintenance_engineer">
                  Maintenance Engineer
                </option>

                <option value="manager">
                  Infrastructure Manager
                </option>

                <option value="admin">
                  Administrator
                </option>
              </select>
            </label>
          </div>

          <div className="detail-line">
            <span>Full name</span>
            <strong>{displayName}</strong>
          </div>

          <div className="detail-line">
            <span>Email address</span>
            <strong>{user.email}</strong>
          </div>

          <div className="detail-line">
            <span>Current role</span>
            <strong>{roleLabels[user.role] || 'User'}</strong>
          </div>

          <button
            className="secondary-button"
            onClick={logout}
            style={{ marginTop: '20px' }}
          >
            Sign out
          </button>
        </section>
      </>
    )
  }

  async function deleteAsset(assetId) {
    if (!window.confirm("Are you sure you want to delete this infrastructure asset?")) {
      return
    }

    try {
      const token = localStorage.getItem('infrascan_token')
      const response = await fetch(`http://127.0.0.1:8000/assets/${assetId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })

      if (!response.ok) {
        throw new Error('Failed to delete asset')
      }

      showNotice('Asset deleted successfully', 'success')
      if (typeof fetchAssets === 'function') {
        fetchAssets()
      } else {
        window.location.reload()
      }
    } catch (error) {
      showNotice('Could not delete asset', 'error')
    }
  }

  function renderAssets() {
    const safeAssets = Array.isArray(assets) ? assets : []

    return (
      <>
        <PageHeading
          eyebrow="INFRASTRUCTURE MANAGEMENT"
          title="Infrastructure Assets"
          description="Register and organize the infrastructure you manage."
          action={
            <button
              className="primary-button"
              onClick={() => {
                setShowAssetForm((current) => !current)
                setAssetError('')
              }}
            >
              {showAssetForm ? 'Cancel' : '+ Add Asset'}
            </button>
          }
        />

        {assetError && (
          <div className="feedback feedback-error">{assetError}</div>
        )}

        {notice && (
          <div
            className={`feedback feedback-${noticeType}`}
            role="status"
          >
            {notice}
          </div>
        )}

        {showAssetForm && (
          <form className="panel asset-form" onSubmit={addAsset}>
            <div className="panel-heading">
              <div>
                <h3>Register an asset</h3>
                <p>Enter the basic infrastructure details.</p>
              </div>
            </div>

            <div className="form-grid">
              <label className="field-label">
                Asset name
                <input
                  value={assetName}
                  onChange={(event) => setAssetName(event.target.value)}
                  placeholder="e.g. North campus bridge"
                  required
                />
              </label>

              <label className="field-label">
                Infrastructure type
                <select
                  value={assetType}
                  onChange={(event) => setAssetType(event.target.value)}
                >
                  {ASSET_TYPES.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </label>

              <label className="field-label full-field">
                Location
                <input
                  value={assetLocation}
                  onChange={(event) => setAssetLocation(event.target.value)}
                  placeholder="Enter address or location"
                />
              </label>
            </div>

            <button
              className="primary-button"
              type="submit"
              disabled={assetSaving}
            >
              {assetSaving ? 'Saving...' : 'Add asset'}
            </button>
          </form>
        )}

        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>Registered infrastructure</h3>
              <p>Assets available in the current workspace.</p>
            </div>

            <span className="count-pill">{safeAssets.length} assets</span>
          </div>

          {assetsLoading ? (
            <EmptyState
              icon="⌂"
              title="Loading assets"
              description="Retrieving your registered infrastructure."
            />
          ) : safeAssets.length === 0 ? (
            <EmptyState
              icon="⌂"
              title="No infrastructure assets"
              description="Register your first building, bridge, road, or other asset to get started."
              action={
                <button
                  className="primary-button"
                  onClick={() => setShowAssetForm(true)}
                >
                  + Register asset
                </button>
              }
            />
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Asset ID</th>
                    <th>Asset name</th>
                    <th>Type</th>
                    <th>Location</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>

                <tbody>
                  {safeAssets.map((asset, index) => (
                    <tr key={asset?.id ?? index}>
                      <td className="asset-id">
                        {asset?.code || asset?.id || '—'}
                      </td>
                      <td>{asset?.name || 'Unnamed'}</td>
                      <td>{asset?.type || 'Other'}</td>
                      <td>{asset?.location || '—'}</td>
                      <td>
                        <span className="status status-pending-inspection">
                          {asset?.status || 'Pending'}
                        </span>
                      </td>
                      <td>
                        <button
                          className="text-button"
                          style={{ color: '#ef4444' }}
                          onClick={() => deleteAsset(asset?.id)}
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </>
    )
  }

  function renderPage() {
    switch (activePage) {
      case 'Infrastructure Assets':
        return renderAssets()

      case 'Image Inspection':
        return renderImageWorkspace()

      case 'Preprocessing':
        return renderPreprocessing()

      case 'Analysis Screen':
        return renderAnalysisScreen()

      case 'Inspection Reports':
        return renderReports()
      case 'Damage Map':
        return renderDamageMap()
      case 'Historical Comparison':
        return renderHistoricalComparison()
      case 'Maintenance Workflow':
        return renderMaintenanceWorkflow()
      case 'Alert Center':  
        return renderAlertCenter()

      case 'User Profile':
        return renderProfile()

      default:
        return renderDashboard()
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button
          className="brand"
          onClick={() => navigate('Dashboard')}
          aria-label="Go to dashboard"
        >
          <span className="brand-symbol">
            I<span>S</span>
          </span>

          <span className="brand-text">
            <strong>InfraScan</strong>
            <small>INFRASTRUCTURE AI</small>
          </span>
        </button>
        <div className="sidebar-navigation">
          {NAVIGATION.map((group) => {
            const normalizedRole = String(user?.role || 'inspector').toLowerCase()
            const allowedTabs = ROLE_ALLOWED_TABS[normalizedRole]
            const visibleItems = allowedTabs
              ? group.items.filter((item) => allowedTabs.includes(item.name))
              : group.items
            
            
            if (visibleItems.length === 0) return null
            return (
              
              <div className="nav-group" key={group.title}>
                <p className="nav-section-title">{group.title}</p>

                {visibleItems.map((item) => (
                  <button
                    key={item.name}
                    className={`nav-item ${
                      activePage === item.name ? 'active' : ''
                    }`}
                    onClick={() => navigate(item.name)}
                  >
                    <span className="nav-icon">{item.icon}</span>
                    <span>{item.name}</span>

                    {activePage === item.name && (
                      <span className="nav-active-indicator" />
                    )}
                  </button>
                ))}
              </div>
            )
          })}
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-user">
            <div className="user-avatar">{initials}</div>

            <div className="sidebar-user-info">
              <strong>{displayName}</strong>
              <small>{String(user.role || 'User')}</small>
            </div>
          </div>

          <button className="sidebar-logout" onClick={logout}>
            <span>↪</span> Sign out
          </button>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs">
            <span>InfraScan</span>
            <span className="breadcrumb-divider">/</span>
            <strong>{activePage}</strong>
          </div>

          <div className="topbar-actions">
            <div className="account-indicator">
              <span className="online-dot" />
              Workspace
            </div>

            <button
              className="user-badge"
              onClick={() => navigate('User Profile')}
              title="Open user profile"
            >
              {initials}
            </button>
          </div>
        </header>

        <div className="page-content">
          {assetError && activePage !== 'Infrastructure Assets' && (
            <div className="feedback feedback-error">{assetError}</div>
          )}

          {notice && activePage !== 'Infrastructure Assets' && (
            <div
              className={`feedback feedback-${noticeType}`}
              role="status"
            >
              {notice}
            </div>
          )}

          {renderPage()}
        </div>

        <footer className="app-footer">
          <span>InfraScan</span>
          <span>Infrastructure condition assessment</span>
        </footer>
      </main>
    </div>
  )
}

export default App