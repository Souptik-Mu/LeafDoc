import { useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'

import Sidebar from '../components/Sidebar'
import Topbar from '../components/Topbar'

function AppLayout() {
  const [menuOpen, setMenuOpen] = useState(false)
  const location = useLocation()
  const pageTheme = location.pathname.split('/')[1] || 'dashboard'

  const closeMenu = () => setMenuOpen(false)

  return (
    <div className={`app-shell theme-${pageTheme}`}>
      {menuOpen && (
        <button
          type="button"
          className="sidebar-backdrop"
          aria-label="Close navigation menu"
          onClick={closeMenu}
        />
      )}
      <Sidebar menuOpen={menuOpen} onNavigate={closeMenu} />

      <main className="main-area">
        <Topbar menuOpen={menuOpen} onToggleMenu={() => setMenuOpen(!menuOpen)} />

        <div className="page-content">
          <Outlet />
        </div>
      </main>
    </div>
  )
}

export default AppLayout