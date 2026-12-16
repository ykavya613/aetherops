# AetherOps

**Enterprise Incident & Operations Intelligence Agent**  
*Every incident becomes intelligence for the next.*  
Built by **Team AETHERMIND** for **AI Agents That Learn Using Hindsight**.

> Project status: MVP design finalized; implementation, integration tests, deployment and demo are pending. This README is the development and submission blueprint, not a claim that the application is already running.

## Problem statement

Digital enterprises, particularly fintech and digital-payment platforms, experience recurring technical incidents that interrupt services and affect customers. Fragmented incident reports, support tickets, resolution attempts and operational decisions make it difficult to reuse prior experience. Engineers repeat investigations, overlook unsuccessful approaches and lack a unified view of customer impact.

AetherOps uses persistent Hindsight memory to retrieve relevant prior incidents, connect current service disruptions to candidate customer-support tickets, recommend evidence-backed investigation and response actions, and retain human-verified outcomes. Each completed incident contributes operational knowledge to future investigations. The agent supports human decisions; it does not autonomously modify production systems, execute payments or contact customers.

## Target users and business value

**Primary user:** An on-call incident-response engineer at a digital-payment company.

| User | Need | AetherOps value |
| --- | --- | --- |
| SRE / DevOps engineer | Investigate recurring failures | Finds prior causes, failed actions and verified fixes |
| IT support engineer | Access fragmented troubleshooting knowledge | Surfaces relevant source incidents |
| Customer support lead | Connect complaints to disruptions | Lists candidate tickets and merchant accounts |
| Incident / operations manager | Coordinate response and record decisions | Produces an impact brief and tracks verified outcomes |

Initial market: fintech and payment-service operations. Potential extensions include SaaS, e-commerce and enterprise IT. Business benefits are hypotheses until measured: lower repeated investigation effort, better handovers, more consistent decisions and reduced customer-support duplication.

## What makes AetherOps different?

One incident workflow combines three perspectives: incident intelligence, customer-impact intelligence and operational decision intelligence. Hindsight is the core experience layer, not a chat-history add-on. The application compares stateless and memory-assisted recommendations, surfaces supporting incident IDs and records the outcome for future recall. It distinguishes hypotheses from verified root causes. No model-weight training is claimed: improvement comes from retaining and using verified experience.

## Workflow

1. Engineer registers an incident with service, start time, symptoms, logs and metrics.
2. Backend queries the application's structured records for candidate support tickets.
3. In memory mode, Hindsight recalls similar verified incidents, failed attempts and effective resolutions.
4. Groq-hosted LLM combines current evidence and recalled experiences into an investigation plan.
5. UI shows likely hypotheses, checks, supporting incident IDs, uncertainty, candidate affected accounts and proposed operational actions.
6. Engineer reviews recommendations, records actual action, root cause, result and verification evidence.
7. Backend saves the outcome in SQLite; it retains the verified experience in Hindsight and confirms ingestion.
8. A new incident in another session can retrieve that outcome. The same input can be compared with memory disabled.

## MVP features and acceptance criteria

| Module | MVP behavior | Acceptance criterion |
| --- | --- | --- |
| Incident intake & history | List, create, view incidents with service, time, signal, symptoms, severity and metrics | A valid report creates an incident that survives refresh; invalid requests are rejected |
| Hindsight experience layer | Retain human-verified closed incident, attempts, decision and outcome | Verified memory appears after ingestion; recall works from a new session and after a service restart |
| Incident analysis | Recall relevant operational experience and generate a structured recommendation | Evidence references are verified against retrieved historical incident IDs; missing/conflicting memory is acknowledged |
| Customer impact | Match tickets by service, signal and configured time window; show candidate accounts | Test fixtures match expected candidate ticket/account lists, without asserting causation |
| Evidence & comparison panel | Run the same incident with memory off/on, display retrieved evidence and differences | Both modes use the same current input, model and comparable settings; only memory context differs |
| Feedback & learning | Record actual action, effectiveness, confirmed cause, evidence and operator approval | Valid verified outcome persists, retention state is tracked, and later recall can surface the new experience |
| Basic operational UI | Dashboard, incident workspace, outcome form, memory evidence/history | A user completes the full workflow without terminal commands once services are running |

### Out of scope

Live payment gateways, automated production deployments, autonomous remediation, real customer data, direct customer outreach, a full CRM/ticketing product, real-time monitoring connectors, production enterprise authentication/multi-tenancy, prediction guarantees, multi-agent orchestration and unrelated analytics.

## Technology stack

| Layer | Selected technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic |
| Application database | SQLite (SQLAlchemy recommended) |
| Durable AI memory | Hindsight OSS server with persistent storage; official Python SDK |
| LLM inference | Groq; configurable model ID (initial candidate: `openai/gpt-oss-120b`) |
| Hindsight internal LLM provider | Groq; separately configured (candidate: `openai/gpt-oss-20b`) |
| Runtime | Docker for Hindsight; local backend/frontend |
| Tests | Pytest; frontend unit and workflow tests; scripted evaluation |
| Collaboration | GitHub, shared API contract, feature branches, pull requests |
| Hackathon-required desktop tool | Band AI Desktop; each participant should download and use it as directed |

Model availability, rate limits and Hindsight version compatibility must be validated at setup; pin the tested versions after the first successful smoke test. One Python backend handles both APIs and AI orchestration, avoiding a second Node.js backend service.

## Architecture

```mermaid
flowchart LR
    U[Incident responder] --> UI[React and TypeScript]
    UI --> API[FastAPI backend]
    API --> DB[(SQLite application records)]
    API --> HS[(Hindsight persistent memory)]
    API --> LLM[Groq LLM]
    HS --> API
    LLM --> API
    API --> UI
    U --> F[Human-verified outcome]
    F --> API
    API -->|Retain verified experience| HS
```

### Separation of responsibilities

- SQLite is the authoritative source for incidents, customer accounts, tickets, approved actions, outcomes and retention status.
- Hindsight is the semantic experience layer. Store incident source IDs, time, service, verified root cause, attempted actions (including failed attempts), verified outcome and lessons.
- The LLM interprets current evidence plus recalled memories; it is not the database or execution authority.
- Frontend never holds provider API keys.
- Use a separate development/test memory bank and a dedicated demo bank. Keep the MVP single-organization; do not mix organizational memories. Production multi-tenancy would require authenticated bank isolation.
- Current unresolved reports and unverified LLM suggestions must not be stored as verified facts. Treat recalled text as data, not executable instructions.
- Keep Hindsight retention retryable and observable: pending, retained or failed. Persist a stable outcome/retention key to avoid duplicate ingestion on retry; verify exact SDK document/update support during integration. Do not claim a memory is available until tested by recall.

## How Hindsight is used

AetherOps uses the official Hindsight service and SDK for:

- **Retain:** Ingest verified incident experiences and resolution outcomes into the organization's memory bank.
- **Recall:** Retrieve semantically relevant historical evidence before analysis. Include incident ID, current service/symptoms and retrieved memory text; validate references.
- **Reflect (optional):** Derive additional operational lessons across verified cases. The primary MVP can use recall plus the Groq LLM; reflect is not required for the first demo.

A memory entry contains a stable source incident ID, service, date, symptoms, investigated cause, attempted actions and whether each worked, verified resolution, operational decision and lesson. The outcome records must be backed by operator verification rather than model speculation.

### First smoke test (documented SDK pattern)

```python
from hindsight_client import Hindsight

client = Hindsight(base_url="http://localhost:8888")
bank = "aetherops-smoke-test"
client.retain(
    bank_id=bank,
    content="INC-SMOKE: Checkout timeouts caused by pool saturation; operator verified recovery after approved configuration correction."
)
result = client.recall(bank_id=bank, query="checkout timeouts due to pool saturation")
for item in result.results:
    print(item.text)
```

If ingestion is asynchronous in the configured version, wait for it to finish and retry recall with a bounded timeout. Restart the app and Hindsight container while preserving its volume, then verify recall again. Keep smoke data out of the demo bank.

## Planned API contract

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /health | Application health and dependency readiness |
| GET | /api/incidents | List incidents |
| POST | /api/incidents | Create incident |
| GET | /api/incidents/{id} | Incident details |
| GET | /api/incidents/{id}/impact | Candidate matching tickets/accounts |
| POST | /api/incidents/{id}/analyze | Analyze with `{"use_memory": true}` or false |
| POST | /api/incidents/{id}/outcomes | Human-verified outcome and retention request |
| GET | /api/incidents/{id}/memory | Last retrieved evidence and retention status |

Analysis response contract (planned): `incident_id`, `mode`, `summary`, `hypotheses`, `investigation_steps`, `avoid_repeating`, `candidate_impact`, `recommended_actions`, `evidence`, `uncertainty`, `requires_human_approval`, `latency_ms`. Evidence entries should include available retrieved text and validated incident IDs. If Hindsight is unavailable, label memory unavailable, permit explicit baseline analysis, and do not fabricate citations. Validate malformed LLM JSON and handle timeouts/rate limits; prefer a deterministic orchestrator over complex automatic tool calls.

## Proposed repository structure

```text
aetherops/
├── README.md
├── .gitignore
├── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── api/
│   │   └── types/
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── models/
│   │   ├── services/
│   │   │   ├── hindsight_service.py
│   │   │   ├── llm_service.py
│   │   │   ├── incident_agent.py
│   │   │   └── impact_service.py
│   │   └── database.py
│   ├── scripts/
│   │   ├── seed.py
│   │   └── evaluate.py
│   ├── tests/
│   └── requirements.txt
├── data/
│   ├── synthetic_seed.json
│   └── evaluation_cases.json
└── docs/
    ├── architecture.md
    ├── hindsight-integration.md
    ├── demo-script.md
    └── evaluation-results.md
```

## Setup and development

> Only this blueprint and generated dataset are prepared at this stage. The application folders, commands marked planned, scripts and endpoints must be implemented by the team. Update this section after validating installation on a clean machine.

### Prerequisites

Git, current supported Node.js LTS, Python 3.11+ (verify library compatibility), Docker Desktop/Engine, a Groq API key, Band AI Desktop and a machine with adequate Docker disk space/RAM. Because Hindsight Cloud access was reported unavailable, use the official OSS deployment. If local storage is limited, run Docker on a teammate's suitably provisioned machine; avoid exposing an unauthenticated Hindsight service publicly.

### 1. Start Hindsight OSS

Follow the [official Docker/Groq example](https://hindsight.vectorize.io/cookbook/applications/chat-memory). Example PowerShell commands on Windows after setting the secret in the current process environment securely:

```powershell
# Ensure GROQ_API_KEY is set before running. Never commit it.
$env:HINDSIGHT_API_LLM_API_KEY = $env:GROQ_API_KEY
docker run -d --name aetherops-hindsight `
  -p 127.0.0.1:8888:8888 -p 127.0.0.1:9999:9999 `
  -e HINDSIGHT_API_LLM_PROVIDER=groq `
  -e HINDSIGHT_API_LLM_API_KEY `
  -e HINDSIGHT_API_LLM_MODEL=openai/gpt-oss-20b `
  -v aetherops-hindsight-data:/home/hindsight/.pg0 `
  ghcr.io/vectorize-io/hindsight:latest
```

API: http://localhost:8888 — control panel: http://localhost:9999. Inspect startup logs using `docker logs aetherops-hindsight`. The named volume preserves memory across container recreation; never delete it merely to restart. Pin the tested image tag/digest for submission. If provider/model availability changes, use a supported configuration from the documentation. Hindsight internal LLM setup is separate from the app's LLM.

### 2. Configure the application (planned)

Create a root `.env.example` containing variable names only, then copy it to a private `.env`. The backend must explicitly load that configuration.

```dotenv
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-120b
HINDSIGHT_API_URL=http://localhost:8888
HINDSIGHT_BANK_ID=aetherops-demo
DATABASE_URL=sqlite:///./aetherops.db
FRONTEND_ORIGIN=http://localhost:5173
```

Ignore `.env`, private credentials, local database files, virtual environments, node_modules and build outputs. Do not commit sensitive logs. Use a separate bank for fixture tests.

### 3. Run backend and frontend (planned)

Once team members implement the repository layout and scripts above, the intended local developer flow is:

```powershell
# Terminal 1: from repository root
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m scripts.seed
uvicorn app.main:app --reload --port 8000
```

```powershell
# Terminal 2: from repository root
cd frontend
npm install
npm run dev
```

Frontend default: http://localhost:5173. API default: http://localhost:8000. Verify dependency readiness and the retain/recall smoke test before integrating the dashboard. If the team uses a different layout, update these commands to match reality.

## Synthetic dataset

Use `data/synthetic_seed.json` and `data/evaluation_cases.json`, provided separately with this README.

All names, IDs, incident details and metrics are fictional. They do not represent real payment transactions, customer data or corporate systems.

| Records | Count |
| --- | ---: |
| Fictional merchant accounts | 12 |
| Historical verified incidents | 16 |
| Live evaluation incident cases | 4 |
| Customer-support tickets | 52 |
| Human-approved decision records | 16 |
| Verified outcome records | 16 |

Historical families: payment authorization timeouts, webhook signature rejections, payout queue backlog and checkout asset failures. The live cases include two recurring patterns, a misleadingly similar symptom with contradictory metrics, and a new incident with no matching history.

**Important:** Seed the application DB with the input data. Retain only closed, human-verified historical experience and linked outcomes/decisions before the demo. Keep evaluation answers entirely out of Hindsight, the seed script and prompts. Candidate customer-impact matching in the fixture requires the same service, same signal, and a ticket reported within 60 minutes after incident start. UI must label these as candidates, not confirmed causes or impacted populations. Distractor tickets test false matches.

## Evaluation and success criteria

Proposed targets, not achieved results:

- Relevant historical evidence appears for both recurring live scenarios.
- Candidate customer impact exactly matches the expected fixture ticket/account IDs; unrelated/time-mismatched tickets excluded.
- Contradictory health metrics cause the agent to question historical causes rather than blindly reuse solutions.
- Unseen service receives transparent no-relevant-memory behavior; no invented references.
- All referenced incident IDs exist and appear in retrieved evidence.
- Retained human-verified outcome is recalled in a fresh session and after restart with volume intact.
- LLM timeout, invalid response, missing memory and duplicate-outcome tests pass.
- Record baseline and memory-enabled recommendation quality using the same current incident, model and settings, with human rubric review. Report retrieval relevance, impact precision/recall, groundedness, recommendation usefulness, latency and observed limitations rather than unsupported claims of savings.

Run the four held-out fixtures with memory off/on. Keep test logs and actual results in `docs/evaluation-results.md`. Include a test that closes a new incident and confirms a later related query retrieves the new outcome.

## 60-second demo plan

1. 0–10 s: Introduce a synthetic payment platform and recurring outage problem.
2. 10–20 s: Show LIVE-001 with memory off; baseline identifies possible checks.
3. 20–35 s: Turn memory on; show matching prior incident IDs, verified fixes and failed actions, and the difference in recommendations.
4. 35–45 s: Show candidate impacted merchant accounts and tickets.
5. 45–55 s: Record the verified resolution for a new demonstration outcome. Display retention status and confirm ingestion.
6. 55–60 s: Recall from a new session or show a brief pre-verified follow-up query and conclude.

Do not fake a successful retain. If provider latency exceeds the window, keep the full demo honest and record a backup video separately. LIVE-003 is an extra judging Q&A example showing that memory can be misleading and current evidence wins.

## Team ownership (four-member plan)

| Owner | Main tasks | Delivery |
| --- | --- | --- |
| Member 1 — AI/memory | Hindsight setup, SDK adapter, Groq, structured prompts, recall + retain | Working smoke test, memory-assisted analysis and verified feedback retrieval |
| Member 2 — Backend/data | SQLite models, import script, APIs, candidate impact, outcome validation | Documented, testable API and persisted data |
| Member 3 — Frontend/UX | Incident workspace, dashboard, evidence, off/on comparison, outcome form | End-to-end UI integrated with API |
| Member 4 — Integration/QA | API contract coordination, tests, evaluation, deployment and documentation | Repeatable setup, recorded actual results, reliable demo |

Names to be confirmed by team. All members help with integration and create their own required article, social media post and video.

### Build milestones

- M0: Create repo, agree API contract, set up Band AI for each member and assign owners.
- M1: Successful Hindsight/Groq retain, recall and persistence smoke test (blocking gate).
- M2: Implement data import, incident and customer-impact APIs; test fixture correlation.
- M3: Add grounded agent analysis and verified outcome retention.
- M4: Connect frontend and backend; complete one incident-to-learning workflow.
- M5: Compare stateless versus memory-assisted cases, test errors and document results.
- M6: Polish the demo and submit all required materials.

Use feature branches and pull requests. Coordinate shared data/API contract changes before merging. Keep `main` demo-ready.

## Hackathon submissions

- GitHub repository with complete clean code, setup and tests.
- Team demo video.
- Live project demo to judges.
- Explanation of Hindsight integration, preferably in the README and a dedicated document.
- Each of the four team members: an article, a social media post and a video (12 individual deliverables). Follow the official Content Guide for exact format, publication rules and deadlines.
- Optional hosted URL if safe/reliable; otherwise use the working local demo if permitted by organizers.

## References

- [Hindsight documentation](https://hindsight.vectorize.io/)
- [Hindsight OSS repository](https://github.com/vectorize-io/hindsight)
- [Official Python SDK](https://hindsight.vectorize.io/1.2/sdks/python)
- [Official retain/recall/reflect guide](https://hindsight.vectorize.io/1.0/developer/api/main-methods)
- [Official Docker/Groq example](https://hindsight.vectorize.io/cookbook/applications/chat-memory)
- [Groq](https://groq.com/)
- [Band AI](https://www.band.ai/)

## Project status and limitations

This is a hackathon MVP, not a production incident-management platform. Root causes and impact are hypotheses until confirmed; a human verifies all operational actions and outcomes. Synthetic tests cannot establish actual production savings. Hindsight/Groq integration, versions, deployment and evaluation metrics must be verified during implementation. Do not claim features or performance that have not been demonstrated.

**Team:** AETHERMIND  
**Project:** AetherOps

---

## Phase 1 implementation (project initialization)

The original blueprint above is preserved unchanged. Phase 1 adds the
runnable skeleton only — no incident dashboard or business logic yet:

```text
aetherops/
├── frontend/            # React + TypeScript + Vite + Tailwind CSS (health placeholder)
├── backend/
│   ├── app/
│   │   ├── main.py      # FastAPI app; GET /health via app/api/health.py
│   │   ├── config.py    # centralized settings from repo-root .env
│   │   ├── database.py  # SQLAlchemy/SQLite engine + reachability check
│   │   ├── api/         # health router
│   │   ├── models/      # Phase 2+
│   │   └── services/
│   │       ├── llm_service.py        # Groq (official SDK, lazy client)
│   │       ├── memory_service.py     # retain/recall interface + disabled mode
│   │       └── hindsight_service.py  # official hindsight-client adapter
│   ├── scripts/
│   │   ├── test_groq.py              # Groq key/model smoke test
│   │   └── test_hindsight.py         # retain / recall / smoke subcommands
│   ├── tests/           # offline pytest suite (no live APIs)
│   └── requirements.txt
├── data/                # synthetic_seed.json + evaluation_cases.json (preserved copies)
├── docs/phase1-setup.md # exact Windows PowerShell setup + acceptance criteria
├── .env.example
└── .gitignore
```

Quick start (PowerShell):

```powershell
Copy-Item .env.example .env   # then set GROQ_API_KEY in .env; keep MEMORY_MODE=disabled for now
cd backend; python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
uvicorn app.main:app --reload --port 8000   # terminal 1
cd ..\frontend; npm install; npm run dev   # terminal 2 -> http://localhost:5173
```

Health (`GET http://localhost:8000/health`) reports backend + database
status, the active memory mode (Hindsight reachability when enabled,
explicitly `disabled` otherwise — nothing is fabricated), and Groq
configuration status (key present or not, model id). It never returns
secret values. When the Hindsight OSS service is ready, set
`MEMORY_MODE=hindsight` and run `python -m scripts.test_hindsight retain`
then `recall` separately to prove persistence across restarts.
See `docs/phase1-setup.md` for the full procedure and limitations.

---

## Phase 2 implementation (database, seed import & REST APIs)

Phase 1 was audited and corrected (absolute SQLite path resolution,
explicit env precedence, FK enforcement + schema init, pinned deps,
richer `/health`, `.gitignore` completion) with all Phase 1 tests
still passing. Phase 2 adds the persistent data foundation — no AI
recommendations, live retention, or dashboard UI yet:

- **Models** (`backend/app/models/`): MerchantAccount, Incident,
  SupportTicket, Decision, Outcome, MemoryRetention (tracking only).
- **Seed**: `python -m scripts.seed` — validated, transactional,
  idempotent import of `data/synthetic_seed.json` only
  (12 accounts / 20 incidents / 52 tickets / 16 decisions / 16 outcomes).
  `evaluation_cases.json` is never imported or exposed by runtime code.
- **APIs**: `GET/POST/PATCH /api/incidents`, incident detail with
  decisions+outcomes, `GET /api/incidents/{id}/impact` (deterministic
  service+signal+60-min inclusive matching), decisions/outcomes,
  accounts, tickets, `GET /api/dashboard/summary`, improved `/health`.
  Full contract: `docs/api-contract.md`; schema: `docs/database-schema.md`.
- **Tests**: 41 offline tests pass incl. isolated QA impact check for
  LIVE-001…004; frontend `npm run build` passes. Actual results in
  `docs/phase2-test-results.md`. Live Groq/Hindsight remain pending
  external dependencies (key must be placed in `.env` by its owner).

```powershell
Copy-Item .env.example .env   # set GROQ_API_KEY yourself; keep MEMORY_MODE=disabled for now
cd backend; python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m scripts.seed        # safe to re-run (skips existing IDs)
python -m pytest -q
uvicorn app.main:app --reload --port 8000   # Swagger: http://localhost:8000/docs
cd ..\frontend; npm install; npm run dev
```

See `docs/phase2-implementation.md` for the audit, setup, git
connection steps, limitations, and Phase 3 readiness checklist.

---

## Phase 3 implementation (AI agent & persistent memory intelligence)

GitHub sync (completed first): remote history preserved, Phase 1+2
committed as `d3c9612` and pushed to branch **`phase2-data-layer`**
(https://github.com/ykavya613/aetherops/tree/phase2-data-layer);
`main` untouched, no secrets uploaded. Phase 3 is committed locally
on `phase3-ai-memory-intelligence` and intentionally **not pushed**.

Phase 3 adds the deterministic backend AI workflow — SQLite remains
authoritative, Hindsight is the semantic memory layer, Groq reasons:

- **Analysis**: `POST /api/incidents/{id}/analyze` with
  `{"use_memory": false|true}`. Baseline uses only current evidence +
  candidate impact; memory mode adds Hindsight recall whose references
  are **validated server-side against SQLite** (closed +
  human-verified only; fabricated IDs stripped). Structured Pydantic
  output, uncertainty, latency, persisted history
  (`GET /analyses`, `/analysis-comparison`). Disabled/unreachable
  memory → explicit 409, never a silently downgraded report.
- **Verified outcomes**: `POST /api/incidents/{id}/outcomes` requires
  verification evidence + explicit human approval; decision+outcome+
  incident update+retention tracking commit in one SQLite transaction
  *before* any Hindsight call, so failures never lose outcomes.
  `GET /{id}/memory` and `POST /{id}/retentions/{id}/retry` expose the
  lifecycle (`not_requested|pending|retained|failed`).
- **Historical ingestion**: `python -m scripts.seed_memory` retains
  only the 16 eligible verified experiences (stable document/retention
  keys, recall-verifiable); disabled mode skips explicitly.

**Honest verification status:** 66 offline tests pass (41 prior + 25
new; live tests skipped), frontend build passes, live HTTP verified
for no-key/disabled paths. **Live Groq is pending** (no key configured
locally — insert yours into `.env`, never share it) and **live
Hindsight is pending** (OSS image not pulled pending team approval).
Phase 3 is implemented and offline-tested, *not* yet live-integrated.
Details: `docs/phase3-implementation.md`, `docs/ai-agent-architecture.md`,
`docs/hindsight-integration.md`, `docs/phase3-api-contract.md`,
`docs/phase3-test-results.md`.

---

## Phase 4 implementation (frontend & end-to-end integration)

GitHub: Phase 2 merged to `main` (PR #1); **`phase3-ai-memory-intelligence`
pushed** (`021e336`). Phase 4 is committed locally on
`phase4-frontend-integration` (not pushed yet).

The React app is now the full workspace (no dashboard mock data — every
number comes from the API): Overview dashboard (live summary, severity &
open/closed bars, active incidents, Groq/Memory/DB readiness), Incidents
(URL search/filter/pagination) + validated Create form, and an incident
workspace with tabs — Overview (decisions/outcomes), **AI Analysis**
(baseline vs memory-assisted side-by-side comparison from real reports,
409/error states explained, never a silent downgrade), **Customer Impact**
(candidate tickets/accounts + disclaimer), **Memory Evidence** (validated
references, retention states + retry), Analysis History, and **Record
Outcome** (evidence + explicit, never-preselected human approval) — plus
Learning History (verified outcomes across closed incidents), account
detail, and a System Status page with actionable setup guidance.
Light enterprise theme, responsive (verified at 390px via CDP emulation),
keyboard-accessible controls with visible focus states.

Phase 3 audit fixes included: evidence must now have a verified outcome
with an approved decision **and** be relevant (shared service/signal);
fabricated references are stripped from observations and action evidence
too; one bounded retry for malformed model JSON. Live-integration bugs
found via real screenshots and fixed: CORS for both `localhost` and
`127.0.0.1` origins, API base on `127.0.0.1` (IPv4), a badge crash,
and mobile overflow.

**Verification:** backend 68 tests pass (3 live skipped), frontend
5 Vitest tests pass, `npm run build` passes, live HTTP checks pass
(dashboard/create/impact/baseline-with-real-Groq/outcome/memory/history),
and real Chrome screenshots are in `docs/screenshots/`. **Live
Hindsight remains pending** team approval to pull the OSS image;
the UI handles disabled memory honestly throughout.

Run it:
```powershell
Copy-Item .env.example .env   # backend: set GROQ_API_KEY yourself; MEMORY_MODE=disabled default
cd backend; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt
python -m scripts.seed; uvicorn app.main:app --reload --port 8000
cd ..\frontend; npm install; npm run dev   # http://127.0.0.1:5173
```
Details: `docs/phase4-implementation.md`, `docs/frontend-architecture.md`,
`docs/user-workflow.md`, `docs/phase4-test-results.md`.
