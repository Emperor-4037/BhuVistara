import numpy as np
import pandas as pd

from ...config import STATE_GEO_ID, TARGET_CLASSES
from .models import MODEL_IDS, fit_all_classes

ORIGINS = [(2018, [2019, 2020, 2021]), (2019, [2020, 2021])]

def qad_matrix(P, O):
    """Quantity/allocation disagreement for year x location x class area arrays.
    T is the total observed area represented by the class partition for each year."""
    P = np.asarray(P, dtype=float); O = np.asarray(O, dtype=float)
    if P.ndim == 2: P = P[None, :, :]
    if O.ndim == 2: O = O[None, :, :]
    ds, qs = [], []
    for y in range(P.shape[0]):
        total = float(O[y].sum())
        if total == 0:
            continue
        diff = np.abs(P[y] - O[y])
        d = 0.5 * diff.sum() / total
        q = 0.5 * np.abs((P[y] - O[y]).sum(axis=0)).sum() / total
        ds.append(d); qs.append(q)
    d = float(np.mean(ds)) if ds else 0.0
    q = float(np.mean(qs)) if qs else 0.0
    return q, d - q, d

def district_geo_ids(train):
    return sorted(train.loc[train.level == "district", "geo_id"].unique())

def forecast(train, geo_id, train_end, future_years, model_id):
    g = train[(train.geo_id == geo_id) & (train.year <= train_end)].sort_values("year")
    if g.empty:
        raise ValueError(f"no training rows for {geo_id}")
    return fit_all_classes(g, future_years, model_id)[0]

def areas(forecast_rows, target, reporting_area):
    return forecast_rows[target]["estimate"] * reporting_area

def run_backtest(train):
    rows = []
    district_ids = district_geo_ids(train)
    geo_ids = district_ids + [STATE_GEO_ID]
    cache = {}
    for train_end, test_years in ORIGINS:
        for geo in geo_ids:
            for model_id in MODEL_IDS:
                try:
                    cache[(model_id, geo, train_end)] = forecast(train, geo, train_end, test_years, model_id)
                except Exception:
                    continue
    # persistence lookup for baseline_mae
    mae_lookup = {}
    metric_base = []
    for (model_id, geo, train_end), fc in cache.items():
        test_years = next(y for te, y in ORIGINS if te == train_end)
        obs = train[(train.geo_id == geo) & (train.year.isin(test_years))].sort_values("year")
        for target in TARGET_CLASSES:
            pred = fc[target]["estimate"][:len(obs)]
            actual = obs[target].to_numpy()
            if len(actual) == 0: continue
            err = pred - actual
            mae = float(np.mean(np.abs(err))); rmse = float(np.sqrt(np.mean(err ** 2)))
            cov = float(np.mean((actual >= fc[target]["lo80"][:len(actual)]) & (actual <= fc[target]["hi80"][:len(actual)])))
            key = (model_id, geo, target, train_end)
            mae_lookup[key] = mae
            metric_base.append({"model_id": model_id, "geo_id": geo, "target_class": target, "train_end": train_end, "test_years": ";".join(map(str, test_years)), "mae": mae, "rmse": rmse, "interval_coverage_80": cov})
    qad_lookup = {}
    for train_end, test_years in ORIGINS:
        for model_id in MODEL_IDS:
            P_years, O_years = [], []
            for year in test_years:
                Pm, Om = [], []
                for geo in district_ids:
                    if (model_id, geo, train_end) not in cache: continue
                    obs = train[(train.geo_id == geo) & (train.year == year)]
                    if obs.empty: continue
                    ra = float(obs.iloc[0]["reporting_area_ha"])
                    fc = cache[(model_id, geo, train_end)]
                    iy = test_years.index(year)
                    Pm.append([fc[t]["estimate"][iy] * ra for t in TARGET_CLASSES])
                    Om.append([float(obs.iloc[0][t]) * ra for t in TARGET_CLASSES])
                if Pm:
                    P_years.append(Pm); O_years.append(Om)
            qd = (0.0, 0.0, 0.0)
            if P_years:
                qd = qad_matrix(np.asarray(P_years), np.asarray(O_years))
            qad_lookup[(model_id, train_end, "district")] = qd
            # state is a single location, so all disagreement is quantity disagreement
            sp, so = [], []
            for year in test_years:
                obs = train[(train.geo_id == STATE_GEO_ID) & (train.year == year)]
                if obs.empty or (model_id, STATE_GEO_ID, train_end) not in cache: continue
                ra = float(obs.iloc[0]["reporting_area_ha"]); iy = test_years.index(year)
                fc = cache[(model_id, STATE_GEO_ID, train_end)]
                sp.append([[fc[t]["estimate"][iy] * ra for t in TARGET_CLASSES]])
                so.append([[float(obs.iloc[0][t]) * ra for t in TARGET_CLASSES]])
            sd = qad_matrix(np.asarray(sp), np.asarray(so))[2] if sp else 0.0
            qad_lookup[(model_id, train_end, "state")] = (sd, 0.0, sd)
    for row in metric_base:
        scope = "state" if row["geo_id"] == STATE_GEO_ID else "district"
        q, a, d = qad_lookup.get((row["model_id"], row["train_end"], scope), (0.0, 0.0, 0.0))
        row["quantity_disagreement"] = q
        row["allocation_disagreement"] = a
        row["baseline_mae"] = mae_lookup.get(("persistence_v1", row["geo_id"], row["target_class"], row["train_end"]))
        rows.append(row)
    return pd.DataFrame(rows)

def select_models(bt):
    selection, detail = {}, []
    for target in TARGET_CLASSES:
        means = bt[bt.target_class == target].groupby("model_id")["mae"].mean().to_dict()
        best = min((m for m in means if m != "persistence_v1"), key=lambda m: means[m], default=None)
        base = means.get("persistence_v1", float("inf"))
        if best is not None and means[best] < base:
            selection[target] = best
            detail.append({"target_class": target, "selected_model": best, "mean_mae": means[best], "persistence_mae": base, "beats_baseline": True})
        else:
            selection[target] = "persistence_v1"
            detail.append({"target_class": target, "selected_model": "persistence_v1", "mean_mae": base, "persistence_mae": base, "beats_baseline": False, "note": "persistence retained because no candidate beat the baseline"})
    return selection, detail
