import csv
from io import BytesIO

from fastapi.testclient import TestClient
from api.app.main import app
from api.app.services.ingest.pii import scan_text, scan_csv_bytes, scan_file, blocking_hits, verhoeff_valid
from api.app.routers import repository as repository_router

def valid_aadhaar():
    prefix = "23456789012"  # eleven data digits; brute-force the twelfth checksum digit
    assert len(prefix) == 11
    for d in "0123456789":
        x = prefix + d
        if verhoeff_valid(x):
            return x
    raise AssertionError("fixture generation failed")

def test_verhoeff_fixture_and_clean_text():
    a = valid_aadhaar()
    assert verhoeff_valid(a)
    hits = scan_text(f"Aadhaar {a} and PAN ABCDE1234F and phone 9876543210 and mail x@example.org S/o Ravi", page=2)
    kinds = {h["type"] for h in hits}
    assert {"aadhaar", "pan", "phone", "email", "relation_name"} <= kinds
    assert all("locations" in h for h in hits)
    assert scan_text("District aggregate land use statistics only.") == []

def test_csv_numeric_measurements_are_not_identifiers():
    # Regression: fractional digits of decimal areas/coordinates must not be treated as standalone identifiers.
    data = b"district,value\nKrishna,62147.855615203145\n"
    assert scan_csv_bytes(data) == []

def test_xlsx_numeric_measurements_are_not_identifiers_but_real_ids_still_block(tmp_path):
    import pandas as pd
    ok = tmp_path / "ok.xlsx"
    pd.DataFrame({"forest_area_pct": [24.436043441556], "year": [2023]}).to_excel(ok, index=False)
    assert blocking_hits(scan_file(ok)) == []
    bad = tmp_path / "bad.xlsx"
    pd.DataFrame({"note": [f"id {valid_aadhaar()}"]}).to_excel(bad, index=False)
    assert [h["type"] for h in blocking_hits(scan_file(bad))] == ["aadhaar"]

def test_e7_accept_and_reject(tmp_path, monkeypatch):
    monkeypatch.setattr(repository_router, "STORAGE_ROOT", tmp_path / "storage")
    monkeypatch.setattr(repository_router, "PROCESSED_ROOT", tmp_path / "processed")
    client = TestClient(app)
    clean = BytesIO(b"column\naggregate statistic\n")
    r = client.post("/api/v1/repository/uploads", files={"file": ("clean.csv", clean, "text/csv")}, data={"title": "clean", "source_url": "x", "licence": "test"})
    assert r.status_code == 201, r.text
    assert r.json()["data"]["decision"] == "accepted"
    a = valid_aadhaar()
    bad = BytesIO(("column\n" + a + "\n").encode())
    r = client.post("/api/v1/repository/uploads", files={"file": ("bad.csv", bad, "text/csv")}, data={"title": "bad", "source_url": "x", "licence": "test"})
    assert r.status_code == 201
    body = r.json()["data"]
    assert body["decision"] == "rejected"
    assert any(h["type"] == "aadhaar" for h in body["pii_hits"])
    assert a not in r.text
