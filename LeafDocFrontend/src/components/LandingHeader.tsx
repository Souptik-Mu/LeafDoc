
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Menu, Sprout, X } from 'lucide-react'
import logo from '../assets/LEAFDOC ICON IMAGE.jpeg'
import './LandingHeader.css'

function LandingHeader() {
  const [menuOpen, setMenuOpen] = useState(false)

  const closeMenu = () => setMenuOpen(false)

  return (
    <header className="landing-header">
      <Link to="/" className="landing-brand" onClick={closeMenu}>
        <img src={logo} alt="LEAFDOC logo" />
        <span>LEAFDOC</span>
      </Link>

      <button
        className="mobile-menu-button"
        onClick={() => setMenuOpen(!menuOpen)}
        aria-label="Toggle navigation"
      >
        {menuOpen ? <X size={23} /> : <Menu size={23} />}
      </button>

      <nav className={`landing-nav ${menuOpen ? 'nav-open' : ''}`}>
        <a href="#about" onClick={closeMenu}>About Us</a>
        <a href="#features" onClick={closeMenu}>Features</a>
        <a href="#how-it-works" onClick={closeMenu}>How It Works</a>

        <div className="landing-nav-actions">
          <Link to="/login" className="nav-login" onClick={closeMenu}>
            Log In
          </Link>

          <Link to="/register" className="nav-register" onClick={closeMenu}>
            Get Started <Sprout size={17} />
          </Link>
        </div>
      </nav>
    </header>
  )
}

export default LandingHeader
