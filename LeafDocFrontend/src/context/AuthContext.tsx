import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import axios from 'axios'
import { authApi } from '../api/authApi'
import { ensureCsrfToken, invalidateCsrfToken, setUnauthorizedHandler } from '../api/axios'
import type { AuthUser, LoginRequest, RegisterRequest } from '../types/auth'

type Status = 'loading' | 'authenticated' | 'unauthenticated' | 'unreachable'
interface Ctx {
  user: AuthUser | null; status: Status
  login: (d: LoginRequest) => Promise<void>
  register: (d: RegisterRequest) => Promise<void>
  logout: () => Promise<void>
  refresh: () => Promise<void>
}
const AuthContext = createContext<Ctx | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [status, setStatus] = useState<Status>('loading')

  const refresh = useCallback(async () => {
    try { setUser(await authApi.me()); setStatus('authenticated') }
    catch (e) {
      setUser(null)
      setStatus(axios.isAxiosError(e) && !e.response ? 'unreachable' : 'unauthenticated')
    }
  }, [])

  useEffect(() => {
    void ensureCsrfToken()
    void refresh()
  }, [refresh])
  useEffect(() => {
    setUnauthorizedHandler(() => { setUser(null); setStatus('unauthenticated') })
    return () => setUnauthorizedHandler(null)
  }, [])

  const login = async (d: LoginRequest) => {
    await authApi.login(d)
    invalidateCsrfToken()
    await refresh()
  }
  const register = (d: RegisterRequest) => authApi.register(d)
  const logout = async () => {
    try { await authApi.logout() }
    finally {
      invalidateCsrfToken()
      setUser(null)
      setStatus('unauthenticated')
    }
  }

  return <AuthContext.Provider value={{ user, status, login, register, logout, refresh }}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}