export interface LoginRequest { email: string; password: string }
export interface RegisterRequest { name: string; email: string; password: string } // no role
export interface AuthUser { userId: number; role: string; sessionId: string }