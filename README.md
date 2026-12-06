# BhuVistara Prototype: Design Package

Design and team split for the capstone prototype "National Digital Platform for Research, Policy Innovation and Evidence-Based Land Governance" (SIH26019, Andhra Pradesh). Prepared 3 Dec 2026. Prototype code for C1 (repository), C2 (RAG search) and C5 (projection) now lives in [`Project/`](Project/AGENTS.md) (run and test commands in `Project/AGENTS.md`); C3, C4 and the frontend are not implemented yet.

## File guide

| File | Content |
|---|---|
| [`docs/system_design.md`](docs/system_design.md) | Architecture diagram, tech stack, data model, dataset → component mapping and cleaning, API summary + examples, guardrails, MUST/SHOULD/COULD scope, rubric coverage |
| [`api_contract.yaml`](api_contract.yaml) | OpenAPI 3.0.3 contract: 21 operations, each with `x-provider` and `x-consumers`. Validated with `openapi-spec-validator`. Mock it with `npx @stoplight/prism-cli mock api_contract.yaml` |
| [`docs/team/person_1.md`](docs/team/person_1.md) | Ria: FastAPI app shell, Next.js frontend, integration and QA lead |
| [`docs/team/person_2.md`](docs/team/person_2.md) | Srujana: C3 governance dashboard, tabular data |
| [`docs/team/person_3.md`](docs/team/person_3.md) | Alekhya: C4 GIS map, crosswalk, agreement metrics |
| [`docs/team/person_4.md`](docs/team/person_4.md) | Gowthami: C5 projection, Projection page, PWA |
| [`docs/team/person_5.md`](docs/team/person_5.md) | Vasu: C2 RAG search (`routers/search.py`, `services/rag/`) |
| [`docs/team/person_6.md`](docs/team/person_6.md) | Sawan: C1 repository, documents, LULC ingestion, PII gate |
| [`docs/team_overview.md`](docs/team_overview.md) | Team table, dependency diagram, repo structure, branch rules, single run command, integration checklist, demo script |
| [`README.md`](README.md) | This file |

Inputs read: `Details/` (capstone PDF incl. architecture and example-dashboard figures, team role profiles, topic form), `PROJECT/Datasets/` (datasets, `dataset_evaluation/` reports, `IMPORTANT_INFO.md`, `README_DATASET_SUMMARY.md`, `sih26019/` pipeline and schema), `Research_paper/` (review paper `main.tex`: gap matrix G1–G9, design considerations R1–R10; figure data), `Reports/` (dataset classification chat export, review protocol, draft report OCR).

## Missing inputs
1. **No evaluation rubric, marking scheme or demo-format file** exists anywhere in `D:\Capstone`. `Reports/Gemini_report.pdf` is a review protocol, not a rubric. The rubric lines in `docs/system_design.md` §8 are **derived** from the capstone PDF objectives, the example dashboard and the topic-form outcomes. Replace them when the official rubric arrives.
2. **No local LULC raster or vector.** C4/C5 therefore use Bhuvan WMS (display only) and Esri-IO / ESA WorldCover via the free Planetary Computer STAC (CC BY 4.0), fetched by a pipeline.
3. **No 2022 (26-district) or 2026 (28-district) AP polygons.** The map uses the 13-district (2014) epoch.
4. **No land-dispute data.** `njdg_district_civil_pendency.csv` is an HTML 404 page, so dispute panels are out of scope.
5. **No AP-level registration data.** NGDRS `physical-progress-report.xlsx` has no Andhra Pradesh row.
6. **Three AP Acts** (assigned lands, NALA, pattadar passbooks) exist only in `Raw_Datasets/04_...`, not in `Datasets_Separated/`, and need partial OCR.
7. **No Telugu documents or Telugu evaluation set.**
8. **No data for the "land acquisition processing time" simulation** example in the capstone PDF.

## Assumptions (simplest option chosen)
1. **Language split (user instruction, revised 6 Dec 2026):** the whole backend is **Python + FastAPI** — one process, one router per component, covering C1/C3/C4 endpoints, C2 RAG, C5 ML and the PII scanner. Offline data pipelines are Python batch jobs. Only the browser UI is JavaScript (Next.js/React).
2. **Each owner writes their own FastAPI router and services** (`api/app/routers/*.py`). Ria owns only the app shell (`main.py`, envelope, `/health`, Dockerfile), the contract, the frontend and integration. This distributes the backend work across the team instead of concentrating it in one person.
3. **Plotly instead of Power BI.** Panels are Plotly JSON built in Python and rendered by `react-plotly.js`. This avoids Power BI licensing and embedding, and Srujana and Alekhya list Plotly.
4. **Qdrant**, not pgvector (`sih26019/db/schema.sql` uses pgvector). Qdrant is in Vasu's profile and experience.
5. **LLM = Gemini API by default** (configurable; OpenAI as alternative). An API key is required at demo time. **Embeddings and NLI run locally.**
6. **No auth.** The demo is public and read-only; role views are COULD.
7. **Scope:**
   - AP only.
   - 13-district map.
   - **4 focus districts** for LULC and projection detail: Krishna, Visakhapatnam, Anantapur, East Godavari.
   - **18 RAG documents**: 16 MUST + 2 SHOULD.
8. **LUS served from 2014 only.** Pre-2014 rows are scaled by 0.564× (documented in `dataset_evaluation/04_coverage_summary.md`).
9. **2022–23 LUS is not rolled up to the 13 parent districts.** This **corrects** `dataset_evaluation/07_demo_readiness.md`, which proposes the roll-up. Per `05_district_name_harmonization.csv`, 8 of the 26 districts were carved from two parents (e.g. Bapatla from Guntur + Prakasam), so a single-parent roll-up misallocates area. 2022–23 is shown at state level and in 26-district tables only.
10. **DILRMP "2022" files are treated as a live MIS snapshot.** They report 28 AP districts (a 2026 vintage), so `as_of` = retrieval date 2026-12-01 with `as_of_basis = retrieved`.
11. **Missing values stay NULL.** For example, West Godavari 2022–23 forests is shown as "not reported", not filled with 0 as one evaluation note suggests.
12. **Map agreement is measured between two satellite products** (Esri-IO vs ESA WorldCover 2021), not against field reference data. It is labelled accordingly.
13. **Unknown licences are recorded as `to-verify`**, never left blank.
14. Census religion/caste columns and the DILRMP Aadhaar-linkage column are not displayed (data minimisation). They are aggregates, not personal data.
15. **Design files are organized under `docs/`** (`docs/system_design.md`, `docs/team_overview.md`, and `docs/team/person_*.md`), while `README.md` and `api_contract.yaml` sit at the repository root.

## Open questions
1. Official rubric and demo format (duration, live vs recorded, who presents)? This affects `docs/system_design.md` §8 and the demo script.
2. Publication date of the DILRMP MIS snapshot (to replace `as_of_basis = retrieved`).
3. Licences to confirm: DES/NDAP LUS extract, the AP boundary files (origin not documented in the workspace), the ICRISAT/Kaggle-derived Census CSV, DILRMP MIS terms, the LBSNAA and World Bank reports, and Bhuvan WMS terms for an academic demo.
4. Current legal status of each AP Act (amendments after the PDF versions). `status_checked_on` must be filled from India Code before the demo.
5. Which LLM API key and quota the team can use on demo day, and whether the venue has internet (Bhuvan WMS and the LLM need it; screenshots are the fallback).
6. Is the capstone PDF's policy-simulation example (land-acquisition processing time) expected? If yes, a data source is needed; currently only the LUS scenario slider is in scope.
7. Should land disputes be in scope? It would need a clean NJDG export.
8. Ria carries the widest surface (app shell + frontend + integration). If the timeline is tight, the first item to drop is the SHOULD upload flow (E7). Second is role views (K4).

## Final check (performed 3 Dec 2026)
- **Every MUST item has exactly one owner:**
  - M1–M5 Sawan
  - M6–M8 Vasu
  - M9–M11 Srujana
  - M12–M13 Alekhya
  - M14–M15 Gowthami
  - M16–M18 Ria
- **Every component has one owner:** C1 Sawan, C2 Vasu, C3 Srujana, C4 Alekhya, C5 Gowthami; API shell, frontend and integration Ria.
- **Every API endpoint has a provider and a consumer:** a script over `api_contract.yaml` asserts that all 21 operations have `x-provider` and `x-consumers`, and the spec passes `openapi-spec-validator`. `docs/system_design.md` §5 lists E1–E21 with the same providers and consumers.
- **Every derived rubric line maps to a deliverable:** E-1…E-14 in `docs/system_design.md` §8 each cite MUST/SHOULD items with an owner, and the demo script in `docs/team_overview.md` §5 covers every rubric line.
