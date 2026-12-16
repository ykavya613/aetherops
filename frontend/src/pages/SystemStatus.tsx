import { useCallback, useEffect, useState } from 'react'
import { fetchHealth } from '../api/health'
import { ErrorState, LoadingState, SectionTitle, StatusBadge } from '../components/ui'
import { toErrorMessage } from '../utils/errors'
import type { HealthResponse } from '../types/health'

function Row({ label, children, hint }: { label: string; children: React.ReactNode; hint?: string }) {
  return (
    <div className="flex flex-wrap items-center gap-3 border-b border-slate-100 py-3 last:border-0">
      <span className="w-44 text-sm font-medium text-slate-600">{label}</span>
      <span className="flex flex-wrap items-center gap-2">{children}</span>
      {hint && <span className="w-full text-xs text-slate-500 sm:pl-44">{hint}</span>}
    </div>
  )
}

export default function SystemStatus() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true); setError(null)
    try { setHealth(await fetchHealth(signal)) }
    catch (e) { if (!signal?.aborted) setError(toErrorMessage(e)) }
    finally { if (!signal?.aborted) setLoading(false) }
  }, [])

  useEffect(() => { const c = new AbortController(); void load(c.signal); return () => c.abort() }, [load])

  if (loading) return <LoadingState label="Checking system status…" />

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">System status</h1>
        <button type="button" onClick={() => void load()} className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">
          Refresh
        </button>
      </div>
      {error && <ErrorState message={`Backend unreachable: ${error} Start it with: cd backend; uvicorn app.main:app --port 8000`} onRetry={() => void load()} />}
      {!health && !error && <p className="text-sm text-slate-500">No status data.</p>}
      {health && (
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <SectionTitle>
            Backend <StatusBadge status={health.status} /> <span className="ml-2 text-xs font-normal text-slate-500">checked {new Date(health.timestamp).toLocaleString()}</span>
          </SectionTitle>
          <Row label="Application"><StatusBadge status={health.backend.status} /></Row>
          <Row label="Database">
            <StatusBadge status={health.database.status} />
            <span className="text-sm">Schema initialized: {String(health.database.schema_initialized)}</span>
            {!health.database.schema_initialized && <span className="text-xs text-amber-700">Run: cd backend; python -m scripts.seed</span>}
          </Row>
          <Row label="Groq (LLM)" hint={typeof health.groq.detail === 'string' ? health.groq.detail : undefined}>
            <StatusBadge status={String(health.groq.status)} />
            <span className="text-sm">Model: {String(health.groq.model)}</span>
            <span className="text-sm">Live connectivity: {String(health.groq.live_connectivity ?? 'unverified')}</span>
            {health.groq.configured === false && <span className="text-xs text-amber-700">Action: set GROQ_API_KEY in backend .env, then restart the backend. Verify with: python -m scripts.test_groq</span>}
          </Row>
          <Row label="Hindsight (memory)" hint={typeof health.memory.detail === 'string' ? health.memory.detail : undefined}>
            <StatusBadge status={String(health.memory.status)} />
            <span className="text-sm">Mode: {String(health.memory.mode)}</span>
            <span className="text-sm">Bank: {String(health.memory.bank_id ?? '—')}</span>
            {String(health.memory.status) === 'disabled' && <span className="text-xs text-amber-700">Memory-assisted analysis unavailable. Enable with MEMORY_MODE=hindsight once the Hindsight OSS service is running.</span>}
            {String(health.memory.status) === 'unreachable' && <span className="text-xs text-red-700">Service unreachable — check the Hindsight container (127.0.0.1:8888) and its logs.</span>}
          </Row>
        </section>
      )}
      <p className="text-xs text-slate-500">
        No secrets are shown here. Health checks never call the AI model, so Groq live connectivity
        stays “unverified” until a smoke test or a real analysis succeeds.
      </p>
    </div>
  )
}
