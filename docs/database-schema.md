# AetherOps — Database Schema (Phase 2)

SQLite via SQLAlchemy 2.1. Foreign keys are enforced on every
connection (`PRAGMA foreign_keys=ON`). Timestamps are stored as UTC
and normalized to aware UTC on read/comparison. Schema init is
`create_all` (missing tables only — never drops data); no migration
framework yet (acceptable at this scale; revisit before Phase 4).

## Tables

### merchant_accounts
| Column | Type | Notes |
|---|---|---|
| account_id | VARCHAR PK | e.g. `M-001` |
| name | VARCHAR NOT NULL | fictional merchant name |
| segment | VARCHAR NULL | `SMB` / `Enterprise` / `Mid-market` |
| region | VARCHAR NULL | |

### incidents
| Column | Type | Notes |
|---|---|---|
| incident_id | VARCHAR PK | seed IDs (`INC-001`, `LIVE-001`) or server-generated `INC-XXXXXXXX` |
| title, service, signal, severity | NOT NULL | severity `SEV-1..SEV-4` (validated at API layer) |
| status | NOT NULL, idx | `open` / `closed`; new API incidents always `open` |
| started_at | DATETIME TZ NOT NULL | |
| ended_at | DATETIME TZ NULL | |
| observed_log | TEXT NULL | |
| observed_metrics | JSON NULL | preserves seed structure |
| customer_impact_summary | TEXT NULL | |
| confirmed_root_cause | TEXT NULL | historical verified values only; API input forbids it |
| root_cause_status | NOT NULL | `unverified` (new) / `human_verified` (seeded historical) |
| investigation_checks | JSON NULL | |
| resolution_attempts | JSON NULL | `[{action, result, note}]` |
| created_at, updated_at | DATETIME TZ NOT NULL | UTC defaults; `updated_at` onupdate |

Indexes: `(status, started_at)`, `(service, signal)`, plus `service`,
`signal`, `severity` individually.

### support_tickets
`ticket_id` PK; `account_id` FK→merchant_accounts NOT NULL;
`incident_id` FK→incidents **NULL** (live tickets are unassigned —
impact matching is rule-based, never via this link);
`service`, `signal` NOT NULL; `summary` NULL; `status`
(`open`/`resolved`); `reported_at` NOT NULL.
Index: `(service, signal, reported_at)`.

### decisions
`decision_id` PK; `incident_id` FK NOT NULL; `action` NOT NULL;
`approval` NOT NULL (`human_approved` in seed); `reason` NULL;
`recorded_at` NULL.

### outcomes
`outcome_id` PK; `incident_id` FK NOT NULL; `decision_id` FK NULL;
`action_taken` NOT NULL; `effectiveness` NOT NULL (`worked` in seed);
`verification` NULL (human verification text); `resolution_minutes`
INT NULL; `verified_at` NULL; `lesson` NULL.

### memory_retentions (tracking only — Phase 3/4 preparation)
`retention_id` PK; `incident_id`/`outcome_id` FKs NULL;
`bank_id` NOT NULL; `retention_key` NOT NULL (stable idempotency key);
`status` ∈ `not_requested|pending|retained|failed` (default
`not_requested`); `attempt_count`; `last_error`; `created_at`,
`updated_at`, `retained_at`.
Unique: `(outcome_id, bank_id, retention_key)`.
**No row may be marked `retained` until a real, verified Hindsight
retain call succeeds.** Phase 2 creates no retention rows.

## Relationships

```
MerchantAccount 1—* SupportTicket *—0..1 Incident
Incident 1—* Decision 1—* Outcome (Outcome also → Incident)
Incident 1—* Outcome, 1—* MemoryRetention
Outcome 1—* MemoryRetention
```

## Seeding invariants

- Source: `data/synthetic_seed.json` only (12/20/52/16/16).
- Whole-file validation (fields, FK references, decision→incident
  consistency, timestamps) **before** any write; one transaction.
- Idempotent: existing IDs are skipped, never overwritten.
- `data/evaluation_cases.json` is never read by seed/runtime code —
  only by `tests/test_evaluation_impact.py` (isolated QA).
