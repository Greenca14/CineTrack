import { createContext } from 'react'
import type { LoginPayload, RegisterPayload } from '../api'

export type AuthContextValue = {
  isAuthenticated: boolean
  isLoading: boolean
  sessionError: string | null
  username: string | null
  login: (payload: LoginPayload) => Promise<void>
  register: (payload: RegisterPayload) => Promise<void>
  logout: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)
