import React, { createContext, useContext, useState, useEffect, type ReactNode } from 'react'
import { supabase, isSupabaseConfigured } from '../lib/supabase'

interface User {
  id: number
  email: string
  full_name: string
  is_active: boolean
  created_at: string
}

interface AuthContextType {
  user: User | null
  token: string | null
  login: (email: string, password: string) => Promise<void>
  logout: () => void
  isAuthenticated: boolean
  loading: boolean
  supabaseConnected: boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const useAuth = () => {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

interface AuthProviderProps {
  children: ReactNode
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const initAuth = async () => {
      const storedToken = localStorage.getItem('auth_token')
      const apiUrl = (import.meta.env.VITE_API_URL || (import.meta.env.PROD ? '' : 'http://localhost:8000')).replace(/\/+$/, '')

      if (storedToken) {
        setToken(storedToken)
        try {
          const userResponse = await fetch(`${apiUrl}/api/auth/me`, {
            headers: {
              Authorization: `Bearer ${storedToken}`,
            },
          })

          if (userResponse.ok) {
            const userData = await userResponse.json()
            setUser(userData)
          }
        } catch (error) {
          console.error('Failed to fetch user data:', error)
        }
      } else if (isSupabaseConfigured && supabase) {
        try {
          const { data } = await supabase.auth.getSession()
          if (data.session) {
            setToken(data.session.access_token)
            setUser({
              id: 0,
              email: data.session.user.email || '',
              full_name: (data.session.user.user_metadata?.full_name as string) || data.session.user.email || 'User',
              is_active: true,
              created_at: data.session.user.created_at,
            })
          }
        } catch (error) {
          console.error('Failed to check Supabase session:', error)
        }
      }

      setLoading(false)
    }

    initAuth()
  }, [])

  const login = async (email: string, password: string) => {
    const apiUrl = (import.meta.env.VITE_API_URL || (import.meta.env.PROD ? '' : 'http://localhost:8000')).replace(/\/+$/, '')

    const response = await fetch(`${apiUrl}/api/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email, password }),
    })

    if (!response.ok) {
      // Fallback to Supabase Auth if backend login fails and Supabase is configured
      if (isSupabaseConfigured && supabase) {
        const { data, error } = await supabase.auth.signInWithPassword({ email, password })
        if (!error && data.session) {
          localStorage.setItem('auth_token', data.session.access_token)
          setToken(data.session.access_token)
          setUser({
            id: 0,
            email: data.user?.email || email,
            full_name: (data.user?.user_metadata?.full_name as string) || email,
            is_active: true,
            created_at: data.user?.created_at || new Date().toISOString(),
          })
          return
        }
      }
      const error = await response.json().catch(() => ({}))
      throw new Error(error.detail || 'Login failed')
    }

    const data = await response.json()
    const authToken = data.access_token

    localStorage.setItem('auth_token', authToken)
    setToken(authToken)

    const userResponse = await fetch(`${apiUrl}/api/auth/me`, {
      headers: {
        Authorization: `Bearer ${authToken}`,
      },
    })

    if (userResponse.ok) {
      const userData = await userResponse.json()
      setUser(userData)
    }
  }

  const logout = () => {
    localStorage.removeItem('auth_token')
    if (isSupabaseConfigured && supabase) {
      supabase.auth.signOut().catch(() => {})
    }
    setToken(null)
    setUser(null)
  }

  const isAuthenticated = !!token

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        login,
        logout,
        isAuthenticated,
        loading,
        supabaseConnected: isSupabaseConfigured,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}
