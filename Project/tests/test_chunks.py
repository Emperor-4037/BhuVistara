import json
from pathlib import Path

CHUNKS = Path(__file__).resolve().parents[1] / "data" / "processed" / "chunks" / "chunks.jsonl"

def rows():
    return [json.loads(x) for x in CHUNKS.open(encoding="utf-8")]

def test_chunk_quality_real_output():
    assert CHUNKS.exists()
    rs = rows()
    docs = {r["doc_id"] for r in rs}
    assert len(docs) == 18
    assert all(r["n_chars"] >= 50 for r in rs)
    statute = [r for r in rs if r["doc_id"].startswith("act_") or r["doc_id"].startswith("bill_")]
    fill = sum(bool(r["section_path"]) for r in statute) / max(len(statute), 1)
    assert fill >= 0.90
    assert all(r["page_start"] <= r["page_end"] for r in rs)
