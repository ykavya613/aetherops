import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import Overview from '../pages/Overview'
import Incidents from '../pages/Incidents'
import CreateIncident from '../pages/CreateIncident'
import OutcomePanel from '../features/workspace/OutcomePanel'
import IncidentWorkspace from '../pages/IncidentWorkspace'

const SUMMARY = {
  total_incidents: 20, open_incidents: 4, closed_incidents: 16,
  incidents_by_severity: { 'SEV-2': 19, 'SEV-3': 1 },
  merchant_accounts: 12, support_tickets: 52, verified_outcomes: 16,
}
const HEALTH = {
  status: 'ok', service: 'AetherOps', phase: 2, timestamp: new Date().toISOString(),
  backend: { status: 'ok' },
  database: { status: 'ok', schema_initialized: true },
  memory: { mode: 'disabled', enabled: false, status: 'disabled' },
  groq: { configured: false, status: 'not_configured', live_connectivity: 'unverified', model: 'openai/gpt-oss-120b' },
}
const INCIDENT = {
  incident_id: 'LIVE-001', title: 'Authorization timeouts during a traffic surge',
  service: 'payment-api', signal: 'AUTH_TIMEOUT', severity: 'SEV-2', status: 'open',
  started_at: '2026-12-15T08:00:00Z', ended_at: null, observed_log: 'WARN timeout',
  observed_metrics: { db_pool_utilization_pct: 97 }, customer_impact_summary: null,
  confirmed_root_cause: null, root_cause_status: 'unverified',
  investigation_checks: [], resolution_attempts: [],
  created_at: '2026-12-15T08:00:00Z', updated_at: '2026-12-15T08:00:00Z',
  decisions: [], outcomes: [],
}
const IMPACT = {
  incident_id: 'LIVE-001', matching_window_minutes: 60, candidate_ticket_count: 1, candidate_account_count: 1,
  candidate_tickets: [{ ticket_id: 'T-033', account_id: 'M-001', incident_id: null, service: 'payment-api', signal: 'AUTH_TIMEOUT', summary: 'Checkout times out', status: 'open', reported_at: '2026-12-15T08:03:00Z' }],
  candidate_accounts: [{ account_id: 'M-001', name: 'LotusCart Demo', segment: 'SMB', region: 'Telangana' }],
  matching_criteria: { service: 'x', signal: 'y', time_window: 'z' },
  disclaimer: 'Candidate customer impact based on correlated support tickets. Causation and total affected population are not confirmed.',
}

function mockFetch() {
  return vi.fn(async (url: string) => {
    const u = String(url)
    const body = u.includes('/api/dashboard/summary') ? SUMMARY
      : u.includes('/health') ? HEALTH
      : u.includes('/impact') ? IMPACT
      : u.includes('/api/incidents/LIVE-001') ? INCIDENT
      : u.includes('/api/incidents') ? { items: [INCIDENT], total: 1, limit: 10, offset: 0 }
      : {}
    return { ok: true, status: 200, json: async () => body } as Response
  })
}

beforeEach(() => { vi.stubGlobal('fetch', mockFetch()) })
afterEach(() => { vi.unstubAllGlobals() })

describe('Overview', () => {
  it('renders real (mocked) dashboard metrics and readiness', async () => {
    render(<MemoryRouter><Overview /></MemoryRouter>)
    expect(await screen.findByText('Operational overview')).toBeInTheDocument()
    expect(screen.getByText('20')).toBeInTheDocument()
    expect(screen.getByText('Verified outcomes')).toBeInTheDocument()
    expect(screen.getByText('Authorization timeouts during a traffic surge')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText('not configured')).toBeInTheDocument())
  })
})

describe('Incident list', () => {
  it('renders incidents and exposes filters + create action', async () => {
    render(<MemoryRouter><Incidents /></MemoryRouter>)
    expect(await screen.findByText('LIVE-001')).toBeInTheDocument()
    expect(screen.getByLabelText(/Search ID or title/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Create incident/ })).toBeInTheDocument()
  })
})

describe('Create incident', () => {
  it('shows client validation instead of submitting empty form', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter><CreateIncident /></MemoryRouter>)
    await user.click(screen.getByRole('button', { name: 'Create incident' }))
    expect(await screen.findByText(/required/)).toBeInTheDocument()
  })
})

describe('Workspace impact tab', () => {
  it('shows candidate disclaimer and tickets', async () => {
    render(
      <MemoryRouter initialEntries={['/incidents/LIVE-001?tab=impact']}>
        <Routes>
          <Route path="/incidents/:incidentId" element={<IncidentWorkspace />} />
        </Routes>
      </MemoryRouter>,
    )
    expect(await screen.findByText(/Candidate customer impact based on correlated/)).toBeInTheDocument()
    expect(screen.getByText('T-033')).toBeInTheDocument()
  })
})

describe('Outcome form', () => {
  it('does not preselect human approval and blocks submit without it', async () => {
    const user = userEvent.setup()
    render(<OutcomePanel incidentId="LIVE-001" />)
    const approval = screen.getByLabelText(/I am a human operator/)
    expect(approval).not.toBeChecked()
    await user.type(screen.getByLabelText(/Actual action taken/), 'Restarted pool')
    await user.type(screen.getByLabelText(/Confirmed root cause/), 'Pool exhausted')
    await user.type(screen.getByLabelText(/Verification evidence/), 'Metrics recovered')
    await user.type(screen.getByLabelText(/Approved operational decision/), 'Restore pool config')
    await user.click(screen.getByRole('button', { name: 'Save verified outcome' }))
    expect(await screen.findByText(/Explicit human approval is required/)).toBeInTheDocument()
  })
})
