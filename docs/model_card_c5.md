# Model card: C5 land-use trend projection

## Data
- Training values are shares of DES nine-fold reporting area, dataset `ds_ap_nine_fold_lus_clean` (source `des_ndap`, licence `to-verify`).
- District training window: 2014-2021 for the 13 pre-reorganisation parent districts. State training window: 2014-2023, summed over districts.
- Targets: `net_area_sown`, `non_agricultural_uses`, `fallow_total`, `forests`, and `other` (remainder). Shares are clipped to [0, 1] when necessary and renormalised to sum to 1.
- In this run `pipelines/c5_train/extract.py` used `data/processed/c3/indicator_value.parquet` (the non-fallback path). It reproduces the earlier raw-LUS fallback exactly for the training panel: maximum absolute difference 0.0 across shares and reporting area.

## Features and models
The only feature is calendar year. Candidate models are persistence, ordinary least-squares linear trend, and a damped Holt trend. Prediction bands use a fixed-seed random-walk residual bootstrap with B=2000: the h-step error is the sum of h resampled one-step-ahead residuals (persistence: first differences; trend models: in-sample residuals), centred and kernel-smoothed, with 80% and 95% quantile bands. Bands widen with horizon and the 95% band contains the 80% band. A candidate is offered for a target only if mean rolling-origin MAE beats persistence; otherwise persistence is served and the selection file says so.

## Backtest
See `docs/c5_backtest_report.md` and `data/processed/c5/backtest_metric.csv` for the complete table. In the current run persistence was selected for all five targets because neither trend candidate beat its mean MAE.

Mean 80% interval coverage after the interval fix (nominal 0.80): persistence net_area_sown 0.76, non_agricultural_uses 0.61, fallow_total 0.80, forests 0.52, other 0.65; damped trend 0.46 to 0.65; linear trend 0.50 to 0.55. Earlier coverage numbers (for example persistence net_area_sown 0.60) came from a single-residual bootstrap that collapsed the bands and are superseded. Coverage remains below nominal for most series; it is reported as measured.

## Limitations
- Only eight annual district observations (ten at state level).
- Reporting area changed in 2014, 2019 and 2020; shares rather than hectares are modelled.
- The 2022 district reorganisation prevents a defensible 13-parent roll-up for 2022-2023.
- No drivers are modelled: prices, irrigation, urban expansion, programmes and other covariates are absent.
- DES values are administrative land use, not satellite land cover.
- Rainfall is an unmodelled confounder; rainfall normals are context only.
- Scenario shifts are arithmetic user assumptions, not behavioural or causal estimates.
- The state series is an aggregate and does not capture changing district composition.

## Disclaimer
PROJECTION, NOT CAUSAL: scenario estimate from historical trends. It is not a forecast of policy impact.
