# Phase 3 — Test & Verification Results (actual runs)

Categories: (1) offline unit, (2) offline API/integration with fakes,
(3) live Groq, (4) live Hindsight, (5) full persistent-memory workflow.
Fakes prove orchestration only — never live success.

## `python -m pytest -q` → 66 passed, 3 skipped, 0 failed

(41 pre-existing Phase 1/2 tests still pass; +25 new Phase 3.)

| Area | New tests | Result |
|---|---:|---|
| Baseline analysis (no memory call, no historical text in prompt, persisted history/comparison) | 2 | ✅ |
| Memory analysis (validated evidence, query contents) | 1 | ✅ |
| Fabricated/unverified evidence rejection + discarded counting | 1 | ✅ |
| Disabled memory → 409; unreachable → 409; empty recall → `empty` | 3 | ✅ |
| LIVE-003 contradictory metrics reach prompt; current-evidence priority instruction present | 1 | ✅ |
| Groq not-configured 503, rate-limit 429, timeout 504, malformed JSON/schema 502, failures not persisted, 404 | 6 | ✅ |
| Outcome: persist+close+verify (disabled→not_requested), validation 422s, duplicate 409, 404 | 3 | ✅ |
| Retention: success→retained, failure preserves outcome + retry→retained (attempt_count 2), retained-retry no-op, retry-while-disabled 409 | 3 | ✅ |
| Memory endpoint (404, empty, records) | 1* | ✅ |
| Ingestion: exactly 16 eligible (no LIVE), content fields, fake retain+recall verify, idempotent re-ingest, failure→failed, disabled→skipped/no rows | 5 | ✅ |
| Live Groq / live Hindsight / full workflow | 3 | ⏭️ **skipped** (pending externals) |

*outcome/memory file counts overlap the rows above.

One real bug was found & fixed by the suite: naive/aware datetime
comparison in outcome submission (SQLite tz stripping) → `ensure_utc`.

## Live checks actually run

| Check | Result |
|---|---|
| `scripts.test_groq` | ✅ **LIVE VERIFIED** (after owner placed key in `.env`): reply `'OK'`, model `openai/gpt-oss-120b`. Two live-discovered fixes: ping budget 8→64 tokens (reasoning model returned empty at 8); analysis tolerant to `uncertainty` as string + 4096-token budget (was truncated/schema-failing at 2048) |
| `scripts.seed_memory` (disabled) | exit 2 — 16 eligible, skipped, none marked retained ✅ |
| `scripts.seed` (dev DB) | 116 skipped, counts unchanged ✅ |
| Live HTTP (isolated temp DB): `/health`, analyze baseline→503, analyze memory→409, outcome POST→201 `not_requested/closed`, `/memory`, `/analyses` | ✅ all as designed |
| Real Groq baseline analysis over HTTP (isolated DB) | ✅ **200**: `ANA-8C0BDAEB`, 3 hypotheses, impact 3 tickets/3 accounts, latency 4541 ms. Memory-mode live analysis still needs Hindsight |
| Real Hindsight retain/recall/restart persistence | ⏳ pending OSS + approval to pull image |
| `npm run build` | ✅ |

Evaluation answer key: still accessed only by
`tests/test_evaluation_impact.py`. Dataset hashes unchanged.
