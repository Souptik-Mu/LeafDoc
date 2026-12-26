
import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
  CheckCircle2,
} from 'lucide-react'

import { authApi } from '../api/authApi'
import { getErrorMessage } from '../api/axios'
import './Auth.css'

function ResetPassword() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token') ?? ''

  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')

    if (!token) {
      setError('The password reset link is missing or invalid.')
      return
    }

    if (password.length < 8) {
      setError('Password must contain at least 8 characters.')
      return
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setLoading(true)

    try {
      await authApi.resetPassword(token, password)
      setSuccess(true)
    } catch (err) {
      setError(
        getErrorMessage(err, 'Unable to reset your password. Please try again.')
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="verify-page">
      <section className="verify-card">
        <div className="auth-mobile-brand">
          <span>LEAFDOC</span>
        </div>

        {success ? (
          <div className="auth-success">
            <span className="success-icon">
              <CheckCircle2 size={30} />
            </span>

            <span className="auth-kicker">PASSWORD UPDATED</span>
            <h2>Password reset successful</h2>

            <p className="auth-subtitle">
              Your password has been changed successfully.
              You can now sign in using your new password.
            </p>

            <Link className="auth-submit auth-submit-link" to="/login">
              Back to sign in <ArrowRight size={17} />
            </Link>
          </div>
        ) : (
          <>
            <span className="verify-icon">
              <Lock size={27} />
            </span>

            <span className="auth-kicker">ACCOUNT SECURITY</span>
            <h2>Reset your password</h2>

            <p className="auth-subtitle">
              Choose a new password for your LeafDoc account.
            </p>

            <form onSubmit={handleSubmit} className="auth-form">
              <label htmlFor="new-password">New password</label>

              <div className="auth-input-wrap">
                <Lock size={18} />

                <input
                  id="new-password"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="At least 8 characters"
                  value={password}
                  onChange={event => setPassword(event.target.value)}
                  autoComplete="new-password"
                  minLength={8}
                  required
                />

                <button
                  className="password-toggle"
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>

              <label htmlFor="confirm-password">Confirm new password</label>

              <div className="auth-input-wrap">
                <Lock size={18} />

                <input
                  id="confirm-password"
                  type="password"
                  placeholder="Re-enter your new password"
                  value={confirmPassword}
                  onChange={event => setConfirmPassword(event.target.value)}
                  autoComplete="new-password"
                  required
                />
              </div>

              {error && (
                <div className="auth-error" role="alert">
                  {error}
                </div>
              )}

              <button
                className="auth-submit"
                type="submit"
                disabled={loading || !token}
              >
                {loading ? 'Updating password...' : 'Reset password'}
                <ArrowRight size={17} />
              </button>
            </form>

            {!token && (
              <p className="auth-error" role="alert">
                No reset token was found in this link. Please request a new
                password reset email.
              </p>
            )}

            <p className="auth-switch">
              Remember your password? <Link to="/login">Sign in</Link>
            </p>
          </>
        )}
      </section>
    </main>
  )
}

export default ResetPassword
