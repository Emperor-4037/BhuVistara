# Person 5

## 1. Name and role
**Vasu**: AI/ML engineer, lead for agentic and generative AI, and owner of the **C2 RAG search**.

## 2. What they are responsible for
- The FastAPI router **`routers/search.py`** (E8–E10) in the shared backend (`api/`), plus `services/rag/` modules. The app shell, envelope helper and Dockerfile are Ria's (M16); Vasu documents his router's health needs and model downloads for it.
- C2 end to end:
  - embeddings and the Qdrant index;
  - retrieval and reranking;
  - LLM answer generation;
  - the **citation verifier**, **abstention** and **validity warnings** (G5, R3–R5);
  - the AP land-law **test set and evaluation report**;
  - related documents (SHOULD) and streaming (SHOULD).
- MUST items owned: M6, M7, M8. SHOULD: S3, S4, S5. COULD: K1.

## 3. What they will work on

| # | Task | Description | Inputs | Outputs |
|---|---|---|---|---|
| 1 | Search service skeleton | `api/app/routers/search.py` + `services/rag/` layout using Ria's `envelope()`. Document for Ria: env vars (`LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `QDRANT_URL`, `DB_URL`), model downloads (`bge-small-en-v1.5`, `ms-marco-MiniLM-L-6-v2`, `nli-deberta-v3-small`) for the API Dockerfile, and `/health` dependencies (qdrant, llm key). | Contract | `routers/search.py` skeleton + `docs/c2_service_notes.md` |
| 2 | Test set first | Write `eval/rag_testset.jsonl` with 40 questions over the 16 MUST documents. Include 30 answerable (gold `doc_id`, section/page, short gold answer) and 10 unanswerable from the corpus (e.g. Telugu circulars, AP Land Titling Act 2023, an individual's survey number). Have a second team member (Srujana) review it. | `documents_manifest.csv`; PDFs | Test set + review sign-off |
| 3 | Index | `pipelines/c2_index`: read `chunks.jsonl`, embed with bge-small (prefix queries per model card), and upsert to Qdrant `land_docs_v1` with the payload in `docs/system_design.md` §3.3 and payload indexes. Make it idempotent (by `chunk_id`). SHOULD: add a BM25 sparse vector for hybrid search. | Sawan's `chunks.jsonl`, `document` table | Qdrant collection; index stats |
| 4 | Retrieval (E9) | Dense top-20 (plus sparse fusion if S4) with filters (jurisdiction, doc_type, doc_id), then cross-encoder rerank to top-k. Return `Passage[]`. Measure Recall@5 and MRR on the answerable set, **separately from generation** (R4). | Task 3; test set | `api/app/services/rag/retrieve.py`; `eval/reports/retrieval.md` |
| 5 | Generation | Prompt templates (system prompt: AP land-governance research assistant; cite only given chunk IDs; say "insufficient" if unsupported; no legal advice). Use JSON-mode output `[{text, citations}]`, temperature 0. | Task 4 | `api/app/services/rag/prompts.py`, `generate.py` |
| 6 | Citation verifier + abstention (M7) | Drop any sentence that has no citation, cites an ID that was not retrieved, or has NLI entailment < 0.5 against its cited chunks. Quotes must be exact substrings of the chunk. Abstain when: top rerank score < τ (calibrated on the test set); fewer than 1 supported sentence or under 60% of sentences survive; or a rule plus classifier detects a request for advice on a specific person or parcel. On abstention, return `closest_passages`. | Tasks 4–5 | `api/app/services/rag/verify.py`; unit tests |
| 7 | Validity warnings | Add a warning if a cited document's `legal_status` is `amended`, `repealed`, `unknown` or `non_statutory`, or if its jurisdiction is `Other-State`. Always add "Research demo, not legal advice". Show `status_checked_on` in each citation. | `document` table | Warning rules + tests |
| 8 | `/search/ask` (E8) | Wire tasks 4–7, log to `rag_log` (no user identifiers), and handle LLM timeouts with an `llm_unavailable` abstention. SHOULD (S5): SSE with `sentence` events carrying only already-verified sentences (verify each sentence before emitting), then a `final` event. | Tasks 4–7 | Router + pytest against contract examples |
| 9 | Evaluation report (M8) | Run the test set end to end. Report Recall@5, citation precision (manually judged on answered items), abstention recall, false-abstention rate and latency p50/p95. List failure cases, and state the limits (English only; 18 docs; single annotator plus one reviewer). | Tasks 2–8 | `eval/reports/rag_eval.md` |
| 10 | SHOULD: related docs (E10) | Mean embedding per document; compute cosine similarity for a `doc_id`, `topic` or `geo_id`. For a district, the query is built from its name plus the topic "land use, land records". Return `reason` from the top matching passage. | Qdrant | Router + tests |
| 11 | COULD: agent router (K1) | LangGraph with 3 tools: retrieve (E9), indicator lookup (SQL tool on the `indicator_value` table, written with Sawan), projection (E20). Only enabled behind a flag; the same verifier applies. | Tasks 4-8 | Flagged endpoint variant |

## 4. Requirements
**Functional**
- E8–E10 conform to the contract. Every answer sentence has at least 1 citation that resolves to a stored chunk with page numbers.
- Abstention is a normal 200 response, with `guardrail.abstained=true` and a reason.
- All endpoints are served by the single FastAPI backend process at `/api/v1`.

**Data**
- Index only the documents in `documents_manifest.csv` with `corpus_tier` must/should.
- No user identifiers in logs. Question text is stored only for evaluation, and the demo log can be wiped.

**Quality bar** (on the 40-question set)
- Recall@5 ≥ 0.8.
- Citation precision ≥ 0.9 on answered items.
- Abstention recall ≥ 0.8 on the unanswerable items.
- False abstention ≤ 0.2.
- p95 latency < 8 s without streaming.

If a target is missed, the report says so; thresholds are not quietly moved.

## 5. What they provide to others and what they need from others
**Provides**
- `routers/search.py` (E8-E10) -> Ria (mounts it; frontend consumes).
- E8, E9 → Ria (Research Assistant page). E10 → Ria (Overview panel 4, Map drawer).
- Prompt and guardrail documentation → everyone.

**Needs**
- **Sawan:** `chunks.jsonl` + `documents_manifest.csv` / `document` table, with legal status and dates (M3).
- **Ria:** the app shell mount for `routers/search.py`, SSE support, and the citation popover using E5/E6.
- **Srujana:** review of the test set.
- **Sawan:** help with the SQL tool (COULD K1 only).

## 6. Deliverables
**D1. Search service skeleton**
- [ ] `routers/search.py` mounts cleanly in Ria's app shell; `/health` reports qdrant and llm.
- [ ] Model download list and env vars documented in `docs/c2_service_notes.md`.
- [ ] Without an LLM key the service runs in `extractive` mode (verified sentences quoted from top passages) and `/health` reports `llm: extractive`.

**D2. RAG search with guardrails (M6, M7)**
- [ ] All MUST chunks are indexed. E8 and E9 pass contract validation.
- [ ] Unit tests cover each drop rule and each abstention reason.
- [ ] Validity warnings appear for amended or unknown documents.

**D3. Test set + evaluation report (M8)**
- [ ] 40 reviewed questions, including 10 unanswerable.
- [ ] The report lists every metric against its target, plus failure cases.

**D4. SHOULD: related docs, hybrid search, streaming (S3–S5)**
- [ ] E10 returns 5 docs with reasons.
- [ ] Hybrid search improves or matches Recall@5.
- [ ] SSE emits only verified sentences.

**D5. Prompt + guardrail documentation**
- [ ] `docs/c2_prompts_and_guardrails.md` covers templates, thresholds (τ, NLI) and how they were calibrated.
