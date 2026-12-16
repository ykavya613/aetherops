import { useEffect, useState } from 'react'
import { fetchAnalyses } from '../../api/incidents'
import { EmptyState, ErrorState, LoadingState, SectionTitle, StatusBadge, formatDateTime } from '../../components/ui'
import { toErrorMessage } from '../../utils/errors'
import type { IncidentAnalysis } from '../../types/api'

export default function HistoryPanel({ incidentId }: { incidentId: string }) {
  const [items, setItems] = useState<IncidentAnalysis[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const c = new AbortController()
    fetchAnalyses(incidentId, c.signal)
      .then(setItems)
      .catch((e) => { if (!c.signal.aborted) setError(toErrorMessage(e)) })
      .finally(() => { if (!c.signal.aborted) setLoading(false) })
    return () => c.abort()
  }, [incidentId])

  if (loading) return <LoadingState label="Loading analysis history…" />
  if (error) return <ErrorState message={error} />
  if (items.length === 0) return <EmptyState>No analyses have been run for this incident yet. Use the AI Analysis tab.</EmptyState>

  return (
    <div>
      <SectionTitle>Analysis history (newest first)</SectionTitle>
      <ul className="space-y-2">
        {items.map((a) => (
          <li key={a.analysis_id} className="flex flex-wrap items-center gap-3 rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm">
            <span className="font-semibold">{a.analysis_id}</span>
            <StatusBadge status={a.mode === 'memory' ? 'ok' : 'not_requested'} />
            <span className="text-slate-600">{a.mode === 'memory' ? 'Memory-assisted' : 'Baseline'} · {a.model} · memory: {a.memory_status}</span>
            <span className="ml-auto text-xs text-slate-500">{formatDateTime(a.generated_at)} · {(a.latency_ms / 1000).toFixed(1)}s</span>
            <span className="w-full truncate text-xs text-slate-500">{a.summary}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
