import json
import math
import os
from functools import lru_cache
from pathlib import Path

import torch  # must precede qdrant_client on this Windows build: qdrant-first import segfaults when sentence-transformers loads
from qdrant_client import QdrantClient

from ...config import QDRANT_PATH, QDRANT_URL, COLLECTION, EMBEDDING_MODEL, RERANK_MODEL, NLI_MODEL, PROCESSED_ROOT

@lru_cache(maxsize=1)
def get_qdrant():
    if QDRANT_URL:
        return QdrantClient(url=QDRANT_URL)
    QDRANT_PATH.mkdir(parents=True, exist_ok=True)
    return QdrantClient(path=str(QDRANT_PATH))

@lru_cache(maxsize=1)
def embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL, device="cpu")

@lru_cache(maxsize=1)
def reranker():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(RERANK_MODEL, device="cpu")

@lru_cache(maxsize=1)
def nli_model():
    from sentence_transformers import CrossEncoder
    model = CrossEncoder(NLI_MODEL, device="cpu", max_length=512)
    return model

def encode_query(text):
    return embedder().encode(["Represent this sentence for searching relevant passages: " + text], normalize_embeddings=True)[0].tolist()

def encode_passages(texts):
    return embedder().encode(texts, normalize_embeddings=True)

def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-float(x)))

def load_documents():
    p = PROCESSED_ROOT / "c1" / "documents.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []

def document_map():
    return {d["doc_id"]: d for d in load_documents()}

def calibration_tau():
    p = PROCESSED_ROOT / "c2" / "calibration.json"
    if p.exists():
        try:
            return float(json.loads(p.read_text(encoding="utf-8")).get("tau", 0.1))
        except Exception:
            pass
    return 0.1
