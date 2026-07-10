import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { login as apiLogin, logout as apiLogout, tryRestoreSession } from '../api/auth'
import { apiGet, setUnauthorizedHandler } from '../api/client'
import type { CurrentUser } from '../api/types'

interface AuthContextValue {
  user: CurrentUser | null
  isLoading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  const fetchMe = useCallback(async () => {
    const me = await apiGet<CurrentUser>('/auth/me/')
    setUser(me)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null))

    let cancelled = false
    ;(async () => {
      const restored = await tryRestoreSession()
      if (restored) {
        try {
          await fetchMe()
        } catch {
          if (!cancelled) setUser(null)
        }
      }
      if (!cancelled) setIsLoading(false)
    })()

    return () => {
      cancelled = true
    }
  }, [fetchMe])

  const login = useCallback(
    async (username: string, password: string) => {
      await apiLogin(username, password)
      await fetchMe()
    },
    [fetchMe],
  )

  const logout = useCallback(async () => {
    await apiLogout()
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ user, isLoading, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth doit être utilisé dans un AuthProvider')
  return ctx
}
