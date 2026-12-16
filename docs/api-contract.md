# AetherOps — API Contract (Phase 2)

Base URL: `http://localhost:8000` · Swagger: `http://localhost:8000/docs`
All timestamps UTC ISO-8601. Errors: `{"detail": "..."}` with
400/404/409/422 as appropriate; 500s never leak stack traces.
Pagination responses: `{"items": [...], "total": n, "limit": l, "offset": o}`.

## GET /health
```json
{ "status": "ok", "service": "AetherOps", "phase": 2, "timestamp": "...",
  "backend": {"status": "ok"},
  "database": {"status": "ok", "schema_initialized": true},
  "memory": {"mode": "disabled", "enabled": false, "status": "disabled", "bank_id": "aetherops-demo", "...": "..."},
  "groq": {"configured": false, "status": "not_configured",
           "live_connectivity": "unverified", "model": "openai/gpt-oss-120b"} }
```
`live_connectivity` is always `unverified` from /health (no inference
call is made); run `python -m scripts.test_groq` to verify live.

## Incidents

### GET /api/incidents?search=&status=&severity=&service=&limit=50&offset=0
200 → paginated `Incident[]`, newest first (`started_at` desc).
limit 1–100, offset ≥ 0 (else 422).

### POST /api/incidents  → 201
Request (extra fields rejected with 422 — incl. `confirmed_root_cause`,
`root_cause_status`, `incident_id`, `status`):
```json
{ "title": "Authorization timeouts", "service": "payment-api",
  "signal": "AUTH_TIMEOUT", "severity": "SEV-2",
  "started_at": "2026-12-16T09:00:00Z",
  "observed_log": "WARN ...", "observed_metrics": {"db_pool_utilization_pct": 97} }
```
Response: created incident with server-generated `incident_id`,
`status: "open"`, `root_cause_status: "unverified"`.

### GET /api/incidents/{id}
200 → incident + `decisions[]` + `outcomes[]`. 404 if unknown.

### PATCH /api/incidents/{id}
Only `title, service, signal, severity, started_at, observed_log,
observed_metrics` may be patched; root-cause fields → 422. 404 unknown.

### GET /api/incidents/{id}/impact
Deterministic candidates: same service AND same signal AND
`started_at ≤ reported_at ≤ started_at + IMPACT_WINDOW_MINUTES`
(default 60, inclusive). Response:
```json
{ "incident_id": "LIVE-001", "matching_window_minutes": 60,
  "candidate_ticket_count": 3, "candidate_account_count": 3,
  "candidate_tickets": [ ... ], "candidate_accounts": [ ... ],
  "matching_criteria": { "service": "...", "signal": "...", "time_window": "..." },
  "disclaimer": "Candidate customer impact based on correlated support tickets. Causation and total affected population are not confirmed." }
```

### GET /api/incidents/{id}/decisions | /outcomes
200 → stored records only (possibly empty). 404 for unknown incident.

## Accounts & tickets (read-only)
- `GET /api/accounts?segment=&region=&search=&limit=&offset=` → paginated
- `GET /api/accounts/{account_id}` → account + `tickets[]`; 404 unknown
- `GET /api/tickets?account_id=&incident_id=&service=&signal=&status=&limit=&offset=`
- `GET /api/tickets/{ticket_id}`; 404 unknown

## GET /api/dashboard/summary
```json
{ "total_incidents": 20, "open_incidents": 4, "closed_incidents": 16,
  "incidents_by_severity": {"SEV-2": 19, "SEV-3": 1},
  "merchant_accounts": 12, "support_tickets": 52, "verified_outcomes": 16 }
```
All values computed live from the database.

## Notes
- No DELETE endpoints (405). No Groq/Hindsight calls in any Phase 2
  endpoint. Evaluation answers are never exposed by any endpoint.
- Frontend mirror types: `frontend/src/types/api.ts`.
