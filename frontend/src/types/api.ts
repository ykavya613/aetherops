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

// --- Phase 3: AI analysis & memory (mirror of backend/app/schemas/analysis.py) ---

export interface Hypothesis {
  description: string
  supporting_observations: string[]
  contradictory_observations: string[]
  suggested_verification_checks: string[]
  supporting_incident_ids: string[]
}

export interface RecommendedAction {
  action: string
  reason: string
  relevant_evidence: string[]
  requires_human_approval: boolean
}

export interface EvidenceReference {
  incident_id: string
  memory_text: string
  historical_root_cause: string | null
  historical_outcome: string | null
  relevance: string
}

export interface IncidentAnalysis {
  incident_id: string
  analysis_id: string
  mode: 'baseline' | 'memory'
  model: string
  summary: string
  hypotheses: Hypothesis[]
  investigation_steps: string[]
  avoid_repeating: string[]
  candidate_impact: CandidateImpact
  recommended_actions: RecommendedAction[]
  evidence: EvidenceReference[]
  uncertainty: string[]
  requires_human_approval: boolean
  memory_status: string // not_used | ok | empty
  latency_ms: number
  generated_at: string
}

export interface AnalysisRequest {
  use_memory: boolean
}

export type RetentionStatus = 'not_requested' | 'pending' | 'retained' | 'failed'

export interface RetentionRecord {
  retention_id: string
  incident_id: string | null
  outcome_id: string | null
  bank_id: string
  retention_key: string
  status: RetentionStatus | string
  attempt_count: number
  last_error: string | null
  created_at: string
  updated_at: string
  retained_at: string | null
}

export interface MemoryStatus {
  incident_id: string
  memory_mode: string
  memory_enabled: boolean
  memory_status: string
  last_retrieved_evidence: EvidenceReference[]
  retention_records: RetentionRecord[]
}

export interface VerifiedOutcomeRequest {
  action_taken: string
  effectiveness: 'worked' | 'failed' | 'partial'
  confirmed_root_cause: string
  verification: string
  human_approval: boolean
  decision_action: string
  decision_reason?: string | null
  resolution_minutes?: number | null
  lesson?: string | null
  verified_at?: string | null
  close_incident?: boolean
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
