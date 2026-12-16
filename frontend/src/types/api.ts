// Shared frontend types mirroring the Phase 2 backend API contract.
// Keep in sync with backend/app/schemas/*. See docs/api-contract.md.

export interface Paginated<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}

export interface Incident {
  incident_id: string
  title: string
  service: string
  signal: string
  severity: string
  status: string
  started_at: string
  ended_at: string | null
  observed_log: string | null
  observed_metrics: Record<string, unknown> | null
  customer_impact_summary: string | null
  confirmed_root_cause: string | null
  root_cause_status: string
  investigation_checks: unknown[] | null
  resolution_attempts: unknown[] | null
  created_at: string
  updated_at: string
}

export interface Decision {
  decision_id: string
  incident_id: string
  action: string
  approval: string
  reason: string | null
  recorded_at: string | null
}

export interface Outcome {
  outcome_id: string
  incident_id: string
  decision_id: string | null
  action_taken: string
  effectiveness: string
  verification: string | null
  resolution_minutes: number | null
  verified_at: string | null
  lesson: string | null
}

export interface IncidentDetail extends Incident {
  decisions: Decision[]
  outcomes: Outcome[]
}

export interface MerchantAccount {
  account_id: string
  name: string
  segment: string | null
  region: string | null
}

export interface SupportTicket {
  ticket_id: string
  account_id: string
  incident_id: string | null
  service: string
  signal: string
  summary: string | null
  status: string
  reported_at: string
}

export interface AccountDetail extends MerchantAccount {
  tickets: SupportTicket[]
}

export interface CandidateImpact {
  incident_id: string
  matching_window_minutes: number
  candidate_ticket_count: number
  candidate_account_count: number
  candidate_tickets: SupportTicket[]
  candidate_accounts: MerchantAccount[]
  matching_criteria: Record<string, string>
  /** Candidates only — causation is not confirmed. */
  disclaimer: string
}

export interface DashboardSummary {
  total_incidents: number
  open_incidents: number
  closed_incidents: number
  incidents_by_severity: Record<string, number>
  merchant_accounts: number
  support_tickets: number
  verified_outcomes: number
}

export interface IncidentCreateRequest {
  title: string
  service: string
  signal: string
  severity: 'SEV-1' | 'SEV-2' | 'SEV-3' | 'SEV-4'
  started_at: string
  observed_log?: string | null
  observed_metrics?: Record<string, unknown> | null
}
