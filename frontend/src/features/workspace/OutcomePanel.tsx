import { useState } from 'react'
import { submitOutcome } from '../../api/incidents'
import { ErrorState, SectionTitle, inputClass, labelClass, primaryButtonClass } from '../../components/ui'
import { toErrorMessage } from '../../utils/errors'
import type { VerifiedOutcomeRequest } from '../../types/api'

interface SavedOutcome {
  outcome_id: string
  retention_status: string
  incident_status: string
}

export default function OutcomePanel({ incidentId, onSaved }: { incidentId: string; onSaved?: () => void }) {
  const [form, setForm] = useState({
    actionTaken: '', effectiveness: 'worked', confirmedRootCause: '', verification: '',
    decisionAction: '', decisionReason: '', resolutionMinutes: '', lesson: '', closeIncident: false,
  })
  const [approval, setApproval] = useState(false) // never preselected
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [saved, setSaved] = useState<SavedOutcome | null>(null)

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }))

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    if (!form.actionTaken.trim() || !form.confirmedRootCause.trim() || !form.verification.trim() || !form.decisionAction.trim()) {
      setError('Action taken, confirmed root cause, verification evidence and the approved decision are all required.')
      return
    }
    if (!approval) { setError('Explicit human approval is required — tick the approval box to confirm you verified this outcome.'); return }
    const payload: VerifiedOutcomeRequest = {
      action_taken: form.actionTaken.trim(),
      effectiveness: form.effectiveness as VerifiedOutcomeRequest['effectiveness'],
      confirmed_root_cause: form.confirmedRootCause.trim(),
      verification: form.verification.trim(),
      human_approval: true,
      decision_action: form.decisionAction.trim(),
      decision_reason: form.decisionReason.trim() || null,
      resolution_minutes: form.resolutionMinutes ? Number(form.resolutionMinutes) : null,
      lesson: form.lesson.trim() || null,
      close_incident: form.closeIncident,
    }
    setSubmitting(true)
    try {
      const result = await submitOutcome(incidentId, payload)
      setSaved({
        outcome_id: String(result.outcome_id),
        retention_status: String(result.retention_status),
        incident_status: String(result.incident_status),
      })
      onSaved?.()
    } catch (err) { setError(toErrorMessage(err)) }
    finally { setSubmitting(false) }
  }

  if (saved) {
    return (
      <div role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 p-5 text-sm text-emerald-950">
        <h3 className="font-bold">Outcome saved: {saved.outcome_id}</h3>
        <p className="mt-1">
          Stored in the application database (SQLite){saved.retention_status === 'retained' ? ' and retained in Hindsight memory.' : saved.retention_status === 'failed' ? ', but Hindsight retention failed — the outcome is safe in SQLite and can be retried from the Memory tab.' : saved.retention_status === 'not_requested' ? '. Hindsight retention was not requested (memory disabled) — nothing was claimed as retained.' : ` (retention: ${saved.retention_status}).`}
        </p>
        <p className="mt-1 text-xs">Incident status: {saved.incident_status}. Dashboard counts refresh on next load.</p>
      </div>
    )
  }

  return (
    <form onSubmit={(e) => void onSubmit(e)} className="space-y-4 rounded-xl border border-slate-200 bg-white p-5" noValidate>
      <div>
        <SectionTitle>Record a human-verified outcome</SectionTitle>
        <p className="text-sm text-slate-500">
          Only record what was actually done and verified outside this app. An AI suggestion alone
          cannot be submitted as a verified outcome.
        </p>
      </div>
      {error && <ErrorState message={error} />}
      <div>
        <label htmlFor="out-action" className={labelClass}>Actual action taken *</label>
        <textarea id="out-action" rows={2} className={inputClass} value={form.actionTaken} onChange={set('actionTaken')} required />
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="out-eff" className={labelClass}>Effectiveness *</label>
          <select id="out-eff" className={inputClass} value={form.effectiveness} onChange={set('effectiveness')}>
            <option value="worked">Worked</option><option value="failed">Failed</option><option value="partial">Partial</option>
          </select>
        </div>
        <div>
          <label htmlFor="out-mins" className={labelClass}>Resolution time (minutes)</label>
          <input id="out-mins" type="number" min={0} className={inputClass} value={form.resolutionMinutes} onChange={set('resolutionMinutes')} />
        </div>
      </div>
      <div>
        <label htmlFor="out-cause" className={labelClass}>Confirmed root cause *</label>
        <textarea id="out-cause" rows={2} className={inputClass} value={form.confirmedRootCause} onChange={set('confirmedRootCause')} required />
      </div>
      <div>
        <label htmlFor="out-verification" className={labelClass}>Verification evidence *</label>
        <textarea id="out-verification" rows={2} className={inputClass} value={form.verification} onChange={set('verification')} required
          placeholder="How was recovery verified? (metrics, sample workflow, operator check…)" />
      </div>
      <div>
        <label htmlFor="out-decision" className={labelClass}>Approved operational decision *</label>
        <textarea id="out-decision" rows={2} className={inputClass} value={form.decisionAction} onChange={set('decisionAction')} required />
      </div>
      <div>
        <label htmlFor="out-reason" className={labelClass}>Decision reason</label>
        <input id="out-reason" className={inputClass} value={form.decisionReason} onChange={set('decisionReason')} />
      </div>
      <div>
        <label htmlFor="out-lesson" className={labelClass}>Lesson learned</label>
        <textarea id="out-lesson" rows={2} className={inputClass} value={form.lesson} onChange={set('lesson')} />
      </div>
      <label htmlFor="out-close" className="flex items-center gap-2 text-sm text-slate-700">
        <input id="out-close" type="checkbox" checked={form.closeIncident}
          onChange={(e) => setForm((f) => ({ ...f, closeIncident: e.target.checked }))} className="h-4 w-4" />
        Close this incident as resolved
      </label>
      <label htmlFor="out-approval" className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950">
        <input id="out-approval" type="checkbox" checked={approval} onChange={(e) => setApproval(e.target.checked)} className="mt-0.5 h-4 w-4" />
        <span>I am a human operator and I confirm this outcome, its verification evidence, and the decision above. (Required — never preselected.)</span>
      </label>
      <button type="submit" disabled={submitting} className={primaryButtonClass}>
        {submitting ? 'Saving…' : 'Save verified outcome'}
      </button>
    </form>
  )
}
