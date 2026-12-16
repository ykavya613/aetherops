import { apiRequest } from './client'
import type {
  AccountDetail,
  CandidateImpact,
  DashboardSummary,
  Incident,
  IncidentAnalysis,
  IncidentCreateRequest,
  IncidentDetail,
  MemoryStatus,
  MerchantAccount,
  Paginated,
  RetentionRecord,
  SupportTicket,
  VerifiedOutcomeRequest,
} from '../types/api'

export interface IncidentListParams {
  search?: string
  status?: string
  severity?: string
  service?: string
  limit?: number
  offset?: number
}

function qs(params: object): string {
  const sp = new URLSearchParams()
  for (const [k, v] of Object.entries(params as Record<string, unknown>)) {
    if (v !== undefined && v !== '') sp.set(k, String(v))
  }
  const s = sp.toString()
  return s ? `?${s}` : ''
}

export function fetchDashboard(signal?: AbortSignal): Promise<DashboardSummary> {
  return apiRequest('/api/dashboard/summary', { signal })
}

export function fetchIncidents(params: IncidentListParams = {}, signal?: AbortSignal): Promise<Paginated<Incident>> {
  return apiRequest(`/api/incidents${qs(params)}`, { signal })
}

export function fetchIncident(id: string, signal?: AbortSignal): Promise<IncidentDetail> {
  return apiRequest(`/api/incidents/${encodeURIComponent(id)}`, { signal })
}

export function createIncident(payload: IncidentCreateRequest): Promise<Incident> {
  return apiRequest('/api/incidents', { method: 'POST', body: payload })
}

export function fetchImpact(id: string, signal?: AbortSignal): Promise<CandidateImpact> {
  return apiRequest(`/api/incidents/${encodeURIComponent(id)}/impact`, { signal })
}

export function fetchMemory(id: string, signal?: AbortSignal): Promise<MemoryStatus> {
  return apiRequest(`/api/incidents/${encodeURIComponent(id)}/memory`, { signal })
}

export function submitOutcome(
  id: string,
  payload: VerifiedOutcomeRequest,
): Promise<{
  outcome_id: string
  retention_status: string
  incident_status: string
  root_cause_status: string
  [key: string]: unknown
}> {
  return apiRequest(`/api/incidents/${encodeURIComponent(id)}/outcomes`, { method: 'POST', body: payload })
}

export function retryRetention(incidentId: string, retentionId: string): Promise<RetentionRecord> {
  return apiRequest(
    `/api/incidents/${encodeURIComponent(incidentId)}/retentions/${encodeURIComponent(retentionId)}/retry`,
    { method: 'POST' },
  )
}

export function fetchAnalyses(id: string, signal?: AbortSignal): Promise<IncidentAnalysis[]> {
  return apiRequest(`/api/incidents/${encodeURIComponent(id)}/analyses`, { signal })
}

export function fetchComparison(
  id: string,
  signal?: AbortSignal,
): Promise<{ incident_id: string; baseline: IncidentAnalysis | null; memory: IncidentAnalysis | null }> {
  return apiRequest(`/api/incidents/${encodeURIComponent(id)}/analysis-comparison`, { signal })
}

export function analyzeIncident(id: string, useMemory: boolean, signal?: AbortSignal): Promise<IncidentAnalysis> {
  return apiRequest(`/api/incidents/${encodeURIComponent(id)}/analyze`, {
    method: 'POST',
    body: { use_memory: useMemory },
    signal,
  })
}

export function fetchAccounts(
  params: { segment?: string; region?: string; search?: string; limit?: number; offset?: number } = {},
  signal?: AbortSignal,
): Promise<Paginated<MerchantAccount>> {
  return apiRequest(`/api/accounts${qs(params)}`, { signal })
}

export function fetchAccount(id: string, signal?: AbortSignal): Promise<AccountDetail> {
  return apiRequest(`/api/accounts/${encodeURIComponent(id)}`, { signal })
}

export function fetchTickets(
  params: { account_id?: string; incident_id?: string; service?: string; signal?: string; status?: string; limit?: number; offset?: number } = {},
  signal?: AbortSignal,
): Promise<Paginated<SupportTicket>> {
  return apiRequest(`/api/tickets${qs(params)}`, { signal })
}
