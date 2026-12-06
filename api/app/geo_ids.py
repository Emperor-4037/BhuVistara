import csv
import json
import re
from functools import lru_cache
from .config import DATASETS_ROOT, STATE_GEO_ID

def norm_name(name: str) -> str:
    x = re.sub(r"[^a-z0-9]+", " ", str(name).lower()).strip()
    fixes = {
        "visakhapatanam": "visakhapatnam",
        "kadapa": "y s r",
        "ysr": "y s r",
        "y s r kadapa": "y s r",
        "spsr nellore": "sri potti sriramulu nellore",
        "sri potti sriramulu nellore": "sri potti sriramulu nellore",
        "nellore": "sri potti sriramulu nellore",
    }
    return fixes.get(x, x)

@lru_cache(maxsize=1)
def district_geo_ids():
    path = DATASETS_ROOT / "Datasets_Separated" / "03_AP_Boundaries" / "ap_districts_13_2011.geojson"
    data = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for f in data["features"]:
        p = f["properties"]
        out[norm_name(p["dtname"])] = (p["dtname"], "AP-D-" + str(p["dtcode11"]))
    hpath = DATASETS_ROOT / "dataset_evaluation" / "05_district_name_harmonization.csv"
    apath = DATASETS_ROOT.parent / "data" / "processed" / "c4" / "geo_alias.csv"
    if apath.exists():
        with apath.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if row.get("geo_id") and row.get("alias"):
                    canonical = row.get("canonical_name") or row["alias"]
                    out.setdefault(norm_name(row["alias"]), (canonical, row["geo_id"]))
    if hpath.exists():
        with hpath.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                parent = row.get("canonical_2011_parent") or ""
                if parent and "/" not in parent and norm_name(parent) in out:
                    canonical, gid = out[norm_name(parent)]
                    for alias in {row.get("raw_district_name", ""), parent}:
                        if alias:
                            out.setdefault(norm_name(alias), (canonical, gid))
    return out

def geo_id_for_district(name: str) -> str:
    key = norm_name(name)
    if key not in district_geo_ids():
        raise KeyError(f"unknown 2011 district name: {name}")
    return district_geo_ids()[key][1]

def district_name(geo_id: str) -> str:
    for canonical, gid in district_geo_ids().values():
        if gid == geo_id:
            return canonical
    if geo_id == STATE_GEO_ID:
        return "Andhra Pradesh"
    raise KeyError(geo_id)

def validate_lus_mapping(names):
    missing = [n for n in sorted(set(names)) if norm_name(n) not in district_geo_ids()]
    if missing:
        raise ValueError(f"LUS districts not mapped to 13 2011 boundaries: {missing}")
    return True
