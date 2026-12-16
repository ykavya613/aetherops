import { useEffect, useState } from 'react'
import { fetchHealth } from './api/health'
import type { HealthResponse } from './types/health'

type LoadState =
  | { kind: 'loading' }
  | { kind: 'ok'; health: HealthResponse }
  | { kind: 'error'; message: string }

// Phase 1 placeholder only: confirms the frontend builds and can reach
// the backend health endpoint. The incident dashboard is a later phase.
function App() {
  const [state, setState] = useState<LoadState>({ kind: 'loading' })

  useEffect(() => {
    const controller = new AbortController()
    fetchHealth(controller.signal)
      .then((health) => setState({ kind: 'ok', health }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        setState({
          kind: 'error',
          message:
            error instanceof Error
              ? error.message
              : 'Backend unreachable. Start it with: uvicorn app.main:app --port 8000 (in backend/).',
        })
      })
    return () => controller.abort()
  }, [])

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto max-w-3xl px-6 py-16">
        <p className="text-sm font-semibold tracking-widest text-cyan-300 uppercase">
          Team AETHERMIND
        </p>
        <h1 className="mt-2 text-4xl font-bold">AetherOps</h1>
        <p className="mt-3 text-slate-300">
          Enterprise incident &amp; operations intelligence agent — Phase 1
          (project initialization). The incident dashboard arrives in a later
          phase.
        </p>

        <section className="mt-10 rounded-xl border border-slate-700 bg-slate-900 p-6">
          <h2 className="text-lg font-semibold">Backend /health</h2>
          {state.kind === 'loading' && (
            <p className="mt-3 text-slate-400">Checking http://localhost:8000/health …</p>
          )}
          {state.kind === 'error' && (
            <p className="mt-3 text-amber-300">
              Not reachable: {state.message} The frontend builds and runs
              independently of the backend.
            </p>
          )}
          {state.kind === 'ok' && (
            <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div>
                <dt className="text-slate-400">Overall</dt>
                <dd className="font-mono">{state.health.status}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Database</dt>
                <dd className="font-mono">{state.health.database.status}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Memory (Hindsight)</dt>
                <dd className="font-mono">
                  {state.health.memory.mode} — {state.health.memory.status}
                </dd>
              </div>
              <div>
                <dt className="text-slate-400">Groq</dt>
                <dd className="font-mono">
                  {state.health.groq.status} ({state.health.groq.model})
                </dd>
              </div>
            </dl>
          )}
        </section>

        <p className="mt-8 text-sm text-slate-500">
          Frontend: React + TypeScript + Vite + Tailwind CSS. No API keys
          live in the frontend.
        </p>
      </div>
    </main>
  )
}

export default App
