import json
import shutil
import uuid
import hashlib
import datetime
from datetime import date
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse

from ..envelope import envelope
from ..config import PROCESSED_ROOT, STORAGE_ROOT
from ..services import repository as svc
from ..services.ingest.pii import scan_file

router = APIRouter()
AS_OF = "2026-12-01"

def env(data, warnings=None):
    return envelope(data, as_of=AS_OF, sources=[], warnings=warnings)

@router.get("/datasets")
def list_datasets(component: str | None = None, q: str | None = None, limit: int = 50, offset: int = 0):
    return env(svc.filter_rows(svc.datasets(), q=q, limit=limit, offset=offset, component=component))

@router.get("/datasets/{dataset_id}")
def get_dataset(dataset_id: str):
    row = next((r for r in svc.datasets() if r.get("dataset_id") == dataset_id), None)
    if not row:
        raise HTTPException(404, "dataset not found")
    out = dict(row)
    out["source"] = svc.sources().get(row.get("source_id"), {"source_id": row.get("source_id"), "licence": row.get("licence", "to-verify")})
    return env(out)

@router.get("/documents")
def list_documents(doc_type: str | None = None, jurisdiction: str | None = None, q: str | None = None, limit: int = 50, offset: int = 0):
    return env(svc.filter_rows(svc.documents(), q=q, limit=limit, offset=offset, doc_type=doc_type, jurisdiction=jurisdiction))

@router.get("/documents/{doc_id}")
def get_document(doc_id: str):
    row = next((r for r in svc.documents() if r.get("doc_id") == doc_id), None)
    if not row:
        raise HTTPException(404, "document not found")
    return env(row)

@router.get("/documents/{doc_id}/file")
def get_document_file(doc_id: str):
    path = STORAGE_ROOT / "documents" / f"{doc_id}.pdf"
    if not path.exists():
        raise HTTPException(404, "document file not found")
    return FileResponse(path, media_type="application/pdf", filename=f"{doc_id}.pdf")

@router.post("/uploads", status_code=201)
def upload_file(file: UploadFile = File(...), title: str = Form(...), source_url: str = Form(...), licence: str = Form(...), as_of_date: str | None = Form(None)):
    quarantine = STORAGE_ROOT / "quarantine"
    quarantine.mkdir(parents=True, exist_ok=True)
    upload_id = "up_" + uuid.uuid4().hex[:10]
    suffix = Path(file.filename or "upload").suffix.lower()
    if suffix not in {".pdf", ".csv", ".txt"}:
        raise HTTPException(422, "only PDF, CSV and text uploads are supported")
    qpath = quarantine / f"{upload_id}{suffix}"
    with qpath.open("wb") as fh:
        shutil.copyfileobj(file.file, fh)
    hits = scan_file(qpath)
    rejected = bool(hits)
    decision = "rejected" if rejected else "accepted"
    dataset_id = None
    warnings = []
    stored = STORAGE_ROOT / "uploads" / qpath.name
    if rejected:
        qpath.unlink(missing_ok=True)
        warnings.append("File contains personal identifiers and was not stored.")
    else:
        stored.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(qpath), stored)
        sha = hashlib.sha256(stored.read_bytes()).hexdigest()
        row_count = None
        if suffix == ".csv":
            try:
                row_count = max(sum(1 for _ in stored.open(encoding="utf-8", errors="replace")) - 1, 0)
            except Exception:
                pass
        dataset_id = "ds_upload_" + upload_id.removeprefix("up_")
        row = {
            "dataset_id": dataset_id, "title": title, "source_id": "user_upload", "format": suffix.lstrip("."),
            "row_count": row_count, "spatial_coverage": "unknown", "temporal_coverage": "unknown",
            "as_of_date": as_of_date or str(date.today()), "as_of_basis": "retrieved", "retrieved_at": str(date.today()),
            "licence": licence, "pii_status": "none", "sha256": sha,
            "quality_flags": {"source_url": source_url}, "component_tags": ["C1"], "file_path": str(stored)
        }
        upath = PROCESSED_ROOT / "c1" / "uploads.json"
        upath.parent.mkdir(parents=True, exist_ok=True)
        rows = json.loads(upath.read_text(encoding="utf-8")) if upath.exists() else []
        rows.append(row)
        upath.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        svc.clear_cache()
    log = {"upload_id": upload_id, "filename_sha256": hashlib.sha256((file.filename or "").encode()).hexdigest(), "sha256": None, "pii_hits": hits, "decision": decision}
    if stored.exists():
        log["sha256"] = hashlib.sha256(stored.read_bytes()).hexdigest()
    log["ts"] = datetime.datetime.now(datetime.UTC).isoformat()
    logpath = PROCESSED_ROOT / "c1" / "upload_scan.jsonl"
    logpath.parent.mkdir(parents=True, exist_ok=True)
    with logpath.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(log) + "\n")
    out_hits = [{"type": h["type"], "count": h["count"], "pages": h.get("locations", [])} for h in hits]
    return env({"upload_id": upload_id, "decision": decision, "dataset_id": dataset_id, "pii_hits": out_hits}, warnings=warnings)
