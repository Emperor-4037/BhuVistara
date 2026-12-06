from .prompts import LEGAL_DISCLAIMER

def validity_warnings(passages, documents):
    docs = {d["doc_id"]: d for d in documents}
    warnings = []
    seen = set()
    for p in passages:
        d = docs.get(p.get("doc_id"), {})
        status = p.get("legal_status") or d.get("legal_status") or "unknown"
        jurisdiction = p.get("jurisdiction") or d.get("jurisdiction")
        key = (p.get("doc_id"), status, jurisdiction)
        if key in seen: continue
        seen.add(key)
        if status == "amended": warnings.append("A cited document has later amendments; verify the current text.")
        elif status == "repealed": warnings.append("A cited document has been repealed; verify the current law.")
        elif status == "unknown": warnings.append("A cited document's current legal status is unknown; verify the current text.")
        elif status == "non_statutory": warnings.append("A cited document is guidance or research, not a statute.")
        if jurisdiction == "Other-State": warnings.append("A cited document is not Andhra Pradesh or Central law.")
    if LEGAL_DISCLAIMER not in warnings:
        warnings.append(LEGAL_DISCLAIMER)
    return warnings
