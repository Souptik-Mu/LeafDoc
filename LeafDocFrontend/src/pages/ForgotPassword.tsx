
import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Mail, ArrowRight, CheckCircle2 } from 'lucide-react'

import { authApi } from '../api/authApi'
import { getErrorMessage } from '../api/axios'
import './Auth.css'

function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setSuccess(false)
    setLoading(true)

    try {
      await authApi.forgotPassword(email.trim().toLowerCase())
      setSuccess(true)
    } catch (err) {
      setError(
        getErrorMessage(err, 'Unable to process your request. Please try again.')
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="verify-page">
      <section className="verify-card">
        <div className="verify-icon">
          {success ? <CheckCircle2 size={30} /> : <Mail size={30} />}
        </div>

        <span className="auth-kicker">ACCOUNT RECOVERY</span>
        <h2>Forgot your password?</h2>
        <p className="auth-subtitle">
          Enter the email address associated with your LeafDoc account.
          We will process your password-reset request.
        </p>

        {success ? (
          <div className="auth-success" role="status">
            If the account is eligible, a password-reset email will be sent.
            Please check your inbox.
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="auth-form">
            <label htmlFor="forgot-email">Email address</label>

            <div className="auth-input-wrap">
              <Mail size={18} />
              <input
                id="forgot-email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={event => setEmail(event.target.value)}
                autoComplete="email"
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
              disabled={loading}
            >
              {loading ? 'Sending request...' : 'Send reset link'}
              <ArrowRight size={17} />
            </button>
          </form>
        )}

        <p className="auth-switch">
          Remember your password? <Link to="/login">Back to Login</Link>
        </p>
      </section>
    </main>
  )
}

export default ForgotPassword
