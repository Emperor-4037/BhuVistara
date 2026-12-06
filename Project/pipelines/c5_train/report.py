import pandas as pd

from api.app.config import PROCESSED_ROOT, TARGET_CLASSES
from api.app.services.projections.data import load_selection

OUT = PROCESSED_ROOT / "c5"
DOCS = OUT.parents[2] / "docs"

def run():
    bt = pd.read_csv(OUT / "backtest_metric.csv")
    sel = load_selection()["selection"]
    detail = load_selection()["detail"]
    mean = bt.groupby(["target_class", "model_id"]).agg(mae=("mae", "mean"), rmse=("rmse", "mean"), cov=("interval_coverage_80", "mean"), base=("baseline_mae", "mean")).reset_index()
    lines = ["# C5 backtest report", "",
             "Rolling origins: train 2014-2018 -> test 2019-2021 and train 2014-2019 -> test 2020-2021. Metrics are computed on shares of reporting area; QD/AD are computed on the district x class area matrix. The persistence baseline is reported for every target.", "",
             "## Model selection", ""]
    for t in TARGET_CLASSES:
        d = mean[(mean.target_class == t) & (mean.model_id == sel[t])].iloc[0]
        lines.append(f"- `{t}`: selected `{sel[t]}`; mean MAE {d.mae:.5f}; persistence MAE {d.base:.5f}. persistence retained because no candidate beat the baseline" if sel[t] == "persistence_v1" else f"- `{t}`: selected `{sel[t]}`; mean MAE {d.mae:.5f}; persistence MAE {d.base:.5f}")
    lines += ["", "## Mean metrics by model and target", "", "| target | model | mean MAE | mean RMSE | mean 80% coverage | mean baseline MAE |", "|---|---|---:|---:|---:|---:|"]
    for r in mean.itertuples():
        lines.append(f"| {r.target_class} | {r.model_id} | {r.mae:.5f} | {r.rmse:.5f} | {r.cov:.3f} | {r.base:.5f} |")
    qad = bt.groupby(["model_id", "train_end"]).agg(qd=("quantity_disagreement", "mean"), ad=("allocation_disagreement", "mean")).reset_index()
    lines += ["", "## Quantity and allocation disagreement", "", "| model | train_end | mean QD | mean AD |", "|---|---:|---:|---:|"]
    for r in qad.itertuples():
        lines.append(f"| {r.model_id} | {r.train_end} | {r.qd:.5f} | {r.ad:.5f} |")
    lines += ["", "## Interval method and honest coverage", "",
              "Bands are a random-walk residual bootstrap (B=2000): the h-step error is the cumulative sum of h independently resampled one-step-ahead residuals per path. One-step residuals are persistence first differences, or in-sample residuals for the trend models. Residuals are centred and kernel-smoothed (Silverman bandwidth) so quantiles stay distinct on short series. Band envelopes are made monotone in horizon. Earlier runs used one resampled residual per horizon and reported 95% bands equal to 80% bands; that is superseded.", "",
              "Nominal 80% coverage is the target. Observed coverage is shown above and is still below nominal for most trend series; the persistence bands are the closest to nominal. These are scenario uncertainty bands from 5-6 residuals, not calibrated probabilistic forecasts.", ""]
    lines += ["## C3 integration", "",
              "The training extract uses `data/processed/c3/indicator_value.parquet`. It reproduces the earlier raw-LUS extract exactly for the training panel (maximum absolute difference 0.0 across shares and reporting area).", ""]
    (DOCS / "c5_backtest_report.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote", DOCS / "c5_backtest_report.md")

if __name__ == "__main__":
    run()
