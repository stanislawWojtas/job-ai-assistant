// Every request goes through the Vite proxy, which strips this prefix (see vite.config.ts)
const API_PREFIX = '/api'
const NETWORK_ERROR_MESSAGE = 'Cannot reach the server. Try again.'
const SESSION_EXPIRED_MESSAGE = 'Your session has expired. Please log in again.'

type TokenResponse = {
  access_token: string
  token_type: string
}

type ErrorResponse = {
  detail?: string | { msg: string }[]
}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

// Kept in memory only: localStorage or a JS-set cookie would let an XSS attack read the token.
// The refresh token is an httpOnly cookie that the browser sends by itself
let accessToken: string | null = null
let refreshPromise: Promise<string | null> | null = null
let onSessionExpired: () => void = () => {}

export function setSessionExpiredHandler(handler: () => void): void {
  onSessionExpired = handler
}

async function readErrorMessage(response: Response): Promise<string> {
  try {
    const body: ErrorResponse = await response.json()
    if (typeof body.detail === 'string') {
      return body.detail
    }
    // FastAPI validation errors (422) are a list; the first one is enough for a form
    if (Array.isArray(body.detail) && body.detail.length > 0) {
      return body.detail[0].msg
    }
  } catch {
    // Not JSON, e.g. the Vite proxy answering while the backend is down
  }
  return `Request failed (HTTP ${response.status}). Try again.`
}

async function ensureOk(response: Response): Promise<Response> {
  if (!response.ok) {
    throw new ApiError(response.status, await readErrorMessage(response))
  }
  return response
}

export function getErrorMessage(error: unknown): string {
  // fetch rejects (TypeError) only when the request could not be sent at all
  return error instanceof ApiError ? error.message : NETWORK_ERROR_MESSAGE
}

// The backend answers 404 both for a missing resource and for another user's one
export function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && error.status === 404
}

export function jsonBody(method: string, data: unknown): RequestInit {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }
}

export async function register(email: string, password: string): Promise<void> {
  await ensureOk(
    await fetch(`${API_PREFIX}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    }),
  )
}

export async function login(email: string, password: string): Promise<void> {
  // OAuth2 password form: the backend reads the email from the "username" field
  const response = await ensureOk(
    await fetch(`${API_PREFIX}/auth/login`, {
      method: 'POST',
      body: new URLSearchParams({ username: email, password }),
    }),
  )
  const token: TokenResponse = await response.json()
  accessToken = token.access_token
}

export async function logout(): Promise<void> {
  accessToken = null
  // The user is logged out locally even if this request fails
  await fetch(`${API_PREFIX}/auth/logout`, { method: 'POST' }).catch(() => undefined)
}

export function refreshAccessToken(): Promise<string | null> {
  // The refresh token is single use: a second parallel request would send an already revoked
  // cookie and log the user out, so all callers (parallel 401s, the StrictMode double effect)
  // wait for the same request
  refreshPromise ??= fetch(`${API_PREFIX}/auth/refresh`, { method: 'POST' })
    .then(async (response) => {
      if (!response.ok) {
        return null
      }
      const token: TokenResponse = await response.json()
      return token.access_token
    })
    .catch(() => null)
    .then((token) => {
      accessToken = token
      return token
    })
    .finally(() => {
      refreshPromise = null
    })
  return refreshPromise
}

function sendWithToken(path: string, init: RequestInit): Promise<Response> {
  const headers = new Headers(init.headers)
  if (accessToken !== null) {
    headers.set('Authorization', `Bearer ${accessToken}`)
  }
  return fetch(`${API_PREFIX}${path}`, { ...init, headers })
}

/**
 * Fetch for endpoints that need the access token. On 401 it refreshes the token once and
 * retries once; a second 401 is reported as an error, so there is no refresh loop
 */
export async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  let response = await sendWithToken(path, init)
  if (response.status === 401) {
    if ((await refreshAccessToken()) === null) {
      onSessionExpired()
      throw new ApiError(401, SESSION_EXPIRED_MESSAGE)
    }
    response = await sendWithToken(path, init)
  }
  return ensureOk(response)
}
