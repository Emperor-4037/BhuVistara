import pytest

import api.app.services.rag.verify as verify
import api.app.services.rag.ask as askmod
from api.app.services.rag.warnings import validity_warnings

def passage(cid="c1", text="Assigned land cannot be transferred under the Act. This is the source sentence."):
    return {"chunk_id": cid, "doc_id": "doc1", "title": "Doc", "section_path": "s.3", "page_start": 1, "page_end": 1, "text": text, "score": .8, "legal_status": "amended", "jurisdiction": "AP"}

def test_verifier_drop_rules(monkeypatch):
    p = passage()
    monkeypatch.setattr(verify, "entailment_score", lambda premise, hyp: 0.9)
    kept, cit, dropped = verify.verify_answer([{"text": "No citation.", "citations": []}], [p])
    assert not kept and dropped == 1
    kept, cit, dropped = verify.verify_answer([{"text": "Bad id.", "citations": ["missing"]}], [p])
    assert not kept and dropped == 1
    monkeypatch.setattr(verify, "entailment_score", lambda premise, hyp: 0.2)
    kept, cit, dropped = verify.verify_answer([{"text": "Unsupported.", "citations": ["c1"]}], [p])
    assert not kept and dropped == 1

def test_verifier_exact_quote(monkeypatch):
    p = passage()
    monkeypatch.setattr(verify, "entailment_score", lambda premise, hyp: 0.9)
    sent = "Assigned land cannot be transferred under the Act."
    kept, citations, dropped = verify.verify_answer([{"text": sent, "citations": ["c1"]}], [p])
    assert dropped == 0 and len(kept) == 1
    assert citations[0]["quote"] in p["text"]
    assert citations[0]["quote"]

def test_abstention_reasons(monkeypatch):
    p = passage()
    monkeypatch.setattr(askmod, "retrieve", lambda *a, **k: [p])
    monkeypatch.setattr(askmod, "calibration_tau", lambda: 0.1)
    monkeypatch.setattr(askmod, "advice_by_llm", lambda q: False)
    monkeypatch.setattr(askmod, "log_rag", lambda row: None)
    data, w, reason = askmod.ask("Should I sell my survey number 112 plot?")
    assert reason == "out_of_scope_legal_advice"

    monkeypatch.setattr(askmod, "retrieve", lambda *a, **k: [{**p, "score": 0.01}])
    data, w, reason = askmod.ask("general question about land")
    assert reason == "low_retrieval_score"

    monkeypatch.setattr(askmod, "retrieve", lambda *a, **k: [p])
    def boom(q, ps):
        from api.app.services.rag.generate import LlmUnavailable
        raise LlmUnavailable("down")
    monkeypatch.setattr(askmod, "generate_answer", boom)
    data, w, reason = askmod.ask("general question about land")
    assert reason == "llm_unavailable"

    monkeypatch.setattr(askmod, "generate_answer", lambda q, ps: [{"text": "Unsupported answer", "citations": ["c1"]}])
    monkeypatch.setattr(askmod, "verify_answer", lambda g, ps: ([], [], 1))
    data, w, reason = askmod.ask("general question about land")
    assert reason == "insufficient_support"

def test_validity_warning_rules():
    docs = [
        {"doc_id": "a", "legal_status": "amended", "jurisdiction": "AP"},
        {"doc_id": "b", "legal_status": "unknown", "jurisdiction": "Other-State"},
        {"doc_id": "c", "legal_status": "non_statutory", "jurisdiction": "Central"},
    ]
    ps = [{"doc_id": "a", "legal_status": "amended"}, {"doc_id": "b", "legal_status": "unknown"}, {"doc_id": "c", "legal_status": "non_statutory"}]
    w = validity_warnings(ps, docs)
    assert any("later amendments" in x for x in w)
    assert any("not Andhra Pradesh" in x for x in w)
    assert any("not a statute" in x for x in w)
    assert "Research demo, not legal advice." in w
