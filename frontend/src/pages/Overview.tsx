import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchDashboard, fetchIncidents } from '../api/incidents'
import { fetchHealth } from '../api/health'
import { EmptyState, ErrorState, LoadingState, SectionTitle, SeverityBadge, StatusBadge } from '../components/ui'
import type { ApiErrorShape } from '../utils/errors'
import { toErrorMessage } from '../utils/errors'
import type { DashboardSummary, Incident } from '../types/api'
import type { HealthResponse } from '../types/health'

export default function Overview() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [active, setActive] = useState<Incident[]>([])
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true)
    setError(null)
    try {
      const [d, incidents, h] = await Promise.all([
        fetchDashboard(signal),
        fetchIncidents({ status: 'open', limit: 10 }, signal).catch(() => null),
        fetchHealth(signal).catch(() => null),
      ])
      setSummary(d)
      if (incidents) setActive(incidents.items)
      setHealth(h)
    } catch (e) {
      if (!signal?.aborted) setError(toErrorMessage(e as ApiErrorShape))
    } finally {
      if (!signal?.aborted) setLoading(false)
    }
  }, [])

  useEffect(() => {
    const c = new AbortController()
    void load(c.signal)
    return () => c.abort()
  }, [load])

  if (loading) return <LoadingState label="Loading dashboard…" />
  if (error) return <ErrorState message={error} onRetry={() => void load()} />
  if (!summary) return <EmptyState>No dashboard data available.</EmptyState>

  const cards = [
    { label: 'Total incidents', value: summary.total_incidents },
    { label: 'Open', value: summary.open_incidents },
    { label: 'Closed', value: summary.closed_incidents },
    { label: 'Merchant accounts', value: summary.merchant_accounts },
    { label: 'Support tickets', value: summary.support_tickets },
    { label: 'Verified outcomes', value: summary.verified_outcomes },
  ]
  const maxSeverity = Math.max(1, ...Object.values(summary.incidents_by_severity))
  const totalForRatio = Math.max(1, summary.total_incidents)

  return (
    <div className="space-y-8">
      <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-end sm:justify-between">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold">Operational overview</h1>
          <p className="mt-1 text-sm text-slate-500">Live counts from the incident database — nothing hardcoded.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {health ? (
            <>
              <span className="inline-flex items-center gap-1">Groq <StatusBadge status={health.groq.status} /></span>
              <span className="inline-flex items-center gap-1">Memory <StatusBadge status={String(health.memory.status)} /></span>
              <span className="inline-flex items-center gap-1">Database <StatusBadge status={health.database.status} /></span>
              <Link to="/status" className="font-semibold text-teal-700 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">System status →</Link>
            </>
          ) : (
            <span className="text-amber-700">Backend health unavailable</span>
          )}
        </div>
      </div>

      <section aria-label="Key metrics" className="grid grid-cols-2 gap-3 [grid-template-columns:repeat(2,minmax(0,1fr))] md:grid-cols-3 xl:grid-cols-6">
        {cards.map((c) => (
          <div key={c.label} className="min-w-0 rounded-xl border border-slate-200 bg-white p-4">
            <p className="text-2xl font-bold text-slate-900">{c.value}</p>
            <p className="mt-1 text-xs font-medium tracking-wide text-slate-500 uppercase">{c.label}</p>
          </div>
        ))}
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-5">
          <SectionTitle>Severity distribution</SectionTitle>
          {Object.entries(summary.incidents_by_severity).length === 0 ? (
            <EmptyState>No incidents recorded.</EmptyState>
          ) : (
            <ul className="space-y-3">
              {Object.entries(summary.incidents_by_severity).map(([sev, count]) => (
                <li key={sev} className="flex items-center gap-3 text-sm">
                  <SeverityBadge severity={sev} />
                  <span className="h-2.5 flex-1 overflow-hidden rounded-full bg-slate-100">
                    <span className="block h-full rounded-full bg-teal-600" style={{ width: `${(count / maxSeverity) * 100}%` }} />
                  </span>
                  <span className="w-8 text-right font-semibold">{count}</span>
                </li>
              ))}
            </ul>
          )}
          <div className="mt-5">
            <SectionTitle>Open vs closed</SectionTitle>
            <div className="flex h-3 overflow-hidden rounded-full bg-slate-100" role="img" aria-label={`${summary.open_incidents} open, ${summary.closed_incidents} closed`}>
              <span className="bg-amber-500" style={{ width: `${(summary.open_incidents / totalForRatio) * 100}%` }} />
              <span className="bg-emerald-500" style={{ width: `${(summary.closed_incidents / totalForRatio) * 100}%` }} />
            </div>
            <p className="mt-2 text-xs text-slate-500">{summary.open_incidents} open · {summary.closed_incidents} closed</p>
          </div>
        </section>

        <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-5">
          <div className="mb-3 flex items-center justify-between">
            <SectionTitle>Active incidents</SectionTitle>
            <Link to="/incidents?status=open" className="text-sm font-semibold text-teal-700 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">
              View all →
            </Link>
          </div>
          {active.length === 0 ? (
            <EmptyState>No open incidents. 🎉</EmptyState>
          ) : (
            <ul className="divide-y divide-slate-100">
              {active.map((i) => (
                <li key={i.incident_id} className="py-2.5">
                  <Link to={`/incidents/${i.incident_id}`} className="group flex items-center gap-3 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 rounded">
                    <SeverityBadge severity={i.severity} />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium group-hover:text-teal-800">{i.title}</span>
                      <span className="block text-xs text-slate-500">{i.incident_id} · {i.service} · {i.signal}</span>
                    </span>
                    <StatusBadge status={i.status} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  )
}
