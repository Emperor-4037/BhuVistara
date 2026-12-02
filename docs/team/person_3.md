# Person 3

## 1. Name and role
**Alekhya**: Data scientist for analytics and GIS, and owner of the **C4 GIS map**.

## 2. What they are responsible for
- Administrative geography: `geo_unit` and `geo_alias` (13 districts; mandals as SHOULD), and the simplified web geometry.
- Choropleth logic: class breaks and legends precomputed into `geo_choropleth_cache`.
- LULC layers:
  - the Bhuvan WMS registry (3 AP LULC epochs);
  - the Esri-IO zonal view;
  - the **land-use / land-cover crosswalk** (G6, R7);
  - the **accuracy + quantity/allocation disagreement** metrics (G7, R8), computed from Sawan's samples.
- SHOULD: rainfall confounder context panel and EDA notebook. COULD: descriptive before/after view.
- MUST items owned: M12, M13. SHOULD: S7, S8. COULD: K2.

## 3. What they will work on

| # | Task | Description | Inputs | Outputs |
|---|---|---|---|---|
| 1 | Geo backbone | Load the 13 district polygons into `geo_unit`. `geo_id = AP-D-<dtcode11>`; state is `AP-S-28`. `vintage_epoch='2014-13dist'`; store `area_sqkm`. Store a simplified geometry (about 50 m) for the web. Load `geo_alias` from the harmonisation table; this covers 26-district and 2026 names for tables, linked by `parent_geo_id` only where there is a single parent. | `03_AP_Boundaries/ap_districts_13_2011.parquet`; `dataset_evaluation/05_district_name_harmonization.csv` | `db/migrations/002_geo.sql`; `pipelines/c4_geo/load_geo.py`; `api.v_geo_boundaries` |
| 2 | Crosswalk | Curate `lulc_class_crosswalk`: DES nine-fold ↔ Esri-IO 9 classes ↔ WorldCover 11 classes ↔ Bhuvan LULC themes, each with relation `exact/partial/none` and a note. Define the 6 harmonised classes used for agreement (water, trees, crops, built, bare, rangeland/other). | `dataset_evaluation/06_taxonomy_mapping.csv`; product class docs | `data/processed/c4/crosswalk.csv` + table |
| 3 | WMS registry | `wms_layer` rows for `AP_LULC50K_0506`, `AP_LULC50K_1112`, `AP_LULC50K_1516` (and optionally `AP_WL50K_0809`), with bbox, attribution "NRSC/ISRO Bhuvan", and the access note "online view only; conditions depend on the dataset". Manually check each layer renders with a WMS GetMap. | `bhuvan_layers_catalog.csv`, WMS capabilities XML | `wms_layer` rows; screenshot evidence |
| 4 | Zonal view | Create `api.v_lulc_zonal` over Sawan's `lulc_zonal` (area km² + share per harmonised class), carrying a crosswalk note. | `lulc_zonal.parquet` (Sawan) | `db/views/geo.sql` |
| 5 | Agreement metrics | `pipelines/c4_geo/agreement.py`. From the stratified sample, build the confusion matrix per focus district and weight it by stratum area to get *p_ij*. Compute overall agreement Σp_ii, quantity disagreement Q = ½Σ\|p_+j − p_j+\|, and allocation disagreement A = (1 − Σp_ii) − Q, plus per-class user/producer agreement. Write `lulc_agreement` with `reference_is_ground_truth=false`. | `agreement_samples.parquet` (Sawan); crosswalk | `lulc_agreement` rows; pytest on a hand-computed 3×3 matrix |
| 6 | Choropleth cache | For every indicator with `mappable=true` and each available period: join `indicator_value` to `geo_unit`, compute quantile (default) and equal-interval breaks (5 classes), and assign a class per district. Write `geo_choropleth_cache`. Never mix vintages: 26-district values are not mapped. | `indicator_value` (Srujana); `geo_unit` | `pipelines/c4_geo/build_choropleth.py`; cache rows |
| 7 | LU ≠ LC check | A test asserting that no panel or choropleth mixes DES land-use and land-cover values, and that every comparison shows the crosswalk relation. | Registry; crosswalk | pytest |
| 8 | SHOULD: mandals | Load 670 mandals (`level=mandal`, parent = district) with simplified geometry. Census 2011 population density is context only. | `ap_mandals_2011.parquet` | `geo_unit` rows; E14 `level=mandal` works |
| 9 | SHOULD: rainfall context + EDA | `rainfall_context` panel (annual normal rainfall by district, labelled as a confounder context) and a `state_comparison` visual panel, both with Srujana's builder conventions. EDA notebook on LUS change vs rainfall, documenting confounders (rainfall, the 2014 bifurcation, 2022 reorganisation, reporting-area changes). | (R) `ap_rainfall_normals.csv`; LUS | `dashboard_panel` rows; `notebooks/c4_eda_confounders.ipynb` |
| 10 | COULD: before/after view | Descriptive split of an indicator around one dated policy event. It is labelled "descriptive, not causal", with the confounder list from task 9. | Tasks 6, 9 | Panel `policy_before_after` |

## 4. Requirements
**Functional**
- E14–E18 must be servable by Node with a single `SELECT` each.
- GeoJSON is in EPSG:4326, and the full 13-district payload is ≤ 1 MB.
- Every choropleth response carries the indicator definition, as_of and `vintage_epoch`.

**Data**
- Geometry is valid (0 invalid after loading). The 13/13 districts join to LUS, wasteland and Census data.
- Bhuvan data are never downloaded or redistributed; only WMS references are stored.
- Agreement is always labelled inter-product agreement, not accuracy against field data.

**Quality bar**
- The agreement function reproduces a textbook example: Pontius & Millones 2011 style, with Q + A = 1 − OA exactly.
- The choropleth cache covers every mappable indicator × period.
- Map layers render in Leaflet at zoom levels 6–10.

## 5. What they provide to others and what they need from others
**Provides**
- `api.v_geo_boundaries`, `geo_choropleth_cache`, `wms_layer`, `api.v_lulc_zonal` and `lulc_agreement` → Ria (E14–E18).
- `geo_unit` / `geo_alias` → Srujana (joins), Sawan (zonal clipping), Gowthami (district list).
- Crosswalk → Sawan (zonal class mapping), Gowthami (land-cover series labelling).
- SHOULD panels → Ria (E13).

**Needs**
- **Sawan:** `lulc_zonal.parquet` and `agreement_samples.parquet` for the 4 focus districts (M4).
- **Srujana:** `indicator_value` with the `mappable` flag.
- **Ria:** E14–E18 routes and the Map page.

## 6. Deliverables
**D1. Geo backbone + choropleth (M12)**
- [ ] 13 districts in `geo_unit` with valid geometry and simplified web geometry.
- [ ] Aliases cover every name variant in the harmonisation table.
- [ ] `geo_choropleth_cache` is complete; E15 passes contract validation.

**D2. LULC layers, crosswalk and agreement (M13)**
- [ ] The 3 Bhuvan AP LULC epochs render through E16, with attribution.
- [ ] `api.v_lulc_zonal` serves 2017–2023 for the 4 focus districts.
- [ ] `lulc_agreement` has OA, QD and AD for each focus district (2021), and the unit test passes.
- [ ] The crosswalk is published, and the LU ≠ LC test passes.

**D3. SHOULD: mandals + confounder context (S7, S8)**
- [ ] E14 `level=mandal` works.
- [ ] The `rainfall_context` panel and EDA notebook exist, with a documented confounder list.

**D4. COULD: before/after view (K2)**
- [ ] Labelled descriptive, not causal, with confounders shown.
