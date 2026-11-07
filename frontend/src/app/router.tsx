import { createBrowserRouter, Navigate } from 'react-router-dom'
import { AuthPage } from '../features/auth/components/AuthPage'
import { HomePage } from './HomePage'
import { ProtectedRoute } from './ProtectedRoute'

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <AuthPage mode="login" />,
  },
  {
    path: '/register',
    element: <AuthPage mode="register" />,
  },
  {
    element: <ProtectedRoute />,
    children: [{ path: '/', element: <HomePage /> }],
  },
  {
    path: '*',
    element: <Navigate to="/" replace />,
  },
])
