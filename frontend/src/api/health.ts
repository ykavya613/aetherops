import { apiRequest } from './client'
import type { HealthResponse } from '../types/health'

export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return apiRequest<HealthResponse>('/health', { signal })
}
