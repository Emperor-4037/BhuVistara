import numpy as np

from ...config import PROCESSED_ROOT
from ...geo_ids import district_name
from .retrieve import retrieve, passage_shape
from .service import embedder, load_documents

def related_documents(doc_id=None, topic=None, geo_id=None, k=5):
    path = PROCESSED_ROOT / "c2" / "doc_embeddings.parquet"
    docs = load_documents()
    if not path.exists():
        return []
    import pandas as pd
    df = pd.read_parquet(path)
    mat = np.vstack(df["embedding"].to_numpy())
    if doc_id:
        hit = df.index[df["doc_id"] == doc_id]
        if len(hit) == 0: return []
        q = mat[int(hit[0])]
    else:
        query = topic or "land use, land records"
        if geo_id:
            try: query = district_name(geo_id) + " land use, land records"
            except Exception: pass
        q = embedder().encode([query], normalize_embeddings=True)[0]
    sims = mat @ q / (np.linalg.norm(mat, axis=1) * max(np.linalg.norm(q), 1e-9))
    order = np.argsort(-sims)
    items = []
    meta = {d["doc_id"]: d for d in docs}
    for ix in order:
        did = df.iloc[int(ix)]["doc_id"]
        if did == doc_id: continue
        query = topic or "land use, land records"
        if geo_id:
            try: query = district_name(geo_id) + " land use, land records"
            except Exception: pass
        passage = retrieve(query, filters={"doc_id": [did]}, top_k=1)
        reason = passage[0]["text"][:220] if passage else "Document-level semantic similarity"
        d = meta.get(did, {})
        items.append({"doc_id": did, "title": d.get("title", did), "doc_type": d.get("doc_type", "research"), "score": float(sims[int(ix)]), "reason": reason})
        if len(items) >= k: break
    return items
