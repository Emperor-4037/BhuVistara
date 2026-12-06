from .service import get_qdrant, encode_query, reranker, sigmoid
from qdrant_client import models
from ...config import COLLECTION

def _filter(filters):
    if not filters:
        return None
    must = []
    for key in ("jurisdiction", "doc_type", "doc_id"):
        vals = filters.get(key) if isinstance(filters, dict) else getattr(filters, key, None)
        if vals:
            must.append(models.FieldCondition(key=key, match=models.MatchAny(any=list(vals))))
    return models.Filter(must=must) if must else None

def dense_search(query, filters=None, limit=20):
    vec = encode_query(query)
    res = get_qdrant().query_points(collection_name=COLLECTION, query=vec, query_filter=_filter(filters), limit=limit, with_payload=True)
    out = []
    for p in res.points:
        row = dict(p.payload or {})
        row["dense_score"] = float(p.score)
        row["point_id"] = str(p.id)
        out.append(row)
    return out


import json, math, os, re
from functools import lru_cache
from ...config import PROCESSED_ROOT

def _tokens(text):
    return re.findall(r"[a-z0-9]+", str(text).lower())

@lru_cache(maxsize=1)
def _bm25_corpus():
    path = PROCESSED_ROOT / "chunks" / "chunks.jsonl"
    rows = []
    if path.exists():
        docs = {}
        dp = PROCESSED_ROOT / "c1" / "documents.json"
        if dp.exists():
            docs = {d.get("doc_id"): d for d in json.loads(dp.read_text(encoding="utf-8"))}
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line); d = docs.get(r.get("doc_id"), {})
                for k in ("title", "short_title", "doc_type", "jurisdiction", "legal_status", "effective_from", "status_checked_on", "source_url"):
                    r.setdefault(k, d.get(k))
                r["tokens"] = _tokens(r.get("text", "")); rows.append(r)
    df = {}
    for r in rows:
        for t in set(r["tokens"]): df[t] = df.get(t, 0) + 1
    avg = sum(len(r["tokens"]) for r in rows) / max(1, len(rows))
    return rows, df, avg

def bm25_search(query, filters=None, limit=20, k1=1.5, b=0.75):
    rows, df, avg = _bm25_corpus()
    if filters:
        allowed = []
        for r in rows:
            ok = True
            for key in ("jurisdiction", "doc_type", "doc_id"):
                vals = filters.get(key) if isinstance(filters, dict) else None
                if vals and r.get(key) not in vals: ok = False
            if ok: allowed.append(r)
        rows = allowed
    n = max(1, len(rows)); qs = set(_tokens(query)); scored = []
    for r in rows:
        tf = {}
        for t in r["tokens"]: tf[t] = tf.get(t, 0) + 1
        score = 0.0
        for q in qs:
            f = tf.get(q, 0)
            if not f: continue
            idf = math.log(1 + (n - df.get(q, 0) + .5) / (df.get(q, 0) + .5))
            score += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(r["tokens"]) / max(avg, 1)))
        if score > 0: scored.append((score, r))
    scored.sort(key=lambda x: x[0], reverse=True)
    out = []
    for score, row in scored[:limit]:
        x = dict(row); x.pop("tokens", None); x["bm25_score"] = float(score); out.append(x)
    return out

def hybrid_candidates(query, filters=None, limit=20):
    dense = dense_search(query, filters=filters, limit=limit)
    lex = bm25_search(query, filters=filters, limit=limit)
    scores = {}
    for rows in (dense, lex):
        for rank, row in enumerate(rows, 1):
            cid = row.get("chunk_id")
            scores.setdefault(cid, {"row": row, "rrf": 0.0})
            scores[cid]["rrf"] += 1 / (60 + rank)
    rows = sorted(scores.values(), key=lambda x: x["rrf"], reverse=True)[:limit]
    out = []
    for x in rows:
        r = dict(x["row"]); r["rrf_score"] = x["rrf"]; out.append(r)
    return out

def rerank(query, rows, top_k=5):
    if not rows:
        return []
    pairs = [[query, r.get("text", "")] for r in rows]
    scores = reranker().predict(pairs)
    if hasattr(scores, "tolist"):
        scores = scores.tolist()
    out = []
    for row, score in zip(rows, scores):
        row = dict(row)
        row["score"] = sigmoid(score)
        row["rerank_logit"] = float(score)
        out.append(row)
    out.sort(key=lambda x: x["score"], reverse=True)
    return out[:top_k]

def retrieve(query, filters=None, top_k=5):
    mode = os.environ.get("RETRIEVAL_MODE", "hybrid").lower()
    rows = hybrid_candidates(query, filters=filters, limit=20) if mode == "hybrid" else dense_search(query, filters=filters, limit=20)
    return rerank(query, rows, top_k=top_k)

def passage_shape(row):
    return {
        "chunk_id": row.get("chunk_id"), "doc_id": row.get("doc_id"), "title": row.get("title"),
        "section_path": row.get("section_path") or "", "page_start": row.get("page_start"), "page_end": row.get("page_end"),
        "score": row.get("score", row.get("dense_score", 0.0)), "text": row.get("text", ""),
        "is_ocr": bool(row.get("is_ocr")), "legal_status": row.get("legal_status", "unknown")
    }
