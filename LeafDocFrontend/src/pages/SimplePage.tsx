import { useState } from 'react'
import {
  BookOpen,
  CheckCircle2,
  Grid2X2,
  List,
  LogOut,
  Palette,
  ShieldCheck,
  Sprout,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import type { SimplePageProps } from '../types/SimplePage'
import { authApi } from '../api/authApi'
import { useAuth } from '../context/AuthContext'
import { useSettings } from '../context/SettingsContext.tsx'
import type { GardenSort, GardenView, ThemePreference } from '../context/SettingsContext.tsx'

import aboutLeafImage from '../assets/about-leaf.jpg'

function SimplePage({ title, subtitle, bannerImage, bannerAlt }: SimplePageProps) {
  const [loggingOut, setLoggingOut] = useState(false)
  const [loggingOutAll, setLoggingOutAll] = useState(false)
  const [notificationMessage, setNotificationMessage] = useState('')

  const navigate = useNavigate()
  const { logout, user, status } = useAuth()
  const {
    theme,
    setTheme,
    confirmLogout,
    setConfirmLogout,
    gardenView,
    setGardenView,
    gardenSort,
    setGardenSort,
    analysisNotifications,
    enableAnalysisNotifications,
    disableAnalysisNotifications,
  } = useSettings()

  async function handleLogout() {
    if (loggingOut || loggingOutAll) return
    if (confirmLogout && !window.confirm('Are you sure you want to log out?')) return

    setLoggingOut(true)
    try {
      await logout()
    } finally {
      setLoggingOut(false)
      navigate('/login', { replace: true })
    }
  }

  async function handleLogoutAll() {
    if (loggingOut || loggingOutAll) return
    if (
      confirmLogout
      && !window.confirm('This will sign you out from all devices. Do you want to continue?')
    ) return

    setLoggingOutAll(true)
    try {
      await authApi.logoutAll()
    } finally {
      setLoggingOutAll(false)
      navigate('/login', { replace: true })
    }
  }

  async function handleNotificationChange(enabled: boolean) {
    setNotificationMessage('')
    if (!enabled) {
      disableAnalysisNotifications()
      setNotificationMessage('Analysis notifications are turned off.')
      return
    }

    const result = await enableAnalysisNotifications()
    if (result.enabled === true) {
      setNotificationMessage('Browser notifications are enabled for completed leaf analyses.')
    } else if (result.reason === 'unsupported') {
      setNotificationMessage('This browser does not support desktop notifications.')
    } else {
      setNotificationMessage('Notification permission was not granted. Allow notifications in your browser settings and try again.')
    }
  }

  const bannerClass =
    title === 'My Profile'
      ? 'profile-page-banner'
      : title === 'Settings'
        ? 'settings-page-banner'
        : ''

  const bannerLabel =
    title === 'My Profile'
      ? 'YOUR PERSONAL LEAFDOC SPACE'
      : title === 'Settings'
        ? 'YOUR PREFERENCES, YOUR WAY'
        : 'GROW AT YOUR OWN PACE'

  const bannerHeading =
    title === 'My Profile'
      ? <>Your space,<br />your gardening journey.</>
      : title === 'Settings'
        ? <>Make your space<br />feel just right.</>
        : <>Every plant deserves<br />a little attention.</>

  return (
    <section className="simple-page">
      <div className="simple-page-heading">
        <div>
          <p className="eyebrow">YOUR LEAFDOC SPACE</p>
          <h1>{title}</h1>
          <p className="welcome-description">{subtitle}</p>
        </div>
      </div>

      {bannerImage && (
        <div className={`simple-page-banner ${bannerClass}`}>
          <img
            src={bannerImage}
            alt={bannerAlt ?? 'Green plants growing in natural light'}
          />
          <div className="simple-page-banner-overlay" />
          <div className="simple-page-banner-copy">
            <span>{bannerLabel}</span>
            <h2>{bannerHeading}</h2>
          </div>
        </div>
      )}

      {title === 'My Profile' && (
        <>
          {status === 'loading' && (
            <div className="profile-info-panel">
              <p>Loading your account information...</p>
            </div>
          )}

          {status === 'unreachable' && (
            <div className="profile-info-panel">
              <h2>Account information unavailable</h2>
              <p>LeafDoc could not connect to the server. Please try again when the backend is available.</p>
            </div>
          )}

          {status === 'authenticated' && user && (
            <>
              <div className="profile-info-panel">
                <div className="profile-user-heading">
                  <div className="profile-user-avatar">
                    {(user.name?.trim()?.[0] || 'L').toUpperCase()}
                  </div>
                  <div>
                    <h2>{user.name?.trim() || 'LeafDoc Member'}</h2>
                    <p>{user.email || 'Email address not provided by the current profile API'}</p>
                  </div>
                  <span className="profile-status">Active</span>
                </div>

                <div className="profile-info-heading">
                  <h2>Account Information</h2>
                  <span className="profile-status">Authenticated</span>
                </div>

                <div className="profile-info-grid">
                  <div className="profile-info-item">
                    <span>Account ID</span>
                    <strong>{user.userId}</strong>
                  </div>
                  <div className="profile-info-item">
                    <span>Account Role</span>
                    <strong>{user.role}</strong>
                  </div>
                  {user.createdAt && (
                    <div className="profile-info-item">
                      <span>Member Since</span>
                      <strong>{new Date(user.createdAt).toLocaleDateString()}</strong>
                    </div>
                  )}
                  {user.email && (
                    <div className="profile-info-item">
                      <span>Email Address</span>
                      <strong>{user.email}</strong>
                    </div>
                  )}
                </div>

                {(!user.name || !user.email) && (
                  <p className="profile-data-note">
                    The current backend response for <code>/auth/me</code> does not include all profile fields.
                    Name, email and membership date will appear here when the backend exposes them.
                  </p>
                )}
              </div>

              <div className="profile-logout-panel">
                <div>
                  <strong>Current device</strong>
                  <p>Sign out of your LeafDoc account on this device.</p>
                </div>
                <button type="button" onClick={handleLogout} disabled={loggingOut || loggingOutAll}>
                  <LogOut size={17} />
                  {loggingOut ? 'Signing out...' : 'Log out'}
                </button>
              </div>

              <div className="profile-logout-panel">
                <div>
                  <strong>All devices</strong>
                  <p>Revoke your active sessions and sign out from all devices.</p>
                </div>
                <button type="button" onClick={handleLogoutAll} disabled={loggingOutAll || loggingOut}>
                  <LogOut size={17} />
                  {loggingOutAll ? 'Signing out everywhere...' : 'Log out everywhere'}
                </button>
              </div>
            </>
          )}
        </>
      )}

      {title === 'Settings' && (
        <div className="settings-page-content">
          <section className="profile-info-panel settings-section">
            <div className="settings-section-heading">
              <div className="settings-section-icon"><Palette size={19} /></div>
              <div>
                <h2>Appearance</h2>
                <p>Choose how LeafDoc looks on this device.</p>
              </div>
            </div>

            <div className="settings-control-row">
              <div className="settings-control-copy">
                <strong>Theme</strong>
                <span>Use a light, dark or system-matched appearance.</span>
              </div>
              <select
                className="settings-select"
                value={theme}
                onChange={event => setTheme(event.target.value as ThemePreference)}
                aria-label="Theme preference"
              >
                <option value="light">Light</option>
                <option value="dark">Dark</option>
                <option value="system">System</option>
              </select>
            </div>
          </section>

          <section className="profile-info-panel settings-section">
            <div className="settings-section-heading">
              <div className="settings-section-icon"><Sprout size={19} /></div>
              <div>
                <h2>My Garden</h2>
                <p>Personalise how your plant collection is displayed.</p>
              </div>
            </div>

            <div className="settings-control-row">
              <div className="settings-control-copy">
                <strong>Garden display</strong>
                <span>Choose a visual layout for your plants.</span>
              </div>
              <div className="settings-choice-group" role="group" aria-label="Garden display">
                <button
                  type="button"
                  className={gardenView === 'grid' ? 'settings-choice active' : 'settings-choice'}
                  onClick={() => setGardenView('grid' as GardenView)}
                  aria-pressed={gardenView === 'grid'}
                >
                  <Grid2X2 size={16} /> Grid
                </button>
                <button
                  type="button"
                  className={gardenView === 'list' ? 'settings-choice active' : 'settings-choice'}
                  onClick={() => setGardenView('list' as GardenView)}
                  aria-pressed={gardenView === 'list'}
                >
                  <List size={16} /> List
                </button>
              </div>
            </div>

            <div className="settings-control-row">
              <div className="settings-control-copy">
                <strong>Sort plants by</strong>
                <span>Sorting is applied locally to your current plant collection.</span>
              </div>
              <select
                className="settings-select"
                value={gardenSort}
                onChange={event => setGardenSort(event.target.value as GardenSort)}
                aria-label="Sort plants"
              >
                <option value="recent">Recently added</option>
                <option value="oldest">Oldest added</option>
                <option value="name-asc">Name: A to Z</option>
                <option value="name-desc">Name: Z to A</option>
                <option value="crop-asc">Crop type: A to Z</option>
              </select>
            </div>
          </section>

          <section className="profile-info-panel settings-section">
            <div className="settings-section-heading">
              <div className="settings-section-icon"><ShieldCheck size={19} /></div>
              <div>
                <h2>Account Preferences</h2>
                <p>Manage sign-out behaviour and analysis updates.</p>
              </div>
            </div>

            <div className="settings-control-row">
              <div className="settings-control-copy">
                <strong>Confirm before logging out</strong>
                <span>Ask before signing out on this device or all devices.</span>
              </div>
              <label className="settings-toggle">
                <input
                  type="checkbox"
                  checked={confirmLogout}
                  onChange={event => setConfirmLogout(event.target.checked)}
                  aria-label="Confirm before logging out"
                />
                <span className="settings-toggle-track" />
              </label>
            </div>

            <div className="settings-control-row">
              <div className="settings-control-copy">
                <strong>Analysis completion notifications</strong>
                <span>Show a browser notification when a leaf analysis finishes.</span>
              </div>
              <label className="settings-toggle">
                <input
                  type="checkbox"
                  checked={analysisNotifications}
                  onChange={event => void handleNotificationChange(event.target.checked)}
                  aria-label="Analysis completion notifications"
                />
                <span className="settings-toggle-track" />
              </label>
            </div>

            {notificationMessage && (
              <p className="settings-feedback" role="status">
                <CheckCircle2 size={15} /> {notificationMessage}
              </p>
            )}

            <p className="profile-data-note">
              <ShieldCheck size={15} />
              Preferences are saved in this browser. They do not change your server account settings.
            </p>
          </section>

          <section className="profile-info-panel settings-section">
            <div className="settings-section-heading">
              <div className="settings-section-icon"><BookOpen size={19} /></div>
              <div>
                <h2>Help &amp; FAQ</h2>
                <p>Quick answers to common LeafDoc questions.</p>
              </div>
            </div>

            <div className="settings-faq-list">
              <details>
                <summary>How do I add a plant to My Garden?</summary>
                <p>Open My Garden, choose Add Plant, enter a plant name, select its crop type, and optionally upload a plant photo.</p>
              </details>
              <details>
                <summary>Which image formats can I upload?</summary>
                <p>LeafDoc accepts JPG, PNG and WEBP images. The current backend upload limit is 2 MB per image.</p>
              </details>
              <details>
                <summary>How do I analyse a leaf?</summary>
                <p>Open Leaf Analysis, upload a clear leaf photo, and select Analyse Image. Your result appears on the analysis page.</p>
              </details>
              <details>
                <summary>Where can I find previous analyses?</summary>
                <p>Open Analysis History from the sidebar to view saved analysis records. Select a record to view its details.</p>
              </details>
              <details>
                <summary>Where are my settings saved?</summary>
                <p>Appearance, garden display, sorting and logout confirmation preferences are saved in this browser. They are not synchronised between devices.</p>
              </details>
              <details>
                <summary>Why am I not receiving browser notifications?</summary>
                <p>Allow notifications for LeafDoc in your browser's site settings. Notifications also require this preference to be enabled here.</p>
              </details>
            </div>
          </section>

          <section className="profile-info-panel settings-section about-leafdoc">
            <img src={aboutLeafImage} alt="Green leaf with natural light" />
            <div className="about-leafdoc-copy">
              <span className="eyebrow">GROW WITH CONFIDENCE</span>
              <h2>About LeafDoc</h2>
              <p>
                LeafDoc brings plant organisation and AI-assisted leaf health analysis together in one personal space for home gardeners and plant enthusiasts.
              </p>
              <ul>
                <li>Organise and manage your personal plant collection.</li>
                <li>Analyse leaf photos and review the results.</li>
                <li>Keep track of previous plant analyses.</li>
              </ul>
              <p className="about-leafdoc-footnote">LeafDoc analysis results are intended as guidance and should be considered alongside careful observation of your plants.</p>
            </div>
          </section>
        </div>
      )}
    </section>
  )
}

export default SimplePage
