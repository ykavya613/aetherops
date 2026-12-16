import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { analyzeIncident, fetchComparison } from '../../api/incidents'
import { fetchHealth as fetchHealthReal } from '../../api/health'
import { ApiError } from '../../api/client'
import { EmptyState, ErrorState, LoadingState, SectionTitle, StatusBadge, primaryButtonClass, secondaryButtonClass } from '../../components/ui'
import { providerHint, toErrorMessage } from '../../utils/errors'
import type { IncidentAnalysis } from '../../types/api'
import type { HealthResponse } from '../../types/health'

function ReportView({ report, title }: { report: IncidentAnalysis; title?: string }) {
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 text-sm">
      {title && <h3 className="mb-2 text-base font-bold">{title}</h3>}
      <div className="mb-3 flex flex-wrap items-center gap-2 text-xs text-slate-500">
        <StatusBadge status={report.mode === 'memory' ? 'ok' : 'not_requested'} />
        <span>{report.mode === 'memory' ? 'Memory-assisted' : 'Baseline (no memory)'}</span>
        <span>· model {report.model}</span>
        <span>· memory: {report.memory_status}</span>
        <span>· {(report.latency_ms / 1000).toFixed(1)}s</span>
        <span>· {report.analysis_id}</span>
      </div>
      <p className="text-slate-800">{report.summary}</p>

      <h4 className="mt-4 font-semibold">Hypotheses (unconfirmed)</h4>
      <ul className="mt-1 space-y-2">
        {report.hypotheses.map((h, i) => (
          <li key={i} className="rounded-lg bg-slate-50 p-3">
            <p className="font-medium">{h.description}</p>
            {h.supporting_observations.length > 0 && (
              <p className="mt-1 text-slate-600"><span className="font-medium">Supporting:</span> {h.supporting_observations.join('; ')}</p>
            )}
            {h.contradictory_observations.length > 0 && (
              <p className="mt-1 text-amber-800"><span className="font-medium">Contradictory:</span> {h.contradictory_observations.join('; ')}</p>
            )}
            {h.supporting_incident_ids.length > 0 && (
              <p className="mt-1 text-xs text-slate-500">
                Supported by historical:{' '}
                {h.supporting_incident_ids.map((id) => (
                  <Link key={id} to={`/incidents/${id}`} className="font-semibold text-teal-800 hover:underline">{id}</Link>
                ))}
              </p>
            )}
          </li>
        ))}
      </ul>

      <div className="mt-4 grid gap-4 md:grid-cols-2">
        <div>
          <h4 className="font-semibold">Investigation steps</h4>
          <ol className="mt-1 list-decimal space-y-1 pl-5 text-slate-700">
            {report.investigation_steps.map((s, i) => <li key={i}>{s}</li>)}
          </ol>
        </div>
        <div>
          <h4 className="font-semibold">Avoid repeating</h4>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-slate-700">
            {report.avoid_repeating.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
      </div>

      <h4 className="mt-4 font-semibold">Recommended actions — human approval required</h4>
      <ul className="mt-1 space-y-2">
        {report.recommended_actions.map((a, i) => (
          <li key={i} className="rounded-lg border border-slate-200 p-3">
            <p className="font-medium">{a.action}</p>
            <p className="mt-0.5 text-slate-600">{a.reason}</p>
            {a.requires_human_approval && <p className="mt-1 text-xs font-semibold text-amber-700">Requires human approval before execution.</p>}
          </li>
        ))}
      </ul>

      {report.evidence.length > 0 && (
        <>
          <h4 className="mt-4 font-semibold">Historical evidence (validated, past incidents)</h4>
          <ul className="mt-1 space-y-1 text-slate-700">
            {report.evidence.map((e) => (
              <li key={e.incident_id}>
                <Link to={`/incidents/${e.incident_id}`} className="font-semibold text-teal-800 hover:underline">{e.incident_id}</Link>
                {e.historical_root_cause ? ` — ${e.historical_root_cause}` : ''}
              </li>
            ))}
          </ul>
        </>
      )}

      {report.uncertainty.length > 0 && (
        <>
          <h4 className="mt-4 font-semibold">Uncertainty / unknowns</h4>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-slate-600">
            {report.uncertainty.map((u, i) => <li key={i}>{u}</li>)}
          </ul>
        </>
      )}
    </article>
  )
}

export default function AnalysisPanel({ incidentId }: { incidentId: string }) {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [baseline, setBaseline] = useState<IncidentAnalysis | null>(null)
  const [memory, setMemory] = useState<IncidentAnalysis | null>(null)
  const [running, setRunning] = useState<'baseline' | 'memory' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [errorStatus, setErrorStatus] = useState<number | undefined>(undefined)

  const loadComparison = useCallback(async (signal?: AbortSignal) => {
    const [c, h] = await Promise.all([
      fetchComparison(incidentId, signal),
      fetchHealthReal(signal).catch(() => null),
    ])
    setBaseline(c.baseline); setMemory(c.memory); setHealth(h)
  }, [incidentId])

  useEffect(() => { const c = new AbortController(); void loadComparison(c.signal).catch(() => {}); return () => c.abort() }, [loadComparison])

  async function run(useMemory: boolean) {
    if (running) return
    setRunning(useMemory ? 'memory' : 'baseline'); setError(null); setErrorStatus(undefined)
    try {
      const report = await analyzeIncident(incidentId, useMemory)
      if (useMemory) setMemory(report); else setBaseline(report)
    } catch (e) {
      setError(toErrorMessage(e))
      setErrorStatus(e instanceof ApiError ? e.status : undefined)
    } finally { setRunning(null) }
  }

  const memoryDisabled = health !== null && String(health.memory.status) === 'disabled'
  const groqConfigured = health?.groq.configured

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <SectionTitle>Run analysis</SectionTitle>
        <p className="text-sm text-slate-600">
          Both modes use the same incident, impact data and model; memory mode additionally uses
          validated historical experiences. Suggestions are hypotheses — a human verifies actions and root causes.
        </p>
        {health && (
          <p className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
            <span>Groq: <StatusBadge status={health.groq.status} /></span>
            <span>Memory: <StatusBadge status={String(health.memory.status)} /></span>
            {memoryDisabled && <span className="text-amber-700">Memory-assisted analysis is unavailable while disabled (backend MEMORY_MODE). Baseline remains available.</span>}
            {groqConfigured === false && <span className="text-amber-700">Groq is not configured — set GROQ_API_KEY in the backend .env (see System Status).</span>}
          </p>
        )}
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="button" disabled={running !== null} onClick={() => void run(false)} className={primaryButtonClass}>
            {running === 'baseline' ? 'Running baseline…' : baseline ? 'Re-run baseline' : 'Run baseline analysis'}
          </button>
          <button type="button" disabled={running !== null} onClick={() => void run(true)} className={secondaryButtonClass}
            title={memoryDisabled ? 'Memory is disabled (MEMORY_MODE=disabled)' : 'Recall validated historical experiences'}>
            {running === 'memory' ? 'Running memory analysis…' : memory ? 'Re-run memory analysis' : 'Run memory-assisted analysis'}
          </button>
        </div>
        {error && (
          <div className="mt-3">
            <ErrorState message={error} onRetry={() => void loadComparison()} />
            {providerHint(errorStatus) && <p className="mt-1 text-xs text-slate-600">{providerHint(errorStatus)}</p>}
            {errorStatus === 409 && <p className="mt-1 text-xs text-slate-600">Memory-assisted analysis could not run — it was <strong>not</strong> silently converted to baseline. Run baseline explicitly if needed.</p>}
          </div>
        )}
      </div>

      {!baseline && !memory && !error && (
        <EmptyState>No analyses yet for this incident. Run baseline and (when available) memory-assisted analysis to compare them here.</EmptyState>
      )}

      {(baseline || memory) && (
        <div>
          <SectionTitle>Baseline vs memory-assisted comparison</SectionTitle>
          <div className="grid gap-4 xl:grid-cols-2">
            {baseline ? <ReportView report={baseline} title="Baseline" /> : (
              <div className="rounded-xl border border-dashed border-slate-300 bg-white p-5 text-sm text-slate-500">
                No baseline analysis yet.{' '}
                <button type="button" disabled={running !== null} onClick={() => void run(false)} className="font-semibold text-teal-700 hover:underline">
                  Run baseline now
                </button>
              </div>
            )}
            {memory ? <ReportView report={memory} title="Memory-assisted" /> : (
              <div className="rounded-xl border border-dashed border-slate-300 bg-white p-5 text-sm text-slate-500">
                No memory-assisted analysis yet.{' '}
                <button type="button" disabled={running !== null || memoryDisabled} onClick={() => void run(true)} className="font-semibold text-teal-700 hover:underline disabled:opacity-50">
                  {memoryDisabled ? 'Unavailable (memory disabled)' : 'Run memory analysis now'}
                </button>
              </div>
            )}
          </div>
          <p className="mt-2 text-xs text-slate-500">
            Comparison shows both reports for the same incident/input. No accuracy improvement is claimed without evaluation.
            {health ? '' : ' (Health check unavailable — mode availability shown from analysis results.)'}
          </p>
        </div>
      )}
      {running && <LoadingState label="Waiting for the model…" />}
    </div>
  )
}
