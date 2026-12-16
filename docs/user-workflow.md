# AetherOps — User Workflow (Phase 4)

The complete incident-to-learning loop in the browser (no Swagger/terminal
needed during normal operation; terminal only to start services once):

1. **Open AetherOps** (`http://127.0.0.1:5173`) → Overview shows live
   counts (20 incidents, 4 open, 16 verified outcomes…), severity/open-closed
   bars, active incidents, and Groq/Memory/DB readiness badges.
2. **Pick or create an incident** — Incidents page (search/filter/paginate)
   or *Create incident* (title, service, signal, severity, start time,
   logs, JSON metrics; root cause cannot be set — it starts open/unverified).
3. **Inspect the workspace** — header shows severity/status/verification,
   observed log & metrics, recorded checks/attempts, past decisions/outcomes.
4. **Customer Impact tab** — candidate tickets/accounts by the deterministic
   rule (same service+signal, ≤60-min inclusive window) with the
   "causation not confirmed" disclaimer; accounts link to account detail.
5. **AI Analysis tab** — *Run baseline* (works with Groq key alone) and/or
   *Run memory-assisted* (needs Hindsight enabled; when disabled the UI
   explains and the backend returns 409 — never a silent downgrade).
   Reports distinguish facts/hypotheses/contradictions, list evidence,
   uncertainty, model, memory status and duration; actions are labelled
   "human approval required".
6. **Compare** — baseline and memory reports sit side-by-side (same incident,
   model and inputs); run the missing one from its empty panel.
7. **Memory Evidence tab** — validated historical references (clickable to
   source incidents), retention records, and *Retry retention* when failed.
8. **Respond outside the app**, then **Record Outcome tab**: action taken,
   effectiveness, confirmed root cause, verification evidence, approved
   decision, resolution time, lesson + explicit approval checkbox
   (never preselected). Backend commits to SQLite first; the UI then
   states exactly where it is stored (SQLite only / +Hindsight / retryable).
9. **Learning History** lists verified outcomes across closed incidents
   with causes, lessons and retention status. **System Status** explains
   any unavailable dependency and the exact fix (e.g. set keys in `.env`).

Screenshots (real running app, Chrome headless):
`docs/screenshots/overview-desktop.png`, `incident-impact-desktop.png`,
`overview-mobile.png` (390px device emulation via CDP).
