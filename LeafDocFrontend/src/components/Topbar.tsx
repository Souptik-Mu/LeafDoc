import { UserRound } from 'lucide-react'
import leafdocIcon from '../assets/LEAFDOC ICON IMAGE.jpeg'
import { NavLink } from 'react-router-dom'

import { useProfile } from '../context/ProfileContext'

type TopbarProps = {
  onToggleMenu: () => void
  menuOpen: boolean
}

function Topbar({ onToggleMenu, menuOpen }: TopbarProps) {
  const { profile, profileImageSrc } = useProfile()

  return (
    <header className="topbar">
      <button
        className="mobile-menu"
        onClick={onToggleMenu}
        aria-label="Toggle navigation"
        aria-expanded={menuOpen}
      >
        <span />
        <span />
        <span />
      </button>

      <div className="topbar-brand">
        <img className="topbar-leafdoc-logo" src={leafdocIcon} alt="LeafDoc logo" />
        <div className="topbar-breadcrumb">
          Your garden <span>/</span> Overview
        </div>
      </div>

      <div className="topbar-right">
        <span className="topbar-message">
          A greener day starts here
        </span>
        <NavLink to="/profile" className="topbar-avatar" aria-label="Open your profile">
          {profileImageSrc ? (
            <img src={profileImageSrc} alt="" />
          ) : profile?.name ? (
            <span>{profile.name.trim()[0]?.toUpperCase() || 'L'}</span>
          ) : (
            <UserRound size={19} />
          )}
        </NavLink>
      </div>
    </header>
  )
}

export default Topbar
