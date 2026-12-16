import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { createIncident } from '../api/incidents'
import { ApiError } from '../api/client'
import { ErrorState, inputClass, labelClass, primaryButtonClass, secondaryButtonClass } from '../components/ui'
import { toErrorMessage } from '../utils/errors'
import type { IncidentCreateRequest } from '../types/api'

export default function CreateIncident() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    title: '', service: '', signal: '', severity: 'SEV-2',
    startedAt: '', observedLog: '', observedMetrics: '',
  })
  const [fieldError, setFieldError] = useState<string | null>(null)
  const [metricsError, setMetricsError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }))

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setFieldError(null); setMetricsError(null)
    if (!form.title.trim() || !form.service.trim() || !form.signal.trim() || !form.startedAt) {
      setFieldError('Title, service, signal, severity and start time are required.')
      return
    }
    let metrics: Record<string, unknown> | null = null
    if (form.observedMetrics.trim()) {
      try {
        const parsed = JSON.parse(form.observedMetrics) as unknown
        if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) throw new Error('not an object')
        metrics = parsed as Record<string, unknown>
      } catch {
        setMetricsError('Observed metrics must be a JSON object, e.g. {"db_pool_utilization_pct": 97}.')
        return
      }
    }
    const payload: IncidentCreateRequest = {
      title: form.title.trim(), service: form.service.trim(), signal: form.signal.trim(),
      severity: form.severity as IncidentCreateRequest['severity'],
      started_at: new Date(form.startedAt).toISOString(),
      observed_log: form.observedLog.trim() || null,
      observed_metrics: metrics,
    }
    setSubmitting(true)
    try {
      const created = await createIncident(payload)
      navigate(`/incidents/${created.incident_id}`)
    } catch (err) {
      setFieldError(toErrorMessage(err) + (err instanceof ApiError && err.status === 422 ? ' (check the values — root cause cannot be set here.)' : ''))
    } finally { setSubmitting(false) }
  }

  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="text-2xl font-bold">Create incident</h1>
      <p className="mt-1 text-sm text-slate-500">
        New incidents start <strong>open</strong> with an <strong>unverified</strong> root cause.
        Verified causes are recorded later, with human approval, in the outcome form.
      </p>

      {fieldError && <div className="mt-4"><ErrorState message={fieldError} /></div>}

      <form onSubmit={(e) => void onSubmit(e)} className="mt-5 space-y-4 rounded-xl border border-slate-200 bg-white p-5" noValidate>
        <div>
          <label htmlFor="inc-title" className={labelClass}>Title *</label>
          <input id="inc-title" className={inputClass} value={form.title} onChange={set('title')} required placeholder="Authorization timeouts during peak traffic" />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="inc-service" className={labelClass}>Service *</label>
            <input id="inc-service" className={inputClass} value={form.service} onChange={set('service')} required placeholder="payment-api" />
          </div>
          <div>
            <label htmlFor="inc-signal" className={labelClass}>Signal *</label>
            <input id="inc-signal" className={inputClass} value={form.signal} onChange={set('signal')} required placeholder="AUTH_TIMEOUT" />
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="inc-severity" className={labelClass}>Severity *</label>
            <select id="inc-severity" className={inputClass} value={form.severity} onChange={set('severity')}>
              {['SEV-1', 'SEV-2', 'SEV-3', 'SEV-4'].map((s) => <option key={s}>{s}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="inc-started" className={labelClass}>Start time *</label>
            <input id="inc-started" type="datetime-local" className={inputClass} value={form.startedAt} onChange={set('startedAt')} required />
          </div>
        </div>
        <div>
          <label htmlFor="inc-log" className={labelClass}>Observed log (optional)</label>
          <textarea id="inc-log" className={inputClass} rows={3} value={form.observedLog} onChange={set('observedLog')} placeholder="WARN payment-api: connection acquisition timeout" />
        </div>
        <div>
          <label htmlFor="inc-metrics" className={labelClass}>Observed metrics — JSON object (optional)</label>
          <textarea id="inc-metrics" aria-describedby={metricsError ? 'inc-metrics-error' : undefined}
            className={inputClass} rows={3} value={form.observedMetrics} onChange={set('observedMetrics')}
            placeholder='{"db_pool_utilization_pct": 97}' />
          {metricsError && <p id="inc-metrics-error" role="alert" className="mt-1 text-xs text-red-700">{metricsError}</p>}
        </div>
        <div className="flex gap-3 pt-1">
          <button type="submit" disabled={submitting} className={primaryButtonClass}>
            {submitting ? 'Creating…' : 'Create incident'}
          </button>
          <button type="button" disabled={submitting} className={secondaryButtonClass} onClick={() => navigate('/incidents')}>
            Cancel
          </button>
        </div>
      </form>
    </div>
  )
}
