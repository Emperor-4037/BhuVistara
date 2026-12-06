# C2 service notes

## Runtime
- `LLM_PROVIDER`: `extractive` (default here), `gemini`, or `openai`.
- `LLM_MODEL`: provider model name. Defaults are `gemini-2.0-flash` or `gpt-4o-mini`.
- `LLM_API_KEY`: required for hosted providers. This environment has no key, so the service runs in extractive mode.
- `QDRANT_URL`: optional remote/server Qdrant. If unset, embedded local mode uses `Project/data/qdrant`. Embedded Qdrant locks its folder, so indexing must run while the API process is stopped; the API uses one shared client.
- Collection: `land_docs_v1`, 384-dimensional cosine vectors.

## Local models downloaded from Hugging Face
- `BAAI/bge-small-en-v1.5` embeddings. Queries use the prefix `Represent this sentence for searching relevant passages: `.
- `cross-encoder/ms-marco-MiniLM-L-6-v2` reranker.
- `cross-encoder/nli-deberta-v3-small` citation-support checker.

## Health dependencies
`/api/v1/health` reports `db: not_configured`, Qdrant `ok/down`, and the LLM provider name (`extractive` in the offline demo).

## Windows native-import note
On this Windows/Python 3.13 environment, native extension import order matters: `api/__init__.py` imports pandas first, and `rag/service.py` imports torch before `qdrant_client`; reversing that order produced access violations/segfaults during development. Do not reorder those imports casually.

## Retrieval mode and streaming updates

`RETRIEVAL_MODE=hybrid` is the default because hybrid Recall@5 equalled dense (1.0) and its citation-precision proxy was slightly better. `RETRIEVAL_MODE=dense` disables lexical retrieval. Hybrid fuses dense retrieval with an in-process BM25 lexical ranking by reciprocal-rank fusion before the same cross-encoder reranker. `/api/v1/search/ask` returns server-sent events when the request has `Accept: text/event-stream`: verified `sentence` events first, then one `final` event containing the complete response envelope.
