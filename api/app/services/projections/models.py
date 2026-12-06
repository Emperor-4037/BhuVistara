import hashlib
import numpy as np

from ...config import TARGET_CLASSES

MODEL_IDS = ["persistence_v1", "linear_trend_v1", "damped_trend_v1"]
MODEL_NAMES = {"persistence_v1": "Persistence", "linear_trend_v1": "Linear trend", "damped_trend_v1": "Damped trend"}

def _linear_fit(years, values, future):
    x = np.asarray(years, dtype=float); y = np.asarray(values, dtype=float)
    coef = np.polyfit(x, y, 1)
    fitted = np.polyval(coef, x)
    pred = np.polyval(coef, np.asarray(future, dtype=float))
    return pred, fitted, {"method": "linear"}

def fit_series(years, values, future, model_id):
    years = list(map(int, years)); values = np.asarray(values, dtype=float); future = list(map(int, future))
    if model_id == "persistence_v1":
        pred = np.repeat(values[-1], len(future)).astype(float)
        fitted = values[:-1].astype(float)
        return pred, fitted, {"method": "persistence"}
    if model_id == "linear_trend_v1" or len(values) < 4:
        return _linear_fit(years, values, future)
    try:
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        fit = ExponentialSmoothing(values, trend="add", damped_trend=True, initialization_method="estimated").fit(optimized=True)
        pred = np.asarray(fit.forecast(len(future)), dtype=float)
        fitted = np.asarray(fit.fittedvalues, dtype=float)
        return pred, fitted, {"method": "damped"}
    except Exception as e:
        pred, fitted, meta = _linear_fit(years, values, future)
        meta["fallback_from"] = "damped_trend_v1"
        meta["fallback_reason"] = type(e).__name__
        return pred, fitted, meta

def one_step_residuals(values, fitted, model_id):
    values = np.asarray(values, dtype=float); fitted = np.asarray(fitted, dtype=float)
    if model_id == "persistence_v1":
        r = values[1:] - fitted
    else:
        r = values - fitted
    r = r[np.isfinite(r)]
    if len(r) and r[0] == 0.0:
        r = r[1:]
    return r

def bootstrap_intervals(point, residuals, seed_text, B=2000):
    """Random-walk residual bootstrap: h-step error = sum of h resampled one-step residuals per path.
    Smoothed with a Silverman-bandwidth Gaussian kernel so quantiles stay distinct on small samples.
    Residuals are centred; band envelopes are made monotone in horizon."""
    point = np.asarray(point, dtype=float)
    residuals = np.asarray([x for x in residuals if np.isfinite(x)], dtype=float)
    if len(residuals) == 0:
        residuals = np.array([0.0])
    residuals = residuals - residuals.mean()
    seed = int(hashlib.sha256(seed_text.encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    sd = float(residuals.std())
    bandwidth = 1.06 * sd * len(residuals) ** (-0.2) if sd > 0 else 0.0
    draws = rng.choice(residuals, size=(B, len(point)), replace=True) + rng.normal(0.0, bandwidth, size=(B, len(point)))
    sims = point[None, :] + np.cumsum(draws, axis=1)
    lo80, hi80 = np.quantile(sims, 0.10, axis=0), np.quantile(sims, 0.90, axis=0)
    lo95, hi95 = np.quantile(sims, 0.025, axis=0), np.quantile(sims, 0.975, axis=0)
    return {
        "lo80": np.minimum.accumulate(lo80), "hi80": np.maximum.accumulate(hi80),
        "lo95": np.minimum.accumulate(lo95), "hi95": np.maximum.accumulate(hi95),
    }

def fit_all_classes(train_geo, future_years, model_id, B=2000):
    result, metas, clipped = {}, {}, False
    for target in TARGET_CLASSES:
        g = train_geo.sort_values("year")
        pred, fitted, meta = fit_series(g["year"].tolist(), g[target].to_numpy(), future_years, model_id)
        residuals = one_step_residuals(g[target].to_numpy(), fitted, model_id)
        intervals = bootstrap_intervals(pred, residuals, f"{model_id}:{target}:{g['year'].max()}:{len(g)}", B=B)
        result[target] = {"estimate": pred, **intervals}
        metas[target] = meta
    # joint clipping and renormalisation, then shift intervals by the point-estimate adjustment
    for i, year in enumerate(future_years):
        raw = np.array([result[t]["estimate"][i] for t in TARGET_CLASSES], dtype=float)
        clipped_raw = np.clip(raw, 0.0, 1.0)
        if not np.allclose(raw, clipped_raw): clipped = True
        s = clipped_raw.sum()
        norm = clipped_raw / s if s else np.repeat(1 / len(TARGET_CLASSES), len(TARGET_CLASSES))
        delta = raw - norm
        for j, target in enumerate(TARGET_CLASSES):
            result[target]["estimate"][i] = norm[j]
            for key in ("lo80", "hi80", "lo95", "hi95"):
                result[target][key][i] = float(np.clip(result[target][key][i] - delta[j], 0.0, 1.0))
    return result, {"target_metadata": metas, "clipping_occurred": clipped}
