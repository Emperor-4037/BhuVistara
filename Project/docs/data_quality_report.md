# Data quality report

Generated from the catalogued files. Counts are file-level; component-specific cleaning is listed afterwards.

| dataset_id | format | rows | null cells | coverage |
|---|---:|---:|---:|---|
| `ds_ap_nine_fold_lus_clean` | csv | 364 | 2 | 20 columns; AP district years 1998-2023; served 2014-2023 |
| `ds_india_nine_fold_lus_1998_2023` | csv | 15456 | 10821 | 19 columns; AP district years 1998-2023; served 2014-2023 |
| `ds_dilrmp_aadhaar_2022` | xlsx | 46 | 166 | first sheet |
| `ds_dilrmp_ercms_2022` | xlsx | 47 | 163 | first sheet |
| `ds_dilrmp_maps_2022` | xlsx | 47 | 284 | first sheet |
| `ds_dilrmp_mrr_2022` | xlsx | 45 | 63 | first sheet |
| `ds_dilrmp_ror_2022_csv` | csv | 37 | 0 | 9 columns |
| `ds_dilrmp_ror_2022_xlsx` | xlsx | 46 | 215 | first sheet |
| `ds_dilrmp_sro_2022` | xlsx | 45 | 214 | first sheet |
| `ds_dilrmp_survey_2022` | xlsx | 45 | 92 | first sheet |
| `ds_dilrmp_ulpin_2022` | xlsx | 36 | 0 | first sheet |
| `ds_dilrmp_state_dashboard_snapshot` | csv | 36 | 1260 | 77 columns |
| `ds_ap_wasteland_area_districts` | csv | 14 | 0 | 4 columns |
| `ds_ap_census_2011_districts` | csv | 23 | 0 | 118 columns; Census 2011 district context |
| `ds_ap_rainfall_normals` | csv | 23 | 0 | 19 columns; rainfall normals context |
| `ds_ap_districts_13_2011_geojson` | geojson | 13 |  | 13 district polygons; 2011 geometry vintage |
| `ds_ap_districts_13_2011_parquet` | parquet | 13 | 0 | 5 columns; 2011 geometry vintage |
| `ds_ap_districts_2011` | parquet | 23 | 0 | 109 columns; 2011 geometry vintage |
| `ds_ap_mandals_2011` | parquet | 670 | 0 | 17 columns; 2011 geometry vintage |
| `ds_districts_2011` | parquet | 641 | 0 | 7 columns |
| `ds_states_2011` | parquet | 36 | 0 | 3 columns |
| `ds_05_district_name_harmonization` | csv | 65 | 29 | 11 columns |
| `ds_06_taxonomy_mapping` | csv | 11 | 31 | 10 columns |
| `ds_bhuvan_layers_catalog` | csv | 3265 | 3265 | 9 columns |
| `ds_fig1_data` | csv | 25 | 5 | 7 columns |
| `ds_authors_calculations` | csv | 23 | 0 | 5 columns |

## Anomalies and cleaning decisions

- **Pre-2014 LUS scaling:** 1998-2013 rows use a different 0.564x scaling after state bifurcation and are not comparable. All downstream indicator/projection use starts in 2014.
- **Visakhapatanam typo:** LUS uses `Visakhapatanam`; it is harmonised to Census/boundary spelling `Visakhapatnam`.
- **Kadapa / Nellore naming:** `Kadapa` is mapped to `Y.S.R.` and `Spsr Nellore` to `Sri Potti Sriramulu Nellore` for the 2011 parent geography.
- **Telangana rows:** Census and rainfall files contain Telangana districts; downstream context use filters to the 13 AP parent districts.
- **2022 multi-parent carve-outs:** eight 2022 districts were carved from more than one parent (for example Bapatla from Guntur and Prakasam), so 2022-2023 values are not rolled up to the 13 parents.
- **West Godavari forest NaN:** 2022-23 missing forest values remain missing; they are not filled with zero.
- **DILRMP vintage:** despite `2022` filenames, the dashboard snapshot reports a later live MIS vintage. `as_of_date` is 2026-12-01 with basis `retrieved` until the publisher date is confirmed.
- **Aadhaar-linkage field:** aggregate DILRMP linkage metrics are catalogued but excluded from display by data-minimisation policy.
- **Water Bodies/NJDG/lus_state exclusions:** the four OGD Water Bodies files, NJDG 404 HTML and rejected `lus_state_2022` extracts are in the allowlist exclusion list and are not ingested.
- **Duplicate raw copies:** duplicate SHA-256 copies under `Raw_Datasets/04` and `Raw_Datasets/05` are deduplicated in favour of the separated checklist copies.
- **OCR:** 95 pages were OCR-readable and are flagged in document/chunk metadata; blank/image pages whose OCR yielded under 50 characters are skipped.
- **PII scan:** final ingest completed with zero blocking Aadhaar/PAN/relation-name hits and zero non-blocking email/mobile review flags. Decimal measurements are treated as measurements, not embedded identifiers.

## C3/C4 update (backend integration phase)

- C3 indicator registry: 30 indicators; 1,334 indicator-value rows after adding India LUS context.
- No source value requested for the C3 build was missing. ASCI village endpoint values 88% and 51% were parsed from the authors' documented `88-51` formula, not independently imputed.
- The 2021/2022/2023 state reporting area is 16,296,690 ha in all three years.
- Nine-fold component sums pass within 5 ha for rows in `lus_clean.parquet` under the source table's treatment of blank cells.
- 13/13 Census, rainfall, wasteland and 2014–2021 LUS parent districts join to geo IDs.
- West Godavari 2022–23 forest values remain NULL.
- Bhuvan WMS GetMap smoke tests returned HTTP 200 image/png for `AP_LULC50K_0506`, `AP_LULC50K_1112`, `AP_LULC50K_1516`, `AP_WL50K_0809`, and `AP_WL50K_1516` (status evidence in `wms_getmap_status.json`).
- Real Esri zonal extraction succeeded for the four focus districts at 100 m effective resolution; area totals are within 0.64% of polygon area. Esri/ESA agreement sampling completed on the bounded retry for all four focus districts (200 points per Esri class per district, 1,200 candidates each; 4,757 valid pairs; see `docs/c4_lulc_methods.md`). The earlier failed attempt is recorded in `lulc_sample_run.log`.
