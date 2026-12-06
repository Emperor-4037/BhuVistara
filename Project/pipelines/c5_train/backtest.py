import json
import pandas as pd

from api.app.config import PROCESSED_ROOT, TARGET_CLASSES
from api.app.services.projections.backtest import run_backtest, select_models
from api.app.services.projections.models import MODEL_IDS, MODEL_NAMES

OUT = PROCESSED_ROOT / "c5"

def run():
    train = pd.read_parquet(OUT / "train.parquet")
    bt = run_backtest(train)
    bt.to_csv(OUT / "backtest_metric.csv", index=False)
    selection, detail = select_models(bt)
    (OUT / "selection.json").write_text(json.dumps({"selection": selection, "detail": detail}, indent=2), encoding="utf-8")
    models = []
    for model_id in MODEL_IDS:
        selected_targets = [t for t in TARGET_CLASSES if selection[t] == model_id]
        if not selected_targets:
            continue
        models.append({
            "model_id": model_id, "name": MODEL_NAMES[model_id], "target_classes": selected_targets,
            "train_start": 2014, "train_end": 2021, "max_horizon": 2030,
            "beats_baseline": model_id != "persistence_v1", "model_card_url": "docs/model_card_c5.md"
        })
    (OUT / "models.json").write_text(json.dumps(models, indent=2), encoding="utf-8")
    print(json.dumps({"backtest_rows": len(bt), "selection": selection}, indent=2))
    return bt

if __name__ == "__main__":
    run()
