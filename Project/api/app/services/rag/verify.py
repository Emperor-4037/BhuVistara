import difflib
import math
import re
from collections import Counter

from .service import nli_model

ADVICE_RE = re.compile(r"\b(should\s+i|can\s+i\s+sell|my\s+(parcel|plot|survey|land|case)|our\s+(parcel|plot|survey|land)|survey\s+(number|no\.?)\s*\w+|first[-\s]person\b)\b", re.I)

def is_advice_request(question, llm_classifier=None):
    if ADVICE_RE.search(question or ""):
        return True
    if llm_classifier:
        try: return bool(llm_classifier(question))
        except Exception: return False
    return False

def softmax(xs):
    m = max(xs); ex = [math.exp(float(x)-m) for x in xs]; s = sum(ex)
    return [x/s for x in ex]

def lexical_entailment(premise, hypothesis):
    pw = Counter(x.lower() for x in re.findall(r"[a-zA-Z]{3,}", premise))
    hw = [x.lower() for x in re.findall(r"[a-zA-Z]{3,}", hypothesis)]
    if not hw: return 0.0
    return sum(1 for x in hw if pw[x] > 0) / len(hw)

def entailment_score(premise, hypothesis):
    try:
        model = nli_model()
        raw = model.predict([(premise, hypothesis)])
        row = raw[0] if getattr(raw, "ndim", 1) > 1 else raw
        if hasattr(row, "tolist"): row = row.tolist()
        probs = softmax(row)
        labels = getattr(getattr(model, "model", model), "config", None)
        id2label = getattr(labels, "id2label", {}) or {}
        entail_idx = None
        for idx, label in id2label.items():
            if "entail" in str(label).lower(): entail_idx = int(idx)
        if entail_idx is None:
            entail_idx = len(probs) - 1
        return float(probs[entail_idx])
    except Exception:
        return lexical_entailment(premise, hypothesis)

def best_quote(chunk_text, answer_sentence):
    if answer_sentence and answer_sentence in (chunk_text or ""):
        return answer_sentence
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", chunk_text or "") if s.strip()]
    if not sentences:
        return ""
    def score(s):
        aw = set(re.findall(r"[a-zA-Z]{3,}", answer_sentence.lower()))
        sw = set(re.findall(r"[a-zA-Z]{3,}", s.lower()))
        overlap = len(aw & sw) / max(len(aw), 1)
        return (overlap, difflib.SequenceMatcher(None, answer_sentence, s).ratio())
    return max(sentences, key=score)

def support_context(chunk_text, answer_sentence):
    """Token-bounded evidence window: exact extractive evidence when available,
    otherwise the best-matching chunk sentence plus one neighbour."""
    if answer_sentence and answer_sentence in (chunk_text or ""):
        return answer_sentence
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", chunk_text or "") if s.strip()]
    if not sentences:
        return chunk_text or ""
    def score(s):
        aw = set(re.findall(r"[a-zA-Z]{3,}", answer_sentence.lower()))
        sw = set(re.findall(r"[a-zA-Z]{3,}", s.lower()))
        overlap = len(aw & sw) / max(len(aw), 1)
        return (overlap, difflib.SequenceMatcher(None, answer_sentence, s).ratio())
    idx = max(range(len(sentences)), key=lambda i: score(sentences[i]))
    return " ".join(sentences[max(0, idx - 1):idx + 2])

def verify_answer(sentences, passages, threshold=0.5):
    by_id = {p["chunk_id"]: p for p in passages}
    kept, citations, dropped = [], [], 0
    citation_refs = {}
    for item in sentences or []:
        text = (item.get("text") or "").strip()
        ids = [x for x in item.get("citations", []) if x in by_id]
        if not text or not ids:
            dropped += 1; continue
        scores = []
        for cid in ids:
            premise = support_context(by_id[cid].get("text", ""), text)
            scores.append(entailment_score(premise, text))
        support = max(scores) if scores else 0.0
        if support < threshold:
            dropped += 1; continue
        for cid in ids:
            if cid not in citation_refs:
                citation_refs[cid] = len(citation_refs) + 1
                p = by_id[cid]
                citations.append({
                    "ref": citation_refs[cid], "chunk_id": cid, "doc_id": p.get("doc_id"), "title": p.get("title"),
                    "section_path": p.get("section_path") or "", "page_start": p.get("page_start"), "page_end": p.get("page_end"),
                    "legal_status": p.get("legal_status", "unknown"), "status_checked_on": p.get("status_checked_on"),
                    "is_ocr": bool(p.get("is_ocr")), "quote": best_quote(p.get("text", ""), text), "source_url": p.get("source_url")
                })
        refs = "".join(f"[{citation_refs[c]}]" for c in ids)
        shown = text if re.search(r"\[\d+\]\s*$", text) else text + " " + refs
        kept.append({"text": shown, "citations": ids, "support_score": round(support, 4)})
    return kept, citations, dropped

def citation_quote_is_exact(citation, passages):
    p = next((x for x in passages if x.get("chunk_id") == citation.get("chunk_id")), None)
    return bool(p and citation.get("quote") and citation["quote"] in p.get("text", ""))
