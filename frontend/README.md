# AetherOps Frontend

React + TypeScript + Vite + Tailwind CSS (Phase 1 placeholder: verifies
the build and displays the backend `/health` status — no dashboard yet).

```powershell
npm install
npm run dev     # http://localhost:5173
npm run build   # type-check + production build
```

Set `VITE_API_BASE_URL` (e.g. `frontend/.env.local`) if the backend is
not at `http://localhost:8000`. Never put API keys in the frontend.
Full setup: `../docs/phase1-setup.md`.
