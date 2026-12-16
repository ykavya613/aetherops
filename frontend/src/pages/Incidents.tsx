import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { fetchIncidents } from '../api/incidents'
import { EmptyState, ErrorState, LoadingState, SeverityBadge, StatusBadge, formatDateTime, inputClass, labelClass, primaryButtonClass } from '../components/ui'
import { toErrorMessage } from '../utils/errors'
import type { Incident } from '../types/api'

const PAGE_SIZE = 10

export default function Incidents() {
  const [params, setParams] = useSearchParams()
  const [items, setItems] = useState<Incident[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const search = params.get('search') ?? ''
  const status = params.get('status') ?? ''
  const severity = params.get('severity') ?? ''
  const service = params.get('service') ?? ''
  const offset = Number(params.get('offset') ?? '0')

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true); setError(null)
    try {
      const page = await fetchIncidents({ search, status, severity, service, limit: PAGE_SIZE, offset }, signal)
      setItems(page.items); setTotal(page.total)
    } catch (e) {
      if (!signal?.aborted) setError(toErrorMessage(e))
    } finally { if (!signal?.aborted) setLoading(false) }
  }, [search, status, severity, service, offset])

  useEffect(() => { const c = new AbortController(); void load(c.signal); return () => c.abort() }, [load])

  const update = (patch: Record<string, string>) => {
    const next = new URLSearchParams(params)
    for (const [k, v] of Object.entries(patch)) {
      if (v) next.set(k, v); else next.delete(k)
    }
    if (!('offset' in patch)) next.delete('offset')
    setParams(next)
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Incidents</h1>
          <p className="mt-1 text-sm text-slate-500">{total} incident{total === 1 ? '' : 's'} in the database.</p>
        </div>
        <Link to="/incidents/new" className={`${primaryButtonClass} inline-flex items-center gap-1.5`}>
          <Plus className="h-4 w-4" aria-hidden /> Create incident
        </Link>
      </div>

      <form
        className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4"
        onSubmit={(e) => e.preventDefault()}
        aria-label="Filter incidents"
      >
        <div>
          <label htmlFor="filter-search" className={labelClass}>Search ID or title</label>
          <input id="filter-search" className={inputClass} value={search} placeholder="e.g. LIVE-001, timeout…"
            onChange={(e) => update({ search: e.target.value })} />
        </div>
        <div>
          <label htmlFor="filter-service" className={labelClass}>Service</label>
          <input id="filter-service" className={inputClass} value={service} placeholder="payment-api"
            onChange={(e) => update({ service: e.target.value })} />
        </div>
        <div>
          <label htmlFor="filter-status" className={labelClass}>Status</label>
          <select id="filter-status" className={inputClass} value={status} onChange={(e) => update({ status: e.target.value })}>
            <option value="">All statuses</option><option value="open">Open</option><option value="closed">Closed</option>
          </select>
        </div>
        <div>
          <label htmlFor="filter-severity" className={labelClass}>Severity</label>
          <select id="filter-severity" className={inputClass} value={severity} onChange={(e) => update({ severity: e.target.value })}>
            <option value="">All severities</option>
            {['SEV-1', 'SEV-2', 'SEV-3', 'SEV-4'].map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
      </form>

      {loading ? <LoadingState label="Loading incidents…" /> : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : items.length === 0 ? (
        <EmptyState>No incidents match these filters.</EmptyState>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs tracking-wide text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-3">Incident</th><th className="px-4 py-3">Service / signal</th>
                <th className="px-4 py-3">Severity</th><th className="px-4 py-3">Status</th><th className="px-4 py-3">Started</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((i) => (
                <tr key={i.incident_id} className="hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <Link to={`/incidents/${i.incident_id}`} className="font-medium text-teal-800 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">
                      {i.incident_id}
                    </Link>
                    <span className="block max-w-md truncate text-xs text-slate-500">{i.title}</span>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{i.service}<span className="block text-xs text-slate-400">{i.signal}</span></td>
                  <td className="px-4 py-3"><SeverityBadge severity={i.severity} /></td>
                  <td className="px-4 py-3"><StatusBadge status={i.status} /></td>
                  <td className="px-4 py-3 whitespace-nowrap text-slate-600">{formatDateTime(i.started_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <nav aria-label="Pagination" className="flex items-center justify-between gap-3 text-sm">
        <button type="button" className="rounded-md border border-slate-300 bg-white px-3 py-1.5 font-medium disabled:opacity-40 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600"
          disabled={offset <= 0} onClick={() => update({ offset: String(Math.max(0, offset - PAGE_SIZE)) })}>
          ← Previous
        </button>
        <span className="text-slate-500">Showing {items.length === 0 ? 0 : offset + 1}–{offset + items.length} of {total}</span>
        <button type="button" className="rounded-md border border-slate-300 bg-white px-3 py-1.5 font-medium disabled:opacity-40 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600"
          disabled={offset + PAGE_SIZE >= total} onClick={() => update({ offset: String(offset + PAGE_SIZE) })}>
          Next →
        </button>
      </nav>
    </div>
  )
}
