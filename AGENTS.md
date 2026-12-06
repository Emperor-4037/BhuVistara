# BhuVistara prototype: agent commands

## Setup

```powershell
cd D:\Capstone\Project
python -m pip install -r requirements.txt
python -m pip install -r requirements-lulc.txt      # optional: satellite extraction
cd frontend
npm ci
npx playwright install chromium                     # e2e only
```

## Seed and run the backend

```powershell
python -m pipelines.seed
python -m uvicorn api.app.main:app --host 127.0.0.1 --port 8000
```

Embedded Qdrant locks `data/qdrant`. Stop uvicorn before reindexing. `QDRANT_URL=http://localhost:6333` uses a Qdrant server instead.

## Run the frontend

```powershell
cd frontend
npm run build
$env:API_BASE='http://127.0.0.1:8000'; npm run start -- -H 127.0.0.1 -p 3000
```

The browser calls only `/api/v1` on the same origin. A catch-all route handler (`app/api/v1/[...path]/route.ts`) forwards to `API_BASE` at runtime, so the same build works in Docker. Other commands: `npm run dev`, `npm run lint`, `npm run typecheck`.

## Tests

```powershell
python -m pytest -q                                 # backend, contract harness, projections, LULC
cd frontend
npm run lint
npm run e2e                                         # Playwright chromium; starts uvicorn and next start
```

`npm run e2e` expects a current `npm run build`. It reuses servers already on ports 8000 and 3000 if they are running. Screenshots are written to `frontend/e2e/screenshots/`.

Lighthouse accessibility (uses the Playwright chromium binary):

```powershell
npx --yes lighthouse@13.6.0 http://127.0.0.1:3000/map --chrome-path="<path from: node -e \"console.log(require('@playwright/test').chromium.executablePath())\">" --chrome-flags="--headless=new --no-sandbox --disable-gpu" --only-categories=accessibility --output=json --output-path=lighthouse/map.json
```

Evaluation (real cross-encoder and NLI models; several minutes):

```powershell
python eval/run_eval.py                             # RETRIEVAL_MODE defaults to hybrid
$env:RETRIEVAL_MODE='dense'; python eval/run_eval.py
```

## Optional satellite extraction

```powershell
python -m pipelines.c1_lulc.zonal_real
python -m pipelines.c1_lulc.agreement_sample_real   # per district, persisted under data/processed/lulc/agreement_parts/
python -m pipelines.c4_geo.agreement
```

Planetary Computer access is required. Outputs: `data/processed/lulc/` and `data/processed/c4/lulc_agreement.json`.

## Contract mock and Docker

```powershell
make mock                                           # or scripts\mock.ps1; references api_contract.yaml
docker compose config
docker compose build api                            # needs Docker Desktop running
docker compose up qdrant
```

Compose services: `db` (PostGIS, unused by this file-backed prototype), `qdrant`, `seed`, `api`, `frontend` (`API_BASE=http://api:8000`). Docker has not been run in this environment; see `docs/integration_checklist.md`.

## Windows import ordering

Do not reorder imports casually. `torch` must precede `qdrant_client` in `api/app/services/rag/service.py`; eager pandas/pyarrow imports in FastAPI import chains previously caused native crashes on this machine.

## Commits

Do not add `Generated with [Devin]` lines or `Co-Authored-By: Devin ...` trailers to commit messages. Commits carry only the human author's identity.
