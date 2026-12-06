# Person 6

## 1. Name and role
**Sawan**: AI/ML engineer, data collection lead for documents and geospatial sources, and owner of the **C1 repository** and the data-processing backbone.

## 2. What they are responsible for
- The C1 catalogue: the `source`, `dataset` and `document` tables, provenance (sha256, retrieved_at, licence, as_of), and the FastAPI router **`routers/repository.py`** (E2-E7).
- File storage (`storage/documents/`, `storage/quarantine/`).
- The document pipeline for the RAG corpus: PDF → text → OCR'd pages → section-aware chunks, plus `documents_manifest.csv` with **legal validity metadata** (R5).
- LULC raster ingestion: Esri-IO zonal stats 2017–2023 and a WorldCover 2021 agreement sample.
- The **PII gate**: ingest allow-list, scanner module, wired into the E7 upload router.
- The data quality report and the `seed` container.
- MUST items owned: M1, M2, M3, M4, M5. SHOULD: S1, S2, S6.

## 3. What they will work on

| # | Task | Description | Inputs | Outputs |
|---|---|---|---|---|
| 1 | Catalogue schema + allow-list | Migration for `source`, `dataset`, `document`, `chunk` and `upload_scan`, with NOT NULL on licence, as_of_date and sha256. `pipelines/c1_ingest/allowlist.yaml` lists every file allowed into the platform. The exclusion list is the 4 OGD Water Bodies files, the NJDG 404 HTML, `lus_state_2022.*`, and the duplicate copies in `Raw_Datasets/04_` and `05_`. | `dataset_evaluation/03_scores_summary.csv`, `08_gaps_and_next_steps.md` | `db/migrations/001_catalogue.sql`; allow-list |
| 2 | Ingest + provenance | `pipelines/c1_ingest/ingest.py` copies each allow-listed file into `data/raw/` (read-only source: `PROJECT/Datasets`), computes sha256, and writes `dataset` / `document` rows. Rows use `sources.yaml` from Srujana and source info from the vintage manifest. Unknown licences are set to `to-verify`, never left blank. | `PROJECT/Datasets/**`; `dataset_vintage_manifest.json`; Srujana's `sources.yaml` | Catalogue rows; `data/raw/` |
| 3 | PII scanner (M5) | Shared Python module `api/app/services/ingest/pii.py`: Aadhaar (12 digits passing a Verhoeff check), PAN, Indian mobile, email, and "S/o, W/o, D/o + capitalised name" patterns, over extracted text and CSV cells. Ingest blocks any hit (`pii_status=blocked`). The E7 upload router calls the same module. | Task 2 | `services/ingest/pii.py`; pytest with synthetic fixtures |
| 4 | Documents manifest | `documents_manifest.csv` for the 18 corpus documents (`docs/system_design.md` §4.2). For each: `doc_id`, title, doc_type, jurisdiction, year, `effective_from`, `legal_status`, `status_checked_on`, source URL, licence, `corpus_tier`. Check the status of each Act on India Code and record the date checked. | PDFs; India Code / DoLR pages | `data/processed/c1/documents_manifest.csv` |
| 5 | Text extraction + OCR | PyMuPDF page text. Pages with < 50 chars of text are rendered and OCR'd with Tesseract (eng), with `is_ocr=true`. Known OCR pages: assigned lands pp. 16–31, NALA pp. 7–12, pattadar passbooks pp. 13–15, plus image pages in the DILRMP / SVAMITVA guidelines. Strip repeating headers and footers (`latestlaws.com`, gazette boilerplate). Fix the World Bank document title. | 16 MUST PDFs (+2 SHOULD) | `data/processed/c1/text/{doc_id}.jsonl` (one line per page) |
| 6 | Section-aware chunking (M3) | Statutes: split on headings (`^\d+[A-Z]?\.\s`, `CHAPTER`, `SCHEDULE`, provisos kept with their section) and build `section_path` (e.g. "Chapter II > s.4 > (2)"). Guidelines and research: 350–500 tokens with 15% overlap, respecting headings. Keep page_start / page_end. | Task 5 | `data/processed/chunks/chunks.jsonl`; `chunk` table rows |
| 7 | Repository router + storage (M2) | `routers/repository.py` + `services/repository.py` implementing E2-E6 over the catalogue tables, with response shapes equal to the contract `Dataset` / `Document` schemas. `storage/documents/{doc_id}.pdf` layout. `storage/quarantine/` for uploads. | Tasks 2, 4 | router + service; storage layout doc |
| 8 | LULC ingestion (M4) | Adapt `sih26019/pipeline/phaseD_lulc/lulc_zonal_stats.py` to AP: STAC `io-lulc-annual-v02` for 2017–2023, clipped to the 4 focus districts (Krishna 547, Visakhapatnam 544, Anantapur 553, East Godavari 545); pixel counts → km² per class via Alekhya's crosswalk. Also fetch `esa-worldcover` 2021, and draw a stratified random sample (500 pixels per Esri class stratum per district) recording both products' classes and the stratum areas. SHOULD (S2): all 13 districts. | `geo_unit` (Alekhya); Planetary Computer STAC (free, CC BY 4.0) | `data/processed/lulc/lulc_zonal.parquet`, `agreement_samples.parquet`; `lulc_zonal` rows |
| 9 | Seed container | `python -m pipelines.seed`: apply migrations and views, load all `data/processed/` artefacts, and trigger `c2_index` if the Qdrant collection is empty. Idempotent. Used by Ria's compose. | All processed artefacts | `pipelines/seed.py`; seed Dockerfile |
| 10 | Data quality report | For each dataset: rows, coverage, nulls, anomalies found (e.g. the 0.564× pre-2014 LUS scaling, Telangana rows in the Census and rainfall files, Visakhapatanam typo, multi-parent 2022 carve-outs), cleaning applied and assumptions. | All tasks | `docs/data_quality_report.md` |
| 11 | SHOULD: upload support (S1) | Implement the E7 router: save to `storage/quarantine/`, run the PII scan, then accept (move file, insert a `dataset` row with the uploader-supplied licence and as_of) or reject (delete file, return hits). | Task 3 | tested E7 flow |

## 4. Requirements
**Functional**
- E2-E7 are implemented in your FastAPI router using `envelope()`; responses must validate against the contract examples in CI (Ria's harness).
- The PII scan returns a decision within 10 s for a 20-page PDF.
- All pipelines can be re-run and are idempotent. Raw inputs are never modified.

**Data**
- Every catalogue row has a licence (or `to-verify`), as_of + as_of_basis, retrieved_at and sha256.
- No file outside the allow-list is ingested. No personal identifiers are present anywhere in `data/` or `storage/` (the scanner runs over everything in CI).
- OCR'd chunks are flagged.

**Quality bar**
- 16/16 MUST documents produce chunks.
- 0 chunks are empty or shorter than 50 chars.
- `section_path` is filled for ≥ 90% of statute chunks.
- Random spot-check: 20 chunks match the PDF page text.
- Zonal areas per district sum to the district polygon area within 2%.

## 5. What they provide to others and what they need from others
**Provides**
- `routers/repository.py` (E2-E7) + `storage/documents/` -> Ria (mounts; frontend consumes).
- `services/ingest/pii.py` -> used inside your own E7 router.
- `chunks.jsonl` + `documents_manifest.csv` / `document` table → Vasu (C2 index, citation metadata).
- `lulc_zonal.parquet`, `agreement_samples.parquet` → Alekhya (E17, E18).
- `dataset_id`s → Srujana (indicator provenance).
- Seed container → Ria (compose).
- `docs/data_quality_report.md` → everyone.

**Needs**
- **Srujana:** `sources.yaml` for tabular sources.
- **Alekhya:** `geo_unit` polygons and the class crosswalk (before task 8).
- **Ria:** the FastAPI app shell to mount `routers/repository.py`.
- **Ria:** the compose service definition for `seed`.

## 6. Deliverables
**D1. Catalogue + repository views (M1, M2)**
- [ ] Every allow-listed file is catalogued with licence, as_of, sha256 and retrieved_at; excluded files are absent.
- [ ] E2-E6 pass contract validation on seeded data.

**D2. Document corpus (M3, S6)**
- [ ] `documents_manifest.csv` has legal status and `status_checked_on` for all 18 documents.
- [ ] `chunks.jsonl` meets the quality bar; OCR pages are flagged.

**D3. LULC ingestion (M4, S2)**
- [ ] Zonal stats 2017–2023 for the 4 focus districts (13 as SHOULD).
- [ ] Agreement sample with stratum areas is ready for Alekhya.
- [ ] Attribution "Esri / Impact Observatory, ESA WorldCover, CC BY 4.0" is recorded.

**D4. PII gate (M5, S1)**
- [ ] The scanner blocks all synthetic fixtures and passes the clean corpus.
- [ ] The scanner is wired into E7; the allow-list is enforced.

**D5. Seed + data quality report**
- [ ] `seed` loads everything idempotently from a clean database.
- [ ] `docs/data_quality_report.md` covers every ingested dataset.
