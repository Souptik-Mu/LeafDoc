import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function ProtectedRoute({ children }: { children: ReactNode }) {
  const { status, refresh } = useAuth()
  const location = useLocation()

  if (status === 'loading') {
    return <div className="auth-loading">Loading your garden...</div>
  }

  if (status === 'unreachable') {
    return (
      <div className="auth-loading">
        Can't reach the LeafDoc server. <button onClick={refresh}>Retry</button>
      </div>
    )
  }

  if (status === 'unauthenticated') {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  return <>{children}</>
}