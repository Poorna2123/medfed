import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function ProtectedRoute({ children, requiredRole }) {
  const { isAuthenticated, user } = useAuth()

  if (!isAuthenticated) return <Navigate to="/login" replace />

  if (requiredRole) {
    const roleHierarchy = { admin: 3, researcher: 2, hospital_client: 1 }
    const userLevel = roleHierarchy[user?.role] || 0
    const required = roleHierarchy[requiredRole] || 0
    if (userLevel < required) return <Navigate to="/dashboard" replace />
  }

  return children
}
