import json
import time
import uuid


from ...config import PROCESSED_ROOT, STATE_GEO_ID, TARGET_CLASSES
from ...geo_ids import district_name
from .data import load_train, load_backtest, load_selection, last_train_year
from .models import fit_all_classes, MODEL_IDS
from .scenario import apply_scenario

def banner_text(level):
    window = "2014-2023" if level == "state" else "2014-2021"
    return f"PROJECTION, NOT CAUSAL: scenario estimate from historical trends ({window}). It is not a forecast of policy impact."

def label_class(x):
    return x.replace("_", " ")

def selected_model(target):
    try: return load_selection()["selection"].get(target, "persistence_v1")
    except Exception: return "persistence_v1"

def cached_or_live_fit(g, geo_id, future_years, model_id):
    cache_path = PROCESSED_ROOT / "c5" / "model_fit_cache.csv"
    meta_path = PROCESSED_ROOT / "c5" / "model_fit_meta.json"
    if cache_path.exists():
        try:
            import pandas as pd
            df = pd.read_csv(cache_path)
            df = df[(df.geo_id == geo_id) & (df.model_id == model_id) & (df.year.isin(future_years))]
            if set(int(x) for x in df.year.unique()) == set(future_years):
                fc = {}
                for target in TARGET_CLASSES:
                    z = df[df.target_class == target].sort_values("year")
                    fc[target] = {key: z[key].to_numpy() for key in ("estimate", "lo80", "hi80", "lo95", "hi95")}
                meta = {}
                if meta_path.exists():
                    meta = json.loads(meta_path.read_text(encoding="utf-8")).get(f"{geo_id}|{model_id}", {})
                return fc, meta
        except Exception:
            pass
    return fit_all_classes(g, future_years, model_id)

def compute_projection(geo_id, target_class, horizon_end, model_id=None, scenario=None):
    train = load_train()
    if geo_id not in set(train.geo_id):
        raise KeyError(geo_id)
    if target_class not in TARGET_CLASSES:
        raise ValueError("unknown target_class")
    model_id = model_id or selected_model(target_class)
    if model_id not in MODEL_IDS:
        raise ValueError("unknown model_id")
    g = train[train.geo_id == geo_id].sort_values("year")
    last_year = int(g.year.max())
    future_years = list(range(last_year + 1, int(horizon_end) + 1))
    fc, meta = cached_or_live_fit(g, geo_id, future_years, model_id)
    if scenario:
        scenario = dict(scenario); scenario["target_class"] = target_class
        fc, scen_clip = apply_scenario(fc, future_years, last_year, scenario)
    else:
        scen_clip = False
    series = [{"year": int(r.year), "observed": float(getattr(r, target_class))} for r in g.itertuples()]
    for i, year in enumerate(future_years):
        series.append({"year": int(year), "estimate": round(float(fc[target_class]["estimate"][i]), 6), "lo80": round(float(fc[target_class]["lo80"][i]), 6), "hi80": round(float(fc[target_class]["hi80"][i]), 6), "lo95": round(float(fc[target_class]["lo95"][i]), 6), "hi95": round(float(fc[target_class]["hi95"][i]), 6)})
    warnings = ["Horizon capped at 2030."]
    if meta.get("clipping_occurred") or scen_clip:
        warnings.append("Projected shares were clipped to [0, 1] and renormalised.")
    assumptions = [f"Past {min(g.year)}-{last_year} trend continues", "Shares of reporting area are renormalised to sum to 1", "No policy response is represented"]
    if scenario and scenario.get("annual_shift_pp"):
        assumptions.insert(1, f"Scenario: {float(scenario['annual_shift_pp']):+.2f} pp/yr moved from {label_class(scenario.get('shift_from','other'))}")
    return {"series": series, "assumptions": assumptions, "warnings": warnings, "model_id": model_id, "last_year": last_year, "future_years": future_years, "model_meta": meta}

def backtest_for(geo_id, target_class, model_id):
    try:
        bt = load_backtest()
        rows = bt[(bt.geo_id == geo_id) & (bt.target_class == target_class) & (bt.model_id == model_id)]
        if rows.empty:
            rows = bt[(bt.target_class == target_class) & (bt.model_id == model_id)]
        if rows.empty: return {}
        r = rows.iloc[0]
        return {"model_id": model_id, "geo_id": geo_id, "target_class": target_class, "train_end": int(r.train_end), "test_years": [int(x) for x in str(r.test_years).split(";") if x], "mae": float(r.mae), "rmse": float(r.rmse), "interval_coverage_80": float(r.interval_coverage_80), "quantity_disagreement": float(r.quantity_disagreement), "allocation_disagreement": float(r.allocation_disagreement), "baseline_mae": float(r.baseline_mae)}
    except Exception:
        return {}

def make_figure(series, geo_id, target_class, last_year):
    years = [r["year"] for r in series]
    obs_y = [r["year"] for r in series if "observed" in r]
    obs_v = [r["observed"] for r in series if "observed" in r]
    est_y = [r["year"] for r in series if "estimate" in r]
    est = [r.get("estimate") for r in series if "estimate" in r]
    hi95 = [r.get("hi95") for r in series if "estimate" in r]
    lo95 = [r.get("lo95") for r in series if "estimate" in r]
    hi80 = [r.get("hi80") for r in series if "estimate" in r]
    lo80 = [r.get("lo80") for r in series if "estimate" in r]
    data = [
        {"type": "scatter", "mode": "lines", "x": est_y, "y": hi95, "line": {"width": 0}, "showlegend": False, "name": "95% upper"},
        {"type": "scatter", "mode": "lines", "x": est_y, "y": lo95, "fill": "tonexty", "fillcolor": "rgba(70,130,180,0.14)", "line": {"width": 0}, "name": "95% interval"},
        {"type": "scatter", "mode": "lines", "x": est_y, "y": hi80, "line": {"width": 0}, "showlegend": False, "name": "80% upper"},
        {"type": "scatter", "mode": "lines", "x": est_y, "y": lo80, "fill": "tonexty", "fillcolor": "rgba(70,130,180,0.28)", "line": {"width": 0}, "name": "80% interval"},
        {"type": "scatter", "mode": "lines+markers", "x": obs_y, "y": obs_v, "name": "observed"},
        {"type": "scatter", "mode": "lines+markers", "x": est_y, "y": est, "name": "estimate"},
    ]
    layout = {"title": f"{district_name(geo_id)}: {label_class(target_class)}", "xaxis": {"title": "year"}, "yaxis": {"title": "share of reporting area", "range": [0, 1]}, "shapes": [{"type": "line", "x0": last_year, "x1": last_year, "y0": 0, "y1": 1, "line": {"dash": "dot", "color": "gray"}}]}
    lp = PROCESSED_ROOT / "lulc" / "lulc_zonal.parquet"
    if lp.exists() and geo_id != STATE_GEO_ID:
        try:
            import pandas as pd
            z = pd.read_parquet(lp)
            z = z[(z.geo_id == geo_id) & (z.harmonised_class == "built")]
            if not z.empty:
                data.append({"type": "scatter", "mode": "lines+markers", "x": z.year.tolist(), "y": z.share.tolist(), "name": "land cover (satellite)", "yaxis": "y2"})
                layout["yaxis2"] = {"title": "land cover (satellite)", "overlaying": "y", "side": "right", "range": [0, 1]}
        except Exception:
            pass
    return {"data": data, "layout": layout}

def run_projection(geo_id, target_class, horizon_end, model_id=None, scenario=None):
    started = time.perf_counter()
    res = compute_projection(geo_id, target_class, horizon_end, model_id, scenario)
    run_id = "r_" + uuid.uuid4().hex[:12]
    data = {"run_id": run_id, "model_id": res["model_id"], "series": res["series"], "figure": make_figure(res["series"], geo_id, target_class, res["last_year"]), "backtest": backtest_for(geo_id, target_class, res["model_id"]), "assumptions": res["assumptions"]}
    return data, res["warnings"], time.perf_counter() - started
