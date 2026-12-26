import { useEffect, useRef, useState, type ChangeEvent } from 'react'
import { BookOpen, Camera, Eye, LogOut, ShieldCheck, Trash2, Upload } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import type { SimplePageProps } from '../types/SimplePage'
import { authApi } from '../api/authApi'
import { useAuth } from '../context/AuthContext'
import { useSettings } from '../context/SettingsContext'
import { useProfile } from '../context/ProfileContext'

import aboutLeafImage from '../assets/about-leaf.jpg'

function SimplePage({ title, subtitle, bannerImage, bannerAlt }: SimplePageProps) {
  const [loggingOut, setLoggingOut] = useState(false)
  const [loggingOutAll, setLoggingOutAll] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const profileMenuRef = useRef<HTMLDivElement>(null)
  const [profileActionError, setProfileActionError] = useState('')
  const [profileMenuOpen, setProfileMenuOpen] = useState(false)
  const [viewProfileImage, setViewProfileImage] = useState(false)
  const [editingBio, setEditingBio] = useState(false)
  const [bioDraft, setBioDraft] = useState('')
  const [savingBio, setSavingBio] = useState(false)

  useEffect(() => {
    if (!profileMenuOpen) return

    function handleOutsidePointer(event: PointerEvent) {
      if (profileMenuRef.current && !profileMenuRef.current.contains(event.target as Node)) {
        setProfileMenuOpen(false)
      }
    }

    function handleEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') setProfileMenuOpen(false)
    }

    document.addEventListener('pointerdown', handleOutsidePointer)
    document.addEventListener('keydown', handleEscape)
    return () => {
      document.removeEventListener('pointerdown', handleOutsidePointer)
      document.removeEventListener('keydown', handleEscape)
    }
  }, [profileMenuOpen])

  const navigate = useNavigate()
  const { logout, status } = useAuth()
  const { confirmLogout, setConfirmLogout } = useSettings()

  const {
    profile,
    profileImageSrc,
    profileLoading,
    profileUploading,
    profileError,
    refreshProfile,
    uploadProfileImage,
    removeProfileImage,
    updateProfile,
  } = useProfile()

  async function handleProfileImageChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return

    const allowedTypes = ['image/jpeg', 'image/png']
    if (!allowedTypes.includes(file.type)) {
      setProfileActionError('Unsupported image format. Please choose a JPG, JPEG or PNG image.')
      return
    }
    if (file.size > 2 * 1024 * 1024) {
      setProfileActionError('The profile picture must be 2 MB or smaller.')
      return
    }

    setProfileActionError('')
    try {
      await uploadProfileImage(file)
    } catch {
      // The shared profile context displays the API error.
    }
  }

  async function handleRemoveProfileImage() {
    if (!window.confirm('Remove your profile picture?')) return
    setProfileActionError('')
    try {
      await removeProfileImage()
    } catch {
      // The shared profile context displays the API error.
    }
  }

  async function handleSaveBio() {
    setSavingBio(true)
    setProfileActionError('')
    try {
      await updateProfile({ bio: bioDraft })
      setEditingBio(false)
    } catch {
      // The shared profile context displays the API error. Keep the text so it can be retried.
    } finally {
      setSavingBio(false)
    }
  }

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
    } catch {
      // A session may already have been revoked (for example, after password reset).
      // The frontend still signs out locally; the backend should clear invalid cookies.
    } finally {
      setLoggingOutAll(false)
      navigate('/login', { replace: true })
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

      {bannerImage && title !== 'My Profile' && title !== 'Settings' && (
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
              <p>Checking your account session...</p>
            </div>
          )}

          {status === 'unreachable' && (
            <div className="profile-info-panel">
              <h2>Profile unavailable</h2>
              <p>LeafDoc could not connect to the server. Please try again when the backend is available.</p>
            </div>
          )}

          {status === 'unauthenticated' && (
            <div className="profile-info-panel">
              <h2>Please sign in again</h2>
              <p>Your session is no longer active.</p>
              <button type="button" className="history-link" onClick={() => navigate('/login')}>Go to Login</button>
            </div>
          )}

          {status === 'authenticated' && (
            <>
              {profileLoading && (
                <div className="profile-info-panel">
                  <p>Loading your profile...</p>
                </div>
              )}

              {profileError && !profile && (
                <div className="profile-info-panel" role="alert">
                  <h2>Unable to load profile</h2>
                  <p>{profileError}</p>
                  <button
                    type="button"
                    className="history-link"
                    onClick={() => { void refreshProfile().catch(() => undefined) }}
                  >
                    Try again
                  </button>
                </div>
              )}

              {profile && !profileLoading && (
                <>
                  <div className="profile-info-panel">
                    <div className="profile-user-heading">
                      <div className="profile-avatar-action-wrap" ref={profileMenuRef}>
                        {profileImageSrc ? (
                          <img
                            className="profile-user-avatar"
                            src={profileImageSrc}
                            alt={`${profile.name}'s profile`}
                          />
                        ) : (
                          <div className="profile-user-avatar">
                            {(profile.name?.trim()?.[0] || 'L').toUpperCase()}
                          </div>
                        )}
                        <input
                          ref={fileInputRef}
                          className="profile-picture-file-input"
                          type="file"
                          accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                          onChange={handleProfileImageChange}
                        />
                        <button
                          type="button"
                          className="profile-avatar-camera-button"
                          onClick={() => setProfileMenuOpen(open => !open)}
                          aria-label="Manage profile picture"
                          aria-expanded={profileMenuOpen}
                          aria-haspopup="menu"
                          disabled={profileUploading}
                          title={profileUploading ? 'Uploading picture...' : 'Manage profile picture'}
                        >
                          <Camera size={22} strokeWidth={2.2} />
                        </button>
                        {profileMenuOpen && (
                          <div className="profile-picture-menu" role="menu" aria-label="Profile picture options">
                            <button
                              type="button"
                              role="menuitem"
                              onClick={() => {
                                setProfileMenuOpen(false)
                                fileInputRef.current?.click()
                              }}
                              disabled={profileUploading}
                            >
                              <Upload size={19} />
                              <span>Change picture</span>
                            </button>
                            <button
                              type="button"
                              role="menuitem"
                              onClick={() => {
                                setProfileMenuOpen(false)
                                if (profileImageSrc) setViewProfileImage(true)
                                else setProfileActionError('You have not uploaded a profile picture yet.')
                              }}
                              disabled={!profileImageSrc}
                            >
                              <Eye size={19} />
                              <span>View picture</span>
                            </button>
                            <button
                              type="button"
                              role="menuitem"
                              className="profile-picture-menu-remove"
                              onClick={() => {
                                setProfileMenuOpen(false)
                                if (profileImageSrc) void handleRemoveProfileImage()
                                else setProfileActionError('There is no profile picture to remove.')
                              }}
                              disabled={!profileImageSrc || profileUploading}
                            >
                              <Trash2 size={19} />
                              <span>Remove picture</span>
                            </button>
                          </div>
                        )}
                      </div>

                      <div>
                        <h2>{profile.name}</h2>
                        <p>{profile.email}</p>
                      </div>
                      <span className="profile-status">Active</span>
                    </div>
                    {(profileActionError || profileError) && (
                      <p className="profile-action-error" role="alert">
                        {profileActionError || profileError}
                      </p>
                    )}
                    <div className="profile-info-heading">
                      <h2>Account Information</h2>
                    </div>

                    <div className="profile-info-grid">
                      <div className="profile-info-item">
                        <span>Account ID</span>
                        <strong>{profile.id}</strong>
                      </div>
                      <div className="profile-info-item">
                        <span>Email Address</span>
                        <strong>{profile.email}</strong>
                      </div>
                      <div className="profile-info-item">
                        <span>Member Since</span>
                        <strong>{new Date(profile.joinedAt).toLocaleDateString()}</strong>
                      </div>

                    </div>
                    <div className="profile-picture-upload-hint">
                      <strong>Profile picture</strong>
                      <span>JPG, JPEG or PNG · Maximum file size: 2 MB</span>
                    </div>

                    <div className="profile-bio">
                      <label htmlFor="profile-bio-input">About Me</label>

                      {editingBio ? (
                        <>
                          <textarea
                            id="profile-bio-input"
                            value={bioDraft}
                            onChange={event => setBioDraft(event.target.value)}
                            maxLength={1000}
                            rows={4}
                            placeholder="Tell us about your plants and gardening"
                            autoFocus
                          />
                          <small>{bioDraft.length} / 1000</small>
                          <div className="profile-bio-actions">
                            <button type="button" onClick={() => void handleSaveBio()} disabled={savingBio}>
                              {savingBio ? 'Saving...' : 'Save bio'}
                            </button>
                            <button type="button" onClick={() => setEditingBio(false)} disabled={savingBio}>
                              Cancel
                            </button>
                          </div>
                        </>
                      ) : (
                        <>
                          <p>{profile.bio || 'You have not written a bio yet.'}</p>
                          <div className="profile-bio-actions">
                            <button
                              type="button"
                              onClick={() => {
                                setBioDraft(profile.bio ?? '')
                                setEditingBio(true)
                              }}
                            >
                              {profile.bio ? 'Edit bio' : 'Add bio'}
                            </button>
                          </div>
                        </>
                      )}
                    </div>


                  </div>

                  {viewProfileImage && profileImageSrc && (
                    <div className="profile-image-viewer" role="dialog" aria-modal="true" aria-label="Profile picture">
                      <button
                        type="button"
                        className="profile-image-viewer-backdrop"
                        aria-label="Close profile picture"
                        onClick={() => setViewProfileImage(false)}
                      />
                      <div className="profile-image-viewer-content">
                        <button
                          type="button"
                          className="profile-image-viewer-close"
                          onClick={() => setViewProfileImage(false)}
                        >
                          Close
                        </button>
                        <img src={profileImageSrc} alt={`${profile.name}'s full-size profile`} />
                        <strong>{profile.name}</strong>
                      </div>
                    </div>
                  )}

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
        </>
      )}

      {title === 'Settings' && (
        <div className="settings-page-content">
          <section className="profile-info-panel settings-section">
            <div className="settings-section-heading">
              <div className="settings-section-icon"><ShieldCheck size={19} /></div>
              <div>
                <h2>Account Preferences</h2>
                <p>Manage your sign-out behaviour.</p>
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

            <p className="profile-data-note">
              <ShieldCheck size={15} />
              This preference is stored in this browser.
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
                <p>Profile pictures: JPG, JPEG or PNG only, up to 2 MB. Leaf analysis image limits may differ.</p>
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
                <p>Your logout confirmation preference is saved in this browser and is not synchronised between devices.</p>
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

      {bannerImage && (title === 'My Profile' || title === 'Settings') && (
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
    </section>
  )
}

export default SimplePage
