import json
import time
from datetime import datetime, timezone

from ...config import PROCESSED_ROOT
from .retrieve import retrieve, passage_shape
from .generate import generate_answer, advice_by_llm, LlmUnavailable
from .verify import verify_answer, is_advice_request
from .warnings import validity_warnings
from .service import load_documents, calibration_tau

def log_rag(row):
    path = PROCESSED_ROOT / "c2" / "rag_log.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    row = dict(row); row["ts"] = datetime.now(timezone.utc).isoformat()
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")

def ask(question, filters=None, top_k=5):
    started = time.perf_counter()
    passages = retrieve(question, filters=filters, top_k=top_k)
    top_score = passages[0]["score"] if passages else 0.0
    docs = load_documents()
    result = {"answer": [], "citations": [], "dropped_sentences": 0, "retrieval_top_score": round(float(top_score), 4)}
    abstain_reason = None
    warnings = []
    if is_advice_request(question, advice_by_llm):
        abstain_reason = "out_of_scope_legal_advice"
        warnings.append("This looks like a request about a specific person or parcel. This service does not provide legal advice.")
    elif not passages or top_score < calibration_tau():
        abstain_reason = "low_retrieval_score"
        warnings.append("No sufficiently relevant passage was found in the 18-document corpus. See the closest passages below.")
    else:
        try:
            generated = generate_answer(question, passages)
        except LlmUnavailable:
            generated = []
            abstain_reason = "llm_unavailable"
            warnings.append("The configured language model is unavailable.")
        if not abstain_reason:
            kept, citations, dropped = verify_answer(generated, passages)
            total = len(generated or [])
            result.update({"answer": kept, "citations": citations, "dropped_sentences": dropped})
            if len(kept) < 1 or (total and len(kept) / total < 0.6):
                abstain_reason = "insufficient_support"
                result["answer"] = []; result["citations"] = []
                warnings.append("No passage in the 18-document corpus supports an answer. See the closest passages below.")
    if abstain_reason:
        result["closest_passages"] = [passage_shape(p) for p in passages[:3]]
        if not any("corpus" in w or "legal advice" in w or "language model" in w for w in warnings):
            warnings.append("No passage in the 18-document corpus supports an answer. See the closest passages below.")
    warnings.extend(validity_warnings(passages[:top_k], docs))
    # de-duplicate while preserving order
    warnings = list(dict.fromkeys(warnings))
    log_rag({"question_text": question, "abstained": bool(abstain_reason), "abstain_reason": abstain_reason, "n_citations": len(result.get("citations", [])), "retrieval_top_score": top_score, "latency_ms": round((time.perf_counter()-started)*1000, 1)})
    return result, warnings, abstain_reason
