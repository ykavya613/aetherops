import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { fetchAccount } from '../api/incidents'
import { EmptyState, ErrorState, LoadingState, SectionTitle, formatDateTime } from '../components/ui'
import { toErrorMessage } from '../utils/errors'
import type { AccountDetail as AccountDetailType } from '../types/api'

export default function AccountDetail() {
  const { accountId = '' } = useParams()
  const [account, setAccount] = useState<AccountDetailType | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const c = new AbortController()
    fetchAccount(accountId, c.signal)
      .then(setAccount)
      .catch((e) => { if (!c.signal.aborted) setError(toErrorMessage(e)) })
      .finally(() => { if (!c.signal.aborted) setLoading(false) })
    return () => c.abort()
  }, [accountId])

  if (loading) return <LoadingState label="Loading merchant account…" />
  if (error) return <ErrorState message={error} />
  if (!account) return null

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold">{account.account_id} — {account.name}</h1>
      <p className="text-sm text-slate-500">{account.segment ?? ''}{account.region ? ` · ${account.region}` : ''}</p>
      <section>
        <SectionTitle>Associated support tickets ({account.tickets.length})</SectionTitle>
        {account.tickets.length === 0 ? <EmptyState>No tickets for this account.</EmptyState> : (
          <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
            {account.tickets.map((t) => (
              <li key={t.ticket_id} className="px-4 py-3 text-sm">
                <span className="font-medium">{t.ticket_id}</span>
                {t.incident_id && (
                  <> · <Link to={`/incidents/${t.incident_id}`} className="text-teal-800 hover:underline">{t.incident_id}</Link></>
                )}
                <span className="block text-slate-600">{t.summary ?? '—'}</span>
                <span className="block text-xs text-slate-400">{t.service} · {t.signal} · {formatDateTime(t.reported_at)} · {t.status}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
