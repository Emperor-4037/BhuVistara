from datetime import datetime, timezone

def envelope(data, *, as_of, sources, banner=None, warnings=None, abstained=False, abstain_reason=None):
    guardrail = {"banner": banner, "warnings": warnings or [], "abstained": bool(abstained)}
    if abstain_reason:
        guardrail["abstain_reason"] = abstain_reason
    return {
        "data": data,
        "meta": {
            "as_of": as_of,
            "sources": sources,
            "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        },
        "guardrail": guardrail,
    }
