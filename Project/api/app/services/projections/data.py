import json
from ...config import PROCESSED_ROOT, TARGET_CLASSES

C5 = PROCESSED_ROOT / "c5"

def load_train():
    import pandas as pd
    return pd.read_parquet(C5 / "train.parquet")

def load_backtest():
    import pandas as pd
    return pd.read_csv(C5 / "backtest_metric.csv")

def load_models():
    return json.loads((C5 / "models.json").read_text(encoding="utf-8"))

def load_selection():
    return json.loads((C5 / "selection.json").read_text(encoding="utf-8"))

def load_baseline_values():
    import pandas as pd
    return pd.read_csv(C5 / "projection_value.csv")

def last_train_year(geo_id, train=None):
    train = load_train() if train is None else train
    return int(train.loc[train.geo_id == geo_id, "year"].max())
