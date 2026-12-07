import axios, { AxiosError } from 'axios'

const baseURL = import.meta.env.VITE_API_URL
if (!baseURL) {
  throw new Error('VITE_API_URL is not set. Add it to .env.local and restart the dev server.')
}

export const api = axios.create({
  baseURL,
  withCredentials: true,
})

let onUnauthorized: (() => void) | null = null
export const setUnauthorizedHandler = (fn: (() => void) | null) => { onUnauthorized = fn }

api.interceptors.response.use(
  res => res,
  (error: AxiosError) => {
    const url = error.config?.url ?? ''
    const isAuthProbe = ['/auth/login', '/auth/me', '/auth/verify-email'].some(p => url.startsWith(p))
    if (error.response?.status === 401 && !isAuthProbe) onUnauthorized?.() // session expired mid-use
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