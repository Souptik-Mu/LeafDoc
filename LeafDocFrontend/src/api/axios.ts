import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'

const baseURL = import.meta.env.VITE_API_URL
if (!baseURL) {
  throw new Error('VITE_API_URL is not set. Add it to .env.local and restart the dev server.')
}

export const api = axios.create({
  baseURL,
  withCredentials: true,
})

const CSRF_COOKIE = 'XSRF-TOKEN'
const CSRF_HEADER = 'X-XSRF-TOKEN'
const SAFE_METHODS = new Set(['get', 'head', 'options', 'trace'])

type CsrfRetryConfig = InternalAxiosRequestConfig & { _csrfRetried?: boolean }

function readCookie(name: string): string | null {
  const entry = document.cookie.split('; ').find(row => row.startsWith(`${name}=`))
  return entry ? decodeURIComponent(entry.slice(name.length + 1)) : null
}

let csrfInFlight: Promise<void> | null = null

/** Drops the CSRF cookie so the next state-changing call gets a fresh token. */
export function invalidateCsrfToken(): void {
  document.cookie = `${CSRF_COOKIE}=; Max-Age=0; Path=/; SameSite=Lax`
}

/** Calls GET /auth/csrf once when the XSRF-TOKEN cookie is missing. */
export function ensureCsrfToken(): Promise<void> {
  if (readCookie(CSRF_COOKIE)) return Promise.resolve()
  if (!csrfInFlight) {
    csrfInFlight = api
      .get('/auth/csrf')
      .then(() => undefined)
      .catch(() => undefined) // the original POST will report any real failure
      .finally(() => { csrfInFlight = null })
  }
  return csrfInFlight
}

api.interceptors.request.use(async config => {
  if (!SAFE_METHODS.has((config.method ?? 'get').toLowerCase())) {
    await ensureCsrfToken()
    const token = readCookie(CSRF_COOKIE)
    if (token) config.headers.set(CSRF_HEADER, token)
  }
  return config
})

let onUnauthorized: (() => void) | null = null
export const setUnauthorizedHandler = (fn: (() => void) | null) => { onUnauthorized = fn }

api.interceptors.response.use(
  res => res,
  async (error: AxiosError) => {
    const config = error.config as CsrfRetryConfig | undefined
    const status = error.response?.status
    const data = error.response?.data as { message?: string; error?: string } | undefined

    // CSRF token missing or rotated: fetch a fresh one and retry once.
    if (status === 403 && data?.error === 'CSRF_INVALID' && config && !config._csrfRetried) {
      config._csrfRetried = true
      await ensureCsrfToken()
      const token = readCookie(CSRF_COOKIE)
      if (token) config.headers.set(CSRF_HEADER, token)
      return api.request(config)
    }

    const url = config?.url ?? ''
    const isAuthProbe = ['/auth/login', '/auth/me', '/auth/verify-email'].some(p => url.startsWith(p))
    if (status === 401 && !isAuthProbe) onUnauthorized?.() // session expired mid-use
    return Promise.reject(error)
  },
)

export function getErrorMessage(error: unknown, fallback = 'Something went wrong. Please try again.') {
  if (axios.isAxiosError(error)) {
    if (!error.response) return 'Cannot reach the server. Is the backend running?'
    if (error.response.status === 413) return 'Image is too large (max 2 MB).'
    const d = error.response.data as { message?: string; error?: string } | undefined
    return d?.message || d?.error || fallback
  }
  return fallback
}
