
import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import {
  UserRound,
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
} from 'lucide-react'

import leafdocLogo from '../assets/LEAFDOC ICON IMAGE.jpeg'
import { useAuth } from '../context/AuthContext'
import { getErrorMessage } from '../api/axios'
import './Auth.css'

function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const navigate = useNavigate()
  const location = useLocation()
  const { login } = useAuth()

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setLoading(true)

    try {
      await login({
        email: email.trim().toLowerCase(),
        password,
      })

      const from =
        (location.state as { from?: string } | null)?.from ?? '/dashboard'

      navigate(from, { replace: true })
    } catch (err) {
      setError(
        getErrorMessage(err, 'Unable to sign in. Please try again.')
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-visual">
        <div className="auth-brand">
          <img
            className="auth-logo"
            src={leafdocLogo}
            alt="LeafDoc logo"
          />
          <span>LEAFDOC</span>
        </div>

        <div className="auth-visual-copy">
          <span className="auth-kicker">
            YOUR PERSONAL PLANT COMPANION
          </span>

          <h1>
            The best app
            <br />
            <em>for your plants.</em>
          </h1>

          <p>
            Understand your plants, explore their health and help your
            garden grow with confidence.
          </p>
        </div>

        <div className="auth-visual-footer">
          A HEALTHIER GARDEN STARTS HERE
        </div>
      </section>

      <section className="auth-panel">
        <div className="auth-form-wrap">
          <div className="auth-mobile-brand">
            <img
              className="auth-logo"
              src={leafdocLogo}
              alt="LeafDoc logo"
            />
            <span>LEAFDOC</span>
          </div>

          <span className="auth-kicker">WELCOME BACK</span>

          <h2>Sign in to LeafDoc</h2>

          <p className="auth-subtitle">
            Login to your account and continue caring for your plants.
          </p>

          <form onSubmit={handleSubmit} className="auth-form">
            <label htmlFor="email">Email address</label>

            <div className="auth-input-wrap">
              <UserRound size={18} />

              <input
                id="email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={event => setEmail(event.target.value)}
                autoComplete="username"
                required
              />
            </div>

            <label htmlFor="password">Password</label>

            <div className="auth-input-wrap">
              <Lock size={18} />

              <input
                id="password"
                type={showPassword ? 'text' : 'password'}
                placeholder="Enter your password"
                value={password}
                onChange={event => setPassword(event.target.value)}
                autoComplete="current-password"
                required
              />

              <button
                className="password-toggle"
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={
                  showPassword ? 'Hide password' : 'Show password'
                }
              >
                {showPassword ? (
                  <EyeOff size={18} />
                ) : (
                  <Eye size={18} />
                )}
              </button>
            </div>

            <div className="forgot-password-row">
              <Link to="/forgot-password">
                Forgot password?
              </Link>
            </div>

            {error && (
              <div className="auth-error" role="alert">
                {error}
              </div>
            )}

            <button
              className="auth-submit"
              type="submit"
              disabled={loading}
            >
              {loading ? 'Signing in...' : 'Login'}
              <ArrowRight size={17} />
            </button>
          </form>

          <p className="auth-switch">
            Don't have an account? <Link to="/register">Sign up</Link>
          </p>
        </div>
      </section>
    </main>
  )
}

export default Login
