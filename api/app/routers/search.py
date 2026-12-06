from typing import Optional
from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse
import json
from pydantic import BaseModel, Field

from ..envelope import envelope
from ..services.rag.retrieve import retrieve, passage_shape
from ..services.rag.ask import ask
from ..services.rag.related import related_documents

router = APIRouter()
AS_OF = "2026-12-03"

class SearchFilters(BaseModel):
    jurisdiction: Optional[list[str]] = None
    doc_type: Optional[list[str]] = None
    doc_id: Optional[list[str]] = None

class AskRequest(BaseModel):
    question: str = Field(min_length=5, max_length=1000)
    filters: Optional[SearchFilters] = None
    top_k: int = Field(default=5, ge=1, le=10)

class RetrieveRequest(BaseModel):
    query: str
    filters: Optional[SearchFilters] = None
    top_k: int = Field(default=5, le=20)

def fdict(f):
    return f.model_dump(exclude_none=True) if f else None

@router.post("/ask")
def ask_endpoint(req: AskRequest, request: Request):
    data, warnings, reason = ask(req.question, filters=fdict(req.filters), top_k=req.top_k)
    payload = envelope(data, as_of=AS_OF, sources=[], warnings=warnings, abstained=bool(reason), abstain_reason=reason)
    if "text/event-stream" in (request.headers.get("accept") or ""):
        def events():
            nl = chr(10)
            for item in data.get("answer", []):
                yield "event: sentence" + nl + "data: " + json.dumps(item) + nl + nl
            yield "event: final" + nl + "data: " + json.dumps(payload) + nl + nl
        return StreamingResponse(events(), media_type="text/event-stream")
    return payload

@router.post("/retrieve")
def retrieve_endpoint(req: RetrieveRequest):
    rows = retrieve(req.query, filters=fdict(req.filters), top_k=req.top_k)
    return envelope({"passages": [passage_shape(r) for r in rows]}, as_of=AS_OF, sources=[])

@router.get("/related")
def related_endpoint(doc_id: str | None = None, topic: str | None = None, geo_id: str | None = None, k: int = Query(default=5, le=10)):
    return envelope({"items": related_documents(doc_id=doc_id, topic=topic, geo_id=geo_id, k=k)}, as_of=AS_OF, sources=[])
