import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { fetchIncidents } from '../api/incidents'
import { ErrorState, LoadingState, inputClass, labelClass } from '../components/ui'
import { toErrorMessage } from '../utils/errors'
import ImpactPanel from '../features/workspace/ImpactPanel'
import MemoryPanel from '../features/workspace/MemoryPanel'
import type { Incident } from '../types/api'

function PickerShell({
  title, description, render,
}: {
  title: string
  description: string
  render: (incidentId: string) => React.ReactNode
}) {
  const [params, setParams] = useSearchParams()
  const selected = params.get('incident') ?? ''
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const c = new AbortController()
    fetchIncidents({ limit: 100 }, c.signal)
      .then((p) => setIncidents(p.items))
      .catch((e) => { if (!c.signal.aborted) setError(toErrorMessage(e)) })
      .finally(() => { if (!c.signal.aborted) setLoading(false) })
    return () => c.abort()
  }, [])

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold">{title}</h1>
        <p className="mt-1 text-sm text-slate-500">{description}</p>
      </div>
      <div className="max-w-md">
        <label htmlFor="picker-incident" className={labelClass}>Incident</label>
        <select id="picker-incident" className={inputClass} value={selected}
          onChange={(e) => setParams(e.target.value ? { incident: e.target.value } : {})}>
          <option value="">Select an incident…</option>
          {incidents.map((i) => (
            <option key={i.incident_id} value={i.incident_id}>{i.incident_id} — {i.title}</option>
          ))}
        </select>
      </div>
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {!loading && selected && render(selected)}
      {!loading && !selected && <p className="text-sm text-slate-500">Choose an incident above.</p>}
    </div>
  )
}

export function ImpactPage() {
  return (
    <PickerShell
      title="Customer impact"
      description="Candidate tickets/accounts correlated by service, signal and time window. Candidate impact is not confirmed causation."
      render={(id) => <ImpactPanel incidentId={id} />}
    />
  )
}

export function MemoryPage() {
  return (
    <PickerShell
      title="Memory & evidence"
      description="Validated historical evidence and retention status for an incident. Evidence is historical context, not proof of the current root cause."
      render={(id) => <MemoryPanel incidentId={id} />}
    />
  )
}
