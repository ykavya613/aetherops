# AetherOps — Frontend Architecture (Phase 4)

React 19 + TypeScript + Vite 8 + Tailwind CSS 4, React Router 7,
Lucide icons. No chart library (CSS bars — data is small, honesty over
decoration). No state-management library (component state + URL search
params for filters/tabs, so pages are refresh-safe and deep-linkable).

```
frontend/src/
├── main.tsx               BrowserRouter (direct URLs + refresh work)
├── App.tsx                Route tree
├── layouts/Layout.tsx     Navy header, 6-item primary nav, active states
├── api/
│   ├── client.ts          Central fetch client: ApiError(status, detail),
│   │                      VITE_API_BASE_URL (default http://127.0.0.1:8000)
│   ├── incidents.ts       All Phase 2/3 endpoints, typed
│   ├── analysis.ts        Re-exports Phase 3 calls from incidents.ts
│   └── health.ts          GET /health
├── types/api.ts           Incident, Account, Ticket, Impact, Analysis,
│                          Hypothesis, Evidence, Retention, Outcome… (mirrors backend schemas)
├── components/ui.tsx      Loading/Error/Empty states, badges, form classes (focus-visible rings)
├── features/workspace/    AnalysisPanel (baseline vs memory + comparison),
│                          ImpactPanel, MemoryPanel (+retry), OutcomePanel, HistoryPanel
├── pages/                 Overview, Incidents, CreateIncident, IncidentWorkspace,
│                          AccountDetail, Learning, SystemStatus, PickerPages (Impact/Memory)
├── utils/errors.ts        Error messages + provider hints per HTTP status
└── __tests__/app.test.tsx Vitest + Testing Library (mocked API, jsdom)
```

## Routing
`/` Overview · `/incidents` (+ filters in URL) · `/incidents/new` ·
`/incidents/:id?tab=overview|analysis|impact|memory|history|outcome` ·
`/accounts/:id` · `/impact` & `/memory` (incident pickers reusing the
workspace panels) · `/learning` · `/status`. Unknown paths redirect home.

## Integration rules honored
- Frontend never holds Groq/Hindsight keys (`frontend/.env.example` has
  only the public API base URL). Only the backend talks to providers.
- No mocked/hardcoded business data in production code; every number
  comes from the API (unit tests mock `fetch` in jsdom only).
- 409 (memory disabled/duplicates) is shown explicitly — a memory
  request is never silently converted to baseline (the Analysis panel
  states this). 422 field errors, 429/502/503/504 provider hints shown.
- Accessibility: labelled controls, `role=tablist/tab`, aria-selected,
  breadcrumb `aria-current`, visible focus rings, status not color-only.

## Two live-integration bugs found by screenshots/tests
1. `localhost` vs `127.0.0.1`: uvicorn binds IPv4; default API base is
   now `http://127.0.0.1:8000`.
2. CORS: backend allowed only `localhost:5173`; default (and the
   team's `.env`) now allow both `localhost:5173` and `127.0.0.1:5173`.
Also fixed: `StatusBadge` crash on undefined status; mobile header
flex overflow (`min-w-0`, column layout < sm).
