// 127.0.0.1 (not localhost): uvicorn binds IPv4 by default, while
// "localhost" may resolve to IPv6 ::1 first on Windows and fail.
const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ??
  'http://127.0.0.1:8000'

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

interface RequestOptions {
  method?: string
  body?: unknown
  signal?: AbortSignal
}

/** Centralized HTTP client. Only this layer talks to the backend;
 *  no provider keys ever live in the frontend. */
export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: options.method ?? 'GET',
      headers: options.body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: options.signal,
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError(0, `Cannot reach backend at ${API_BASE_URL}. Start it with: cd backend; uvicorn app.main:app --port 8000`)
  }
  if (!response.ok) {
    const payload = (await response.json().catch(() => ({}))) as { detail?: unknown }
    let message = `Request failed (${response.status})`
    if (typeof payload.detail === 'string') message = payload.detail
    else if (Array.isArray(payload.detail)) {
      message = payload.detail
        .map((d) => (typeof d === 'object' && d !== null && 'msg' in d ? String(d.msg) : JSON.stringify(d)))
        .join('; ')
    }
    throw new ApiError(response.status, message)
  }
  return (await response.json()) as T
}

export { API_BASE_URL }
