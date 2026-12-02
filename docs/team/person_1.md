# Person 1

## 1. Name and role
**Ria**: Full-stack engineer, covering the Node.js backend, the Next.js frontend and integration. **Integration lead and end-to-end QA lead.**

## 2. What they are responsible for
- Owns `api_contract.yaml`: versioning, review of changes, and Prism mocks for everyone.
- Owns the **Node.js backend** (`backend/`, Express, plain JavaScript):
  - every public route that is not AI, i.e. E1–E7 and E11–E18;
  - the reverse proxy to the Python AI service for `/search/*` and `/projections/*`, including SSE;
  - response validation against the contract, the shared envelope, CORS and logging.
- Owns the **Next.js app shell** and the Overview, Repository, Research Assistant, Dashboard and Map pages. Gowthami builds the Projection page inside this shell (M20).
- Owns `docker-compose.yml`, `.env.example`, the single run command, the Playwright smoke test, the integration checklist and the final demo build.
- MUST items owned: M16, M17, M18. COULD: K4.

## 3. What they will work on

| # | Task | Description | Inputs | Outputs |
|---|---|---|---|---|
| 1 | Repo + contract bootstrap | Create the repo layout from `docs/team_overview.md`. Commit `api_contract.yaml`. Add `make mock` (Prism on :4010). Add branch protection on `main` and `dev`. | `api_contract.yaml`, `docs/system_design.md` | Repo skeleton; running mock server; CONTRIBUTING notes on branches and contract PRs |
| 2 | Compose skeleton | `docker-compose.yml` with `db` (postgis/postgis:16-3.4), `qdrant`, `backend` (node:20), `ai` (python:3.11, built from Vasu's Dockerfile), `frontend`, `seed` (one-shot). Add healthchecks and the `.env.example` (DB URL, `AI_URL`, `LLM_*`, `DATA_RAW_DIR`). | Dockerfiles from Vasu (ai) and Sawan (seed) | `docker compose up --build` starts all containers (empty data is OK at this stage) |
| 3 | Node backend core | Express app with: `envelope()` helper; `express-openapi-validator` loading `api_contract.yaml` with request and response validation; `pg` pool; pino; error mapper (contract `Error` schema); CORS; E1 `/health` (pings db, qdrant, `ai/health`). | Contract; DB URL | `backend/src/app.js`, `envelope.js`, `db.js`, `health.js`; Jest + supertest setup |
| 4 | Proxy to AI service | `http-proxy-middleware` for `/api/v1/search/*` → `ai:8001/search/*` and `/api/v1/projections/*` → `ai:8001/projections/*`, with SSE pass-through (no buffering). Post-check on `/projections/*` JSON: if `guardrail.banner` is empty, return 500 (guardrail backstop). Block `/internal/*` from outside. | `AI_URL`; contract | `backend/src/proxy.js`; Jest tests with a stub AI server, including the banner-less fixture |
| 5 | C1 routes | E2–E6 read `api.v_datasets` / `api.v_documents` (Sawan). E6 streams `storage/documents/{doc_id}.pdf` with `Content-Type: application/pdf`. SHOULD E7: `multer` to `storage/quarantine/`, call E22 `/internal/pii-scan`; on `accepted` move the file and insert a `dataset` row, on `rejected` delete it and return hits. | Sawan's views and storage layout | `backend/src/routes/repository.js` + tests against contract examples |
| 6 | C3 routes | E11, E12 from `api.v_indicators` / `api.v_indicator_values`. E13 returns the `dashboard_panel` row; the response validator ensures each indicator has a definition, unit and as_of. | Srujana's views and `dashboard_panel` table | `backend/src/routes/indicators.js`, `dashboard.js` + tests (including a fixture panel without a definition, which must fail) |
| 7 | C4 routes | E14 from `api.v_geo_boundaries` (assemble a FeatureCollection). E15 from `geo_choropleth_cache` + legend. E16 from `wms_layer`. E17 from `api.v_lulc_zonal`. E18 from `lulc_agreement`. | Alekhya's views and tables | `backend/src/routes/geo.js` + tests |
| 8 | Frontend shell | Next.js app: layout, navigation, React Query client (base URL is the mock or the backend via env), shared components: `<SourceFooter meta>` (as_of + sources + licence), `<GuardrailBanner>`, `<Warnings>`, `<DefinitionTooltip>`, `<PlotlyFigure figure>`. "Research demo, not legal advice" in the footer. | Contract schemas | `frontend/` shell; component library used by Gowthami too |
| 9 | Repository page | Dataset and document tables with filters (component, doc_type, jurisdiction). Detail drawer showing provenance, licence, as_of, quality flags, legal status and the "open PDF at page" link. SHOULD: upload form showing the PII rejection. | E2–E7 | `/repository` page |
| 10 | Research Assistant page | Chat UI calling E8 (SSE if available). Each sentence is rendered with numbered citation chips; a popover shows title, section, page, quote, legal status and "open at page" (E6). Shows an abstention state with closest passages, a "show retrieved passages" toggle (E9) and the warnings list. | E8, E9, E5, E6 | `/assistant` page |
| 11 | Dashboard page | Grid of panels from E13 (`lus_trend`, `ror_map_linkage`, `svamitva_stages`, `field_audit`, plus SHOULD panels). Every panel shows the definition tooltip and the as-of footer. The audit card is styled distinctly. | E11–E13 | `/dashboard` page |
| 12 | Map page | react-leaflet: district boundaries (E14), choropleth with indicator/period picker and legend (E15), Bhuvan WMS layer switcher with attribution and access note (E16). The district drawer has the LULC class bar chart (E17), the "Map quality" card (E18) and related documents (E10). | E14–E18, E10 | `/map` page |
| 13 | Overview ("Final dashboard") page | Recreates the capstone PDF's 4-panel output for a selected focus district: 1 historical analysis (E13 `lus_trend`), 2 future estimates (E20, with banner), 3 interactive map (mini map), 4 relevant reports and policies (E10). | All of the above | `/` page |
| 14 | Integration + QA | Run the integration checklist. Write a Playwright smoke test for the demo path (assistant answer with citation, abstention, dashboard footer, map agreement card, projection banner). Do the switch-over from mocks to the real backend and the seeded-data rehearsal. | Everyone's deliverables | `e2e/smoke.spec.ts`, `docs/integration_checklist.md` signed off |

## 4. Requirements
**Functional**
- The browser only ever calls the Node backend at `/api/v1`. The AI service is never exposed.
- Every Node route returns the envelope `{data, meta, guardrail}` and passes response validation. A validation failure returns 500 and is logged. It is never silently passed through.
- `/projections/*` responses without a banner are blocked by the proxy.
- The UI renders `guardrail.banner` as non-dismissable. It renders `guardrail.warnings` always and the `meta.as_of` + source footer on every data view.
- The UI never shows an answer sentence without at least one citation chip.

**Data**
- No route computes indicators, classes or metrics. Node only reads provider-owned views and tables (`docs/system_design.md` §1.2 rule 2).
- No user identifiers are logged. Upload filenames are hashed in logs.

**Quality bar**
- Jest + supertest cover every Node route with the contract example, plus one negative case each.
- Playwright smoke test passes on a clean `docker compose up --build`.
- Lighthouse accessibility score ≥ 85 on all pages.
- Pages are usable at 375 px width.

## 5. What they provide to others and what they need from others
**Provides**
- `api_contract.yaml` and a Prism mock (to everyone).
- Node routes E1–E7 and E11–E18, and the proxy for E8–E10 and E19–E21 (to the frontend; to Vasu and Gowthami, as their public path).
- Frontend shell components (to Gowthami for M20).
- The compose stack and `.env.example` (to everyone).

**Needs**
- **Sawan:** `api.v_datasets`, `api.v_documents` (E2–E5), the `storage/documents/` layout (E6) and E22 `/internal/pii-scan` (for E7); the seed container.
- **Srujana:** `api.v_indicators`, `api.v_indicator_values`, and `dashboard_panel` rows (E11–E13).
- **Alekhya:** `api.v_geo_boundaries`, `geo_choropleth_cache`, `wms_layer`, `api.v_lulc_zonal`, `lulc_agreement` (E14–E18).
- **Vasu:** the `ai` Dockerfile and `/health`; E8–E10 implemented to contract, including SSE event names.
- **Gowthami:** E19–E21 implemented to contract; the Projection page (M20) merged into the shell.

## 6. Deliverables
**D1. API contract + mocks (M16 part)**
- [ ] `api_contract.yaml` validates (openapi-spec-validator), and every operation has `x-provider`, `x-runs-in` and `x-consumers`.
- [ ] `make mock` serves all examples.
- [ ] Contract-change PR template requires approval from both the provider and a consumer.

**D2. Node.js backend (M16)**
- [ ] All Node routes E1–E7 and E11–E18 implemented and passing response validation on seeded data.
- [ ] Proxy streams E8 SSE without buffering, and blocks banner-less `/projections/*`.
- [ ] `/internal/*` is unreachable via :8000.
- [ ] Jest suite is green.

**D3. Frontend (M17)**
- [ ] Overview, Repository, Research Assistant, Dashboard and Map pages work against the real backend.
- [ ] Footer with as_of + source on every data view; definition tooltips on every indicator.
- [ ] Citation popover opens the PDF at the cited page; the abstention state is shown clearly.
- [ ] WMS layers show attribution and the access note.

**D4. One-command stack + integration (M18)**
- [ ] `docker compose up --build` on a clean machine reaches a working Overview page with seeded data.
- [ ] Playwright smoke test is green.
- [ ] `docs/integration_checklist.md` is complete and every row is ticked by its owner.
- [ ] Demo rehearsed within 10 minutes.
