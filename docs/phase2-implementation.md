# AetherOps — Phase 2 Implementation

Phase 2 = persistent data layer + REST API. No AI recommendations,
no live memory ingestion, no dashboard UI (frontend types prepared).

## Phase 1 audit findings & corrections

| # | Finding (verified) | Correction |
|---|---|---|
| 1 | Relative `sqlite:///./aetherops.db` resolved against CWD — different DB file depending on launch directory | `resolve_database_url()` pins relative SQLite paths to the repo root (`aetherops/aetherops.db`); absolute/in-memory/override URLs unchanged. Test added. |
| 2 | Env-file precedence implicit (tuple order) | Explicit: process env > `aetherops/.env` > `backend/.env` > defaults; first existing file loaded (`resolve_env_file()`), CWD-independent. |
| 3 | No FK enforcement, no schema init (health only `SELECT 1`) | `PRAGMA foreign_keys=ON` per connection; `init_db()` = create-missing-tables on app start (never drops); health reports `schema_initialized`. |
| 4 | Health didn't distinguish schema / Groq connectivity | Health now reports `database.schema_initialized`, `groq.live_connectivity: "unverified"` (never calls Groq), memory `disabled\|ok\|unreachable`. |
| 5 | Dependencies unpinned (ranges) | Pinned to tested versions (fastapi 0.168.1, pydantic 2.14.4, SQLAlchemy 2.1.10, groq 0.37.1, hindsight-client 1.3.2, pytest 8.4.2…). Frontend `package-lock.json` untouched. |
| 6 | `.gitignore` missing `*.db-wal` / `*.db-shm` | Added. |
| 7 | Phase 1 tests: 9/9 passed before changes; re-run after: all pass (now 41 total) | Regression preserved. |
| 8 | Groq key screenshot shows a masked key named “AetherOps”; **no key exists locally** (no `.env`, env unset) | Live Groq marked *pending*, not passed. Owner must copy the key into `aetherops/.env` themselves (never paste keys into chat/code). |

Git: `cc\` and `cc\aetherops\` are **not** git repositories locally
(no remote configured), while `github.com/ykavya613/aetherops`
exists remotely (main, README + seed files via web upload). Per
instructions, no repo was initialized/pushed without clarification.
Exact connection steps are in the completion report / below.

## What was built

- **Models** (`backend/app/models/`): MerchantAccount, Incident,
  SupportTicket, Decision, Outcome, MemoryRetention (tracking-only,
  statuses not_requested/pending/retained/failed). FKs, indexes,
  JSON columns preserving seed structures, UTC timestamps.
- **Schemas** (`backend/app/schemas/`): request/response, pagination
  envelope, create/patch inputs that *forbid* root-cause fields.
- **Services**: `seed_service` (validate-first, transactional,
  idempotent, skip-never-overwrite), `incident_service` (list/search/
  filter, server-generated IDs, 409 on duplicate), `impact_service`
  (deterministic service+signal+inclusive-window matching).
- **APIs**: incidents CRUD-ish (no DELETE), impact, decisions,
  outcomes, accounts, tickets, dashboard summary, improved health.
- **Seed script**: `python -m scripts.seed` (twice-verified:
  116 imported → 116 skipped).
- **Tests**: 41 total (see phase2-test-results.md), incl. isolated
  QA comparison of LIVE-001…004 impact vs evaluation_cases.json —
  the only place that file is read.
- **Frontend types**: `frontend/src/types/api.ts` mirrors contracts;
  health page unchanged; `npm run build` passes.

## PowerShell setup (Windows)

```powershell
# 0) Configure (once). Never commit .env.
Copy-Item .env.example .env   # then set GROQ_API_KEY in .env (your AetherOps key)

# 1) Backend
cd backend
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m scripts.seed          # fresh DB -> 12/20/52/16/16; safe to re-run
python -m pytest -q             # offline suite (temp DBs only)
python -m scripts.test_groq     # live check once the key is in .env (pending until then)
uvicorn app.main:app --reload --port 8000

# 2) Frontend (second terminal)
cd frontend; npm install; npm run dev    # http://localhost:5173
npm run build                            # type-check + production build

# 3) Verify: http://localhost:8000/health  ·  Swagger: http://localhost:8000/docs
```

Configuration precedence: process env vars override `aetherops/.env`,
which overrides `backend/.env`, which overrides defaults.
Key settings: `DATABASE_URL`, `MEMORY_MODE` (`disabled` default),
`IMPACT_WINDOW_MINUTES` (default 60), `GROQ_API_KEY`, `GROQ_MODEL`,
`HINDSIGHT_API_URL`, `HINDSIGHT_BANK_ID`.

## Git connection steps (NOT executed — awaiting your confirmation)

The remote repo `https://github.com/ykavya613/aetherops` currently
contains only the uploaded README/datasets. To connect this local
project without overwriting remote history:

```powershell
cd aetherops
git init -b phase2-data-layer
git add -A            # .gitignore excludes .env, .venv, node_modules, *.db, dist
git status            # REVIEW: confirm no .env / keys / db files staged
git commit -m "Phase 1+2: scaffolding, database, seed, impact APIs, tests"
git remote add origin https://github.com/ykavya613/aetherops.git
git fetch origin
git push -u origin phase2-data-layer   # feature branch; PR into main when reviewed
```

Do **not** force-push or push straight to `main` without team review.

## Known limitations

- Live Groq unverified (no local key yet); Hindsight still disabled
  (OSS service not running; Cloud unavailable) — adapters unchanged
  except health reporting. No endpoint depends on either.
- No migrations framework (`create_all` only); schema changes later
  will need Alembic or a reset+reseed decision.
- MemoryRetention is tracking-only; no retention rows are created.
- Tickets/accounts are read-only via API (seed-only writes); new
  ticket creation is out of MVP scope.

## Phase 3 readiness checklist

- [x] Stable incident/account/ticket/impact contracts + TS types
- [x] Disabled-memory mode safe with Hindsight down
- [x] MemoryRetention tracking table + retention_key idempotency design
- [ ] Owner puts Groq key in `.env`, runs `scripts.test_groq` green
- [ ] Hindsight OSS up; `MEMORY_MODE=hindsight`; smoke retain/recall green
- [ ] Git feature branch pushed + PR opened (steps above)
- [ ] Phase 3: incident agent (recall → Groq structured analysis),
      outcome submission → retention with status transitions
