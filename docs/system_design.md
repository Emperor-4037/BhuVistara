# BhuVistara Prototype: System Design

Prototype of the "National Digital Platform for Research, Policy Innovation and Evidence-Based Land Governance" (SIH 2026, topic SIH26019), with Andhra Pradesh (AP) as the only state in scope.

**Status:** this is a design document. It describes no code that exists yet. The prototype is a research demo, not production software and not legal advice.
**Design date:** 3 Dec 2026. Every data claim below was checked against the files in `D:\Capstone` on that date.

Short names used throughout:

| Code | Component | Owner (see `docs/team_overview.md`) |
|---|---|---|
| C1 | Repository of land documents and datasets, with metadata and provenance | Sawan |
| C2 | RAG search over legal and policy documents, grounded in citations | Vasu |
| C3 | Governance dashboard (indicators with definitions and "as of" dates) | Srujana |
| C4 | GIS map with LULC layers over administrative boundaries | Alekhya |
| C5 | Land-use trend projection (scenario estimates, not causal) | Gowthami |
| FE/BE/INT | Web frontend, Node.js API backend, integration, end-to-end QA | Ria (integration lead) |

**Language split (team decision, 3 Dec 2026):** the request-serving **backend is JavaScript** (Node.js + Express). The **AI parts are Python**: C2 RAG and C5 ML run as one Python FastAPI service, `ai/`. Offline data pipelines (`pipelines/`: ETL, OCR, raster zonal stats, agreement metrics, panel building) also stay in Python. They do not serve requests, and every data owner's profile lists only Python tooling (Pandas, GeoPandas, rasterio, Plotly).

Review paper references: gaps **G1–G9** and design considerations **R1–R10** come from `Research_paper/paper/main.tex` (Table "Evidence-based gap matrix" and Section "Design considerations").

---

## 1. Architecture

### 1.1 Diagram

```mermaid
flowchart TB
  subgraph SRC["External sources (Tier 1, not components)"]
    S1["DES / NDAP nine-fold LUS<br/>ap_nine_fold_lus_clean.csv"]
    S2["DILRMP MIS + PIB releases<br/>dilrmp_*.csv/xlsx, fig1_data.csv"]
    S3["Census 2011 (district aggregates)"]
    S4["OGD India<br/>ap_wasteland_area_districts.csv"]
    S5["India Code / DoLR / research PDFs<br/>16 MUST + 2 SHOULD documents"]
    S6["AP boundaries 2011-geometry<br/>13 districts, 670 mandals"]
    S7["ISRO Bhuvan WMS<br/>AP_LULC50K 2005-06 / 2011-12 / 2015-16"]
    S8["Esri-IO 10 m LULC 2017-2023<br/>ESA WorldCover 2021 (Planetary Computer STAC)"]
    S9["IMD rainfall normals (confounder context)"]
  end

  subgraph ING["Ingestion and processing (pipelines/, batch, re-runnable)"]
    P1["c1_ingest: checksum, provenance record,<br/>licence, as-of, PII gate"]
    P2["c1_docs: PDF to text, OCR flagged pages,<br/>section-aware chunking"]
    P3["c3_etl: LUS slice >=2014, name harmonisation,<br/>indicator registry + values"]
    P4["c1_lulc: STAC fetch, zonal stats,<br/>stratified agreement sample"]
    P5["c4_geo: boundaries to PostGIS,<br/>aliases, class crosswalk"]
    P6["c5_train: backtest, model selection,<br/>projection runs"]
    P7["c2_index: embed chunks, upsert Qdrant"]
  end

  subgraph STORE["Storage"]
    DB[("PostgreSQL 16 + PostGIS<br/>catalogue, indicators, geo, LULC, projections")]
    QD[("Qdrant<br/>chunk vectors + payload")]
    FS[("storage/ (local files)<br/>original PDFs, processed CSV/Parquet")]
  end

  subgraph BE["Node.js backend (backend/, Express, JavaScript) - public API /api/v1"]
    R1["/repository (C1)<br/>reads api.v_* views"]
    R3["/indicators, /dashboard (C3)<br/>serves precomputed panels"]
    R4["/geo (C4)<br/>GeoJSON, choropleth cache, LULC"]
    RP["proxy /search/* and /projections/*"]
    G["Contract validation (express-openapi-validator)<br/>envelope + guardrail fields required<br/>banner assertion on /projections"]
  end

  subgraph AI["Python AI service (ai/, FastAPI) - internal only, port 8001"]
    R2["/search (C2)<br/>retrieve, rerank, LLM, citation check, abstain"]
    R5["/projections (C5)<br/>model runs, backtest, banner"]
    RI["/internal/pii-scan (C1 upload gate)"]
  end

  subgraph FE["Next.js frontend (frontend/)"]
    F1["Repository browser"]
    F2["Research assistant (chat with citations)"]
    F3["Dashboard (Plotly panels)"]
    F4["Map (Leaflet + WMS)"]
    F5["Projection explorer + banner"]
  end

  S1 & S2 & S3 & S4 & S9 --> P1 --> P3 --> DB
  S5 --> P1 --> P2 --> P7 --> QD
  P2 --> DB
  S6 --> P5 --> DB
  S8 --> P4 --> DB
  S7 -. "online WMS, display only" .-> F4
  P3 --> P6 --> DB
  P1 --> FS
  DB --> R1 & R3 & R4
  DB --> R5
  QD --> R2
  DB --> R2
  RP --> R2 & R5
  R1 -. "upload" .-> RI
  R1 & R3 & R4 & RP --- G
  G --> F1 & F2 & F3 & F4 & F5
```

### 1.2 Design rules

1. **Two services, one public entry point.**
   - The **Node.js backend** (`backend/`, Express, plain JavaScript, ES modules) is the only thing the browser calls.
     - It serves C1, C3 and C4 directly from PostgreSQL.
     - It reverse-proxies `/api/v1/search/*` and `/api/v1/projections/*`, including SSE streaming, to the **Python AI service** (`ai/`, FastAPI). That service is not exposed outside the compose network.
   - Ria writes all Node routes. They are thin: parameter checks, one SQL query against an owner-maintained `api.v_*` view or precomputed table, and the envelope. Data logic lives with the data owners, in SQL views and Python pipelines.
   - Vasu owns the AI service shell. Vasu (C2) and Gowthami (C5) each own their router in it. Sawan owns its `/internal/pii-scan` router.
2. **Precompute in Python, serve from Node.** Dashboard panel figures (Plotly JSON), choropleth classes and breaks, LULC zonal tables and agreement metrics are all computed by Python pipelines and written to tables. Node only reads them. This keeps every number's logic in the language its owner knows.
3. **Batch pipelines, served from storage.** All heavy work runs offline in `pipelines/`: OCR, embeddings, raster zonal statistics and model training. Outputs are versioned as CSV/Parquet in `data/processed/` and loaded by a one-shot `seed` container. The demo therefore runs offline, except for the Bhuvan WMS layers and the LLM API.
4. **Guardrails are enforced server-side, twice.** First, the producing code enforces each guardrail: the Python verifier, banner and panel builder, and the DB constraints. Second, the Node backend validates every response against `api_contract.yaml` (`express-openapi-validator` with `validateResponses: true`). For example, it returns 500 instead of a panel without a definition or as-of, or a projection without a banner. The frontend renders `guardrail` fields but cannot switch them off.
5. **Contract first.** `api_contract.yaml` (OpenAPI 3.0) is the source of truth for both services. The frontend starts against a Prism mock generated from it. Node routes (Jest + supertest) and Python routers (pytest) are tested against its examples.

---

## 2. Tech stack

The stack is kept small and uses only what the team profiles already show (`Details/Team Role Profiles ... .pdf`).

| Layer | Choice | Why (one line) |
|---|---|---|
| Backend language / API | Node.js 20 LTS + Express 4, plain JavaScript (ES modules) | Team decision; Ria lists Express.js and is the only full-stack engineer. |
| Backend libraries | `pg` (node-postgres), `express-openapi-validator`, `http-proxy-middleware`, `multer`, `pino` | Minimal set: SQL, contract validation, proxy to the AI service, uploads, logs. No ORM; queries hit owner-maintained views. |
| AI / data language | Python 3.11 | All five data/ML profiles list Python + Pandas; covers RAG, ML and pipelines. |
| AI service API | FastAPI + Pydantic v2 (`ai/`, internal port 8001) | Listed by Vasu and Gowthami; supports async streaming for the chat. |
| Relational + spatial DB | PostgreSQL 16 + PostGIS 3.4 | Listed by Srujana, Alekhya, Sawan, Vasu; the existing `sih26019/db/schema.sql` already targets it. |
| Python DB access (pipelines, AI service) | SQLAlchemy 2 + GeoAlchemy2 | Listed by Srujana and Sawan. |
| Vector DB | Qdrant (single node, Docker) | Listed by Vasu; he has prior Qdrant and FastAPI experience (see `Reports/project_datasets_essential_vs_future.md`). |
| Embeddings | `BAAI/bge-small-en-v1.5` via sentence-transformers (local, CPU) | Free, small (384-d) and English. The corpus is English. |
| Reranker / support check | `cross-encoder/ms-marco-MiniLM-L-6-v2` (rerank), `cross-encoder/nli-deberta-v3-small` (entailment) | Both are small and local, so the citation check needs no second LLM call. |
| LLM | Gemini API (Flash-class model), set by `LLM_PROVIDER`/`LLM_MODEL` env vars, temperature 0; OpenAI as an alternative | Listed by Vasu. A free tier is available. The provider can be swapped without code change. |
| PDF / OCR | PyMuPDF + Tesseract (`pytesseract`) for flagged pages only | Listed by Sawan (PyMuPDF/pdfplumber). OCR covers only the roughly 25 image-only pages. |
| Geo processing | GeoPandas, Shapely, rasterio/rioxarray, rasterstats, pystac-client + planetary-computer | GeoPandas (Alekhya), GDAL/rasterio (Sawan). The STAC fetch reuses `sih26019/pipeline/phaseD_lulc/lulc_zonal_stats.py`. |
| ML | scikit-learn + statsmodels (linear/damped trend, Holt) | Gowthami lists scikit-learn. With 8 annual points per district, small models are the honest choice. |
| Charts | Plotly (Python builds figure JSON, frontend renders with `react-plotly.js`) | Srujana and Alekhya list Plotly. Power BI was not chosen (see README "Assumptions"). |
| Frontend | Next.js (React) + Tailwind + React Query + react-leaflet | Exactly Ria's listed stack. Leaflet also renders Bhuvan WMS natively. |
| Mock server | Stoplight Prism (`npx @stoplight/prism-cli mock api_contract.yaml`) | Lets the frontend be built in parallel with zero backend code. |
| Packaging | Docker Compose (db, qdrant, backend [Node], ai [Python], frontend, seed [Python]) | Listed by Ria, Gowthami, Vasu, Sawan. It provides the single run command. |
| Tests | Jest + supertest (Node backend), pytest (AI service, pipelines), Playwright (one end-to-end smoke test) | Kept minimal. |

Not used: LangGraph agent (COULD only), MinIO (local folder is enough), MLflow, Power BI, auth/JWT (the demo is public and read-only).

---

## 3. Data model

### 3.1 Metadata every record carries

Every row that reaches the UI can be traced to these fields, either on the row itself or via a foreign key:

| Field | Meaning |
|---|---|
| `source_id` | Points to `source` (publisher, URL, licence, access conditions). |
| `dataset_id` / `doc_id` | Points to the catalogued file (sha256, retrieved_at, file path). |
| `licence` | SPDX-like string or `"to-verify"`. Never left blank. |
| `as_of_date` | Date the value describes or was published. If only a retrieval date is known, it is used and flagged with `as_of_basis = "retrieved"`. |
| `definition` | Indicators only: plain-language definition, numerator, denominator and unit. |
| `vintage_epoch` | Geographic units only: boundary epoch (`2011-geometry/2014-13dist`, `2022-26dist`, `2026-28dist`). |

### 3.2 PostgreSQL tables (schema `bhu`)

```text
source(source_id PK, name, publisher, homepage_url, licence, access_conditions, notes)

dataset(dataset_id PK, title, source_id FK, file_path, sha256, format, row_count,
        spatial_coverage, temporal_coverage, as_of_date, as_of_basis, retrieved_at,
        licence, pii_status ENUM(none|aggregate_only|blocked), quality_flags JSONB,
        cleaning_log TEXT, version, component_tags TEXT[])

document(doc_id PK, title, short_title, doc_type ENUM(act|rules|amendment|guideline|sop|manual|
         metadata|research|review), jurisdiction ENUM(AP|Central|Other-State), issuing_body,
         year, effective_from, legal_status ENUM(in_force|amended|repealed|non_statutory|unknown),
         status_checked_on, source_id FK, source_url, licence, sha256, pages, ocr_pages INT[],
         language, file_path, corpus_tier ENUM(must|should))

chunk(chunk_id PK, doc_id FK, ordinal, section_path TEXT,   -- e.g. "Chapter II > s.4 > (2)"
      page_start, page_end, text, n_chars, is_ocr BOOL)     -- mirrored in Qdrant payload

geo_unit(geo_id PK, level ENUM(state|district|mandal), name, lgd_code, census2011_code,
         parent_geo_id, vintage_epoch, geom GEOMETRY(MultiPolygon,4326), area_sqkm)
geo_alias(alias, geo_id FK, source_dataset, rule)          -- from 05_district_name_harmonization.csv

indicator(indicator_id PK, name, definition, unit, numerator, denominator, category
          ENUM(official|audit|derived|context), source_id FK, dataset_id FK, frequency,
          caveat, not_comparable_with TEXT[], gap_ref TEXT[])   -- e.g. {G1,G4}
indicator_value(indicator_id FK, geo_id FK, period_label, period_start, period_end,
                as_of_date, as_of_basis, value, value_status ENUM(reported|derived|rolled_up),
                note, PRIMARY KEY(indicator_id, geo_id, period_label, as_of_date))

lulc_class_crosswalk(scheme, class_code, class_name, harmonised_class, relation
                     ENUM(exact|partial|none), note)          -- seeded from 06_taxonomy_mapping.csv
lulc_zonal(geo_id FK, product, year, harmonised_class, area_sqkm, pixel_count, dataset_id FK)
lulc_agreement(geo_id FK, product_a, product_b, year, n_samples, sampling_design,
               overall_agreement, quantity_disagreement, allocation_disagreement,
               per_class JSONB, reference_is_ground_truth BOOL DEFAULT false, method_note)

projection_model(model_id PK, name, version, target, features, train_start, train_end,
                 selection_metric, model_card_path)
backtest_metric(model_id FK, geo_id FK, target_class, train_end, test_years INT[],
                mae, rmse, interval_coverage_80, quantity_disagreement, allocation_disagreement)
projection_run(run_id PK, model_id FK, scenario JSONB, horizon_end, created_at)
projection_value(run_id FK, geo_id FK, year, target_class, estimate, lo80, hi80, lo95, hi95)

dashboard_panel(panel_id, geo_id NULLABLE, title, figure JSONB, indicator_ids TEXT[], notes TEXT[],
                gap_refs TEXT[], built_at)                     -- precomputed by Python, served by Node
geo_choropleth_cache(indicator_id, period, geo_id, value, class, breaks JSONB, method)
wms_layer(layer_id PK, title, wms_url, wms_layer, epoch, kind, bbox, attribution, access_note)

-- schema `api`: read-only views for the Node backend (one per endpoint family), e.g.
-- api.v_datasets, api.v_documents, api.v_indicators, api.v_indicator_values,
-- api.v_geo_boundaries (ST_AsGeoJSON of pre-simplified geometry), api.v_lulc_zonal

rag_log(query_id PK, ts, question_text, abstained BOOL, abstain_reason, n_citations,
        retrieval_top_score, latency_ms)                     -- no user identifiers stored
upload_scan(upload_id PK, filename, sha256, pii_hits JSONB, decision ENUM(accepted|rejected), ts)
```

### 3.3 Qdrant collection `land_docs_v1`

Each point holds a 384-d cosine vector. Payload fields: `chunk_id, doc_id, title, short_title, doc_type, jurisdiction, legal_status, effective_from, section_path, page_start, page_end, is_ocr, source_url`. The payload indexes are `doc_type`, `jurisdiction` and `legal_status`, so filtered search works without a database round trip.

---

## 4. Datasets per component, with cleaning

Paths are relative to `PROJECT/Datasets/`. Prefer `Datasets_Separated/` (the de-duplicated set). Use `Raw_Datasets/` only for files that exist only there; these are marked (R).

### 4.1 C1 Repository: every file below gets a `dataset` or `document` row
C1 holds the catalogue for everything. It also applies the exclusion list from `dataset_evaluation/08_gaps_and_next_steps.md` P0-3:
- Never ingest: the 4 OGD Water Bodies files (`RESTRICTED-PII`), `njdg_district_civil_pendency.csv` (an HTML 404 page) and `lus_state_2022.xls/csv` (`REJECT`).
- De-duplicate the SHA-256 copies in `Raw_Datasets/04_` and `05_` folders.

### 4.2 C2 RAG corpus: 18 documents (16 MUST + 2 SHOULD)

| # | Document (file) | Type / jurisdiction | Pages | Cleaning needed |
|---|---|---|---|---|
| 1 | `04_.../act_ap_land_ceiling_1973.pdf` | Act / AP | 32 | Strip repeating `latestlaws.com` headers |
| 2 | (R) `04_.../act_ap_assigned_lands_1977.pdf` | Act / AP | 35 | OCR 16 image-only pages |
| 3 | (R) `04_.../act_ap_nala_conversion_2006.pdf` | Act / AP | 12 | OCR 6 pages |
| 4 | (R) `04_.../act_ap_pattadar_passbooks_1971.pdf` | Act / AP (incl. 2025 amendment pp. 13–15) | 15 | OCR 3 pages; record amendment as a separate `section_path` |
| 5 | `04_.../act_central_rfctlarr_2013_searchable.pdf` | Act / Central | 45 | Strip gazette boilerplate. Do NOT use the image-only `act_central_rfctlarr_2013.pdf` |
| 6 | `01_.../legal_pdfs/act_central_fra_2006_and_rules.pdf` | Act + Rules / Central | 52 | 9 blank pages; split Act vs Rules in `section_path` |
| 7 | `01_.../legal_pdfs/dilrmp_3_operational_guidelines_2026.pdf` | Guideline / Central | 202 | 36 image pages: OCR only if they contain text, else skip |
| 8 | `01_.../legal_pdfs/dilrmp_operational_guidelines_2024.pdf` | Guideline / Central | 245 | 15 blank pages; mark as superseded by #7 where relevant (`legal_status=amended`) |
| 9 | `01_.../legal_pdfs/svamitva_sop_english.pdf` | SOP / Central | 12 | None |
| 10 | `01_.../legal_pdfs/svamitva_sop_framework.pdf` | Framework / Central | 104 | 10 image pages |
| 11 | `01_.../legal_pdfs/naksha_desktop_user_manual.pdf` | Manual / Central | 8 | None |
| 12 | `02_.../documents/document_registration_system_enterprise_architecture_framework.pdf` | Guideline / Central (NGDRS) | 192 | None |
| 13 | `02_.../documents/Metadata-for-LUS.pdf` | Metadata / Central (DES) | 5 | Also feeds C3 indicator definitions |
| 14 | `02_.../documents/Annual-Release-Calendar-ARC-of-LUS-.pdf` | Metadata / Central | 2 | None |
| 15 | `04_.../research_lbsnaa_bplrm_2016.pdf` | Research | 200 | Fix MuPDF function warnings (harmless); 8 blank pages |
| 16 | `04_.../research_wb_lgaf_india_2022.pdf` | Research (World Bank) | 15 | Fix title metadata (evaluation notes say it is the June 2021 "Agricultural Land Leasing Reform" note) |
| 17 (SHOULD) | `Research_paper/paper/main.pdf` | Review (team's own, not peer reviewed) | 11 | Label `doc_type=review` so answers cite it as secondary |
| 18 (SHOULD) | `01_.../legal_pdfs/act_od_rfctlarr_amendment_bill_2023.pdf` | Amendment bill / Other-State | 8 | `legal_status=unknown` (a bill). Used only to test the "not AP law" warning |

Common cleaning for all documents:
- Extract text page by page.
- Chunk by section, using regex on statute headings (`^\d+[A-Z]?\.\s`, `CHAPTER`, `SCHEDULE`), with a fallback of 350–500 tokens and 15% overlap for guidelines.
- Keep `page_start`/`page_end`.
- Set `is_ocr` on OCR'd chunks.
- Fill `legal_status`, `effective_from` and `status_checked_on` by hand in `documents_manifest.csv`, owned by C1. This is R5's validity metadata.

### 4.3 C3 Governance dashboard

| Dataset | Indicators produced | Cleaning |
|---|---|---|
| `01_AP_Nine_Fold_LUS/ap_nine_fold_lus_clean.csv` | Nine-fold areas and shares per district: net sown area, non-agricultural uses, forests, current fallow, culturable waste, cropping intensity = total cropped / net sown | **Keep `year >= 2014` only** (1998–2013 rows are scaled by 0.564×; see `dataset_evaluation/04_coverage_summary.md`). Fix `Visakhapatanam` to `Visakhapatnam`. West Godavari `forests_ha` NaN in 2022–23 stays NaN and is shown as "not reported"; it is not filled with 0, because the indicator must not be invented. 2014–2021 is served at 13 districts. 2022–2023 is served for 26 districts in tables and as state totals in charts. **No roll-up of 2022–23 to 13 parents**: 8 of the 26 districts were carved from two parents (`05_district_name_harmonization.csv`, e.g. Bapatla from Guntur + Prakasam), so a roll-up would be wrong. |
| `01_.../dilrmp_ror_2022.csv` + `Raw_Datasets/01_.../dilrmp_state_dashboard_snapshot.csv` | AP vs India: RoR computerised (villages %), maps digitised %, **RoR–map integration %**, villages georeferenced %, ULPIN villages %, SRO computerised % | Despite the "2022" name, the snapshot reports 28 AP districts (a 2026 vintage), so it is a live MIS snapshot. Set `as_of_date = 2026-12-01`, `as_of_basis = retrieved` (manifest `generated_at_utc`) until the MIS date is confirmed (README open question). Exclude the Aadhaar-linkage column from display (G9 minimisation; the aggregate is not personal, but it is not needed). |
| `Research_paper/paper/figures/fig1_data.csv` | National DILRMP (PIB 18 Apr 2023 and 23 Sep 2026), SVAMITVA stages (national, 20 Nov 2026) and AP SVAMITVA stages (19 Mar 2026), each with `as_of` and `source_key` | Already tidy. Map each `source_key` to a `source` row using `paper/figures/refs_register.csv`. Mark the 76.16% vs 77.68% georeferencing pair as `not_comparable_with` (G4). |
| ASCI 2024 two-village audit (values in `authors_calculations.csv` and main.tex G2) | Audit observations: 88% shares on maps (village A), 51% with subdivision numbers (village B) | `category = audit`, shown in a separate "Field audit observations" card, never on the same axis as state indicators (R6, G2). |
| `02_AP_Cleaned_Tabular/ap_wasteland_area_districts.csv` | Wasteland area (km²) 2005-06, 2008-09 | Drop `Total` row; `unit = sq_km`; harmonise `Cuddapah`/`Nellore`/`Visakhapatanam`. |
| (R) `02_AP_Cleaned_Tabular/ap_census_2011_districts.csv` | Context: population, households, cultivators, agricultural workers (2011) | Filter to the 13 AP parent districts (drop the 10 Telangana districts). Keep only the columns listed. Drop religion/caste columns as unnecessary (data minimisation). |
| (R) `02_AP_Cleaned_Tabular/ap_rainfall_normals.csv` | Context: annual normal rainfall (mm) | Filter to the 13 AP districts and upper-case-normalise names. Shown as a confounder context, not as an indicator of policy performance. |

### 4.4 C4 GIS map

| Dataset | Use | Cleaning / processing |
|---|---|---|
| `03_AP_Boundaries/ap_districts_13_2011.geojson` / `.parquet` | District polygons (13, EPSG:4326, 0 invalid geometries) | Load to `geo_unit` with `vintage_epoch='2014-13dist'`. Simplify to about 50 m tolerance for the web GeoJSON. |
| `03_AP_Boundaries/ap_mandals_2011.parquet` (SHOULD) | 670 mandal polygons, with 2011 population as context | Load and simplify. Population density is shown only as Census 2011 context. |
| Bhuvan WMS `https://bhuvan-vec2.nrsc.gov.in/bhuvan/lulc/wms` layers `AP_LULC50K_0506`, `AP_LULC50K_1112`, `AP_LULC50K_1516` (from `bhuvan_layers_catalog.csv`) | LULC display layers in three epochs | Display only (online WMS overlay). Access and terms depend on NRSC; do not download or redistribute tiles. Shown with a "source: NRSC Bhuvan, access conditions apply" note. |
| Esri / Impact Observatory 10 m Annual LULC `io-lulc-annual-v02` (2017–2023), CC BY 4.0, Planetary Computer STAC | Zonal class areas per district per year (numbers, not tiles) | `pipelines/c1_lulc`: clip to 4 focus districts (MUST), all 13 (SHOULD); 9-class pixel counts to km²; map to harmonised classes via `lulc_class_crosswalk`. |
| ESA WorldCover 10 m 2021 (`esa-worldcover`, CC BY 4.0, Planetary Computer) | Second product for agreement statistics | Stratified random sample of 500 pixels per class stratum per focus district. Compute agreement against Esri-IO 2021 after crosswalk. |
| `dataset_evaluation/06_taxonomy_mapping.csv` | Land-use (DES) vs land-cover (Esri/Bhuvan) crosswalk (G6, R7) | Curate into `lulc_class_crosswalk` with relation `exact/partial/none`. |

**Focus districts** ("a few districts"): **Krishna** (peri-urban growth around Vijayawada), **Visakhapatnam** (urban + forest), **Anantapur** (dryland, wasteland) and **East Godavari** (delta; most AP LULC literature in the review). The choropleth covers all 13.

### 4.5 C5 Projection

| Dataset | Use | Cleaning |
|---|---|---|
| C3's cleaned LUS 2014–2021, 13 districts (from `indicator_value`, not raw CSV) | Targets: shares of reporting area for net sown area, non-agricultural uses, fallow (total), forests, other (remainder) | Shares are computed per district-year and sum to 1. Years with reporting-area jumps (2014, 2019, 2020: reporting area differs from 16.30 M ha) are flagged; models use shares, not hectares, so they are robust to this. |
| State totals 2014–2023 | State-level projection (10 points) | Sum of districts, conserved across the 2022 reorganisation (verified 16,296,690 ha in 2021, 2022 and 2023). |
| Esri-IO built-area series 2017–2023 for focus districts (SHOULD) | Second, land-cover-based series for comparison | From `lulc_zonal`. Always shown on a separate axis and labelled "land cover". |
| Rainfall normals (context only) | Listed in the model card as an unmodelled confounder | None. |

Not used anywhere: `ap_crop_production_clean.csv` (16 crops wrongly dropped), raw `india_nine_fold_lus_1998_2023.csv` (except as a C1 catalogue entry), the Kaggle soil/crop recommendation data, NGDRS physical progress (it has no AP row), and the pilot-state (KA/MH/OD) acts except #18.

---

## 5. API contract (summary; full spec in `api_contract.yaml`)

Base path is `/api/v1`. Every response uses the same envelope:

```json
{
  "data": {},
  "meta": { "as_of": "2026-12-01", "sources": [{"source_id": "dilrmp_mis", "licence": "to-verify"}], "generated_at": "2026-12-03T10:00:00Z" },
  "guardrail": { "banner": null, "warnings": [], "abstained": false }
}
```

**Provider** means the person accountable for the content and logic behind the endpoint (data, view, model). **Runs in** shows which service answers. All Node routes are written by Ria. Each reads only the view or table named, which the provider owns. Python routes are written by their provider.

| # | Method + path | Provider (content) | Runs in (route author) | Reads | Consumer(s) | Purpose |
|---|---|---|---|---|---|---|
| E1 | `GET /health` | Ria | Node (Ria) | pings db, qdrant, ai `/health` | Docker healthcheck, Playwright | Status of db, qdrant, ai, llm |
| E2 | `GET /repository/datasets` | Sawan | Node (Ria) | `api.v_datasets` | FE Repository page | List catalogued datasets with provenance (filter `component`, `q`) |
| E3 | `GET /repository/datasets/{dataset_id}` | Sawan | Node (Ria) | `api.v_datasets`, `source` | FE; C3/C4 `meta.sources` links | One dataset with quality flags and cleaning log |
| E4 | `GET /repository/documents` | Sawan | Node (Ria) | `api.v_documents` | FE Repository page | List documents with legal status and validity metadata |
| E5 | `GET /repository/documents/{doc_id}` | Sawan | Node (Ria) | `api.v_documents` | FE citation popover | Document metadata |
| E6 | `GET /repository/documents/{doc_id}/file` | Sawan | Node (Ria) | `storage/documents/{doc_id}.pdf` | FE "open source at page" link | Serve the stored PDF |
| E7 | `POST /repository/uploads` (SHOULD) | Sawan | Node (Ria), calls E22 | `storage/quarantine/` | FE Upload form | Upload a PDF/CSV; PII gate; returns accepted/rejected |
| E8 | `POST /search/ask` | Vasu | Python ai (Vasu), proxied by Node | Qdrant, `chunk`, `document` | FE Research Assistant | Question → answer with verified citations or abstention |
| E9 | `POST /search/retrieve` | Vasu | Python ai (Vasu), proxied | Qdrant | FE "show retrieved passages" toggle; RAG eval harness | Retrieval only (R4: evaluated separately from generation) |
| E10 | `GET /search/related` (SHOULD) | Vasu | Python ai (Vasu), proxied | Qdrant, `document` | FE Overview panel 4 "Relevant reports and policies"; FE Map district drawer | Related documents for a topic, district or doc_id |
| E11 | `GET /indicators` | Srujana | Node (Ria) | `api.v_indicators` | FE Dashboard; FE Map indicator picker (`mappable=true`) | Indicator registry with definitions |
| E12 | `GET /indicators/{indicator_id}/values` | Srujana | Node (Ria) | `api.v_indicator_values` | FE Dashboard tables, CSV export | Values by geo and period, each with as_of |
| E13 | `GET /dashboard/panels/{panel_id}` | Srujana | Node (Ria) | `dashboard_panel` (precomputed) | FE Dashboard + Overview | Plotly figure JSON + definitions + as_of for one panel |
| E14 | `GET /geo/boundaries` | Alekhya | Node (Ria) | `api.v_geo_boundaries` (pre-simplified) | FE Map | Simplified GeoJSON for district or mandal level |
| E15 | `GET /geo/choropleth` | Alekhya | Node (Ria) | `geo_choropleth_cache` (precomputed) | FE Map | GeoJSON features with value, class and legend for one indicator-period |
| E16 | `GET /geo/layers` | Alekhya | Node (Ria) | `wms_layer` | FE Map layer switcher | WMS layer registry (Bhuvan) with access notes |
| E17 | `GET /geo/lulc/zonal` | Alekhya | Node (Ria) | `api.v_lulc_zonal` | FE Map district drawer | Class areas per district per year (Esri-IO) |
| E18 | `GET /geo/lulc/agreement` | Alekhya | Node (Ria) | `lulc_agreement` | FE Map "Map quality" card | Overall agreement + quantity/allocation disagreement |
| E19 | `GET /projections/models` | Gowthami | Python ai (Gowthami), proxied | `projection_model`, `backtest_metric` | FE Projection page | Available models, training window, backtest metrics |
| E20 | `POST /projections/run` | Gowthami | Python ai (Gowthami), proxied | `indicator_value`, model artefacts | FE Projection page; FE Overview panel 2 | Scenario projection with intervals and mandatory banner |
| E21 | `GET /projections/backtest` | Gowthami | Python ai (Gowthami), proxied | `backtest_metric` | FE Projection "How reliable is this?" card | Hindcast metrics incl. QD/AD |
| E22 | `POST /internal/pii-scan` (internal, not proxied) | Sawan | Python ai (Sawan) | file bytes | Node upload route E7 (Ria) | Returns PII hits for an uploaded file |

### 5.1 Key examples (abridged; full examples in YAML)

Numbers in the examples are illustrative, except Krishna 2021 observed (155,743 / 872,700 ha = 0.1785 from `ap_nine_fold_lus_clean.csv`) and the AP DILRMP values (92.4%, 61.43% from `dilrmp_ror_2022.csv`). `geo_id` = `AP-D-` + Census 2011 district code (`dtcode11`), e.g. Krishna `AP-D-547`.

**E8 `POST /search/ask`**
```json
// request
{ "question": "Under the AP Assigned Lands Act, can assigned land be transferred?", "filters": {"jurisdiction": ["AP"]}, "top_k": 5 }
// response (answered)
{ "data": {
    "answer": [
      {"text": "The Act prohibits transfer of assigned land, and any such transfer is treated as null and void [1].", "citations": ["c_ap_assigned_1977_0012"], "support_score": 0.91}
    ],
    "citations": [
      {"ref": 1, "chunk_id": "c_ap_assigned_1977_0012", "doc_id": "act_ap_assigned_lands_1977", "title": "A.P. Assigned Lands (Prohibition of Transfers) Act, 1977",
       "section_path": "s.3 > (1)", "page_start": 2, "page_end": 2, "legal_status": "amended", "status_checked_on": "2026-12-03",
       "quote": "...", "source_url": "https://www.indiacode.nic.in/..."}
    ],
    "dropped_sentences": 0 },
  "meta": {"as_of": "2026-12-03", "sources": [{"source_id": "india_code", "licence": "public-statute"}]},
  "guardrail": {"abstained": false, "warnings": ["Document has later amendments; verify the current text.", "Research demo, not legal advice."], "banner": null } }
// response (abstained)
{ "data": {"answer": [], "citations": [], "dropped_sentences": 2},
  "guardrail": {"abstained": true, "abstain_reason": "insufficient_support", "warnings": ["No passage in the 18-document corpus supports an answer."], "banner": null } }
```
The sentence text and quote are illustrative. The real text comes from the corpus.

**E13 `GET /dashboard/panels/ror_map_linkage`**
```json
{ "data": { "panel_id": "ror_map_linkage", "title": "Records computerised vs records linked to maps (AP and India)",
    "figure": {"data": [{"type": "bar", "x": ["RoR computerised", "RoR linked to maps"], "y": [92.4, 61.43], "name": "AP"}], "layout": {}},
    "indicators": [{"indicator_id": "dilrmp_ror_map_integration_pct", "definition": "Share of villages whose textual RoR is integrated with the cadastral map", "unit": "% of villages", "denominator": "villages in MIS", "as_of": "2026-12-01", "as_of_basis": "retrieved", "source_id": "dilrmp_mis"}],
    "gap_refs": ["G1", "G4"] },
  "guardrail": {"warnings": ["Digitisation and map linkage are different indicators; neither measures tenure security."]} }
```

**E15 `GET /geo/choropleth?indicator_id=lus_non_agri_share&period=2021`**
```json
{ "data": { "type": "FeatureCollection", "features": [
    {"type": "Feature", "geometry": {"type": "MultiPolygon", "coordinates": []}, "properties": {"geo_id": "AP-D-553", "name": "Anantapur", "value": 0.071, "class": 2}} ],
    "legend": {"breaks": [0.04, 0.06, 0.08, 0.10], "method": "quantile", "unit": "share of reporting area"},
    "indicator": {"indicator_id": "lus_non_agri_share", "definition": "Area under non-agricultural uses / reporting area (DES nine-fold)", "as_of": "2021", "vintage_epoch": "2014-13dist"} } }
```

**E18 `GET /geo/lulc/agreement?geo_id=AP-D-547&year=2021`**
```json
{ "data": { "geo_id": "AP-D-547", "product_a": "esri_io_lulc_v02", "product_b": "esa_worldcover_v200", "year": 2021,
    "n_samples": 3000, "sampling_design": "stratified random by product_a class",
    "overall_agreement": 0.78, "quantity_disagreement": 0.07, "allocation_disagreement": 0.15,
    "reference_is_ground_truth": false },
  "guardrail": {"warnings": ["Agreement between two satellite products, not accuracy against field data."]} }
```

**E20 `POST /projections/run`**
```json
// request
{ "geo_id": "AP-D-547", "target_class": "non_agricultural_uses", "horizon_end": 2028, "model_id": "damped_trend_v1",
  "scenario": {"annual_shift_pp": 0.10, "shift_from": "net_area_sown"} }
// response
{ "data": { "run_id": "r_20261203_0001", "series": [
      {"year": 2021, "observed": 0.1785},
      {"year": 2025, "estimate": 0.1862, "lo80": 0.1815, "hi80": 0.1909, "lo95": 0.1790, "hi95": 0.1934}],
    "backtest": {"train_end": 2018, "test_years": [2019, 2020, 2021], "mae": 0.0021, "rmse": 0.0027, "interval_coverage_80": 0.83,
                 "quantity_disagreement": 0.004, "allocation_disagreement": 0.006},
    "assumptions": ["Past 2014-2021 trend continues", "Scenario adds +0.10 pp/yr moved from net sown area", "No policy effect is modelled"] },
  "guardrail": { "banner": "PROJECTION, NOT CAUSAL: scenario estimate from historical trends (2014-2021). It is not a forecast of policy impact.", "warnings": ["Horizon capped at 2030."], "abstained": false } }
```

### 5.2 Internal (non-HTTP) interfaces

| Interface | Provider | Consumer | Form |
|---|---|---|---|
| `api.v_*` SQL views (`db/views/*.sql`): one file per view, owned by the content provider in §5 | Sawan, Srujana, Alekhya | Ria (Node routes) | SQL; column names = contract field names, so Node maps rows 1:1. A view change needs a PR approved by Ria. |
| `indicator_value` table | Srujana | Alekhya (choropleth cache builder), Gowthami (training extract) | DB table, read via SQLAlchemy in Python pipelines |
| `dashboard_panel` table (`panel_id, geo_id, title, figure JSONB, indicator_ids[], notes[], gap_refs[], built_at`) | Srujana (Alekhya for `rainfall_context`, `state_comparison` visual) | Ria (E13) | Written by `pipelines/c3_panels/build_panels.py` |
| `geo_choropleth_cache` (`indicator_id, period, geo_id, value, class, breaks JSONB, method`) | Alekhya | Ria (E15) | Written by `pipelines/c4_geo/build_choropleth.py` for every mappable indicator × period |
| `geo_unit`, `geo_alias` tables | Alekhya | Srujana (joins), Sawan (LULC zonal), Gowthami | DB tables, created by `db/migrations/002_geo.sql` |
| `chunks.jsonl` (`chunk_id, doc_id, section_path, page_start, page_end, text, is_ocr`) | Sawan | Vasu (`pipelines/c2_index`) | File in `data/processed/chunks/`, one line per chunk |
| `lulc_zonal.parquet`, `agreement_samples.parquet` | Sawan | Alekhya | Files in `data/processed/lulc/` |
| AI service base URL `AI_URL=http://ai:8001` and the rule that `/api/v1/search/*` → `ai:/search/*`, `/api/v1/projections/*` → `ai:/projections/*` | Ria | Vasu, Gowthami | Env var + proxy config. The AI service must return the full envelope itself. |
| `documents_manifest.csv` | Sawan | Vasu (payload), Ria (Repository page) | File plus `document` table |

---

## 6. Guardrails

| Guardrail | Where | Mechanism | Test (owner) |
|---|---|---|---|
| **Citation check** (G5, R4–R5) | C2, Python `ai/app/search/verify.py` | 1. The LLM must return JSON `[{text, citations:[chunk_id]}]` and may cite only retrieved chunk IDs.<br>2. The verifier drops any sentence that has no citation, cites an ID that was not retrieved, or has NLI entailment probability < 0.5 against the concatenated cited chunks (`nli-deberta-v3-small`).<br>3. Quotes shown to the user are exact substrings of the stored chunk. | 40-question AP land-law test set (`eval/rag_testset.jsonl`): citation precision ≥ 0.9 on answered items (Vasu) |
| **Abstention** (R5) | C2 | Abstain when any of these holds: (a) max rerank score < τ, with τ calibrated on the test set; (b) after verification, < 1 supported sentence or < 60% of sentences survive; (c) the question asks for advice on a specific person's or parcel's case (rule + LLM classifier), in which case the response says "not legal advice". Abstentions return the top passages so the user can read the sources directly. | 10 of 40 test questions are unanswerable from the corpus; abstention recall ≥ 0.8 and false-abstention ≤ 0.2 (Vasu) |
| **Validity metadata** (R5) | C1 + C2 | Every citation carries `legal_status`, `effective_from` and `status_checked_on`. A warning is added if a cited document is `amended`, `repealed`, `unknown` or `Other-State`. Every answer includes "Research demo, not legal advice". | Unit test on warning rules (Vasu) |
| **Indicator definitions and dates** (G4, R1, R6) | C3 Python panel builder + DB constraint + Node response validation | `indicator.definition`, `unit`, `denominator` and `indicator_value.as_of_date` are `NOT NULL`. `pipelines/c3_panels/build_panels.py` raises an error if any indicator in a figure lacks them. Node's response validator rejects any panel whose `indicators[]` items miss `definition`/`unit`/`as_of`. `not_comparable_with` pairs are never put on one axis. Audit values (`category=audit`) are only rendered in the audit card. | pytest: every row in `dashboard_panel` has a definition and as_of for every trace (Srujana); Jest: E13 rejects a fixture panel without them (Ria); Playwright checks the footer is visible (Ria) |
| **LU vs LC separation** (G6, R7) | C4 + C5 | DES land-use and satellite land-cover values never share an axis. The crosswalk relation (`exact/partial/none`) is shown next to any comparison. | pytest (Alekhya) |
| **Accuracy + quantity/allocation disagreement** (G7, R8) | C4, Python `pipelines/c4_geo/agreement.py` (offline, result stored in `lulc_agreement`) | From the stratified sample: confusion matrix *n_ij* converted to proportions *p_ij* with stratum weights. Overall agreement = Σ p_ii. Quantity disagreement Q = ½ Σ_j \|p_+j − p_j+\|. Allocation disagreement A = (1 − Σ p_ii) − Q (Pontius & Millones 2011). Labelled "inter-product agreement" because no field reference data exist (`reference_is_ground_truth=false`). | Unit test on a hand-computed 3×3 matrix (Alekhya) |
| **Projection QD/AD + error** (G7, R9) | C5, Python `ai/app/projections/backtest.py` | Rolling-origin hindcast (train 2014–2018, test 2019–2021; and train 2014–2019, test 2020–2021). The metrics are MAE, RMSE, 80% interval coverage, and Q/A disagreement on the district × class area matrix, with districts as "locations": D = ½ Σ_dc \|P_dc − O_dc\| / T, Q = ½ Σ_c \|Σ_d P_dc − Σ_d O_dc\| / T, A = D − Q. A naive persistence baseline is reported next to each model, and a model is offered only if it beats the baseline. | Unit test + backtest report (Gowthami) |
| **"Projection, not causal" banner** (G8, R9) | C5 Python router + Node proxy check | `guardrail.banner` is always set by the Python service for every `/projections/*` response. The Node proxy also checks it and replaces any response without a banner with a 500. The frontend renders it as a non-dismissable banner above the chart. Horizon ≤ 2030. Scenario inputs are echoed in `assumptions`. The UI never uses the words "impact" or "effect". | pytest: banner present on every response (Gowthami); Jest: proxy rejects banner-less fixture; Playwright: banner visible (Ria) |
| **No personal identifiers** (G9, R10) | C1 Python ingest + `ai` `/internal/pii-scan` (E22), called by the Node upload route | 1. Ingest only from the allow-list in `pipelines/c1_ingest/allowlist.yaml`. All of these are aggregates at district level or above, or statutes.<br>2. A PII scanner runs on every text and CSV: Aadhaar (12 digits + Verhoeff check), PAN, Indian mobile numbers, email, and "S/o / W/o / D/o + name" patterns. Any hit blocks the file (`pii_status=blocked`).<br>3. No RoR, owner names or survey-number-level records are ingested.<br>4. `rag_log` stores no user identifiers. | pytest with synthetic PII fixtures (Sawan) |

---

## 7. Scope

### MUST (the demo fails without these; each has exactly one owner)

| ID | Item | Owner |
|---|---|---|
| M1 | Catalogue tables `source/dataset/document` populated for all ingested files, with licence, as_of, sha256 and retrieved_at | Sawan |
| M2 | `api.v_datasets`, `api.v_documents` views + `storage/documents/` layout backing E2–E6 | Sawan |
| M3 | 16 MUST documents extracted, OCR'd where flagged, section-chunked into `chunks.jsonl`, with `documents_manifest.csv` (legal status, dates) | Sawan |
| M4 | LULC zonal stats (Esri-IO 2017–2023) + WorldCover 2021 agreement sample for 4 focus districts | Sawan |
| M5 | PII gate on ingest + allow-list + data quality report | Sawan |
| M6 | Qdrant index of all chunks; E8 `/search/ask` and E9 `/search/retrieve` | Vasu |
| M7 | Citation verifier + abstention + validity warnings | Vasu |
| M8 | 40-question RAG test set + evaluation report (Recall@5, citation precision, abstention) | Vasu |
| M9 | Cleaned LUS (2014+), DILRMP, PIB/SVAMITVA, audit, wasteland, Census context loaded to `indicator_value` with definitions | Srujana |
| M10 | `api.v_indicators`, `api.v_indicator_values` views + `dashboard_panel` rows for at least 4 panels: (a) historical LUS trend, (b) RoR computerised vs map-linked (AP vs India), (c) SVAMITVA stage funnel AP vs India, (d) field audit observations card | Srujana |
| M11 | Data dictionary (`docs/data_dictionary.md`) | Srujana |
| M12 | `geo_unit`/`geo_alias` loaded (13 districts) + `api.v_geo_boundaries` + `geo_choropleth_cache` backing E14, E15 | Alekhya |
| M13 | `wms_layer` rows (3 Bhuvan AP LULC epochs) + `api.v_lulc_zonal` + `lulc_agreement` (OA, QD, AD) + LU/LC crosswalk, backing E16–E18 | Alekhya |
| M14 | C5 backtest + model selection vs persistence baseline, Python routers E19–E21, banner, horizon cap | Gowthami |
| M15 | Model card (data, features, metrics, limitations, disclaimer) | Gowthami |
| M16 | Node.js backend: all Node routes (E1–E7, E11–E18), proxy to `ai`, response validation against the contract, envelope, CORS; `api_contract.yaml` ownership; Prism mocks | Ria |
| M17 | Next.js app shell + pages: Overview ("Final dashboard", the 4-panel layout in the capstone PDF), Repository, Research Assistant, Dashboard, Map | Ria |
| M18 | `docker compose up --build` brings up the whole stack with seeded data; Playwright smoke test; integration checklist | Ria |
| M19 | Python AI service shell (`ai/`: FastAPI app, envelope helper, `/health`, Dockerfile, model download at build) | Vasu |
| M20 | Projection page in the Next.js app (chart with intervals, scenario inputs, non-dismissable banner, backtest card), built inside Ria's app shell | Gowthami |

### SHOULD

| ID | Item | Owner |
|---|---|---|
| S1 | E7 upload with PII scan | Sawan |
| S2 | LULC zonal stats for all 13 districts | Sawan |
| S3 | E10 related documents (dashboard panel 4) | Vasu |
| S4 | Hybrid retrieval (BM25 sparse + dense) and reranker | Vasu |
| S5 | Streaming answer (SSE) for `/search/ask` | Vasu |
| S6 | Documents #17–18 indexed | Sawan |
| S7 | Mandal-level boundaries layer | Alekhya |
| S8 | Rainfall-normal confounder context panel + EDA notebook | Alekhya |
| S9 | Land-cover (Esri built-area) series beside LUS projection | Gowthami |
| S10 | Indicator values exportable as CSV with metadata header | Srujana |

### COULD

| ID | Item | Owner |
|---|---|---|
| K1 | Agent router (LangGraph) choosing between search, indicators and projection tools | Vasu (with Sawan for the DB tool) |
| K2 | Descriptive before/after view around a dated policy, e.g. AP resurvey launch, with confounder list and "descriptive, not causal" label | Alekhya |
| K3 | PWA manifest + offline shell for the Next.js app | Gowthami |
| K4 | Role views (official / researcher / public) | Ria |

### Explicitly NOT in the prototype
- Any state other than AP. Any individual RoR, owner, parcel or survey-number data. Any land-record verification.
- Causal policy-impact estimates. "Land acquisition processing time" simulation (no data in the workspace; see README open questions).
- Telugu documents or Telugu QA (no Telugu test set exists, G5). Court/dispute statistics (the NJDG file is broken).
- Training our own LULC classifier. Downloading or redistributing Bhuvan tiles. 2022/2026 district polygons (not in the workspace).
- Auth, multi-tenant use, production hosting, Power BI, native Android app.

---

## 8. Coverage of the evaluation rubric

**No rubric, marking scheme or demo-format file exists in the workspace** (searched all of `D:\Capstone`; see README). The criteria below are derived from the capstone PDF objectives 1–6, the "Final Dashboard (Example Output)" figure, the topic form outcomes 1–4, and the guardrails in the brief. They should be replaced with the official rubric when it is received.

| Rubric line (derived) | Source of the line | Design coverage | Deliverable(s) |
|---|---|---|---|
| E-1 Centralised repository with metadata and source references | PDF objective 1; outcome 1 | C1 catalogue (§3), provenance fields, document validity metadata | M1, M2, M3 (Sawan); Repository page (Ria) |
| E-2 Data analysis and visualisation of land use and trends | PDF objective 2; dashboard panel 1 "Historical Analysis" | C3 LUS trend panel and state comparison | M9, M10 (Srujana) |
| E-3 Governance and policy-performance indicators | PDF objective 2 ("policy performance"), source A (DILRMP) | DILRMP and SVAMITVA panels with definitions and dates (G1, G3, G4) | M10, M11 (Srujana) |
| E-4 AI search and recommendation with source-based answers | PDF objective 3; outcome 2; dashboard panel 4 | C2 RAG + citations + related documents | M6, M7, S3 (Vasu) |
| E-5 Reliability of AI answers (hallucination control) | Brief guardrails; review G5/R3–R5 | Citation check, abstention, test-set metrics | M7, M8 (Vasu) |
| E-6 Interactive GIS visualisation | PDF objective 5; dashboard panel 3 "Interactive Map" | Choropleth + Bhuvan LULC layers + district drawer | M12, M13 (Alekhya); Map page (Ria) |
| E-7 Map validity (accuracy + QD/AD) | Brief guardrails; review G7/R8 | Agreement card with OA, QD, AD | M4 (Sawan), M13 (Alekhya) |
| E-8 ML trend prediction with evaluation | PDF ML module; dashboard panel 2 "Future Estimates (ML)" | Backtested projection with intervals | M14, M15, M20 (Gowthami) |
| E-9 Policy support / simulation, labelled as estimates | PDF objectives 4 and 6 | Scenario input in E20 + banner; confounder context (S8) | M14 (Gowthami), S8 (Alekhya) |
| E-10 Evidence-based caution (definitions, dates, not causal) | PDF objective 4 ("must account for other factors"); review G4/G8 | Indicator metadata enforcement, banner, audit separation | M10 (Srujana), M14 (Gowthami) |
| E-11 Privacy and responsible data use | Brief ("no personal identifiers"); PDF note on DILRMP/Census; review G9/R10 | PII gate, allow-list, minimisation | M5 (Sawan) |
| E-12 Working integrated system and architecture | PDF architecture diagram | Single compose stack, Node backend + Python AI service, contract-first API | M16, M17, M18 (Ria), M19 (Vasu) |
| E-13 Use of the six named external sources | PDF "External data sources" A–F | A DILRMP (C3), B Bhuvan (C4), C DES LUS (C3/C5), D OGD (C3 wasteland), E Census (C3 context), F DoLR/NGDRS (C2 corpus #7–12) | M1, M9, M13 |
| E-14 Demo quality (7–10 min) | Assumed | Demo script in `docs/team_overview.md` | M18 (Ria) |
