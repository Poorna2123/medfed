import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { authAPI } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const stored = localStorage.getItem('medfed_user')
      return stored ? JSON.parse(stored) : null
    } catch { return null }
  })
  const [loading, setLoading] = useState(false)

  const login = useCallback(async (email, password) => {
    setLoading(true)
    try {
      const { data } = await authAPI.login(email, password)
      localStorage.setItem('medfed_token', data.access_token)
      const userData = {
        user_id: data.user_id,
        email: data.email,
        role: data.role,
        full_name: data.full_name,
      }
      localStorage.setItem('medfed_user', JSON.stringify(userData))
      setUser(userData)
      return { success: true }
    } catch (err) {
      // Network error = backend not reachable
      if (!err.response) {
        return {
          success: false,
          error: 'Cannot reach the backend server. Make sure the backend is running on port 8002.'
        }
      }
      // 401 = wrong credentials
      if (err.response?.status === 401) {
        return { success: false, error: 'Incorrect email or password.' }
      }
      // Other HTTP error
      const detail = err.response?.data?.detail
      return {
        success: false,
        error: typeof detail === 'string' ? detail : 'Login failed. Please try again.'
      }
    } finally {
      setLoading(false)
    }
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem('medfed_token')
    localStorage.removeItem('medfed_user')
    setUser(null)
  }, [])

  const isAdmin = user?.role === 'admin'
  const isResearcher = user?.role === 'researcher' || isAdmin
  const isAuthenticated = !!user

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, isAdmin, isResearcher, isAuthenticated }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
