import { api } from './axios'
import type { AuthUser, LoginRequest, RegisterRequest } from '../types/auth'

export const authApi = {
  register:       (d: RegisterRequest) => api.post('/auth/register', d).then(() => undefined),
  login:          (d: LoginRequest)    => api.post('/auth/login', d).then(() => undefined),
  verifyEmail:    (token: string)      => api.post('/auth/verify-email', null, { params: { token } }).then(() => undefined),
  forgotPassword: (email: string)      => api.post('/auth/forgot-password', null, { params: { email } }).then(() => undefined),
  resetPassword:  (token: string, newPassword: string) => api.post('/auth/reset-password', { token, newPassword }).then(() => undefined),
  me:             ()                   => api.get<AuthUser>('/auth/me').then(r => r.data),
  logout:         ()                   => api.post('/auth/logout').then(() => undefined),
  logoutAll:      ()                   => api.post('/auth/logout-all').then(() => undefined),
}