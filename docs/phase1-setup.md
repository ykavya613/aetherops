# AetherOps — Phase 1 Setup (Windows PowerShell)

Phase 1 = project initialization only: React/TypeScript/Vite/Tailwind
frontend, FastAPI backend with `GET /health`, Groq + Hindsight service
adapters, disabled-memory mode, smoke scripts, offline tests. No
incident dashboard or business logic yet.

> Hindsight Cloud is unavailable for now. Use the official Hindsight
> OSS service (Docker) when ready. Until then keep `MEMORY_MODE=disabled`
> — the app runs, stores/recalls nothing, and never fabricates memories.

## 0. Prerequisites

- Python 3.11+ (developed/verified on 3.12), Node.js LTS (verified on 24),
  Git, Docker Desktop (only when running Hindsight OSS), a Groq API key.

## 1. Configure environment

From the repository root (`aetherops/`):

```powershell
Copy-Item .env.example .env
notepad .env   # set GROQ_API_KEY; keep MEMORY_MODE=disabled until Hindsight runs
```

`.env` is gitignored. Never commit it or paste keys into code/chat.

## 2. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Offline tests (no live APIs needed)
python -m pytest -q

# Groq smoke test (makes one tiny real API call; needs GROQ_API_KEY in ..\.env)
python -m scripts.test_groq

# Run the API
uvicorn app.main:app --reload --port 8000
```

Verify health in another terminal:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

Expected (with defaults): `status: ok`, database `ok`,
memory `mode: disabled`, groq `not_configured` until a key is set.
No secret values are ever returned.

## 3. Frontend

```powershell
# from repository root, in a second terminal
cd frontend
npm install
npm run dev        # http://localhost:5173 - shows live /health status
npm run build      # production build check (tsc + vite build)
```

Optional: set `VITE_API_BASE_URL` (e.g. in `frontend/.env.local`) if the
backend is not at `http://localhost:8000`. No keys belong in the frontend.

## 4. Hindsight OSS (when ready) + smoke test

Start the official OSS service (separate Groq key usage inside Hindsight):

```powershell
$env:HINDSIGHT_API_LLM_API_KEY = $env:GROQ_API_KEY   # set GROQ_API_KEY first
docker run -d --name aetherops-hindsight `
  -p 127.0.0.1:8888:8888 -p 127.0.0.1:9999:9999 `
  -e HINDSIGHT_API_LLM_PROVIDER=groq `
  -e HINDSIGHT_API_LLM_API_KEY `
  -e HINDSIGHT_API_LLM_MODEL=openai/gpt-oss-20b `
  -v aetherops-hindsight-data:/home/hindsight/.pg0 `
  ghcr.io/vectorize-io/hindsight:latest
docker logs aetherops-hindsight
```

Then in `.env` set `MEMORY_MODE=hindsight` (restart the backend), and
run the smoke test against a dedicated smoke bank — retain and recall
are separate commands so persistence can be proven after a restart:

```powershell
cd backend
python -m scripts.test_hindsight retain --bank-id aetherops-smoke-test
python -m scripts.test_hindsight recall --bank-id aetherops-smoke-test
# ... restart backend (and Hindsight container, keeping its volume), then:
python -m scripts.test_hindsight recall --bank-id aetherops-smoke-test
```

If `MEMORY_MODE` is not `hindsight`, the script exits with code 2 and
does nothing (add `--force-hindsight` to override deliberately).

## 5. Data files (preserved, not ingested in Phase 1)

- `data/synthetic_seed.json` — copy of the supplied seed (byte-identical).
- `data/evaluation_cases.json` — evaluation answer key. **Never** ingest
  this into Hindsight, SQLite seed data, or prompts.

Seeding/import and retention of verified historical incidents are Phase 2+.

## Phase 1 acceptance criteria

- [x] Clean `frontend/` + `backend/` structure; datasets/docs preserved.
- [x] `GET /health` works with Hindsight disabled; reports database,
      memory-mode and Groq configuration status truthfully, no secrets.
- [x] Groq service + `scripts/test_groq.py` smoke script.
- [x] Memory interface (`retain`/`recall`); official-SDK Hindsight
      adapter; explicit disabled mode that fabricates nothing.
- [x] `scripts/test_hindsight.py` with separate retain/recall commands.
- [x] Offline pytest suite passes; frontend `npm run build` passes.
- [ ] Live Groq call verified (needs a real `GROQ_API_KEY`).
- [ ] Live Hindsight retain/recall + restart persistence (needs the
      Hindsight OSS service running; blocked until then, by design).
