# Person 4

## 1. Name and role
**Gowthami**: ML engineer with Android/React experience, and owner of the **C5 land-use trend projection**. COULD: PWA configuration.

## 2. What they are responsible for
- The C5 model:
  - training extract and models;
  - rolling-origin backtest against a persistence baseline, with MAE, RMSE, interval coverage and **quantity/allocation disagreement** (G7, R9);
  - scenario inputs;
  - horizon cap at 2030.
- The FastAPI router **`routers/projections.py`** (E19–E21) in the shared backend, which always sets the **"projection, not causal" banner** (G8, R9).
- The model card.
- COULD: PWA configuration for the Next.js app (K3).
- MUST items owned: M14, M15. SHOULD: S9. COULD: K3.

## 3. What they will work on

| # | Task | Description | Inputs | Outputs |
|---|---|---|---|---|
| 1 | Training extract | From `indicator_value`, take nine-fold shares per district-year for 2014–2021 (13 districts) and state 2014–2023. Targets: `net_area_sown`, `non_agricultural_uses`, `fallow_total`, `forests`, `other` (remainder, so shares sum to 1). | Srujana's `indicator_value`; `geo_unit` | `pipelines/c5_train/extract.py` → `data/processed/c5/train.parquet` |
| 2 | Candidate models | (a) persistence (last value); (b) linear trend on share; (c) damped linear trend (statsmodels Holt, damped); (d) SHOULD: pooled ridge with a district fixed effect and year. Renormalise the projected shares to sum to 1, and clip each to [0, 1]. Build 80% and 95% intervals with residual bootstrap. | Task 1 | `pipelines/c5_train/models.py` |
| 3 | Backtest | Rolling origin: train 2014–2018 → test 2019–2021, and train 2014–2019 → test 2020–2021. For each model, class and district compute MAE, RMSE and 80% coverage. On the district × class area matrix compute D = ½Σ\|P−O\|/T, Q = ½Σ_c\|ΣP−ΣO\|/T, A = D − Q. Select a model per target only if it beats persistence on MAE; otherwise serve persistence and say so. | Tasks 1–2 | `backtest_metric` rows; `docs/c5_backtest_report.md` |
| 4 | Projection runs | Precompute baseline runs (no scenario) for the state and the 4 focus districts up to 2030, and store them in `projection_run` / `projection_value`. Live runs with a scenario are computed on request (fast, small models). | Selected models | `projection_*` rows; model artefacts in `data/processed/c5/models/` |
| 5 | Scenario logic | `annual_shift_pp` (−1 to +1 pp/yr) is moved from `shift_from` to `target_class`, applied on top of the model path, with intervals shifted accordingly. Inputs are echoed in `assumptions`. No "impact" or "effect" wording. Reject `horizon_end > 2030` with 422. | Task 4 | Scenario function + pytest |
| 6 | Router E19–E21 | `api/app/routers/projections.py` + `services/projections/`, mounted in Ria's app shell: use `envelope()`; `guardrail.banner` set on **every** response, including errors; `meta.as_of` = last training period; include the Plotly `figure` (observed, estimate, 80/95 bands, a vertical line at the last observed year). | Tasks 3–5; contract | Router + pytest (banner present on all responses; 422 cases) |
| 7 | Model card | Data used (with dataset_ids), period, features, models, backtest table, known limitations, and disclaimer text. Limitations to cover: 8 annual points; reporting-area changes; 2022 reorganisation; no drivers modelled; land use, not land cover; rainfall is an unmodelled confounder. | Tasks 1–6 | `docs/model_card_c5.md` (linked by E19 `model_card_url`) |
| 8 | Projection page spec + review | Write the page brief for Ria (pickers, scenario slider, horizon ≤ 2030, bands, non-dismissable banner, assumptions, reliability card with MAE vs baseline, coverage, QD/AD in plain language) and review her implementation against it. | E19–E21 | `docs/c5_projection_page_brief.md`; review sign-off |
| 9 | SHOULD: land-cover series | Show Esri-IO built-area share 2017–2023 (read from `lulc_zonal` in Python) beside the LUS projection, on a separate axis labelled "land cover (satellite)". It is not used as a training target. | Sawan's `lulc_zonal`; Alekhya's crosswalk | Extra trace in `figure` |
| 10 | COULD: PWA | Next.js PWA manifest, icons and an offline shell for Overview, Dashboard and Map (read-only cached responses). | Ria's app | `frontend/public/manifest.json`, service worker config |

## 4. Requirements
**Functional**
- E19–E21 conform to the contract, and the banner text is exactly the contract's text.
- The horizon is capped at 2030.
- A run that would produce shares outside [0, 1] is clipped and gets a warning.

**Data**
- Train only on LUS 2014–2021 (district) or 2014–2023 (state); nothing pre-2014.
- No personal data.
- Training data are read from `indicator_value`, not from raw CSVs, so C3 and C5 use the same numbers.

**Quality bar**
- The backtest report includes the persistence baseline for every target.
- 80% interval coverage is reported honestly, even if it is poor.
- pytest covers: banner on every response, horizon validation, share sums = 1 ± 1e-6, and the Q + A = D identity.
- A live E20 run finishes in < 1 s.

## 5. What they provide to others and what they need from others
**Provides**
- E19–E21 → Ria (frontend, Overview panel 2, Projection page).
- `docs/model_card_c5.md` and the backtest report → everyone (demo, README).
- PWA config → Ria (COULD).

**Needs**
- **Srujana:** `indicator_value` LUS shares 2014–2021 (M9).
- **Ria:** the FastAPI app shell (`api/app/main.py`) to mount `routers/projections.py`.
- **Ria:** the frontend shell components, `<GuardrailBanner>`, and the Projection page implementing your brief.
- **Sawan / Alekhya:** `lulc_zonal` + crosswalk (SHOULD S9 only).

## 6. Deliverables
**D1. Backtested projection service (M14)**
- [ ] Persistence, linear and damped models backtested; selection rule applied.
- [ ] E19–E21 pass contract validation.
- [ ] The banner is present on 100% of responses (pytest), and horizon > 2030 returns 422.
- [ ] QD/AD, MAE, RMSE and coverage are stored in `backtest_metric`.

**D2. Model card + backtest report (M15)**
- [ ] Lists the data, features, metrics vs baseline, limitations and disclaimer.
- [ ] Linked from E19.

**D3. Projection page brief + review**
- [ ] `docs/c5_projection_page_brief.md` covers pickers, slider, bands, banner, assumptions and the reliability card.
- [ ] Ria's implementation reviewed and signed off.

**D4. SHOULD / COULD (S9, K3)**
- [ ] The land-cover series is on a separate, labelled axis.
- [ ] The PWA installs and the offline shell loads.
