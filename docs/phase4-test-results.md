# Phase 4 — Test & Verification Results (actual runs)

## Backend — `python -m pytest -q`
**68 passed, 3 skipped** (all Phase 1–3 tests + new irrelevant-evidence
test + flaky-retry test; live Groq/Hindsight/full-workflow still opt-in skipped).

## Frontend — `npm test` (Vitest + Testing Library, mocked API)
**5 passed**: dashboard renders API data + readiness; incident list
renders with filters/create link; create form client validation;
workspace impact tab shows disclaimer + ticket (through real Route);
outcome form approval unchecked by default and blocks submit without it.
Found & fixed: StatusBadge crash on undefined status.

## Build — `npm run build` ✅ (tsc + vite, 323 kB JS / 97 kB gzip)

## Live HTTP integration (backend + Vite together, isolated seeded DB)
```
FRONTEND / 200 · deep link /incidents/LIVE-001 200 · /status 200
DASHBOARD 200 (20 incidents, 16 verified outcomes)
CREATE INCIDENT 201 INC-6355D435 → GET 200
IMPACT LIVE-001 200 (3 candidates)
ANALYZE baseline (real Groq) 200 · ANALYZE memory (disabled) 409
OUTCOME (probe incident) 201 not_requested · MEMORY 200 not_requested
HISTORY LIVE-001 200 (1 analysis)
```

## Browser screenshots (real Chrome; docs/screenshots/)
- `overview-desktop.png` (1440): metrics 20/4/16/12/52/16, severity bars
  SEV-2:19/SEV-3:1, open-vs-closed bar, active incidents, Groq configured /
  Memory disabled / DB ok badges.
- `incident-impact-desktop.png`: LIVE-001 header (SEV-2/open/unverified),
  impact disclaimer, 3 tickets (T-033…035), 3 accounts, matching criteria.
- `overview-mobile.png`: true 390px via CDP device emulation —
  `scrollWidth=390`, zero overflowing elements (headless window-size
  screenshots crop at ~442px; CDP emulation is the accurate check).

## Providers
- Groq: ✅ live verified (`test_groq` OK; live baseline 200). Frontend
  shows configured status from `/health` without exposing the key.
- Hindsight: ⏳ pending (not running; image not pulled pending approval).
  UI tested in disabled mode + backend fake-memory tests.
- Playwright E2E: not installed — substituted by Vitest component tests
  + real-browser screenshots + live HTTP checks. Marked pending, not passed.
