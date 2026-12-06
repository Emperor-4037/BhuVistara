import json
from functools import lru_cache
from ..config import PROCESSED_ROOT

C1 = PROCESSED_ROOT / "c1"

def _read(name, default):
    p = C1 / name
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))

@lru_cache(maxsize=1)
def sources():
    rows = _read("sources.json", [])
    return {r["source_id"]: r for r in rows}

@lru_cache(maxsize=1)
def datasets():
    rows = _read("datasets.json", [])
    up = C1 / "uploads.json"
    if up.exists():
        rows = rows + json.loads(up.read_text(encoding="utf-8"))
    return rows

@lru_cache(maxsize=1)
def documents():
    return _read("documents.json", [])

def clear_cache():
    sources.cache_clear(); datasets.cache_clear(); documents.cache_clear()

def filter_rows(rows, q=None, limit=50, offset=0, **filters):
    out = rows
    for key, val in filters.items():
        if val is not None:
            if key == "component":
                out = [r for r in out if val in r.get("component_tags", [])]
            else:
                out = [r for r in out if r.get(key) == val]
    if q:
        needle = q.casefold()
        out = [r for r in out if needle in (r.get("title", "") + " " + r.get("dataset_id", "") + " " + r.get("doc_id", "")).casefold()]
    return {"total": len(out), "items": out[offset:offset + limit]}
