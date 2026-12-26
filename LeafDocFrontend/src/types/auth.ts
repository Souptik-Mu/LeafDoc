export interface LoginRequest { email: string; password: string }
export interface RegisterRequest { name: string; email: string; password: string } // no role
// The current API documents userId, role and sessionId only.
// These optional fields are rendered only if /auth/me supplies them.
export interface AuthUser {
  userId: number
  role: string
  sessionId: string
  name?: string | null
  email?: string | null
  createdAt?: string | null
}