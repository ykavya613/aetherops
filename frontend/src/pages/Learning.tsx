import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchIncident, fetchIncidents, fetchMemory } from '../api/incidents'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { toErrorMessage } from '../utils/errors'
import type { Incident, Outcome } from '../types/api'

interface LearningRow {
  incident: Incident
  outcomes: Outcome[]
  retentionStatus: string | null
}

export default function Learning() {
  const [rows, setRows] = useState<LearningRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const c = new AbortController()
    void (async () => {
      try {
        const closed = await fetchIncidents({ status: 'closed', limit: 100 }, c.signal)
        const enriched = await Promise.all(
          closed.items.map(async (incident) => {
            const [detailInc, mem] = await Promise.allSettled([
              fetchIncident(incident.incident_id, c.signal),
              fetchMemory(incident.incident_id, c.signal),
            ])
            const outcomes = detailInc.status === 'fulfilled' ? detailInc.value.outcomes : []
            const retentionStatus =
              mem.status === 'fulfilled' && mem.value.retention_records.length > 0
                ? mem.value.retention_records[0].status
                : null
            return { incident, outcomes, retentionStatus }
          }),
        )
        const withOutcomes = enriched.filter((r) => r.outcomes.length > 0)
        if (!c.signal.aborted) setRows(withOutcomes)
      } catch (e) {
        if (!c.signal.aborted) setError(toErrorMessage(e))
      } finally { if (!c.signal.aborted) setLoading(false) }
    })()
    return () => c.abort()
  }, [])

  if (loading) return <LoadingState label="Loading learning history…" />
  if (error) return <ErrorState message={error} />

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold">Learning history</h1>
        <p className="mt-1 text-sm text-slate-500">
          Human-verified decisions and outcomes retained from past incidents — the experience
          base that future memory-assisted analysis recalls from (when Hindsight is enabled).
        </p>
      </div>
      {rows.length === 0 ? (
        <EmptyState>No verified outcomes recorded yet.</EmptyState>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs tracking-wide text-slate-500 uppercase">
              <tr><th className="px-4 py-3">Source incident</th><th className="px-4 py-3">Confirmed cause</th><th className="px-4 py-3">Action taken</th><th className="px-4 py-3">Effectiveness</th><th className="px-4 py-3">Retention</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.flatMap((r) => r.outcomes.map((o) => (
                <tr key={o.outcome_id} className="align-top hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <Link to={`/incidents/${r.incident.incident_id}`} className="font-medium text-teal-800 hover:underline">{r.incident.incident_id}</Link>
                    <span className="block text-xs text-slate-500">{r.incident.service} · {r.incident.signal}</span>
                  </td>
                  <td className="px-4 py-3 text-slate-700">{r.incident.confirmed_root_cause ?? '—'}</td>
                  <td className="px-4 py-3 text-slate-700">{o.action_taken}
                    {o.lesson && <span className="block text-xs text-slate-500">Lesson: {o.lesson}</span>}
                  </td>
                  <td className="px-4 py-3"><StatusBadge status={o.effectiveness} /></td>
                  <td className="px-4 py-3">{r.retentionStatus ? <StatusBadge status={r.retentionStatus} /> : <span className="text-xs text-slate-400">not tracked</span>}</td>
                </tr>
              )))}
            </tbody>
          </table>
        </div>
      )}
      <p className="text-xs text-slate-500">Retention retry is available per-record in each incident’s Memory Evidence tab.</p>
    </div>
  )
}
