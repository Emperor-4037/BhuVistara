import json
import pandas as pd

from api.app.config import DATASETS_ROOT, PROCESSED_ROOT, STATE_GEO_ID, TARGET_CLASSES
from api.app.geo_ids import geo_id_for_district, norm_name, validate_lus_mapping

OUT = PROCESSED_ROOT / "c5" / "train.parquet"
AREA_COLS = {
    "net_area_sown": "net_area_sown_ha",
    "non_agricultural_uses": "non_agricultural_uses_ha",
    "fallow_total": "fallow_land_total_ha",
    "forests": "forests_ha",
}

def canonical_lus_name(name):
    # Match the 13-parent Census/boundary spellings used in geo_ids.
    n = norm_name(name)
    reverse = {
        "y s r": "Y.S.R.", "sri potti sriramulu nellore": "Sri Potti Sriramulu Nellore",
        "visakhapatnam": "Visakhapatnam"
    }
    return reverse.get(n, str(name).strip())

def shares_from_areas(df):
    out = pd.DataFrame()
    out["year"] = df["year"].astype(int)
    out["reporting_area_ha"] = df["reporting_area_ha"].astype(float)
    denom = df["reporting_area_ha"].replace(0, pd.NA).astype(float)
    partial = 0.0
    for target, col in AREA_COLS.items():
        out[target] = df[col].astype(float) / denom
        partial = partial + out[target].fillna(0)
    out["other"] = (1.0 - partial).clip(lower=0)
    total = out[TARGET_CLASSES].sum(axis=1)
    for target in TARGET_CLASSES:
        out[target] = out[target] / total
    return out

def extract():
    c3 = PROCESSED_ROOT / "c3" / "indicator_value.parquet"
    if c3.exists():
        print("C5 extract: using data/processed/c3/indicator_value.parquet")
        iv = pd.read_parquet(c3)
        idmap = {
            "net_area_sown": "lus_net_sown_share",
            "non_agricultural_uses": "lus_non_agri_share",
            "fallow_total": "lus_fallow_share",
            "forests": "lus_forests_share",
            "other": "lus_other_share",
        }
        wanted = list(idmap.values()) + ["lus_reporting_area_ha"]
        d = iv[iv.indicator_id.isin(wanted) & iv.period_label.str.fullmatch(r"\d{4}")].copy()
        d["year"] = d.period_label.astype(int)
        p = d.pivot_table(index=["geo_id", "year"], columns="indicator_id", values="value", aggfunc="first").reset_index()
        rows = []
        for r in p.to_dict("records"):
            if r["geo_id"] == STATE_GEO_ID:
                level, name = "state", "Andhra Pradesh"
            elif str(r["geo_id"]).startswith("AP-D-") and 2014 <= int(r["year"]) <= 2021:
                level, name = "district", str(r["geo_id"])
            else:
                continue
            row = {"geo_id": r["geo_id"], "level": level, "district_name": name, "year": int(r["year"]), "reporting_area_ha": float(r["lus_reporting_area_ha"])}
            for target, iid in idmap.items():
                row[target] = float(r[iid])
            rows.append(row)
        train = pd.DataFrame(rows).sort_values(["geo_id", "year"])
        counts = train[train.level == "district"].groupby("year").geo_id.nunique().to_dict()
        bad = {y: n for y, n in counts.items() if n != 13}
        if bad or sorted(counts) != list(range(2014, 2022)):
            raise AssertionError(f"expected 13 districts per year 2014-2021 from C3, got {counts}")
        OUT.parent.mkdir(parents=True, exist_ok=True)
        train.to_parquet(OUT, index=False)
        print(f"C5 train rows={len(train)} path={OUT} source=c3")
        return train
    print("C5 extract fallback: deriving shares from ap_nine_fold_lus_clean.csv because C3 indicator_value.parquet is absent")
    raw = pd.read_csv(DATASETS_ROOT / "Datasets_Separated" / "01_AP_Nine_Fold_LUS" / "ap_nine_fold_lus_clean.csv")
    raw = raw[raw["year"] >= 2014].copy()
    raw["canonical"] = raw["district_name"].map(canonical_lus_name)
    d13 = raw[raw["year"].between(2014, 2021)].copy()
    validate_lus_mapping(d13["canonical"])
    rows = []
    for (name, year), grp in d13.groupby(["canonical", "year"], sort=True):
        sh = shares_from_areas(grp.iloc[[0]].reset_index(drop=True)).iloc[0]
        rows.append({"geo_id": geo_id_for_district(name), "level": "district", "district_name": name, "year": int(year), "reporting_area_ha": float(grp.iloc[0]["reporting_area_ha"]), **{t: float(sh[t]) for t in TARGET_CLASSES}})
    counts = pd.DataFrame(rows).groupby("year")["geo_id"].nunique().to_dict()
    bad = {y: n for y, n in counts.items() if n != 13}
    if bad or sorted(counts) != list(range(2014, 2022)):
        raise AssertionError(f"expected 13 districts per year 2014-2021, got {counts}")
    numeric = ["reporting_area_ha"] + [AREA_COLS[t] for t in AREA_COLS]
    state_src = raw.groupby("year", as_index=False)[numeric].sum()
    for _, r in state_src.iterrows():
        one = pd.DataFrame([{**{c: r[c] for c in numeric}, "year": r["year"]}])
        sh = shares_from_areas(one).iloc[0]
        rows.append({"geo_id": STATE_GEO_ID, "level": "state", "district_name": "Andhra Pradesh", "year": int(r["year"]), "reporting_area_ha": float(r["reporting_area_ha"]), **{t: float(sh[t]) for t in TARGET_CLASSES}})
    train = pd.DataFrame(rows).sort_values(["geo_id", "year"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    train.to_parquet(OUT, index=False)
    print(f"C5 train rows={len(train)} path={OUT}")
    return train

if __name__ == "__main__":
    extract()
