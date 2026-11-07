import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../features/auth/hooks/useAuth'

export function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth()

  if (isLoading) {
    return (
      <main className="session-loading" aria-label="Проверяем сессию">
        <span className="loading-mark" />
      </main>
    )
  }

  return isAuthenticated ? <Outlet /> : <Navigate to="/login" replace />
}
