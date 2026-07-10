import type { Paginated } from './types'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api'

// L'access token JWT ne vit qu'en mémoire (jamais localStorage, pour limiter le risque XSS) ;
// le refresh token est un cookie httpOnly posé par le backend, invisible ici.
let accessToken: string | null = null
let onUnauthorized: (() => void) | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

export function setUnauthorizedHandler(handler: () => void) {
  onUnauthorized = handler
}

export class ApiError extends Error {
  status: number
  body: unknown
  detail?: string

  constructor(status: number, body: unknown, detail?: string) {
    super(detail ?? `Erreur API (${status})`)
    this.status = status
    this.body = body
    this.detail = detail
  }
}

async function rawRequest(path: string, options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers)
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
  if (options.body && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }
  return fetch(`${API_BASE_URL}${path}`, { ...options, headers, credentials: 'include' })
}

async function refreshAccessToken(): Promise<boolean> {
  const response = await rawRequest('/auth/refresh/', { method: 'POST' })
  if (!response.ok) return false
  const data = await response.json()
  setAccessToken(data.access)
  return true
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  let response = await rawRequest(path, options)

  if (response.status === 401 && accessToken !== null) {
    if (await refreshAccessToken()) {
      response = await rawRequest(path, options)
    }
  }

  if (response.status === 401) {
    onUnauthorized?.()
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new ApiError(response.status, body, body?.detail)
  }

  if (response.status === 204) return undefined as T
  return response.json()
}

export const apiGet = <T>(path: string) => apiRequest<T>(path, { method: 'GET' })

export const apiPost = <T>(path: string, body?: unknown) =>
  apiRequest<T>(path, { method: 'POST', body: body !== undefined ? JSON.stringify(body) : undefined })

export const apiPatch = <T>(path: string, body?: unknown) =>
  apiRequest<T>(path, { method: 'PATCH', body: body !== undefined ? JSON.stringify(body) : undefined })

// La plupart des endpoints de liste sont paginés par DRF ({count, next, previous, results}) ;
// ce helper évite de répéter l'extraction dans chaque hook.
export async function apiGetList<T>(path: string): Promise<T[]> {
  const data = await apiGet<Paginated<T>>(path)
  return data.results
}
