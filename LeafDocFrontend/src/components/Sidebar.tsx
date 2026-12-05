import { useState } from 'react'
import { ChevronRight, LogOut, LoaderCircle } from 'lucide-react'
import { NavLink, useNavigate } from 'react-router-dom'

import leafdocIcon from '../assets/LEAFDOC ICON IMAGE.jpeg'
import { navigation, personalNavigation } from '../data/NavigationData'
import { logout } from '../services/authService'

type SidebarProps = {
  menuOpen: boolean
  onNavigate: () => void
}

function Sidebar({ menuOpen, onNavigate }: SidebarProps) {
  const navigate = useNavigate()
  const [loggingOut, setLoggingOut] = useState(false)

  async function handleLogout() {
    if (loggingOut) return
    setLoggingOut(true)
    try {
      await logout()
    } catch {
      // Continue to login if the server session has already expired.
    } finally {
      localStorage.removeItem('leafdoc_user')
      sessionStorage.removeItem('leafdoc_user')
      setLoggingOut(false)
      onNavigate()
      navigate('/login', { replace: true })
    }
  }

  return (
    <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
      <NavLink to="/dashboard" className="brand" onClick={onNavigate}>
        <span className="brand-mark"><img src={leafdocIcon} alt="LeafDoc logo" /></span>
        <span className="brand-name">LeafDoc</span>
      </NavLink>

      <div className="sidebar-navigation-scroll">
        <div className="sidebar-section">
          <p className="nav-label">MENU</p>
          <nav className="side-nav">
            {navigation.map(({ label, path, icon: Icon }) => (
              <NavLink key={path} to={path} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`} onClick={onNavigate}>
                <Icon size={19} strokeWidth={1.8} />
                <span>{label}</span>
                {path === '/analysis' && <span className="nav-new">NEW</span>}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="sidebar-section personal-section">
          <p className="nav-label">PERSONAL</p>
          <nav className="side-nav">
            {personalNavigation.map(({ label, path, icon: Icon }) => (
              <NavLink key={path} to={path} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`} onClick={onNavigate}>
                <Icon size={19} strokeWidth={1.8} />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>
        </div>
      </div>

      <div className="sidebar-bottom">
        

        <NavLink to="/profile" className="sidebar-user" onClick={onNavigate}>
          <div className="user-avatar">P</div>
          <div><strong>Plant Lover</strong><span>My LEAFDOC space</span></div>
          <ChevronRight size={17} />
        </NavLink>

        <button type="button" className="sidebar-logout" onClick={handleLogout} disabled={loggingOut}>
          {loggingOut ? <LoaderCircle className="spin" size={18} /> : <LogOut size={18} />}
          <span>{loggingOut ? 'Signing out...' : 'Log out'}</span>
        </button>
      </div>
    </aside>
  )
}

export default Sidebar
