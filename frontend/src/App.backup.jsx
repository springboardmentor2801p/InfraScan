

import { useEffect, useState } from 'react'
import './App.css'

const API_URL = 'http://localhost:8000'

const NAVIGATION = [
  {
    title: 'OVERVIEW',
    items: [
      { name: 'Dashboard', icon: '▦' },
    ],
  },
  {
    title: 'INFRASTRUCTURE',
    items: [
      { name: 'Infrastructure Assets', icon: '⌂' },
      { name: 'Image Inspection', icon: '▧' },
      { name: 'Preprocessing', icon: '⌘' },
      { name: 'Inspection Reports', icon: '▤' },
    ],
  },
  {
    title: 'ACCOUNT',
    items: [
      { name: 'User Profile', icon: '○' },
    ],
  },
]

const ASSET_TYPES = ['Building', 'Bridge', 'Road', 'Tunnel', 'Other']

function getErrorMessage(data, fallback) {
  if (typeof data?.detail === 'string') return data.detail

  if (Array.isArray(data?.detail)) {
    return data.detail.map((item) => item.msg).join(', ')
  }

  return fallback
}

function AuthPage({ onLogin }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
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
            email: email.trim(),
            full_name: fullName.trim(),
            password,
          }),
        })

        const data = await response.json()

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
      formData.append('username', email.trim())
      formData.append('password', password)

      const response = await fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: formData.toString(),
      })

      const data = await response.json()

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
          ? 'Cannot connect to the server. Check that InfraScan backend is running.'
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
            <span className="brand-symbol">I<span>S</span></span>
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
            <span className="brand-symbol">I<span>S</span></span>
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

function App() {
  const [token, setToken] = useState(
    () => localStorage.getItem('infrascan_token')
  )

  const [user, setUser] = useState(null)
  const [authChecking, setAuthChecking] = useState(true)
  const [activePage, setActivePage] = useState('Dashboard')

  // These assets are held in browser memory until backend storage is connected.
  const [assets, setAssets] = useState([])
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

  async function handleLogin(accessToken) {
    const response = await fetch(`${API_URL}/auth/me`, {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    })

    if (!response.ok) {
      localStorage.removeItem('infrascan_token')
      throw new Error('Unable to load your account. Please sign in again.')
    }

    const profile = await response.json()

    localStorage.setItem('infrascan_token', accessToken)
    setToken(accessToken)
    setUser(profile)
    setActivePage('Dashboard')
  }

  function logout() {
    localStorage.removeItem('infrascan_token')
    setToken(null)
    setUser(null)
    setSelectedImage(null)
    setImagePreview('')
    setActivePage('Dashboard')
  }

  function navigate(page) {
    setActivePage(page)
    setNotice('')
  }

  function addAsset(event) {
    event.preventDefault()
    setAssetError('')

    if (!assetName.trim()) {
      setAssetError('Enter an asset name.')
      return
    }

    const newAsset = {
      id: `INF-${String(Date.now()).slice(-6)}`,
      name: assetName.trim(),
      type: assetType,
      location: assetLocation.trim(),
      status: 'Pending Inspection',
    }

    setAssets((current) => [...current, newAsset])
    setAssetName('')
    setAssetLocation('')
    setAssetType('Building')
    setShowAssetForm(false)
    setNotice('Asset added to the current workspace.')
  }

  function chooseImage(event) {
    const file = event.target.files?.[0]

    setNotice('')

    if (!file) return

    const allowedTypes = [
      'image/jpeg',
      'image/png',
      'image/webp',
    ]

    if (!allowedTypes.includes(file.type)) {
      setNotice('Choose a JPG, PNG, or WEBP image.')
      event.target.value = ''
      return
    }

    if (file.size > 10 * 1024 * 1024) {
      setNotice('The image must be smaller than 10 MB.')
      event.target.value = ''
      return
    }

    setSelectedImage(file)
    setImagePreview(URL.createObjectURL(file))
  }

  useEffect(() => {
    return () => {
      if (imagePreview) URL.revokeObjectURL(imagePreview)
    }
  }, [imagePreview])

  function submitInspection(event) {
    event.preventDefault()

    if (!selectedImage) {
      setNotice('Choose an infrastructure image first.')
      return
    }

    setNotice(
      'Image selected successfully. Server upload and AI assessment must be connected before an inspection can be submitted.'
    )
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

  const displayName = user.name || user.full_name || user.email
  const initials = displayName.slice(0, 2).toUpperCase()

  const needsReview = assets.filter(
    (asset) => asset.status === 'Needs Review'
  ).length

  function renderDashboard() {
    return (
      <>
        <section className="welcome-banner">
          <div className="welcome-copy">
            <span className="eyebrow light-eyebrow">
              INFRASTRUCTURE CONDITION MANAGEMENT
            </span>

            <h2>Welcome back, {displayName.split(' ')[0]}.</h2>

            <p>
              Manage your infrastructure assets and organize
              structural inspection activities in one place.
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
          <article className="metric-card">
            <div className="metric-top">
              <span className="metric-icon blue">⌂</span>
              <span className="metric-label">ASSETS</span>
            </div>
            <h3>{assets.length}</h3>
            <p>Registered in this session</p>
          </article>

          <article className="metric-card">
            <div className="metric-top">
              <span className="metric-icon orange">⌕</span>
              <span className="metric-label">NEEDS REVIEW</span>
            </div>
            <h3>{needsReview}</h3>
            <p>Assets requiring attention</p>
          </article>

          <article className="metric-card">
            <div className="metric-top">
              <span className="metric-icon green">▧</span>
              <span className="metric-label">IMAGE WORKSPACE</span>
            </div>
            <h3>{selectedImage ? 1 : 0}</h3>
            <p>Image currently selected</p>
          </article>

          <article className="metric-card">
            <div className="metric-top">
              <span className="metric-icon purple">✓</span>
              <span className="metric-label">INSPECTIONS</span>
            </div>
            <h3>—</h3>
            <p>No completed inspections recorded</p>
          </article>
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

            {assets.length === 0 ? (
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
                {assets.slice(0, 4).map((asset) => (
                  <div className="asset-row" key={asset.id}>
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
                        {asset.id} · {asset.location || 'Location not specified'}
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
                <small>Access available assessment results.</small>
              </span>
              <b>→</b>
            </button>
          </article>
        </section>

        <div className="professional-note">
          <span>ⓘ</span>
          <p>
            Automated assessment supports inspection workflows and does
            not replace professional engineering evaluation.
          </p>
        </div>
      </>
    )
  }

  function renderAssets() {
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

        {notice && (
          <div className="feedback feedback-success">{notice}</div>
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
                    <option key={type}>{type}</option>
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

            {assetError && (
              <div className="feedback feedback-error">{assetError}</div>
            )}

            <button className="primary-button" type="submit">
              Add asset
            </button>
          </form>
        )}

        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>Registered infrastructure</h3>
              <p>Assets available in the current workspace.</p>
            </div>
            <span className="count-pill">{assets.length} assets</span>
          </div>

          {assets.length === 0 ? (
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
                  </tr>
                </thead>
                <tbody>
                  {assets.map((asset) => (
                    <tr key={asset.id}>
                      <td className="asset-id">{asset.id}</td>
                      <td>{asset.name}</td>
                      <td>{asset.type}</td>
                      <td>{asset.location || '—'}</td>
                      <td>
                        <span className="status status-pending-inspection">
                          {asset.status}
                        </span>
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

  function renderImageWorkspace() {
    return (
      <>
        <PageHeading
          eyebrow="STRUCTURAL ASSESSMENT"
          title="Image Inspection"
          description="Select an infrastructure image for the inspection workflow."
        />

        {notice && (
          <div className="feedback feedback-info">{notice}</div>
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
                  <p>
                    {(selectedImage.size / 1024).toFixed(1)} KB
                  </p>
                </div>
                <button
                  type="button"
                  className="remove-file"
                  aria-label="Remove selected image"
                  onClick={() => {
                    setSelectedImage(null)
                    setImagePreview('')
                    setNotice('')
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
              Associated infrastructure
              <select
                value={inspectionAsset}
                onChange={(event) => setInspectionAsset(event.target.value)}
              >
                <option value="">Select an asset (optional)</option>
                {assets.map((asset) => (
                  <option value={asset.id} key={asset.id}>
                    {asset.name}
                  </option>
                ))}
              </select>
            </label>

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
              <strong>Assessment information</strong>
              <p>
                An image must be uploaded to the server and processed
                by a configured assessment model before AI results can
                be generated.
              </p>
            </div>

            <button
              className="primary-button full-button"
              type="submit"
            >
              Continue to assessment →
            </button>
          </section>
        </form>
      </>
    )
  }

  function renderPreprocessing() {
    return (
      <>
        <PageHeading
          eyebrow="IMAGE WORKSPACE"
          title="Preprocessing"
          description="Review the selected image before automated analysis."
        />

        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>Image preparation</h3>
              <p>Inspect the selected image and its file properties.</p>
            </div>
          </div>

          {selectedImage && imagePreview ? (
            <div className="preprocessing-layout">
              <div className="preprocessing-preview">
                <img src={imagePreview} alt="Image to prepare" />
              </div>

              <div className="preprocessing-info">
                <span className="eyebrow">SELECTED IMAGE</span>
                <h3>{selectedImage.name}</h3>

                <div className="detail-line">
                  <span>File type</span>
                  <strong>{selectedImage.type || 'Unknown'}</strong>
                </div>

                <div className="detail-line">
                  <span>File size</span>
                  <strong>
                    {(selectedImage.size / 1024).toFixed(1)} KB
                  </strong>
                </div>

                <div className="notice-box">
                  <strong>Image processing</strong>
                  <p>
                    Resizing, normalization, and other preprocessing
                    operations require a connected processing service.
                  </p>
                </div>

                <button
                  className="primary-button"
                  onClick={() => navigate('Image Inspection')}
                >
                  Return to inspection
                </button>
              </div>
            </div>
          ) : (
            <EmptyState
              icon="▧"
              title="No image selected"
              description="Choose an infrastructure image in Image Inspection to review it here."
              action={
                <button
                  className="primary-button"
                  onClick={() => navigate('Image Inspection')}
                >
                  Choose an image
                </button>
              }
            />
          )}
        </section>
      </>
    )
  }

  function renderReports() {
    return (
      <>
        <PageHeading
          eyebrow="ASSESSMENT RECORDS"
          title="Inspection Reports"
          description="Review the results of infrastructure inspections."
        />

        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>Inspection history</h3>
              <p>Completed assessment records.</p>
            </div>
          </div>

          <EmptyState
            icon="▤"
            title="No inspection reports available"
            description="Reports will appear here after inspection submissions are processed and the results service is connected."
            action={
              <button
                className="primary-button"
                onClick={() => navigate('Image Inspection')}
              >
                Start an inspection
              </button>
            }
          />
        </section>
      </>
    )
  }

  function renderProfile() {
    return (
      <>
        <PageHeading
          eyebrow="ACCOUNT"
          title="User Profile"
          description="View your account information."
        />

        <section className="panel profile-panel">
          <div className="profile-avatar">{initials}</div>

          <div className="profile-main">
            <h3>{displayName}</h3>
            <p>{user.email}</p>

            <span className="status status-healthy">
              {String(user.role)}
            </span>
          </div>
        </section>

        <section className="panel profile-information">
          <h3>Account information</h3>

          <div className="detail-line">
            <span>Full name</span>
            <strong>{displayName}</strong>
          </div>

          <div className="detail-line">
            <span>Email address</span>
            <strong>{user.email}</strong>
          </div>

          <div className="detail-line">
            <span>Account role</span>
            <strong>{String(user.role)}</strong>
          </div>

          <button className="secondary-button" onClick={logout}>
            Sign out
          </button>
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

      case 'Inspection Reports':
        return renderReports()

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
          <span className="brand-symbol">I<span>S</span></span>
          <span className="brand-text">
            <strong>InfraScan</strong>
            <small>INFRASTRUCTURE AI</small>
          </span>
        </button>

        <div className="sidebar-navigation">
          {NAVIGATION.map((group) => (
            <div className="nav-group" key={group.title}>
              <p className="nav-section-title">{group.title}</p>

              {group.items.map((item) => (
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
          ))}
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-user">
            <div className="user-avatar">{initials}</div>
            <div className="sidebar-user-info">
              <strong>{displayName}</strong>
              <small>{String(user.role)}</small>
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

export default App

