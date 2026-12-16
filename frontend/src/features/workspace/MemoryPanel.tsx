import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchMemory, retryRetention } from '../../api/incidents'
import { ApiError } from '../../api/client'
import { EmptyState, ErrorState, LoadingState, SectionTitle, StatusBadge, primaryButtonClass } from '../../components/ui'
import { toErrorMessage } from '../../utils/errors'
import type { MemoryStatus } from '../../types/api'

export default function MemoryPanel({ incidentId }: { incidentId: string }) {
  const [data, setData] = useState<MemoryStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [retryingId, setRetryingId] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true); setError(null)
    try { setData(await fetchMemory(incidentId, signal)) }
    catch (e) { if (!signal?.aborted) setError(toErrorMessage(e)) }
    finally { if (!signal?.aborted) setLoading(false) }
  }, [incidentId])

  useEffect(() => { const c = new AbortController(); void load(c.signal); return () => c.abort() }, [load])

  async function retry(retentionId: string) {
    setRetryingId(retentionId); setNotice(null); setError(null)
    try {
      const updated = await retryRetention(incidentId, retentionId)
      setNotice(`Retention ${retentionId}: now “${updated.status}” (attempt ${updated.attempt_count}).`)
      await load()
    } catch (e) {
      setError(e instanceof ApiError ? toErrorMessage(e) : toErrorMessage(e))
    } finally { setRetryingId(null) }
  }

  if (loading) return <LoadingState label="Loading memory status…" />
  if (error && !data) return <ErrorState message={error} onRetry={() => void load()} />
  if (!data) return null

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 text-sm">
        <span>Memory mode: <strong>{data.memory_mode}</strong></span>
        <StatusBadge status={data.memory_enabled ? 'ok' : 'disabled'} />
        <span className="text-slate-500">Service status: {data.memory_status}</span>
        {!data.memory_enabled && (
          <span className="text-amber-700">Memory-assisted analysis is unavailable while disabled; baseline analysis remains available.</span>
        )}
      </div>
      {notice && <p role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">{notice}</p>}
      {error && <ErrorState message={error} />}

      <section>
        <SectionTitle>Last retrieved evidence (historical context — not proof of the current root cause)</SectionTitle>
        {data.last_retrieved_evidence.length === 0 ? (
          <EmptyState>{data.memory_enabled ? 'No relevant evidence retrieved yet for this incident. Run a memory-assisted analysis.' : 'Memory is disabled, so no evidence can be retrieved.'}</EmptyState>
        ) : (
          <ul className="space-y-3">
            {data.last_retrieved_evidence.map((ev) => (
              <li key={ev.incident_id} className="rounded-xl border border-slate-200 bg-white p-4 text-sm">
                <Link to={`/incidents/${ev.incident_id}`} className="font-semibold text-teal-800 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">
                  {ev.incident_id}
                </Link>
                {ev.historical_root_cause && <p className="mt-1"><span className="font-medium">Verified historical root cause:</span> {ev.historical_root_cause}</p>}
                {ev.historical_outcome && <p className="mt-1"><span className="font-medium">Verified outcome:</span> {ev.historical_outcome}</p>}
                <p className="mt-1 text-slate-600">{ev.relevance}</p>
                <details className="mt-2">
                  <summary className="cursor-pointer text-xs font-medium text-slate-500">Retrieved memory text</summary>
                  <pre className="mt-1 overflow-x-auto rounded bg-slate-50 p-3 text-xs whitespace-pre-wrap">{ev.memory_text}</pre>
                </details>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <SectionTitle>Retention records</SectionTitle>
        {data.retention_records.length === 0 ? (
          <EmptyState>No retention records yet. Recording a verified outcome creates one.</EmptyState>
        ) : (
          <ul className="space-y-2">
            {data.retention_records.map((r) => (
              <li key={r.retention_id} className="flex flex-wrap items-center gap-3 rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm">
                <span className="font-medium">{r.outcome_id ?? r.retention_id}</span>
                <StatusBadge status={r.status} />
                <span className="text-xs text-slate-500">attempts: {r.attempt_count}{r.retained_at ? ` · retained ${new Date(r.retained_at).toLocaleString()}` : ''}</span>
                {r.last_error && <span className="w-full text-xs text-red-700">{r.last_error}</span>}
                {(r.status === 'failed' || r.status === 'not_requested') && (
                  <button type="button" disabled={retryingId === r.retention_id || !data.memory_enabled}
                    onClick={() => void retry(r.retention_id)} className={`${primaryButtonClass} ml-auto px-3 py-1.5 text-xs`}
                    title={data.memory_enabled ? 'Retry Hindsight retention' : 'Enable MEMORY_MODE=hindsight to retry'}>
                    {retryingId === r.retention_id ? 'Retrying…' : 'Retry retention'}
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
