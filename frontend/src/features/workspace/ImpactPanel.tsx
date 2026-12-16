import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchImpact } from '../../api/incidents'
import { EmptyState, ErrorState, LoadingState, SectionTitle } from '../../components/ui'
import { toErrorMessage } from '../../utils/errors'
import type { CandidateImpact } from '../../types/api'

export default function ImpactPanel({ incidentId }: { incidentId: string }) {
  const [data, setData] = useState<CandidateImpact | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const c = new AbortController()
    setLoading(true); setError(null)
    fetchImpact(incidentId, c.signal)
      .then(setData)
      .catch((e) => { if (!c.signal.aborted) setError(toErrorMessage(e)) })
      .finally(() => { if (!c.signal.aborted) setLoading(false) })
    return () => c.abort()
  }, [incidentId])

  if (loading) return <LoadingState label="Matching candidate tickets…" />
  if (error) return <ErrorState message={error} />
  if (!data) return null

  return (
    <div className="space-y-5">
      <div role="note" className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
        {data.disclaimer}
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-2xl font-bold">{data.candidate_ticket_count}</p>
          <p className="text-xs font-medium tracking-wide text-slate-500 uppercase">Candidate tickets</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-2xl font-bold">{data.candidate_account_count}</p>
          <p className="text-xs font-medium tracking-wide text-slate-500 uppercase">Candidate merchant accounts</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 sm:col-span-2">
          <p className="text-sm font-semibold">Matching window: {data.matching_window_minutes} minutes (inclusive)</p>
          <ul className="mt-1 list-disc pl-4 text-xs text-slate-600">
            <li>{data.matching_criteria.service}</li>
            <li>{data.matching_criteria.signal}</li>
            <li>{data.matching_criteria.time_window}</li>
          </ul>
        </div>
      </div>

      {data.candidate_ticket_count === 0 ? (
        <EmptyState>No candidate tickets match this incident’s service, signal and time window.</EmptyState>
      ) : (
        <>
          <section>
            <SectionTitle>Correlated support tickets</SectionTitle>
            <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
              <table className="min-w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs tracking-wide text-slate-500 uppercase">
                  <tr><th className="px-4 py-3">Ticket</th><th className="px-4 py-3">Account</th><th className="px-4 py-3">Summary</th><th className="px-4 py-3">Reported</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.candidate_tickets.map((t) => (
                    <tr key={t.ticket_id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-medium">{t.ticket_id}</td>
                      <td className="px-4 py-3">{t.account_id}</td>
                      <td className="px-4 py-3 text-slate-600">{t.summary ?? '—'}</td>
                      <td className="px-4 py-3 whitespace-nowrap text-slate-600">{new Date(t.reported_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <section>
            <SectionTitle>Candidate merchant accounts (deduplicated)</SectionTitle>
            <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {data.candidate_accounts.map((a) => (
                <li key={a.account_id} className="rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm">
                  <Link to={`/accounts/${a.account_id}`} className="font-semibold text-teal-800 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">
                    {a.account_id} — {a.name}
                  </Link>
                  <span className="block text-xs text-slate-500">{a.segment ?? ''} {a.region ? `· ${a.region}` : ''}</span>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  )
}
