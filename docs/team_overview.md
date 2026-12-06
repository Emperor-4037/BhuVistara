# Team Overview: BhuVistara Prototype (AP)

Integration lead: **Ria**. Endpoint numbers (E1–E21) and MUST/SHOULD/COULD IDs refer to `docs/system_design.md` §5 and §7.

## 1. People, roles, components

| # | Person | Role | Components owned | MUST items | Main deliverables |
|---|---|---|---|---|---|
| 1 | **Ria** | Full-stack: FastAPI app shell + Next.js frontend; **integration and QA lead** | API shell (`main.py`, envelope, `/health`); all frontend pages; compose | M16, M17, M18 | API contract + mocks; FastAPI shell + contract-test harness; frontend; one-command stack; Playwright smoke test; integration checklist |
| 2 | **Srujana** | Data scientist; tabular data lead | **C3** governance dashboard | M9, M10, M11 | Cleaned tabular data + indicator registry; `routers/indicators.py` + `routers/dashboard.py` with 4 MUST panels; data dictionary |
| 3 | **Alekhya** | Data scientist; analytics + GIS | **C4** GIS map | M12, M13 | Geo backbone; `routers/geo.py` (boundaries, choropleth, WMS registry, zonal, agreement); LU/LC crosswalk; agreement metrics (OA, QD, AD) |
| 4 | **Gowthami** | ML engineer (Android/React) | **C5** projection | M14, M15 | Backtested projection service with banner (`routers/projections.py`); model card; projection page brief; PWA (COULD) |
| 5 | **Vasu** | AI/ML lead (agentic/GenAI) | **C2** RAG search | M6, M7, M8 | `routers/search.py` with citation check and abstention; Qdrant index; 40-question test set + evaluation report |
| 6 | **Sawan** | AI/ML engineer; documents and geospatial data lead | **C1** repository + data processing | M1, M2, M3, M4, M5 | Catalogue + provenance; 18-document chunked corpus; LULC zonal stats + agreement sample; PII gate; `routers/repository.py`; seed; data quality report |

Every component has exactly one owner: C1 Sawan, C2 Vasu, C3 Srujana, C4 Alekhya, C5 Gowthami; API shell, frontend and integration Ria.

Runtime: a single **Python FastAPI backend** (`api/`) serves all endpoints at `/api/v1`. Each provider writes their own router and service modules in Python; Ria owns only the app shell (`main.py`, envelope, health, Dockerfile) and the frontend. Data pipelines are Python batch jobs. The browser UI is Next.js/React.

## 2. Who depends on whom

```mermaid
flowchart LR
  Sawan["Sawan (C1)"]
  Srujana["Srujana (C3)"]
  Alekhya["Alekhya (C4)"]
  Vasu["Vasu (C2)"]
  Gowthami["Gowthami (C5)"]
  Ria["Ria (API shell + FE + integration)"]

  Srujana -- "sources.yaml" --> Sawan
  Alekhya -- "geo_unit, crosswalk" --> Sawan
  Alekhya -- "geo_unit / geo_alias" --> Srujana
  Sawan -- "chunks.jsonl, documents_manifest" --> Vasu
  Sawan -- "lulc_zonal, agreement_samples" --> Alekhya
  Sawan -- "dataset_ids" --> Srujana
  Srujana -- "services/indicators.get_values() + indicator_value" --> Alekhya
  Srujana -- "indicator_value (LUS shares)" --> Gowthami
  Ria -- "app shell, envelope(), contract-test harness" --> Sawan & Srujana & Alekhya & Vasu & Gowthami
  Sawan -- "routers/repository.py, seed, storage" --> Ria
  Srujana -- "routers/indicators+dashboard.py" --> Ria
  Alekhya -- "routers/geo.py" --> Ria
  Vasu -- "routers/search.py" --> Ria
  Gowthami -- "routers/projections.py" --> Ria
  Ria -- "contract + Prism mocks, FE shell, compose" --> Sawan & Srujana & Alekhya & Vasu & Gowthami
```

**Critical path:** contract + mocks (Ria) → `geo_unit` (Alekhya) and the catalogue (Sawan) → `indicator_value` (Srujana) and `chunks.jsonl` (Sawan) → C2 index (Vasu), C5 backtest (Gowthami), choropleth service (Alekhya) → routers mounted in the shell → seeded integration → demo.

**Unblocking rule:**
- Until a real artefact lands, each consumer works against the Prism mock (HTTP) or a 2–3 row fixture file committed by the provider (tables/files) in `fixtures/<artefact>`.
- Providers commit their fixture on day one of their task, with real column names.
- Router authors can develop end-to-end against the shell immediately: `main.py` mounts routers lazily, so a missing router never blocks the others.

## 3. Repository structure

```text
bhuvistara/
├── api_contract.yaml              # OpenAPI 3.0 - source of truth (Ria)
├── docker-compose.yml             # db, qdrant, api, frontend, seed (Ria)
├── .env.example                   # DB_URL, QDRANT_URL, LLM_PROVIDER, LLM_MODEL, LLM_API_KEY, DATA_RAW_DIR
├── Makefile                       # mock, test, pipelines, demo
├── api/                           # Python 3.11 FastAPI - THE backend (shell: Ria)
│   ├── app/main.py                # mounts all routers under /api/v1 (Ria)
│   ├── app/envelope.py            # {data, meta, guardrail} helper (Ria)
│   ├── app/routers/
│   │   ├── repository.py          # C1 E2-E7   (Sawan)
│   │   ├── search.py              # C2 E8-E10  (Vasu)
│   │   ├── indicators.py          # C3 E11-E12 (Srujana)
│   │   ├── dashboard.py           # C3 E13     (Srujana)
│   │   ├── geo.py                 # C4 E14-E18 (Alekhya)
│   │   └── projections.py         # C5 E19-E21 (Gowthami)
│   ├── app/services/
│   │   ├── ingest/  repository/   # Sawan (incl. pii.py)
│   │   ├── rag/                   # Vasu (retrieve, generate, verify)
│   │   ├── indicators.py dashboard.py   # Srujana
│   │   ├── geo/                   # Alekhya (choropleth, lulc, agreement)
│   │   └── projections/           # Gowthami (models, backtest)
│   ├── tests/                     # pytest + httpx; Ria's contract-test fixtures
│   └── Dockerfile                 # pre-downloads embedding/reranker/NLI models
├── frontend/                      # Next.js + Tailwind + React Query (Ria)
│   └── app/{page.tsx, repository/, assistant/, dashboard/, map/, projection/}
├── pipelines/                     # Python batch jobs
│   ├── c1_ingest/ c1_docs/ c1_lulc/ seed.py   # Sawan
│   ├── c2_index/                  # Vasu
│   ├── c3_etl/                    # Srujana
│   ├── c4_geo/                    # Alekhya (load_geo, agreement)
│   └── c5_train/                  # Gowthami
├── db/migrations/                 # 001_catalogue (Sawan) 002_geo (Alekhya) 003_indicators (Srujana) 004_lulc (Sawan/Alekhya) 005_projection (Gowthami)
├── data/
│   ├── raw/                       # gitignored; copied from D:\Capstone\PROJECT\Datasets by c1_ingest
│   └── processed/                 # committed small artefacts so the demo runs offline
├── storage/documents/  storage/quarantine/      # gitignored except .keep
├── fixtures/                      # tiny provider fixtures for parallel work
├── eval/rag_testset.jsonl  eval/reports/
├── notebooks/
├── e2e/smoke.spec.ts              # Playwright (Ria)
└── docs/ system_design.md data_dictionary.md data_quality_report.md model_card_c5.md
         c2_prompts_and_guardrails.md c5_projection_page_brief.md integration_checklist.md
```

### Branch naming and flow
- `main` holds demo-ready code and is protected; only Ria merges into it, from `dev`, at integration checkpoints.
- `dev` is the integration branch. Every PR needs 1 review and green CI (pytest + contract tests, PII scan over `data/processed`).
- Feature branches are named `<area>/<short-desc>`, where area ∈ `c1 c2 c3 c4 c5 be fe api infra docs`. Examples: `c2/citation-verifier`, `c4/agreement-metrics`, `api/shell`, `fe/map-page`.
- Contract changes go on `contract/<desc>` and must be approved by the endpoint's provider **and** a consumer (usually Ria).

### Single command to run the whole project
```bash
cp .env.example .env    # add LLM_API_KEY once
docker compose up --build
```
- The `seed` service applies the migrations, loads `data/processed/`, and builds the Qdrant index if it is empty. Then `api` (:8000) and `frontend` (:3000) start.
- Open http://localhost:3000.
- Optional, to regenerate the artefacts: `make pipelines`. This needs internet access for the STAC fetch; the demo does not.

## 4. Integration checklist (final demo)

| # | Must work together | Check | Owners |
|---|---|---|---|
| 1 | Clean `docker compose up --build` → all healthchecks green | `/api/v1/health` shows db, qdrant and llm as ok | Ria, Vasu, Sawan |
| 2 | Catalogue → Repository page | 18 documents and all allow-listed datasets are listed, each with licence, as_of and sha256; excluded files are absent | Sawan, Ria |
| 3 | Chunks → Qdrant → E8 → citation popover → E6 PDF at page | 3 rehearsed questions answer with valid citations, and the PDF opens at the cited page | Sawan, Vasu, Ria |
| 4 | Abstention path | 2 rehearsed unanswerable questions abstain and show the closest passages | Vasu, Ria |
| 5 | Validity warning | A question citing an amended Act shows the warning | Sawan (manifest), Vasu |
| 6 | Indicators → panels → Dashboard | 4 MUST panels render with a definition tooltip and an as-of footer; the audit card is separate | Srujana, Ria |
| 7 | Contract-test harness | A deliberately broken fixture panel or banner-less projection fails CI | Ria |
| 8 | geo_unit + indicator_value → choropleth → Map | Choropleth for `lus_non_agri_share` 2021 with legend; 13/13 districts coloured | Alekhya, Srujana, Ria |
| 9 | Bhuvan WMS | 3 AP LULC epochs toggle, with attribution and access note (needs internet; a fallback screenshot is ready) | Alekhya, Ria |
| 10 | LULC zonal + agreement → district drawer | Krishna drawer shows 2017–2023 class areas and an OA/QD/AD card labelled "inter-product agreement" | Sawan, Alekhya, Ria |
| 11 | indicator_value → C5 → Projection page | Krishna `non_agricultural_uses` to 2028 with bands; banner visible; reliability card shows MAE vs baseline and QD/AD | Srujana, Gowthami, Ria |
| 12 | Overview page | All 4 panels (history, estimates + banner, map, related docs) for one focus district | Ria (+ all) |
| 13 | Privacy | PII scan over `data/` and `storage/` is clean; SHOULD: an upload with a fake Aadhaar is rejected by E7 | Sawan, Ria |
| 14 | Docs | data dictionary, data quality report, model card, RAG evaluation report and prompts/guardrails doc are all present | Srujana, Sawan, Gowthami, Vasu |

## 5. Demo script (about 9 minutes), mapped to the derived rubric (docs/system_design.md §8)

| Time | Presenter | What is shown | Rubric lines |
|---|---|---|---|
| 0:00–0:45 | Ria | Problem statement and architecture: one FastAPI backend, PostgreSQL/PostGIS, Qdrant, Next.js frontend. Scope: AP, 13 districts, 4 focus districts, 18 documents. "Research demo, not legal advice." | E-12, E-13 |
| 0:45–1:45 | Sawan | Repository: filter documents by AP Acts; open one to show legal status, `status_checked_on` and OCR pages. Open a dataset to show provenance, licence, as_of, quality flags and the cleaning log. State the allow-list and PII gate in one sentence (SHOULD: live rejected upload). | E-1, E-11 |
| 1:45–3:45 | Vasu | Assistant: (1) an AP land-law question gets an answer with citation chips; open the popover to see section, page and quote, then click to the PDF page. (2) A question citing an amended Act shows the validity warning. (3) An unanswerable question (e.g. "Telugu circular on …" or a specific survey number) abstains and shows the closest passages. Show the evaluation table: Recall@5, citation precision, abstention. | E-4, E-5 |
| 3:45–5:15 | Srujana | Dashboard: LUS trend 2014–2021 for Krishna, with the definition tooltip and as-of. RoR computerised vs map-linked (AP 92.4% vs 61.43%) with a note on why these differ (G1, G4). SVAMITVA stage funnel, AP vs India. Field audit card kept separate from official counts. | E-2, E-3, E-10 |
| 5:15–6:45 | Alekhya | Map: choropleth of non-agricultural share 2021; toggle the Bhuvan LULC epochs; open the Krishna drawer to see Esri-IO class areas 2017–2023 and the agreement card (OA, QD, AD), explaining "two products, not field truth". Mention the LU vs LC crosswalk. | E-6, E-7 |
| 6:45–8:15 | Gowthami | Projection: Krishna non-agricultural share to 2028 with 80/95% bands and the banner. Move the scenario slider (+0.1 pp/yr). Reliability card: MAE vs persistence, coverage, QD/AD. One line from the model card on limitations. | E-8, E-9, E-10 |
| 8:15–9:00 | Ria | Overview page: the 4-panel "Final dashboard" for Krishna (history, estimates, map, related documents). Close with what is not claimed (no causal impact, no individual records, English only) and next steps. | E-12, E-14 |

The buffer to 10:00 is for questions. Rehearse with the Playwright demo path. Keep screenshots ready in case Bhuvan WMS or the LLM API is unreachable.
