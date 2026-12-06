
import { Link } from 'react-router-dom'
import { Leaf, ArrowUpRight } from 'lucide-react'
import logo from '../assets/LEAFDOC ICON IMAGE.jpeg'
import './LandingFooter.css'

function LandingFooter() {
  return (
    <footer className="landing-footer">

      <div className="footer-main">

        {/* Brand and About */}
        <div className="footer-about">

          <div className="footer-brand">
            <img src={logo} alt="LeafDoc Logo" />
            <span>LEAFDOC</span>
          </div>

          <p className="footer-tagline">
            Rooted in care. Growing with knowledge.
          </p>

          <h3>About LeafDoc</h3>

          <p className="footer-description">
            LEAFDOC is designed to help everyday gardeners understand
            plant health through leaf image analysis. Upload a leaf
            image, explore possible disease conditions and manage
            your personal garden in one place.
          </p>

        </div>

        {/* Explore Links */}
        <div className="footer-links">

          <h3>Explore</h3>

          <Link to="/login">
            Log In <ArrowUpRight size={14} />
          </Link>

          <Link to="/register">
            Sign Up <ArrowUpRight size={14} />
          </Link>

          <a href="#features">
            Our Features <ArrowUpRight size={14} />
          </a>

          <a href="#how-it-works">
            How It Works <ArrowUpRight size={14} />
          </a>

          <a href="#about">
            About Us <ArrowUpRight size={14} />
          </a>

        </div>

        {/* Project Information */}
        <div className="footer-info">

          <div className="footer-leaf-icon">
            <Leaf size={30} strokeWidth={1.3} />
          </div>

          <h3>Grow with Care</h3>

          <p>
            Every leaf has a story. Let LeafDoc help you
            understand yours.
          </p>

          <Link to="/register" className="footer-cta">
            Get Started <ArrowUpRight size={17} />
          </Link>

        </div>

      </div>

      {/* Bottom Copyright */}
      <div className="footer-bottom">

        <p>
          © {new Date().getFullYear()} LEAFDOC. All rights reserved.
        </p>

        <p>
          Made for every plant lover.
        </p>

      </div>

    </footer>
  )
}

export default LandingFooter
