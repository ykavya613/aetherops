import { NavLink, Outlet } from 'react-router-dom'
import { Activity, Brain, GraduationCap, LayoutDashboard, Siren, Users } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

interface NavItem {
  to: string
  label: string
  icon: LucideIcon
  end?: boolean
}

const NAV: NavItem[] = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/incidents', label: 'Incidents', icon: Siren },
  { to: '/impact', label: 'Customer Impact', icon: Users },
  { to: '/memory', label: 'Memory & Evidence', icon: Brain },
  { to: '/learning', label: 'Learning History', icon: GraduationCap },
  { to: '/status', label: 'System Status', icon: Activity },
]

export default function Layout() {
  return (
    <div className="min-h-screen overflow-x-clip bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-[#0f2040] text-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-2">
            <Activity className="h-6 w-6 text-teal-300" aria-hidden />
            <div>
              <p className="text-lg leading-none font-bold tracking-tight">AetherOps</p>
              <p className="text-[11px] tracking-wide text-slate-300">Incident &amp; operations intelligence · Team AETHERMIND</p>
            </div>
          </div>
          <nav aria-label="Primary" className="ml-auto flex flex-wrap gap-1">
            {NAV.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-300 ${
                    isActive ? 'bg-white/15 text-white' : 'text-slate-200 hover:bg-white/10 hover:text-white'
                  }`
                }
              >
                <Icon className="h-4 w-4" aria-hidden />
                {label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 py-4 text-center text-xs text-slate-500">
        AetherOps MVP — AI suggestions require human approval. Candidate impact is not confirmed causation.
      </footer>
    </div>
  )
}
