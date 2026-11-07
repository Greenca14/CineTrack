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
  refresh as refreshRequest,
  register as registerRequest,
} from '../api'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import { setAccessToken } from '../../../shared/lib/http'
import { AuthContext } from './authContext'

export function AuthProvider({ children }: PropsWithChildren) {
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [sessionError, setSessionError] = useState<string | null>(null)
  const [username, setUsername] = useState<string | null>(null)

  const clearSession = useCallback(() => {
    setAccessToken(null)
    setIsAuthenticated(false)
    setUsername(null)
  }, [])

  useEffect(() => {
    let active = true

    async function restoreSession() {
      try {
        const token = await refreshRequest()
        if (active) {
          setAccessToken(token.access_token)
          setIsAuthenticated(true)
        }
      } catch (error) {
        clearSession()
        if (
          active &&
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

  const login = useCallback(async (payload: Parameters<typeof loginRequest>[0]) => {
    const token = await loginRequest(payload)
    setAccessToken(token.access_token)
    setIsAuthenticated(true)
    setSessionError(null)
    setUsername(null)
  }, [])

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
    await logoutRequest()
    clearSession()
    setSessionError(null)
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
