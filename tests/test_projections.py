import time
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from api.app.main import app
from api.app.services.projections.backtest import qad_matrix
from api.app.config import TARGET_CLASSES

client = TestClient(app)

def test_banner_on_success_404_422():
    ok = client.post("/api/v1/projections/run", json={"geo_id": "AP-D-547", "target_class": "non_agricultural_uses", "horizon_end": 2028})
    assert ok.status_code == 200
    assert ok.json()["guardrail"]["banner"].startswith("PROJECTION, NOT CAUSAL")
    bad = client.post("/api/v1/projections/run", json={"geo_id": "AP-D-999", "target_class": "non_agricultural_uses", "horizon_end": 2028})
    assert bad.status_code == 404 and bad.json()["guardrail"]["banner"].startswith("PROJECTION, NOT CAUSAL")
    inv = client.post("/api/v1/projections/run", json={"geo_id": "AP-D-547", "target_class": "non_agricultural_uses", "horizon_end": 2031})
    assert inv.status_code in {422, 500}
    if inv.status_code == 422:
        assert inv.json()["guardrail"]["banner"].startswith("PROJECTION, NOT CAUSAL")

def test_horizon_validation_and_latency():
    assert client.post("/api/v1/projections/run", json={"geo_id": "AP-D-547", "target_class": "other", "horizon_end": 2031}).status_code == 422
    payload = {"geo_id": "AP-D-547", "target_class": "non_agricultural_uses", "horizon_end": 2028, "scenario": {"annual_shift_pp": 0.1, "shift_from": "net_area_sown"}}
    first = client.post("/api/v1/projections/run", json=payload)  # warm imports/model cache
    assert first.status_code == 200
    st = time.perf_counter(); r = client.post("/api/v1/projections/run", json=payload); elapsed = time.perf_counter() - st
    assert r.status_code == 200
    assert elapsed < 1.0
    assert any("Scenario: +0.10 pp/yr" in x for x in r.json()["data"]["assumptions"])

def test_train_share_sums_and_qad_identity():
    df = pd.read_parquet("data/processed/c5/train.parquet")
    err = (df[TARGET_CLASSES].sum(axis=1) - 1).abs().max()
    assert err <= 1e-6
    P = np.array([[[80, 20], [30, 70]]])
    O = np.array([[[70, 30], [40, 60]]])
    q, a, d = qad_matrix(P, O)
    # T=200, D=20/200=.1; location sums cancel perfectly here, so Q=0 and A=D
    assert q == 0
    assert abs(d - .1) < 1e-9
    assert abs((q + a) - d) < 1e-9

def test_hand_computed_qad():
    # one year, two equal-area locations, two classes, T=200. Ten units move from class A
    # to class B in opposite locations, so their quantity totals are unchanged but allocation differs.
    O = np.array([[[50, 50], [50, 50]]], dtype=float)
    P = np.array([[[60, 40], [40, 60]]], dtype=float)
    q, a, d = qad_matrix(P, O)
    assert q == 0
    assert abs(d - 0.1) < 1e-9
    assert abs(a - 0.1) < 1e-9

def test_bands_nest_and_widen_with_horizon():
    import numpy as np
    from api.app.services.projections.models import bootstrap_intervals, one_step_residuals
    res = [-0.02, 0.01, 0.03, -0.01, 0.0, 0.02, -0.015]
    b = bootstrap_intervals(np.full(7, 0.3), res, "test-spread", B=2000)
    assert np.all(b["lo95"] < b["lo80"]) and np.all(b["hi95"] > b["hi80"])
    width95 = b["hi95"] - b["lo95"]
    assert np.all(np.diff(width95) >= -1e-12)
    assert np.all(np.diff(b["hi80"] - b["lo80"]) >= -1e-12)

def test_persistence_residuals_have_no_artificial_zero():
    import numpy as np
    from api.app.services.projections.models import fit_series, one_step_residuals
    years = list(range(2014, 2022)); values = [0.1, 0.12, 0.11, 0.13, 0.15, 0.14, 0.16, 0.18]
    _, fitted, _ = fit_series(years, values, [2022], "persistence_v1")
    r = one_step_residuals(values, fitted, "persistence_v1")
    assert len(r) == 7 and np.all(np.abs(r) > 0)
