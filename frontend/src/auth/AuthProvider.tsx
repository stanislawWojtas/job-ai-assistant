import { useEffect, useState, type ReactNode } from 'react'

import * as api from '../api/client'
import { AuthContext } from './useAuth'

type AuthStatus = 'loading' | 'authenticated' | 'anonymous'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading')

  useEffect(() => {
    api.setSessionExpiredHandler(() => setStatus('anonymous'))
    // StrictMode runs this effect twice in development; both runs share one refresh request
    api.refreshAccessToken().then((token) => {
      setStatus(token === null ? 'anonymous' : 'authenticated')
    })
  }, [])

  async function login(email: string, password: string): Promise<void> {
    await api.login(email, password)
    setStatus('authenticated')
  }

  async function register(email: string, password: string): Promise<void> {
    await api.register(email, password)
    await login(email, password)
  }

  async function logout(): Promise<void> {
    await api.logout()
    setStatus('anonymous')
  }

  // Nothing is rendered until the first refresh answers, so after F5 a logged-in user
  // never sees the login page flash
  if (status === 'loading') {
    return null
  }

  return (
    <AuthContext value={{ isAuthenticated: status === 'authenticated', login, register, logout }}>
      {children}
    </AuthContext>
  )
}
