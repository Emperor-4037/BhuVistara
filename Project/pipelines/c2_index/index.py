import json
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
from api.app.services.rag.service import get_qdrant, embedder
from qdrant_client import models

from api.app.config import COLLECTION, PROCESSED_ROOT

CHUNKS = PROCESSED_ROOT / "chunks" / "chunks.jsonl"
DOCS = PROCESSED_ROOT / "c1" / "documents.json"
OUT = PROCESSED_ROOT / "c2" / "doc_embeddings.parquet"

def point_uuid(chunk_id):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "bhuvistara:" + chunk_id))

def load_inputs():
    chunks = [json.loads(x) for x in CHUNKS.open(encoding="utf-8")]
    docs = {d["doc_id"]: d for d in json.loads(DOCS.read_text(encoding="utf-8"))}
    return chunks, docs

def run(batch_size=64):
    chunks, docs = load_inputs()
    client = get_qdrant()
    names = {c.name for c in client.get_collections().collections}
    if COLLECTION not in names:
        client.create_collection(collection_name=COLLECTION, vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE))
    for field in ("doc_type", "jurisdiction", "legal_status", "doc_id"):
        try: client.create_payload_index(COLLECTION, field, models.PayloadSchemaType.KEYWORD)
        except Exception: pass
    model = embedder()
    doc_vectors = {}
    for start in range(0, len(chunks), batch_size):
        part = chunks[start:start + batch_size]
        vectors = model.encode([c["text"] for c in part], normalize_embeddings=True, show_progress_bar=False)
        points = []
        for c, v in zip(part, vectors):
            d = docs.get(c["doc_id"], {})
            payload = {
                "chunk_id": c["chunk_id"], "doc_id": c["doc_id"], "title": d.get("title"), "short_title": d.get("short_title"),
                "doc_type": d.get("doc_type"), "jurisdiction": d.get("jurisdiction"), "legal_status": d.get("legal_status"),
                "effective_from": d.get("effective_from"), "status_checked_on": d.get("status_checked_on"),
                "section_path": c.get("section_path"), "page_start": c.get("page_start"), "page_end": c.get("page_end"),
                "is_ocr": bool(c.get("is_ocr")), "source_url": d.get("source_url"), "text": c.get("text")
            }
            points.append(models.PointStruct(id=point_uuid(c["chunk_id"]), vector=np.asarray(v).tolist(), payload=payload))
            doc_vectors.setdefault(c["doc_id"], []).append(np.asarray(v))
        client.upsert(collection_name=COLLECTION, points=points)
        print(f"indexed {min(start+batch_size,len(chunks))}/{len(chunks)}")
    rows = [{"doc_id": did, "embedding": np.mean(np.vstack(vs), axis=0).astype(float)} for did, vs in doc_vectors.items()]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(OUT, index=False)
    print(json.dumps({"indexed_chunks": len(chunks), "documents": len(rows), "collection": COLLECTION}))
    return {"indexed_chunks": len(chunks), "documents": len(rows)}

def collection_count():
    try:
        return get_qdrant().count(COLLECTION).count
    except Exception:
        return 0

if __name__ == "__main__":
    run()
