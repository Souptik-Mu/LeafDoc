import { useState } from 'react'
import { LogOut } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import type { SimplePageProps } from '../types/SimplePage'
import { useAuth } from '../context/AuthContext'

function SimplePage({ title, subtitle, bannerImage, bannerAlt }: SimplePageProps) {
  const [loggingOut, setLoggingOut] = useState(false)
  const navigate = useNavigate()
  const { logout } = useAuth()

  async function handleLogout() {
    if (loggingOut) return
    setLoggingOut(true)
    try {
      await logout()
    } finally {
      setLoggingOut(false)
      navigate('/login', { replace: true })
    }
  }

  const bannerClass =
    title === 'Analysis History' ? 'history-page-banner'
    : title === 'My Profile' ? 'profile-page-banner'
    : title === 'Settings' ? 'settings-page-banner'
    : ''

  const bannerLabel =
    title === 'Analysis History' ? 'YOUR PLANTS, YOUR JOURNEY'
    : title === 'My Profile' ? 'YOUR PERSONAL LEAFDOC SPACE'
    : title === 'Settings' ? 'YOUR PREFERENCES, YOUR WAY'
    : 'GROW AT YOUR OWN PACE'

  const bannerHeading =
    title === 'Analysis History' ? <>Every plant has a story<br />worth remembering.</>
    : title === 'My Profile' ? <>Your space,<br />your gardening journey.</>
    : title === 'Settings' ? <>Make your space<br />feel just right.</>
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
          <img src={bannerImage} alt={bannerAlt ?? 'Green plants growing in natural light'} />
          <div className="simple-page-banner-overlay" />
          <div className="simple-page-banner-copy">
            <span>{bannerLabel}</span>
            <h2>{bannerHeading}</h2>
          </div>
        </div>
      )}

      {title === 'My Profile' && (
        <div className="profile-logout-panel">
          <div><strong>Account session</strong><p>Sign out of your LeafDoc account on this device.</p></div>
          <button type="button" onClick={handleLogout} disabled={loggingOut}>
            <LogOut size={17} /> {loggingOut ? 'Signing out...' : 'Log out'}
          </button>
        </div>
      )}
    </section>
  )
}

export default SimplePage