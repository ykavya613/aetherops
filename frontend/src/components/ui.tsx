import type { ReactNode } from 'react'

export function LoadingState({ label = 'Loading…' }: { label?: string }) {
  return (
    <p role="status" className="py-8 text-center text-sm text-slate-500">
      <span className="mr-2 inline-block h-4 w-4 animate-spin rounded-full border-2 border-teal-600 border-t-transparent align-[-3px]" />
      {label}
    </p>
  )
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
      <p>{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-2 rounded-md border border-red-300 bg-white px-3 py-1 text-xs font-medium text-red-700 hover:bg-red-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-red-600"
        >
          Retry
        </button>
      )}
    </div>
  )
}

export function EmptyState({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-500">
      {children}
    </div>
  )
}

const severityStyles: Record<string, string> = {
  'SEV-1': 'bg-red-100 text-red-800',
  'SEV-2': 'bg-amber-100 text-amber-800',
  'SEV-3': 'bg-sky-100 text-sky-800',
  'SEV-4': 'bg-slate-100 text-slate-700',
}

export function SeverityBadge({ severity }: { severity: string }) {
  return (
    <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-semibold ${severityStyles[severity] ?? 'bg-slate-100 text-slate-700'}`}>
      {severity}
    </span>
  )
}

export function StatusBadge({ status: rawStatus }: { status: string }) {
  const status = rawStatus ?? 'unknown'
  const styles: Record<string, string> = {
    open: 'bg-amber-100 text-amber-800',
    closed: 'bg-emerald-100 text-emerald-800',
    resolved: 'bg-emerald-100 text-emerald-800',
    ok: 'bg-emerald-100 text-emerald-800',
    retained: 'bg-emerald-100 text-emerald-800',
    failed: 'bg-red-100 text-red-800',
    error: 'bg-red-100 text-red-800',
    unreachable: 'bg-red-100 text-red-800',
    disabled: 'bg-slate-200 text-slate-700',
    not_requested: 'bg-slate-100 text-slate-600',
    pending: 'bg-amber-100 text-amber-800',
    configured: 'bg-emerald-100 text-emerald-800',
    not_configured: 'bg-amber-100 text-amber-800',
    degraded: 'bg-amber-100 text-amber-800',
  }
  return (
    <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-semibold ${styles[status] ?? 'bg-slate-100 text-slate-700'}`}>
      {status.replaceAll('_', ' ')}
    </span>
  )
}

export function SectionTitle({ children }: { children: ReactNode }) {
  return <h2 className="mb-3 text-base font-semibold text-slate-900">{children}</h2>
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—'
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString()
}

export const inputClass =
  'w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600/40'

export const labelClass = 'mb-1 block text-xs font-semibold tracking-wide text-slate-600 uppercase'

export const primaryButtonClass =
  'rounded-md bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50'

export const secondaryButtonClass =
  'rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 disabled:cursor-not-allowed disabled:opacity-50'
