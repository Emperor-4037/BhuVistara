# C5 backtest report

Rolling origins: train 2014-2018 -> test 2019-2021 and train 2014-2019 -> test 2020-2021. Metrics are computed on shares of reporting area; QD/AD are computed on the district x class area matrix. The persistence baseline is reported for every target.

## Model selection

- `net_area_sown`: selected `persistence_v1`; mean MAE 0.02015; persistence MAE 0.02015. persistence retained because no candidate beat the baseline
- `non_agricultural_uses`: selected `persistence_v1`; mean MAE 0.00227; persistence MAE 0.00227. persistence retained because no candidate beat the baseline
- `fallow_total`: selected `persistence_v1`; mean MAE 0.01797; persistence MAE 0.01797. persistence retained because no candidate beat the baseline
- `forests`: selected `persistence_v1`; mean MAE 0.00132; persistence MAE 0.00132. persistence retained because no candidate beat the baseline
- `other`: selected `persistence_v1`; mean MAE 0.00147; persistence MAE 0.00147. persistence retained because no candidate beat the baseline

## Mean metrics by model and target

| target | model | mean MAE | mean RMSE | mean 80% coverage | mean baseline MAE |
|---|---|---:|---:|---:|---:|
| fallow_total | damped_trend_v1 | 0.02300 | 0.02479 | 0.506 | 0.01797 |
| fallow_total | linear_trend_v1 | 0.02193 | 0.02353 | 0.548 | 0.01797 |
| fallow_total | persistence_v1 | 0.01797 | 0.01936 | 0.798 | 0.01797 |
| forests | damped_trend_v1 | 0.00159 | 0.00188 | 0.208 | 0.00132 |
| forests | linear_trend_v1 | 0.00158 | 0.00185 | 0.310 | 0.00132 |
| forests | persistence_v1 | 0.00132 | 0.00168 | 0.518 | 0.00132 |
| net_area_sown | damped_trend_v1 | 0.02542 | 0.02720 | 0.464 | 0.02015 |
| net_area_sown | linear_trend_v1 | 0.02436 | 0.02591 | 0.506 | 0.02015 |
| net_area_sown | persistence_v1 | 0.02015 | 0.02153 | 0.762 | 0.02015 |
| non_agricultural_uses | damped_trend_v1 | 0.00234 | 0.00270 | 0.512 | 0.00227 |
| non_agricultural_uses | linear_trend_v1 | 0.00264 | 0.00303 | 0.500 | 0.00227 |
| non_agricultural_uses | persistence_v1 | 0.00227 | 0.00260 | 0.613 | 0.00227 |
| other | damped_trend_v1 | 0.00181 | 0.00201 | 0.649 | 0.00147 |
| other | linear_trend_v1 | 0.00260 | 0.00282 | 0.548 | 0.00147 |
| other | persistence_v1 | 0.00147 | 0.00166 | 0.649 | 0.00147 |

## Quantity and allocation disagreement

| model | train_end | mean QD | mean AD |
|---|---:|---:|---:|
| damped_trend_v1 | 2018 | 0.00531 | 0.02357 |
| damped_trend_v1 | 2019 | 0.00825 | 0.01313 |
| linear_trend_v1 | 2018 | 0.00750 | 0.01829 |
| linear_trend_v1 | 2019 | 0.00882 | 0.01502 |
| persistence_v1 | 2018 | 0.00409 | 0.01813 |
| persistence_v1 | 2019 | 0.00383 | 0.01233 |

## Interval method and honest coverage

Bands are a random-walk residual bootstrap (B=2000): the h-step error is the cumulative sum of h independently resampled one-step-ahead residuals per path. One-step residuals are persistence first differences, or in-sample residuals for the trend models. Residuals are centred and kernel-smoothed (Silverman bandwidth) so quantiles stay distinct on short series. Band envelopes are made monotone in horizon. Earlier runs used one resampled residual per horizon and reported 95% bands equal to 80% bands; that is superseded.

Nominal 80% coverage is the target. Observed coverage is shown above and is still below nominal for most trend series; the persistence bands are the closest to nominal. These are scenario uncertainty bands from 5-6 residuals, not calibrated probabilistic forecasts.

## C3 integration

The training extract uses `data/processed/c3/indicator_value.parquet`. It reproduces the earlier raw-LUS extract exactly for the training panel (maximum absolute difference 0.0 across shares and reporting area).
