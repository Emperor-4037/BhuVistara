import csv
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import fitz
import pandas as pd
import yaml

from api.app.config import DATA_ROOT, DATASETS_ROOT, PROCESSED_ROOT, PROJECT_ROOT, STORAGE_ROOT
from api.app.services.ingest.pii import scan_file, blocking_hits, review_hits

C1_OUT = PROCESSED_ROOT / "c1"
RAW_OUT = PROJECT_ROOT / "data" / "raw"
HERE = Path(__file__).resolve().parent

class PiiBlockError(RuntimeError):
    pass

def resolve_input(rel: str, root: str = "datasets") -> Path:
    base = DATA_ROOT if root == "data" else DATASETS_ROOT
    return (base / rel).resolve()

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def count_rows(path: Path):
    try:
        suffix = path.suffix.lower()
        if suffix == ".csv":
            with path.open("rb") as f:
                return max(sum(1 for _ in f) - 1, 0)
        if suffix in {".xlsx", ".xls"}:
            return sum(len(pd.read_excel(path, sheet_name=None)[s]) for s in pd.ExcelFile(path).sheet_names)
        if suffix == ".parquet":
            return len(pd.read_parquet(path))
        if suffix == ".geojson":
            return len(json.loads(path.read_text(encoding="utf-8")).get("features", []))
    except Exception:
        return None
    return None

def load_yaml(name):
    return yaml.safe_load((HERE / name).read_text(encoding="utf-8"))

def run(verbose=True):
    C1_OUT.mkdir(parents=True, exist_ok=True)
    RAW_OUT.mkdir(parents=True, exist_ok=True)
    (STORAGE_ROOT / "documents").mkdir(parents=True, exist_ok=True)
    allow = load_yaml("allowlist.yaml")
    sources = load_yaml("sources.yaml")["sources"]
    retrieved = datetime.now(timezone.utc).date().isoformat()
    datasets, documents, missing, blocked = [], [], [], []
    seen_hashes = {}
    prior_docs = {}
    prior_path = C1_OUT / "documents.json"
    if prior_path.exists():
        try:
            prior_docs = {d["doc_id"]: d for d in json.loads(prior_path.read_text(encoding="utf-8"))}
        except Exception:
            pass

    for entry in allow["files"]:
        src = resolve_input(entry["path"], entry.get("root", "datasets"))
        if not src.exists():
            missing.append(entry["path"])
            continue
        sha = sha256_file(src)
        if sha in seen_hashes and entry.get("kind") != "document":
            # Catalogue the de-duplicated preferred copy only.
            continue
        seen_hashes.setdefault(sha, entry["path"])
        hits = scan_file(src)
        bad = blocking_hits(hits)
        if bad:
            blocked.append({"path": entry["path"], "hits": [{"type": h["type"], "count": h["count"], "locations": h["locations"]} for h in bad]})
            continue
        quality_flags = {}
        reviews = review_hits(hits)
        if reviews:
            quality_flags["pii_review"] = reviews
        raw_dest = RAW_OUT / entry["dataset_id"] / src.name
        raw_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, raw_dest)
        if entry.get("kind") == "document":
            mrows = list(csv.DictReader((C1_OUT / "documents_manifest.csv").open(encoding="utf-8")))
            m = next((r for r in mrows if r["doc_id"] == entry["dataset_id"]), None)
            if not m:
                continue
            dest = STORAGE_ROOT / "documents" / f"{m['doc_id']}.pdf"
            shutil.copy2(src, dest)
            pages = 0
            try:
                with fitz.open(dest) as pdf:
                    pages = pdf.page_count
            except Exception:
                pass
            doc = dict(m)
            for key in ["year", "pages"]:
                if doc.get(key):
                    try: doc[key] = int(doc[key])
                    except Exception: pass
            doc.update({
                "effective_from": m.get("effective_from") or None,
                "status_checked_on": m.get("status_checked_on") or None,
                "sha256": sha,
                "pages": pages,
                "ocr_pages": prior_docs.get(m["doc_id"], {}).get("ocr_pages", []),
                "ocr_attempted_pages": prior_docs.get(m["doc_id"], {}).get("ocr_attempted_pages", []),
                "file_path": str(dest),
                "retrieved_at": retrieved,
                "pii_status": "none",
                "quality_flags": quality_flags,
            })
            if not m.get("year"):
                doc.pop("year", None)
            documents.append(doc)
        else:
            row_count = count_rows(src)
            fmt = src.suffix.lower().lstrip(".")
            temporal = "unknown"
            spatial = "unknown"
            if "nine_fold" in src.name:
                temporal = "1998-2023"; spatial = "Andhra Pradesh districts"
                quality_flags["split_break_pre_2014"] = True
            if "census" in src.name:
                temporal = "2011"; spatial = "Andhra Pradesh districts"
            if "boundaries" in str(src) or "ap_districts" in src.name or "ap_mandals" in src.name:
                spatial = "Andhra Pradesh"
            temporal = entry.get("temporal_coverage", temporal)
            spatial = entry.get("spatial_coverage", spatial)
            datasets.append({
                "dataset_id": entry["dataset_id"], "title": src.stem.replace("_", " "), "source_id": infer_source(entry["path"]),
                "file_path": str(raw_dest), "sha256": sha, "format": fmt, "row_count": row_count,
                "spatial_coverage": spatial, "temporal_coverage": temporal,
                "as_of_date": entry["as_of_date"], "as_of_basis": entry["as_of_basis"],
                "retrieved_at": retrieved, "licence": entry.get("licence") or "to-verify",
                "pii_status": "none", "quality_flags": quality_flags, "cleaning_log": "Catalogued byte-identical input; component-specific cleaning happens downstream.",
                "version": "v1", "component_tags": entry.get("component_tags", ["C1"])
            })
    (C1_OUT / "sources.json").write_text(json.dumps(sources, indent=2), encoding="utf-8")
    (C1_OUT / "datasets.json").write_text(json.dumps(datasets, indent=2), encoding="utf-8")
    (C1_OUT / "documents.json").write_text(json.dumps(documents, indent=2), encoding="utf-8")
    summary = {"datasets": len(datasets), "documents": len(documents), "missing": missing, "blocked": blocked, "retrieved_at": retrieved}
    (C1_OUT / "ingest_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    if verbose:
        print(json.dumps(summary, indent=2))
    if blocked:
        raise PiiBlockError(json.dumps(blocked, indent=2))
    return summary

def infer_source(path):
    p = path.lower()
    if "nine_fold" in p or "metadata-for-lus" in p: return "des_ndap"
    if "dilrmp" in p or "naksha" in p or "ngdrs" in p: return "dilrmp_mis"
    if "census" in p: return "census_2011"
    if "rainfall" in p: return "imd"
    if "wasteland" in p: return "ogd_india"
    if "bhuvan" in p: return "nrsc_bhuvan"
    if "forest_cover" in p: return "fsi"
    if "icrisat" in p: return "icrisat"
    if "india_land_indicators" in p: return "worldbank"
    if "act_" in p or "research_paper" in p: return "india_code"
    return "des_ndap" if "lus" in p else "dilrmp_mis"

if __name__ == "__main__":
    run()
