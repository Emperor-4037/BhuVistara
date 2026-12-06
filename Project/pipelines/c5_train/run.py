import json
import pandas as pd

from api.app.config import PROCESSED_ROOT, STATE_GEO_ID, FOCUS_DISTRICTS, TARGET_CLASSES
from api.app.services.projections.data import load_selection
from api.app.services.projections.models import fit_all_classes, MODEL_IDS

OUT = PROCESSED_ROOT / "c5"

def run():
    train = pd.read_parquet(OUT / "train.parquet")
    selection = load_selection()["selection"]
    geos = [STATE_GEO_ID] + list(FOCUS_DISTRICTS)
    runs, values = [], []
    for geo in geos:
        g = train[train.geo_id == geo].sort_values("year")
        last = int(g.year.max())
        future = list(range(last + 1, 2031))
        run_id = "r_baseline_" + geo.replace("-", "_").lower()
        model_key = ",".join(sorted(set(selection.values())))
        runs.append({"run_id": run_id, "model_id": "selected_per_target", "scenario": None, "horizon_end": 2030, "created_at": "seed"})
        cache = {}
        for target in TARGET_CLASSES:
            model = selection[target]
            if model not in cache:
                cache[model] = fit_all_classes(g, future, model)[0]
            fc = cache[model][target]
            for i, year in enumerate(future):
                values.append({"run_id": run_id, "geo_id": geo, "year": int(year), "target_class": target, "model_id": model, "estimate": float(fc["estimate"][i]), "lo80": float(fc["lo80"][i]), "hi80": float(fc["hi80"][i]), "lo95": float(fc["lo95"][i]), "hi95": float(fc["hi95"][i])})

    # Persist every baseline model fit through 2030. Scenario moves are applied in the
    # service layer, so these cached fits keep explicit-model API calls interactive.
    cache_rows, fit_meta = [], {}
    for geo in sorted(train.geo_id.unique()):
        g = train[train.geo_id == geo].sort_values("year")
        last = int(g.year.max())
        future = list(range(last + 1, 2031))
        for model in MODEL_IDS:
            fc, meta = fit_all_classes(g, future, model)
            fit_meta[f"{geo}|{model}"] = {"clipping_occurred": bool(meta.get("clipping_occurred")), "target_metadata": meta.get("target_metadata", {})}
            for target in TARGET_CLASSES:
                for i, year in enumerate(future):
                    cache_rows.append({"geo_id": geo, "model_id": model, "target_class": target, "year": int(year), "estimate": float(fc[target]["estimate"][i]), "lo80": float(fc[target]["lo80"][i]), "hi80": float(fc[target]["hi80"][i]), "lo95": float(fc[target]["lo95"][i]), "hi95": float(fc[target]["hi95"][i])})
    pd.DataFrame(cache_rows).to_csv(OUT / "model_fit_cache.csv", index=False)
    (OUT / "model_fit_meta.json").write_text(json.dumps(fit_meta, indent=2), encoding="utf-8")
    (OUT / "projection_run.json").write_text(json.dumps(runs, indent=2), encoding="utf-8")
    pd.DataFrame(values).to_csv(OUT / "projection_value.csv", index=False)
    print(json.dumps({"baseline_runs": len(runs), "projection_values": len(values), "model_fit_cache_rows": len(cache_rows)}, indent=2))

if __name__ == "__main__":
    run()
