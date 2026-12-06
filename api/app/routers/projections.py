from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ..envelope import envelope
from ..config import STATE_GEO_ID, TARGET_CLASSES
from ..services.projections.data import load_models, load_backtest, load_train
from ..services.projections.service import run_projection, banner_text

router = APIRouter()
SOURCES = [{"source_id": "des_ndap", "licence": "to-verify"}]

class Scenario(BaseModel):
    annual_shift_pp: float = Field(ge=-1, le=1)
    shift_from: str

class RunRequest(BaseModel):
    geo_id: str
    target_class: str
    horizon_end: int
    model_id: Optional[str] = None
    scenario: Optional[Scenario] = None

def level_for(geo_id):
    return "state" if geo_id == STATE_GEO_ID else "district"

def meta_as_of(geo_id=None):
    try:
        train = load_train()
        if geo_id:
            year = int(train.loc[train.geo_id == geo_id, "year"].max())
        else:
            year = int(train.loc[train.level == "district", "year"].max())
    except Exception:
        year = 2021
    return f"{year}-06-30"

def penv(data, geo_id=None, warnings=None):
    return envelope(data, as_of=meta_as_of(geo_id), sources=SOURCES, banner=banner_text(level_for(geo_id or "")), warnings=warnings or ["Horizon capped at 2030."])

@router.get("/models")
def models():
    return penv({"items": load_models()})

@router.post("/run")
def run(req: RunRequest):
    if not 2024 <= int(req.horizon_end) <= 2030:
        raise HTTPException(422, "horizon_end must be between 2024 and 2030")
    if req.target_class not in TARGET_CLASSES:
        raise HTTPException(422, "unknown target_class")
    if req.scenario and req.scenario.shift_from not in {"net_area_sown", "fallow_total", "other"}:
        raise HTTPException(422, "unknown shift_from")
    try:
        scenario = req.scenario.model_dump() if req.scenario else None
        data, warnings, _ = run_projection(req.geo_id, req.target_class, req.horizon_end, req.model_id, scenario)
    except KeyError:
        raise HTTPException(404, "unknown geo_id")
    except ValueError as e:
        raise HTTPException(422, str(e))
    return penv(data, req.geo_id, warnings)

@router.get("/backtest")
def backtest(geo_id: str | None = None, target_class: str | None = None, model_id: str | None = None):
    df = load_backtest()
    if geo_id: df = df[df.geo_id == geo_id]
    if target_class: df = df[df.target_class == target_class]
    if model_id: df = df[df.model_id == model_id]
    items = []
    for r in df.head(500).itertuples():
        items.append({"model_id": r.model_id, "geo_id": r.geo_id, "target_class": r.target_class, "train_end": int(r.train_end), "test_years": [int(x) for x in str(r.test_years).split(";") if x], "mae": float(r.mae), "rmse": float(r.rmse), "interval_coverage_80": float(r.interval_coverage_80), "quantity_disagreement": float(r.quantity_disagreement), "allocation_disagreement": float(r.allocation_disagreement), "baseline_mae": float(r.baseline_mae)})
    return penv({"items": items}, geo_id)
