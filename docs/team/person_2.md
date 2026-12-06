# Person 2

## 1. Name and role
**Srujana**: Data scientist, data collection lead for tabular sources, and owner of the **C3 governance dashboard**.

## 2. What they are responsible for
- Tabular ETL for every C3 indicator: DES nine-fold LUS, DILRMP MIS, PIB DILRMP/SVAMITVA figures, the ASCI audit observations, OGD wasteland, and Census 2011 context.
- The **indicator registry**: definitions, units, numerators and denominators, `as_of`, caveats, and pairs marked `not_comparable_with`.
- The FastAPI routers **`routers/indicators.py` + `routers/dashboard.py`** (E11–E13) and their service modules, including the Plotly panel builder.
- The data dictionary shared with the whole team.
- MUST items owned: M9, M10, M11. SHOULD: S10.

## 3. What they will work on

| # | Task | Description | Inputs | Outputs |
|---|---|---|---|---|
| 1 | Source inventory rows | For each tabular source, write a `source` / `dataset` row spec (publisher, URL, licence or `to-verify`, as_of, as_of_basis, access conditions). Sawan loads these through the C1 ingest. | `dataset_vintage_manifest.json`, `dataset_evaluation/01_inventory.csv`, `Research_paper/paper/figures/refs_register.csv` | `pipelines/c3_etl/sources.yaml` |
| 2 | LUS cleaning | Load `ap_nine_fold_lus_clean.csv`. Keep **year ≥ 2014**. Fix `Visakhapatanam`. Keep West Godavari 2022–23 forests as NULL ("not reported"). Harmonise names to `geo_id` via `geo_alias` (Alekhya). Serve 2014–2021 at 13 districts, 2022–23 at 26 districts (table only) plus state totals. **Do not roll 2022–23 up to 13 parents** (8 multi-parent carve-outs). Flag reporting-area jumps (2014, 2019, 2020). | LUS CSV; `05_district_name_harmonization.csv`; `geo_alias` | `data/processed/c3/lus_clean.parquet`; cleaning log |
| 3 | DILRMP + PIB indicators | AP and India from `dilrmp_ror_2022.csv` and `dilrmp_state_dashboard_snapshot.csv` (RoR computerised, maps digitised, RoR–map integration, villages georeferenced, ULPIN villages, SRO computerised). Set `as_of = 2026-12-01`, `as_of_basis = retrieved` until confirmed. National series from `fig1_data.csv` with their `as_of`. Mark 76.16% vs 77.68% as `not_comparable_with`. Do not display the Aadhaar-linkage column. | DILRMP files; `fig1_data.csv` | `indicator` + `indicator_value` rows |
| 4 | SVAMITVA + audit | SVAMITVA stage funnel, AP (19 Mar 2026) vs India (20 Nov 2026), with stage definitions (G3). ASCI 2024 two-village observations as `category=audit` (G2), with the note "different villages, distinct measures, not a causal estimate". | `fig1_data.csv` panels B/C; `authors_calculations.csv` | `indicator_value` rows |
| 5 | Context indicators | Wasteland km² 2005-06/2008-09: drop the `Total` row and harmonise names. Census 2011 (13 AP districts only): population, households, cultivators, agricultural workers. Religion and caste columns are dropped. | `ap_wasteland_area_districts.csv`; (R) `ap_census_2011_districts.csv` | `indicator_value` rows (`category=context`) |
| 6 | Registry + service | Migration for `indicator` / `indicator_value`, with NOT NULL on definition, unit, denominator and as_of_date. Write `api/app/services/indicators.py` (`list_indicators`, `get_values`, same shapes as the contract) and `routers/indicators.py` for E11, E12; add a `mappable` flag. | Contract schemas `Indicator`, `IndicatorValue` | `db/migrations/003_indicators.sql`; service + router |
| 7 | Panel builder + router | `api/app/services/dashboard.py` builds Plotly figure JSON for the MUST panels on request (small TTL cache) and `routers/dashboard.py` serves E13, per focus district where relevant:<br>(a) `lus_trend`: nine-fold shares 2014–2021 per district and state 2014–2023;<br>(b) `ror_map_linkage`: AP vs India bars, with the "different indicators" note (G1, G4);<br>(c) `svamitva_stages`: funnel;<br>(d) `field_audit`: card. | Tasks 2–6 | `dashboard_panel` rows; pytest |
| 8 | Definition guard | In the builder: refuse to write a panel if any indicator lacks definition, unit or as_of, or if two `not_comparable_with` indicators share an axis, or if an `audit` indicator appears outside `field_audit`. | Registry | Failing pytest cases for each rule |
| 9 | Data dictionary | Every table and column in the `bhu` and `api` schemas: meaning, unit, source and example. | Everyone's migrations | `docs/data_dictionary.md` |
| 10 | SHOULD: CSV export | Ensure E12 rows carry everything needed for a CSV with a metadata header. Ria adds the button. | Views | Agreed column list |

## 4. Requirements
**Functional**
- E11–E13 are implemented in your FastAPI routers using `envelope()`; responses must validate against the contract examples in CI (Ria's harness).
- Panels exist for the state and for each of the 4 focus districts: Krishna 547, Visakhapatnam 544, Anantapur 553, East Godavari 545.

**Data**
- Every `indicator_value` row has `as_of_date` and `as_of_basis`, and its `indicator` has a definition, unit and denominator.
- Missing values stay NULL and are shown as "not reported". They are never imputed.
- Only district or higher aggregates; no personal data.
- Pre-2014 LUS rows never reach any view.

**Quality bar**
- Nine-fold components sum to the reporting area within 5 ha for every served row (test).
- 2021 / 2022 / 2023 state reporting area = 16,296,690 ha (test).
- 13/13 district names join to `geo_unit` (test).
- Panel JSON validates against the contract `Panel` schema.

## 5. What they provide to others and what they need from others
**Provides**
- `routers/indicators.py` + `routers/dashboard.py` (E11–E13) → Ria (mounts them; frontend consumes).
- `indicator_value` table → Alekhya (choropleth cache) and Gowthami (C5 training extract: LUS shares 2014–2021).
- `sources.yaml` → Sawan (C1 catalogue).
- `docs/data_dictionary.md` → everyone.

**Needs**
- **Alekhya:** `geo_unit` / `geo_alias` (district `geo_id`s) before task 2 finishes.
- **Sawan:** C1 ingest of the raw files, with `dataset_id`s and sha256, so indicators can point to `dataset_id`.
- **Ria:** E11–E13 routes and the Dashboard page.
- **Alekhya:** SHOULD panels `rainfall_context` and `state_comparison`, written with the same builder conventions.

## 6. Deliverables
**D1. Cleaned tabular data + registry (M9)**
- [ ] LUS 2014+ only; typo fixed; NULLs kept; no 13-parent roll-up of 2022–23.
- [ ] DILRMP, PIB, SVAMITVA, audit, wasteland and Census context loaded with definitions and as_of.
- [ ] All quality-bar tests pass.

**D2. Dashboard panels (M10)**
- [ ] `lus_trend`, `ror_map_linkage`, `svamitva_stages` and `field_audit` exist for the state and the 4 focus districts (where applicable).
- [ ] The definition guard rejects the three bad-panel fixtures.
- [ ] E13 responses pass contract validation on seeded data.

**D3. Data dictionary (M11)**
- [ ] Covers every table and view in the `bhu` and `api` schemas.
- [ ] Reviewed by Sawan and Alekhya.

**D4. SHOULD: CSV export columns (S10)**
- [ ] The export includes as_of, definition and source in the header.
