# Data dictionary

All prototype runtime artefacts are file-backed under `data/processed/`; the SQL migrations document the production schema of record but are not executed.

## C1 catalogue

- `c1/sources.json`: source registry (`source_id`, publisher, licence).
- `c1/datasets.json`: one row per catalogued dataset file (`dataset_id`, source, hash, format, rows, as-of metadata, PII status, quality flags, component tags).
- `c1/documents.json`: legal/document manifest enriched with sha256, page counts and OCR page counts.
- `chunks/chunks.jsonl`: retrieval chunks (`chunk_id`, `doc_id`, text, pages, OCR flag, section path).
- `c1/rag_log.jsonl` is not a C1 artefact; see C2 below.
- `c1/upload_scan.jsonl`: upload scan outcomes; filenames are stored as hashes, never user identifiers.

## C3 indicators

- `c3/indicator.csv`: indicator registry. Required display metadata are `indicator_id`, `name`, `definition`, `unit`, `category`, `source_id`, plus numerator/denominator, frequency, caveat, `not_comparable_with`, gaps, mappability and latest as-of.
- `c3/indicator_value.parquet`: long values (`indicator_id`, `geo_id`, `period_label`, period bounds, `as_of_date`, `as_of_basis`, nullable `value`, `value_status`, note, vintage). NULL means not reported and is not zero-filled.
- `c3/lus_clean.parquet`: cleaned LUS input rows, year >= 2014, with geo IDs and vintage labels. 2022–23 rows are table-only (`AP-T-*`) and are not rolled up to 2011 parents.
- `data/cleaned Datasets/`: team-cleaned inputs read by `pipelines/c3_etl/etl.py` and catalogued in C1 (`ds_cleaned_*`):
  - `cleaned_survey.csv`, `cleaned_ror.csv`, `dilrmp_mrr_cleaned.csv`: AP and India DILRMP survey, Modern Record Room and female land-owner share indicators (India = sum over listed States/UTs). `cleaned_ror` `ror_linked_*` columns are not used (they contradict the DILRMP map-linkage figures); Aadhaar columns are never emitted.
  - `forest_cover_isfr2019_state_cleaned.xlsx`: `forest_cover_isfr2019_pct`, canopy-based, not comparable with DES forest land use.
  - `india_land_indicators_processed.xlsx`: `wb_*` national World Bank series, 2001-2024.
  - `ap_icrisat_dld_processed.xlsx`: `icrisat_ap_*` crop area and yield, state sums over 11 districts at 1966 boundaries, 1966-2017, never mapped to the 13 districts.
  - Present but not used: `cleaned_modernization.csv` (identical to the DILRMP RoR summary already used), `cleaned_sro.csv`, the DILRMP aadhaar/ercms/maps files, bhuvan, OGD catalogue and `sih26019_state_master_integrated.csv`.
- `c3/cleaning_log.md`: deterministic cleaning decisions and unfound values (none in the current run).

## C4 geography and land cover

- `c4/geo_unit.geojson`: full-resolution 2011 parent district geometries.
- `c4/geo_unit_web.geojson`: simplified district web payload (`AP-D-*`, vintage `2014-13dist`, spherical area method documented in pipeline output).
- `c4/mandals_web.geojson`: simplified mandals (`AP-M-*`) with parent district geo IDs.
- `c4/geo_alias.csv`: district aliases and parent-vintage mappings.
- `c4/crosswalk.csv`: crosswalk among DES nine-fold land use, Esri/ESA land cover, and Bhuvan themes where available. `relation` is exact/partial/none; DES rows are always partial because land use is not land cover.
- `c4/wms_layers.json`: external Bhuvan WMS registry. Layers are referenced, not redistributed.
- `c4/lulc_agreement.json`: inter-product agreement when agreement samples exist; `reference_is_ground_truth=false`.
- `lulc/lulc_zonal.parquet`: satellite zonal rows (`geo_id`, product, year, harmonised class, area/share, effective resolution).
- `lulc/agreement_samples.parquet`: stratified sample rows used for agreement.

## C5 projections

- `c5/train.parquet`: annual training shares and reporting area by geo.
- `c5/backtest_metric.csv`: rolling-origin error/coverage/QD/AD metrics.
- `c5/models.json`: selected model metadata and model-card link.
- `c5/projection_run.json`, `c5/projection_value.csv`: precomputed baseline runs.
- `c5/model_fit_cache.csv`: cached fitted values used for interactive explicit model choices.

## Logs

- `c2/rag_log.jsonl`: aggregate question text and retrieval/answer outcome; no user identifiers.
- `c1/upload_scan.jsonl`: upload acceptance/rejection and PII hit types/counts; filenames are hashed.

## E12 CSV export note

The authoritative contract does not define `text/csv` for `/indicators/{indicator_id}/values`; JSON rows therefore remain the export source. A frontend CSV export should use columns: `indicator_id`, `indicator_name`, `definition`, `unit`, `geo_id`, `period_label`, `period_start`, `period_end`, `as_of_date`, `as_of_basis`, `value`, `value_status`, `note`, `vintage_epoch`, `source_id`, `dataset_id`. The service retains all of these fields or joins them from `indicator.csv` without forcing NULLs to zero.
