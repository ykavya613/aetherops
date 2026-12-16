// Phase 3 API client functions (no UI yet — dashboard arrives in Phase 4).
import type {
  AnalysisRequest,
  IncidentAnalysis,
  MemoryStatus,
  RetentionRecord,
  VerifiedOutcomeRequest,
} from '../types/api'
import type { Outcome } from '../types/api'

const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ??
  'http://localhost:8000'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { detail?: string }
    throw new Error(body.detail ?? `Request failed (${response.status})`)
  }
  return (await response.json()) as T
}

export function analyzeIncident(
  incidentId: string,
  payload: AnalysisRequest,
): Promise<IncidentAnalysis> {
  return request(`/api/incidents/${incidentId}/analyze`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function submitVerifiedOutcome(
  incidentId: string,
  payload: VerifiedOutcomeRequest,
): Promise<Outcome & { retention_status: string; incident_status: string; root_cause_status: string }> {
  return request(`/api/incidents/${incidentId}/outcomes`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function fetchMemoryStatus(incidentId: string): Promise<MemoryStatus> {
  return request(`/api/incidents/${incidentId}/memory`)
}

export function retryRetention(
  incidentId: string,
  retentionId: string,
): Promise<RetentionRecord> {
  return request(`/api/incidents/${incidentId}/retentions/${retentionId}/retry`, {
    method: 'POST',
  })
}

export function fetchAnalysisHistory(incidentId: string): Promise<IncidentAnalysis[]> {
  return request(`/api/incidents/${incidentId}/analyses`)
}

export function fetchAnalysisComparison(incidentId: string): Promise<{
  incident_id: string
  baseline: IncidentAnalysis | null
  memory: IncidentAnalysis | null
}> {
  return request(`/api/incidents/${incidentId}/analysis-comparison`)
}
