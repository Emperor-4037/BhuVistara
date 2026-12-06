# Person 1

## 1. Name and role
**Ria**: Full-stack engineer, covering the FastAPI app shell, the Next.js frontend and integration. **Integration lead and end-to-end QA lead.**

## 2. What they are responsible for
- Owns `api_contract.yaml`: versioning, review of changes, and Prism mocks for everyone.
- Owns the **FastAPI application shell** (`api/`): `main.py` that mounts every owner's router, the shared `envelope()` response helper, `/health` (E1), CORS, error mapping, settings, the Dockerfile, and the contract-test harness. Owners write their own routers; Ria does not.
- Owns the **Next.js frontend**: app shell, shared components, and all pages — Overview, Repository, Research Assistant, Dashboard, Map, Projection.
- Owns `docker-compose.yml`, `.env.example`, the single run command, the Playwright smoke test, the integration checklist and the final demo build.
- MUST items owned: M16, M17, M18. COULD: K4.

## 3. What they will work on

| # | Task | Description | Inputs | Outputs |
|---|---|---|---|---|
| 1 | Repo + contract bootstrap | Create the repo layout from `docs/team_overview.md`. Commit `api_contract.yaml`. Add `make mock` (Prism on :4010). Add branch protection on `main` and `dev`. | `api_contract.yaml`, `docs/system_design.md` | Repo skeleton; running mock server; CONTRIBUTING notes on branches and contract PRs |
| 2 | Compose skeleton | `docker-compose.yml` with `db` (postgis/postgis:16-3.4), `qdrant`, `api` (python:3.11 FastAPI), `frontend`, `seed` (one-shot). Healthchecks and `.env.example` (DB URL, `QDRANT_URL`, `LLM_*`, `DATA_RAW_DIR`). | Dockerfiles from Sawan (seed) | `docker compose up --build` starts all containers (empty data is OK at this stage) |
| 3 | FastAPI shell | `api/app/main.py`: creates the app, mounts `routers/repository.py` (Sawan), `routers/search.py` (Vasu), `routers/indicators.py` + `routers/dashboard.py` (Srujana), `routers/geo.py` (Alekhya), `routers/projections.py` (Gowthami), each under `/api/v1`. Writes `envelope.py` (the `{data, meta, guardrail}` helper all routers must use), error handlers producing the contract `Error` schema, CORS, pino-style structured logging, and E1 `/health` (pings db, qdrant, LLM key present). Owners merge routers as separate files — Ria only reviews the mount. | Contract | `api/app/main.py`, `envelope.py`, `health.py`; Dockerfile that pre-downloads the embedding/reranker/NLI models |
| 4 | Contract test harness | pytest + httpx fixtures and a helper `assert_envelope(resp)` / `assert_schema(resp, schema_name)` used by every owner's router tests; runs the contract examples as smoke cases in CI. | `api_contract.yaml` | `api/tests/conftest.py` + CI job |
| 5 | Frontend shell | Next.js app: layout, navigation, React Query client (base URL is the mock or the backend via env), shared components: `<SourceFooter meta>` (as_of + sources + licence), `<GuardrailBanner>`, `<Warnings>`, `<DefinitionTooltip>`, `<PlotlyFigure figure>`. "Research demo, not legal advice" in the footer. | Contract schemas | `frontend/` shell + component library |
| 6 | Repository page | Dataset and document tables with filters (component, doc_type, jurisdiction). Detail drawer showing provenance, licence, as_of, quality flags, legal status and the "open PDF at page" link (E6). SHOULD: upload form showing the PII rejection (E7). | E2–E7 | `/repository` page |
| 7 | Research Assistant page | Chat UI calling E8 (SSE if available). Each sentence rendered with numbered citation chips; a popover shows title, section, page, quote, legal status and "open at page" (E5/E6). Shows the abstention state with closest passages, a "show retrieved passages" toggle (E9) and the warnings list. | E8, E9, E5, E6 | `/assistant` page |
| 8 | Dashboard page | Grid of panels from E13 (`lus_trend`, `ror_map_linkage`, `svamitva_stages`, `field_audit`, plus SHOULD panels). Every panel shows the definition tooltip and the as-of footer. The audit card is styled distinctly. | E11–E13 | `/dashboard` page |
| 9 | Map page | react-leaflet: district boundaries (E14), choropleth with indicator/period picker and legend (E15), Bhuvan WMS layer switcher with attribution and access note (E16). District drawer: LULC class bar chart (E17), "Map quality" card (E18), related documents (E10). | E14–E18, E10 | `/map` page |
| 10 | Projection page | District and target pickers, scenario slider, horizon (≤ 2030), chart from E20 `figure` with 80/95 bands, non-dismissable `<GuardrailBanner>`, assumptions list, and a "How reliable is this?" card from E21 (MAE vs baseline, coverage, QD/AD in plain language). | E19–E21 | `/projection` page |
| 11 | Overview ("Final dashboard") page | Recreates the capstone PDF's 4-panel output for a selected focus district: 1 historical analysis (E13 `lus_trend`), 2 future estimates (E20, with banner), 3 interactive map (mini map), 4 relevant reports and policies (E10). | All of the above | `/` page |
| 12 | Integration + QA | Run the integration checklist. Write a Playwright smoke test for the demo path (assistant answer with citation, abstention, dashboard footer, map agreement card, projection banner). Switch from mocks to the real backend; rehearse the seeded-data demo. | Everyone's deliverables | `e2e/smoke.spec.ts`, `docs/integration_checklist.md` signed off |

## 4. Requirements
**Functional**
- The browser only ever calls the FastAPI backend at `/api/v1`.
- Every router uses `envelope()` and returns `{data, meta, guardrail}`.
- The UI renders `guardrail.banner` as non-dismissable, always renders `guardrail.warnings`, and shows the `meta.as_of` + source footer on every data view.
- The UI never shows an answer sentence without at least one citation chip.

**Data**
- No user identifiers are logged. Upload filenames are hashed in logs.

**Quality bar**
- The contract-test harness runs against every router in CI.
- Playwright smoke test passes on a clean `docker compose up --build`.
- Lighthouse accessibility score ≥ 85 on all pages.
- Pages are usable at 375 px width.

## 5. What they provide to others and what they need from others
**Provides**
- `api_contract.yaml` and a Prism mock (to everyone).
- The FastAPI shell: `main.py`, `envelope.py`, `/health`, Dockerfile, contract-test fixtures (to all router authors).
- Frontend shell components and pages (the consumer of all endpoints).
- The compose stack and `.env.example` (to everyone).

**Needs**
- **Sawan:** `routers/repository.py` E2–E7, the `storage/documents/` layout, the seed container.
- **Srujana:** `routers/indicators.py` + `routers/dashboard.py` E11–E13.
- **Alekhya:** `routers/geo.py` E14–E18.
- **Vasu:** `routers/search.py` E8–E10, including SSE event names if S5.
- **Gowthami:** `routers/projections.py` E19–E21.

## 6. Deliverables
**D1. API contract + mocks (M16 part)**
- [ ] `api_contract.yaml` validates (openapi-spec-validator), and every operation has `x-provider` and `x-consumers`.
- [ ] `make mock` serves all examples.
- [ ] Contract-change PR template requires approval from both the provider and a consumer.

**D2. FastAPI shell + contract tests (M16)**
- [ ] `main.py` mounts all five owners' routers; `/health` green on seeded data.
- [ ] The contract-test harness runs in CI and fails on a fixture response missing a definition or banner.
- [ ] The API Dockerfile pre-downloads the ML models (offline-capable rebuild).

**D3. Frontend (M17)**
- [ ] Overview, Repository, Research Assistant, Dashboard, Map and Projection pages work against the real backend.
- [ ] Footer with as_of + source on every data view; definition tooltips on every indicator; non-dismissable projection banner.
- [ ] Citation popover opens the PDF at the cited page; the abstention state is shown clearly.
- [ ] WMS layers show attribution and the access note.

**D4. One-command stack + integration (M18)**
- [ ] `docker compose up --build` on a clean machine reaches a working Overview page with seeded data.
- [ ] Playwright smoke test is green.
- [ ] `docs/integration_checklist.md` is complete and every row is ticked by its owner.
- [ ] Demo rehearsed within 10 minutes.
