# AetherOps — Hindsight Integration (Phase 3)

Official SDK: `hindsight-client 1.3.2` (installed; signatures verified
via `inspect.signature` at audit):
`Hindsight(base_url, api_key=None, timeout=300.0)`,
`retain(bank_id, content, context, document_id, metadata: dict[str,str], retain_async=False)`,
`recall(bank_id, query, max_tokens=4096, …) → .results[].text/.type/.chunk_id`,
`get_version()`. Adapter: `backend/app/services/hindsight_service.py`
(lazy client, bounded timeout from `HINDSIGHT_TIMEOUT_SECONDS`).

## Modes

- `MEMORY_MODE=disabled` (**default**): `DisabledMemoryService` —
  retain stores nothing, recall returns empty `disabled`; app,
  baseline analysis and outcome persistence all work; nothing is
  ever marked retained.
- `MEMORY_MODE=hindsight`: `HindsightMemoryService`. Unreachable →
  health reports `unreachable`; memory-assisted analysis returns
  HTTP 409; outcome retention records `failed` (SQLite outcome kept).

## Banks (separate by purpose, via `HINDSIGHT_BANK_ID` / `--bank-id`)

| Purpose | Suggested bank |
|---|---|
| Smoke tests | `aetherops-smoke-test` |
| Automated integration | `aetherops-test` |
| Development | `aetherops-dev` |
| Final demo | `aetherops-demo` (default in `.env.example`) |

## OSS deployment (official Docker example — NOT auto-installed)

Docker is present and disk checked (~302 GB free, no images pulled)
but image installation awaits explicit team approval. When approved:

```powershell
$env:HINDSIGHT_API_LLM_API_KEY = $env:GROQ_API_KEY   # set GROQ_API_KEY first (in .env)
docker run -d --name aetherops-hindsight `
  -p 127.0.0.1:8888:8888 -p 127.0.0.1:9999:9999 `
  -e HINDSIGHT_API_LLM_PROVIDER=groq `
  -e HINDSIGHT_API_LLM_API_KEY `
  -e HINDSIGHT_API_LLM_MODEL=openai/gpt-oss-20b `
  -v aetherops-hindsight-data:/home/hindsight/.pg0 `
  ghcr.io/vectorize-io/hindsight:latest
docker logs aetherops-hindsight
```

Bind to localhost only (127.0.0.1) — never expose unauthenticated.

## Historical ingestion

`python -m scripts.seed_memory [--bank-id …] [--verify]` retains the
16 eligible experiences (closed + human_verified + verified outcome +
human_approved decision) with stable `document_id`
(`INC-001-O-001`), metadata, and `retention_key` (`INC-001:O-001`)
tracked in `memory_retentions`. **Dedupe limits:** `retained` rows are
skipped and document IDs are stable, but the provider gives no
exactly-once guarantee for ambiguous failures (timeout after server
accept) — failed rows are retried deliberately (`failed` → retry
endpoint/script), never in an automatic loop. `--verify` separately
recalls to prove discoverability; `retained` means ingestion was
acknowledged, verify proves recall.

## Verification status: PENDING (honest)

- Disabled mode: ✅ tested (app works, nothing fabricated/marked).
- Enabled-but-unreachable: ✅ tested (honest 409/failed, no fake success).
- Live retain → recall → restart → recall: ⏳ pending OSS service +
  team approval to pull the image. Steps are scripted
  (`scripts/test_hindsight.py retain|recall`, `seed_memory --verify`)
  and the live pytest is opt-in (`RUN_LIVE_HINDSIGHT=1`).
