# AetherOps — Phase 3 API Contract

Base: `http://localhost:8000` · Swagger: `/docs`. Phase 2 endpoints
unchanged (see `docs/api-contract.md`). Errors: `{"detail": "..."}`.

## POST /api/incidents/{id}/analyze
Request: `{"use_memory": false}` (extra fields → 422).
- Baseline (`false`): current incident + logs/metrics + candidate
  impact + model knowledge only. No historical/memory access.
- Memory (`true`): same inputs + validated recalled experiences.
  Disabled/unreachable Hindsight → **409** (no report; use baseline).
- Groq missing → 503 · rate-limit → 429 · timeout → 504 ·
  auth/malformed/schema → 502. Failed analyses are not persisted.

200 response (`AnalysisResponse`):
```json
{ "incident_id": "LIVE-001", "analysis_id": "ANA-XXXXXXXX",
  "mode": "baseline | memory", "model": "openai/gpt-oss-120b",
  "summary": "...",
  "hypotheses": [{ "description": "...", "supporting_observations": [],
    "contradictory_observations": [], "suggested_verification_checks": [],
    "supporting_incident_ids": [] }],
  "investigation_steps": ["..."], "avoid_repeating": ["..."],
  "candidate_impact": { "...": "see Phase 2 impact contract" },
  "recommended_actions": [{ "action": "...", "reason": "...",
    "relevant_evidence": [], "requires_human_approval": true }],
  "evidence": [{ "incident_id": "INC-001", "memory_text": "...",
    "historical_root_cause": "...", "historical_outcome": "...",
    "relevance": "..." }],
  "uncertainty": ["..."], "requires_human_approval": true,
  "memory_status": "not_used | ok | empty",
  "latency_ms": 0, "generated_at": "2026-..." }
```
Notes: `evidence` is server-validated against SQLite (closed +
human_verified only); model-invented incident IDs are stripped.
No confirmed current root cause is ever claimed; no confidence %.

## POST /api/incidents/{id}/outcomes → 201
```json
{ "action_taken": "...", "effectiveness": "worked|failed|partial",
  "confirmed_root_cause": "...", "verification": "<evidence, required>",
  "human_approval": true, "decision_action": "...",
  "decision_reason": "...", "resolution_minutes": 25, "lesson": "...",
  "verified_at": "2026-12-15T08:25:00Z", "close_incident": true }
```
Rules: verification evidence required; `human_approval` must be
explicitly true; `verified_at` ≥ incident start; duplicate
(incident + same action) → 409; unknown incident → 404; invalid → 422.
One SQLite transaction commits decision+outcome+incident update+
retention row **before** any Hindsight call. Response adds
`retention_status` (`not_requested|pending|retained|failed`),
`incident_status`, `root_cause_status`.

## GET /api/incidents/{id}/memory
`{incident_id, memory_mode, memory_enabled, memory_status,
last_retrieved_evidence[], retention_records[]}` — safe errors only.

## POST /api/incidents/{id}/retentions/{retention_id}/retry
200 → updated record (no-op if already retained; attempt_count not
incremented). 409 while `MEMORY_MODE=disabled`. 404 unknown pair.

## GET /api/incidents/{id}/analyses · /analysis-comparison
History (newest first) and `{baseline: latest|null, memory: latest|null}`.
Raw stored reports — no computed/fake comparison statistics.

## Scripts
`python -m scripts.seed_memory [--bank-id B] [--verify]` (exit 2 when
disabled/skipped) · `python -m scripts.test_groq` · `scripts.test_hindsight retain|recall|smoke`.
