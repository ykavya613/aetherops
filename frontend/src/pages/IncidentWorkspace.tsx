import { useCallback, useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { fetchIncident } from '../api/incidents'
import { ErrorState, LoadingState, SectionTitle, SeverityBadge, StatusBadge, formatDateTime } from '../components/ui'
import { toErrorMessage } from '../utils/errors'
import AnalysisPanel from '../features/workspace/AnalysisPanel'
import ImpactPanel from '../features/workspace/ImpactPanel'
import MemoryPanel from '../features/workspace/MemoryPanel'
import OutcomePanel from '../features/workspace/OutcomePanel'
import HistoryPanel from '../features/workspace/HistoryPanel'
import type { IncidentDetail } from '../types/api'

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'analysis', label: 'AI Analysis' },
  { id: 'impact', label: 'Customer Impact' },
  { id: 'memory', label: 'Memory Evidence' },
  { id: 'history', label: 'Analysis History' },
  { id: 'outcome', label: 'Record Outcome' },
] as const

type TabId = (typeof TABS)[number]['id']

export default function IncidentWorkspace() {
  const { incidentId = '' } = useParams()
  const [searchParams, setSearchParams] = useSearchParams()
  const tabParam = searchParams.get('tab')
  const tab: TabId = TABS.some((t) => t.id === tabParam) ? (tabParam as TabId) : 'overview'

  const [incident, setIncident] = useState<IncidentDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true); setError(null)
    try { setIncident(await fetchIncident(incidentId, signal)) }
    catch (e) { if (!signal?.aborted) setError(toErrorMessage(e)) }
    finally { if (!signal?.aborted) setLoading(false) }
  }, [incidentId, refreshKey])

  useEffect(() => { const c = new AbortController(); void load(c.signal); return () => c.abort() }, [load])

  if (loading) return <LoadingState label="Loading incident…" />
  if (error) return <ErrorState message={error} onRetry={() => setRefreshKey((k) => k + 1)} />
  if (!incident) return null

  const metrics = incident.observed_metrics
    ? Object.entries(incident.observed_metrics).map(([k, v]) => `${k}: ${String(v)}`).join(' · ')
    : '—'

  return (
    <div className="space-y-5">
      <nav aria-label="Breadcrumb" className="text-sm text-slate-500">
        <Link to="/incidents" className="hover:text-teal-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">Incidents</Link>
        {' / '}<span aria-current="page" className="font-medium text-slate-800">{incident.incident_id}</span>
      </nav>

      <header className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-start gap-3">
          <div className="min-w-0 flex-1">
            <h1 className="text-xl font-bold break-words">{incident.title}</h1>
            <p className="mt-1 text-sm text-slate-500">
              {incident.incident_id} · {incident.service} · {incident.signal} · started {formatDateTime(incident.started_at)}
            </p>
          </div>
          <SeverityBadge severity={incident.severity} />
          <StatusBadge status={incident.status} />
          <StatusBadge status={incident.root_cause_status} />
        </div>
        <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
          <div><dt className="text-xs font-semibold tracking-wide text-slate-500 uppercase">Observed log</dt><dd className="mt-0.5 break-words">{incident.observed_log ?? '—'}</dd></div>
          <div><dt className="text-xs font-semibold tracking-wide text-slate-500 uppercase">Observed metrics</dt><dd className="mt-0.5 break-words">{metrics}</dd></div>
          <div><dt className="text-xs font-semibold tracking-wide text-slate-500 uppercase">Root cause</dt>
            <dd className="mt-0.5">{incident.confirmed_root_cause ?? 'Not confirmed (unverified)'}</dd></div>
        </dl>
      </header>

      <div role="tablist" aria-label="Incident workspace sections" className="flex flex-wrap gap-1 border-b border-slate-200">
        {TABS.map((t) => (
          <button key={t.id} type="button" role="tab" aria-selected={tab === t.id}
            onClick={() => setSearchParams({ tab: t.id })}
            className={`rounded-t-md px-3 py-2 text-sm font-medium focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 ${
              tab === t.id ? 'border-b-2 border-teal-700 text-teal-800' : 'text-slate-600 hover:text-slate-900'
            }`}>
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'overview' && (
        <div className="space-y-6">
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <SectionTitle>Investigation checks &amp; attempts (recorded)</SectionTitle>
            {(incident.investigation_checks?.length ?? 0) === 0 && (incident.resolution_attempts?.length ?? 0) === 0 ? (
              <p className="text-sm text-slate-500">Nothing recorded yet for this incident.</p>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <h3 className="text-sm font-semibold">Checks</h3>
                  <ul className="mt-1 list-disc pl-5 text-sm text-slate-700">
                    {(incident.investigation_checks ?? []).map((c, i) => <li key={i}>{String(c)}</li>)}
                  </ul>
                </div>
                <div>
                  <h3 className="text-sm font-semibold">Resolution attempts</h3>
                  <ul className="mt-1 space-y-1 text-sm text-slate-700">
                    {(incident.resolution_attempts ?? []).map((a, i) => {
                      const o = a as { action?: string; result?: string }
                      return <li key={i}>• {o.action} <span className="text-slate-500">({o.result})</span></li>
                    })}
                  </ul>
                </div>
              </div>
            )}
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <SectionTitle>Historical decisions ({incident.decisions.length})</SectionTitle>
            {incident.decisions.length === 0 ? <p className="text-sm text-slate-500">No decisions recorded.</p> : (
              <ul className="space-y-2 text-sm">
                {incident.decisions.map((d) => (
                  <li key={d.decision_id} className="rounded-lg bg-slate-50 p-3">
                    <span className="font-medium">{d.decision_id}</span> <StatusBadge status={d.approval} />
                    <p className="mt-1">{d.action}</p>
                    {d.reason && <p className="text-slate-500">{d.reason}</p>}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <SectionTitle>Verified outcomes ({incident.outcomes.length})</SectionTitle>
            {incident.outcomes.length === 0 ? <p className="text-sm text-slate-500">No verified outcomes yet — use the Record Outcome tab after responding.</p> : (
              <ul className="space-y-2 text-sm">
                {incident.outcomes.map((o) => (
                  <li key={o.outcome_id} className="rounded-lg bg-slate-50 p-3">
                    <span className="font-medium">{o.outcome_id}</span> <StatusBadge status={o.effectiveness} />
                    <p className="mt-1">{o.action_taken}</p>
                    {o.verification && <p className="text-slate-600">Verification: {o.verification}</p>}
                    {o.lesson && <p className="text-slate-600">Lesson: {o.lesson}</p>}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}

      {tab === 'analysis' && <AnalysisPanel incidentId={incident.incident_id} />}
      {tab === 'impact' && <ImpactPanel incidentId={incident.incident_id} />}
      {tab === 'memory' && <MemoryPanel incidentId={incident.incident_id} />}
      {tab === 'history' && <HistoryPanel incidentId={incident.incident_id} />}
      {tab === 'outcome' && (
        <OutcomePanel incidentId={incident.incident_id} onSaved={() => setRefreshKey((k) => k + 1)} />
      )}
    </div>
  )
}
