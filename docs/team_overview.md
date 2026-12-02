# Team Overview: BhuVistara Prototype (AP)

Integration lead: **Ria**. Endpoint numbers (E1–E22) and MUST/SHOULD/COULD IDs refer to `docs/system_design.md` §5 and §7.

## 1. People, roles, components

| # | Person | Role | Components owned | MUST items | Main deliverables |
|---|---|---|---|---|---|
| 1 | **Ria** | Full-stack: Node.js backend + Next.js frontend; **integration and QA lead** | Node backend (all public routes, proxy); frontend shell + 5 pages; compose | M16, M17, M18 | API contract + mocks; Node backend; frontend; one-command stack; Playwright smoke test; integration checklist |
| 2 | **Srujana** | Data scientist; tabular data lead | **C3** governance dashboard | M9, M10, M11 | Cleaned tabular data + indicator registry; 4 MUST dashboard panels; data dictionary |
| 3 | **Alekhya** | Data scientist; analytics + GIS | **C4** GIS map | M12, M13 | Geo backbone + choropleth cache; Bhuvan WMS registry; LU/LC crosswalk; agreement metrics (OA, QD, AD) |
| 4 | **Gowthami** | ML engineer (Android/React) | **C5** projection + Projection page | M14, M15, M20 | Backtested projection service with banner; model card; Projection page; PWA (COULD) |
| 5 | **Vasu** | AI/ML lead (agentic/GenAI) | **C2** RAG search + Python AI service shell | M6, M7, M8, M19 | AI service; RAG with citation check and abstention; 40-question test set + evaluation report |
| 6 | **Sawan** | AI/ML engineer; documents and geospatial data lead | **C1** repository + data processing | M1, M2, M3, M4, M5 | Catalogue + provenance; 18-document chunked corpus; LULC zonal stats + agreement sample; PII gate; seed; data quality report |

Every component has exactly one owner: C1 Sawan, C2 Vasu, C3 Srujana, C4 Alekhya, C5 Gowthami, and Node backend + frontend + integration Ria.

Runtime split: the public backend is **Node.js (Express, JavaScript)**, written by Ria, serving C1/C3/C4 from owner-maintained SQL views. The **AI parts are Python**: C2 RAG and C5 ML run in the `ai/` FastAPI service, which sits behind the Node proxy. Data pipelines are also Python.

## 2. Who depends on whom

```mermaid
flowchart LR
  Sawan["Sawan (C1)"]
  Srujana["Srujana (C3)"]
  Alekhya["Alekhya (C4)"]
  Vasu["Vasu (C2 + ai shell)"]
  Gowthami["Gowthami (C5)"]
  Ria["Ria (Node BE + FE + integration)"]

  Srujana -- "sources.yaml" --> Sawan
  Alekhya -- "geo_unit, crosswalk" --> Sawan
  Alekhya -- "geo_unit / geo_alias" --> Srujana
  Sawan -- "chunks.jsonl, documents_manifest" --> Vasu
  Sawan -- "lulc_zonal, agreement_samples" --> Alekhya
  Sawan -- "dataset_ids" --> Srujana
  Srujana -- "indicator_value" --> Alekhya
  Srujana -- "indicator_value (LUS shares)" --> Gowthami
  Vasu -- "ai service shell (M19)" --> Gowthami
  Vasu -- "ai service shell (M19)" --> Sawan
  Sawan -- "api.v_datasets/v_documents, storage, E22, seed" --> Ria
  Srujana -- "api.v_indicators/values, dashboard_panel" --> Ria
  Alekhya -- "api.v_geo_*, choropleth cache, wms_layer, lulc_agreement" --> Ria
  Vasu -- "E8-E10 (proxied)" --> Ria
  Gowthami -- "E19-E21 (proxied), Projection page" --> Ria
  Ria -- "contract + Prism mocks, proxy, FE shell, compose" --> Sawan & Srujana & Alekhya & Vasu & Gowthami
```

**Critical path:** contract + mocks (Ria) → `geo_unit` (Alekhya) and the catalogue (Sawan) → `indicator_value` (Srujana) and `chunks.jsonl` (Sawan) → C2 index (Vasu), C5 backtest (Gowthami), choropleth cache (Alekhya) → Node routes on real data (Ria) → demo.

**Unblocking rule:**
- Until a real artefact lands, each consumer works against the Prism mock (HTTP) or a 2–3 row fixture file committed by the provider (tables/files) in `fixtures/<artefact>`.
- Providers commit their fixture on day one of their task, with real column names.

## 3. Repository structure

```text
bhuvistara/
├── api_contract.yaml              # OpenAPI 3.0 - source of truth (Ria)
├── docker-compose.yml             # db, qdrant, ai, backend, frontend, seed (Ria)
├── .env.example                   # DB_URL, AI_URL, LLM_PROVIDER, LLM_MODEL, LLM_API_KEY, DATA_RAW_DIR
├── Makefile                       # mock, test, pipelines, demo
├── backend/                       # Node.js 20 + Express, plain JS (Ria)
│   ├── src/{app,envelope,db,proxy,health}.js
│   ├── src/routes/{repository,indicators,dashboard,geo}.js
│   └── test/                      # Jest + supertest
├── ai/                            # Python 3.11 FastAPI, internal :8001 (shell: Vasu)
│   ├── app/main.py, app/envelope.py
│   ├── app/search/                # C2 (Vasu): retrieve, generate, verify, related
│   ├── app/projections/           # C5 (Gowthami): models, backtest, routers
│   ├── app/internal/              # PII scan E22 (Sawan)
│   └── tests/
├── frontend/                      # Next.js + Tailwind + React Query (Ria)
│   └── app/{page.tsx, repository/, assistant/, dashboard/, map/}
│       └── projection/            # Gowthami (M20)
├── pipelines/                     # Python batch jobs
│   ├── common/pii.py              # Sawan
│   ├── c1_ingest/ c1_docs/ c1_lulc/ seed.py   # Sawan
│   ├── c2_index/                  # Vasu
│   ├── c3_etl/ c3_panels/         # Srujana
│   ├── c4_geo/                    # Alekhya
│   └── c5_train/                  # Gowthami
├── db/
│   ├── migrations/001_catalogue.sql (Sawan) 002_geo.sql (Alekhya) 003_indicators.sql (Srujana) 004_lulc.sql (Sawan/Alekhya) 005_projection.sql (Gowthami)
│   └── views/{repository,indicators,geo}.sql   # owned by content providers
├── data/
│   ├── raw/                       # gitignored; copied from D:\Capstone\PROJECT\Datasets by c1_ingest
│   └── processed/                 # committed small artefacts (parquet/csv/jsonl) so the demo runs offline
├── storage/documents/  storage/quarantine/      # gitignored except .keep
├── fixtures/                      # tiny provider fixtures for parallel work
├── eval/rag_testset.jsonl  eval/reports/
├── notebooks/
├── e2e/smoke.spec.ts              # Playwright (Ria)
└── docs/
    ├── system_design.md
    ├── team_overview.md
    ├── team/                      # person_1.md .. person_6.md
    └── ...                        # data_dictionary.md, data_quality_report.md, model_card_c5.md,
                                   # c2_prompts_and_guardrails.md, integration_checklist.md
```

### Branch naming and flow
- `main` holds demo-ready code and is protected; only Ria merges into it, from `dev`, at integration checkpoints.
- `dev` is the integration branch. Every PR needs 1 review and green CI (Jest, pytest, contract validation, PII scan over `data/processed`).
- Feature branches are named `<area>/<short-desc>`, where area ∈ `c1 c2 c3 c4 c5 be fe ai infra docs`. Examples: `c2/citation-verifier`, `c4/agreement-metrics`, `be/geo-routes`, `fe/map-page`.
- Contract changes go on `contract/<desc>` and must be approved by the endpoint's provider **and** a consumer (usually Ria).

### Single command to run the whole project
```bash
cp .env.example .env    # add LLM_API_KEY once
docker compose up --build
```
- The `seed` service applies the migrations and views, loads `data/processed/`, and builds the Qdrant index if it is empty. Then `backend` (:8000), `ai` (internal :8001) and `frontend` (:3000) start.
- Open http://localhost:3000.
- Optional, to regenerate the artefacts: `make pipelines`. This needs internet access for the STAC fetch; the demo does not.

## 4. Integration checklist (final demo)

| # | Must work together | Check | Owners |
|---|---|---|---|
| 1 | Clean `docker compose up --build` → all healthchecks green | `/api/v1/health` shows db, qdrant, ai and llm as ok | Ria, Vasu, Sawan |
| 2 | Catalogue → Repository page | 18 documents and all allow-listed datasets are listed, each with licence, as_of and sha256; excluded files are absent | Sawan, Ria |
| 3 | Chunks → Qdrant → E8 → citation popover → E6 PDF at page | 3 rehearsed questions answer with valid citations, and the PDF opens at the cited page | Sawan, Vasu, Ria |
| 4 | Abstention path | 2 rehearsed unanswerable questions abstain and show the closest passages | Vasu, Ria |
| 5 | Validity warning | A question citing an amended Act shows the warning | Sawan (manifest), Vasu |
| 6 | Indicators → panels → Dashboard | 4 MUST panels render with a definition tooltip and an as-of footer; the audit card is separate | Srujana, Ria |
| 7 | Node response validation | A deliberately broken fixture panel or banner-less projection returns 500 in CI | Ria |
| 8 | geo_unit + indicator_value → choropleth → Map | Choropleth for `lus_non_agri_share` 2021 with legend; 13/13 districts coloured | Alekhya, Srujana, Ria |
| 9 | Bhuvan WMS | 3 AP LULC epochs toggle, with attribution and access note (needs internet; a fallback screenshot is ready) | Alekhya, Ria |
| 10 | LULC zonal + agreement → district drawer | Krishna drawer shows 2017–2023 class areas and an OA/QD/AD card labelled "inter-product agreement" | Sawan, Alekhya, Ria |
| 11 | indicator_value → C5 → proxy → Projection page | Krishna `non_agricultural_uses` to 2028 with bands; banner visible; reliability card shows MAE vs baseline and QD/AD | Srujana, Gowthami, Ria |
| 12 | Overview page | All 4 panels (history, estimates + banner, map, related docs) for one focus district | Ria (+ all) |
| 13 | Privacy | PII scan over `data/` and `storage/` is clean; SHOULD: an upload with a fake Aadhaar is rejected | Sawan, Ria |
| 14 | Docs | data dictionary, data quality report, model card, RAG evaluation report and prompts/guardrails doc are all present | Srujana, Sawan, Gowthami, Vasu |

## 5. Demo script (about 9 minutes), mapped to the derived rubric (`docs/system_design.md` §8)

| Time | Presenter | What is shown | Rubric lines |
|---|---|---|---|
| 0:00–0:45 | Ria | Problem statement and architecture: Node backend, Python AI service, PostGIS, Qdrant. Scope: AP, 13 districts, 4 focus districts, 18 documents. "Research demo, not legal advice." | E-12, E-13 |
| 0:45–1:45 | Sawan | Repository: filter documents by AP Acts; open one to show legal status, `status_checked_on` and OCR pages. Open a dataset to show provenance, licence, as_of, quality flags and the cleaning log. State the allow-list and PII gate in one sentence (SHOULD: live rejected upload). | E-1, E-11 |
| 1:45–3:45 | Vasu | Assistant: (1) an AP land-law question gets an answer with citation chips; open the popover to see section, page and quote, then click to the PDF page. (2) A question citing an amended Act shows the validity warning. (3) An unanswerable question (e.g. "Telugu circular on …" or a specific survey number) abstains and shows the closest passages. Show the evaluation table: Recall@5, citation precision, abstention. | E-4, E-5 |
| 3:45–5:15 | Srujana | Dashboard: LUS trend 2014–2021 for Krishna, with the definition tooltip and as-of. RoR computerised vs map-linked (AP 92.4% vs 61.43%) with a note on why these differ (G1, G4). SVAMITVA stage funnel, AP vs India. Field audit card kept separate from official counts. | E-2, E-3, E-10 |
| 5:15–6:45 | Alekhya | Map: choropleth of non-agricultural share 2021; toggle the Bhuvan LULC epochs; open the Krishna drawer to see Esri-IO class areas 2017–2023 and the agreement card (OA, QD, AD), explaining "two products, not field truth". Mention the LU vs LC crosswalk. | E-6, E-7 |
| 6:45–8:15 | Gowthami | Projection: Krishna non-agricultural share to 2028 with 80/95% bands and the banner. Move the scenario slider (+0.1 pp/yr). Reliability card: MAE vs persistence, coverage, QD/AD. One line from the model card on limitations. | E-8, E-9, E-10 |
| 8:15–9:00 | Ria | Overview page: the 4-panel "Final dashboard" for Krishna (history, estimates, map, related documents). Close with what is not claimed (no causal impact, no individual records, English only) and next steps. | E-12, E-14 |

The buffer to 10:00 is for questions. Rehearse with the Playwright demo path. Keep screenshots ready in case Bhuvan WMS or the LLM API is unreachable.
