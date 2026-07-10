import { apiPost, setAccessToken } from './client'

interface TokenResponse {
  access: string
}

export async function login(username: string, password: string) {
  const data = await apiPost<TokenResponse>('/auth/login/', { username, password })
  setAccessToken(data.access)
}

export async function logout() {
  try {
    await apiPost('/auth/logout/')
  } finally {
    setAccessToken(null)
  }
}

/** Tente de restaurer une session à partir du cookie de refresh httpOnly (ex: rechargement de page). */
export async function tryRestoreSession(): Promise<boolean> {
  try {
    const data = await apiPost<TokenResponse>('/auth/refresh/')
    setAccessToken(data.access)
    return true
  } catch {
    return false
  }
}
