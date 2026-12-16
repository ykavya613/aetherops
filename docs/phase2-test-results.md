# Phase 2 — Test & Verification Results (actual runs)

Environment: Python 3.12.10, Node 24.22.0, Windows PowerShell.
All backend tests use temporary file databases; the dev database
(`aetherops/aetherops.db`, seeded separately) is never touched by tests.

## Automated tests — `python -m pytest -q`

**41 passed, 0 failed** (1 pre-existing StarletteDeprecationWarning).

| File | Tests | Covers |
|---|---:|---|
| test_health.py | 2 | health ok/schema/disabled/groq-unverified; no key or path leakage |
| test_config.py | 4 | safe defaults; `.env.example` keys; absolute SQLite resolution; env-file precedence rule |
| test_memory_service.py | 3 | disabled fabricates nothing; factory; Hindsight adapter via fake client |
| test_llm_service.py | 2 | unconfigured raises clearly; fake-client completion; no key in status |
| test_seed.py | 6 | counts 12/20/52/16/16; idempotent + never-overwrite; FK relationships; invalid-seed full rollback; persistence across sessions; dataset file hashes unchanged |
| test_incidents_api.py | 12 | list/pagination/sort, filters+search, detail w/ decisions+outcomes, 404s, create 201 defaults, root-cause input 422, validation 422s, duplicate 409 (service), restricted PATCH, decisions/outcomes endpoints, no DELETE (405) |
| test_catalog_api.py | 4 | accounts+filters, account tickets, tickets+filters+404, dashboard exact counts |
| test_impact.py | 7 | LIVE-001 rule match; inclusive start/+60 boundaries; +61/before excluded; diff service/signal excluded; account dedupe; zero matches; UTC-offset normalization; not based on incident_id link |
| test_evaluation_impact.py | 1 | **QA-only:** LIVE-001…004 candidate tickets/accounts exactly match `evaluation_cases.json` expected sets |

Phase 1 regression: the original 9 tests are included above (health,
config, memory, llm) and still pass.

## Seed script (dev DB)

```
python -m scripts.seed   # 1st: accounts 12, incidents 20, tickets 52, decisions 16, outcomes 16 imported=116
python -m scripts.seed   # 2nd: imported=0 skipped=116 (counts unchanged) ✓
```

## Live HTTP verification (isolated temp DB, real uvicorn server)

```
HEALTH ok {'status': 'ok', 'schema_initialized': True}
INCIDENTS total 20
LIVE-001 IMPACT 3 ['T-033','T-034','T-035'] ['M-001','M-002','M-003']
ACCOUNTS 12  TICKETS 52  DASHBOARD {20/4/16, SEV-2:19 SEV-3:1, 12, 52, 16}
CREATED 201 INC-E62564C3 open unverified
AFTER RESTART ... INC-E62564C3 still retrievable ✓ (persistence)
```

## Customer-impact evaluation (QA comparison)

LIVE-001 → T-033/34/35, M-001/002/003 ✓ · LIVE-002 → T-038/39/40, M-004/005/006 ✓ ·
LIVE-003 → T-043/44/45, M-007/008/009 ✓ · LIVE-004 → T-048/49/50, M-010/011/012 ✓
(Exact set equality with the held-out key, via the isolated QA test only.)

## Frontend

`npm run build` ✅ (tsc + vite build; package-lock.json unchanged).

## Pending (not passed, not failed)

- `python -m scripts.test_groq` → exit 2 “not configured”: no key is
  present locally (the Groq screenshot shows a masked key). Owner:
  paste your AetherOps key into `aetherops/.env` as `GROQ_API_KEY=…`,
  then re-run. **Do not share the key in chat.**
- Hindsight live retain/recall → pending OSS service (Cloud unavailable;
  adapter fake-tested only). `MEMORY_MODE=disabled` remains the default.
