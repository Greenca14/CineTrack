import { useQueryClient } from '@tanstack/react-query'
import axios from 'axios'
import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type PropsWithChildren,
} from 'react'
import {
  login as loginRequest,
  logout as logoutRequest,
  me as meRequest,
  refresh as refreshRequest,
  register as registerRequest,
} from '../api'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import { setAccessToken } from '../../../shared/lib/http'
import { AuthContext } from './authContext'

export function AuthProvider({ children }: PropsWithChildren) {
  const queryClient = useQueryClient()
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [sessionError, setSessionError] = useState<string | null>(null)
  const [username, setUsername] = useState<string | null>(null)

  const clearSession = useCallback(() => {
    setAccessToken(null)
    setIsAuthenticated(false)
    setUsername(null)
    // Never show the previous account's diary, library or profile to the next user.
    queryClient.clear()
  }, [queryClient])

  const loadCurrentUser = useCallback(async () => {
    const profile = await meRequest()
    setUsername(profile.username)
    return profile
  }, [])

  useEffect(() => {
    let active = true

    async function restoreSession() {
      try {
        const token = await refreshRequest()
        if (!active) return
        setAccessToken(token.access_token)
        const profile = await meRequest()
        if (!active) return
        setUsername(profile.username)
        setIsAuthenticated(true)
      } catch (error) {
        if (!active) return
        clearSession()
        if (
          !(axios.isAxiosError(error) && error.response?.status === 401)
        ) {
          setSessionError(
            getApiErrorMessage(
              error,
              'Не удалось проверить сохранённую сессию. Попробуйте войти.',
            ),
          )
        }
      } finally {
        if (active) {
          setIsLoading(false)
        }
      }
    }

    void restoreSession()

    function handleExpiredSession() {
      clearSession()
    }

    window.addEventListener('cinetrack:session-expired', handleExpiredSession)
    return () => {
      active = false
      window.removeEventListener(
        'cinetrack:session-expired',
        handleExpiredSession,
      )
    }
  }, [clearSession])

  const login = useCallback(
    async (payload: Parameters<typeof loginRequest>[0]) => {
      const token = await loginRequest(payload)
      setAccessToken(token.access_token)
      try {
        await loadCurrentUser()
      } catch {
        // The token is valid even if the profile call failed; retry lazily.
        setUsername(null)
      }
      setIsAuthenticated(true)
      setSessionError(null)
    },
    [loadCurrentUser],
  )

  const register = useCallback(
    async (payload: Parameters<typeof registerRequest>[0]) => {
      const user = await registerRequest(payload)
      const token = await loginRequest({
        email: payload.email,
        password: payload.password,
      })
      setAccessToken(token.access_token)
      setSessionError(null)
      setUsername(user.username)
      setIsAuthenticated(true)
    },
    [],
  )

  const logout = useCallback(async () => {
    try {
      await logoutRequest()
    } catch {
      // A failed server-side logout must still end the local session.
    } finally {
      clearSession()
      setSessionError(null)
    }
  }, [clearSession])

  const value = useMemo(
    () => ({
      isAuthenticated,
      isLoading,
      sessionError,
      username,
      login,
      register,
      logout,
    }),
    [isAuthenticated, isLoading, sessionError, username, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
