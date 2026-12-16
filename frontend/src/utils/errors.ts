export interface ApiErrorShape {
  status?: number
  message?: string
}

export function toErrorMessage(error: ApiErrorShape | Error | unknown): string {
  if (error instanceof Error) return error.message
  if (typeof error === 'object' && error !== null && 'message' in error) {
    return String((error as ApiErrorShape).message)
  }
  return 'Something went wrong. Please retry.'
}

export function providerHint(status: number | undefined): string | null {
  switch (status) {
    case 503: return 'AI provider is not configured. Set GROQ_API_KEY in the backend .env (see System Status).'
    case 429: return 'AI provider rate limit reached — wait a moment and retry.'
    case 504: return 'AI provider timed out — retry when the service is responsive.'
    case 502: return 'AI provider returned an invalid response — retry, or check backend logs.'
    case 409: return 'This request conflicts with current state (e.g. memory disabled, or an outcome already exists).'
    case 422: return 'Please check the highlighted inputs and try again.'
    default: return null
  }
}
