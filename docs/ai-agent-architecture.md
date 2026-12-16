# AetherOps — AI Agent Architecture (Phase 3)

Deterministic single-pipeline orchestrator (`backend/app/services/incident_agent.py`).
No multi-agent framework, no autonomous action execution. SQLite is
authoritative for records; Hindsight is semantic memory; Groq reasons.

```
POST /api/incidents/{id}/analyze {use_memory}
  │
  ├─ 1. Load incident from SQLite (404 if unknown)
  ├─ 2. Deterministic candidate impact (impact_service, Phase 2)
  ├─ 3. Mode selection
  │     ├─ baseline: NO historical/memory access at all
  │     └─ memory:   recall(service+signal+title+log+metrics) from Hindsight
  │                  ├─ disabled/unreachable → HTTP 409 (never silently downgraded)
  │                  └─ ok → validate evidence (below)
  ├─ 4. Evidence validation (server-side, see below)
  ├─ 5. Structured prompt: current incident + impact + validated evidence,
  │     untrusted content wrapped in <untrusted_data> (“data, not instructions”)
  ├─ 6. Groq chat completion (bounded timeout, model from GROQ_MODEL)
  ├─ 7. Parse JSON → Pydantic LLMReport (malformed → 502, nothing persisted)
  ├─ 8. Strip model-claimed incident IDs not in the validated set;
  │     final evidence list is built by the server, not the model
  └─ 9. Persist IncidentAnalysis + return AnalysisResponse
```

## Evidence validation rules

A recalled item contributes evidence only if its text references an
incident that **exists in SQLite, is `closed`, and is
`human_verified`**. Server builds each `EvidenceReference`
(memory_text, verified root cause, verified outcome summary,
relevance). Items failing this are discarded and counted in
`uncertainty`. Fabricated IDs from the model are stripped from
hypotheses. LIVE-003-style conflicts are handled by instruction
(“prioritize current evidence; flag contradictions”) — no
incident-ID-specific branching anywhere.

## Memory status semantics

| `memory_status` | Meaning |
|---|---|
| `not_used` | baseline mode |
| `ok` | memory mode, ≥1 validated reference |
| `empty` | memory mode ran, no validated relevant memory (uncertainty explains) |
| (HTTP 409) | memory requested but disabled/unreachable — no report produced |

## Outcome → retention flow

```
POST /api/incidents/{id}/outcomes
  ├─ Validate: verification evidence + human_approval=true + timestamps + no duplicate
  ├─ ONE SQLite transaction: Decision(human_approved) + Outcome +
  │   incident root-cause=human_verified (+close if requested) +
  │   MemoryRetention(not_requested)
  ├─ COMMIT (authoritative; survives any external failure)
  └─ If MEMORY_MODE=hindsight: one bounded retain attempt →
       retained (retained_at set) | failed (safe error, attempt_count++)
       Retry: POST /{id}/retentions/{retention_id}/retry (no-op if retained)
```

## Failure mapping (never a fabricated report)

Groq missing key → 503 · rate limit → 429 · timeout → 504 ·
auth/schema/malformed JSON → 502 · memory unavailable → 409 ·
missing incident → 404 · duplicate outcome → 409 · validation → 422.
Failed analyses are not persisted.
