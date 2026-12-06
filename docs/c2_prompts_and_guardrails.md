# C2 prompts and guardrails

Prompt templates live unchanged in `api/app/services/rag/prompts.py`: a system prompt requiring JSON sentences with retrieved chunk IDs only, a user/passage template, an advice classifier prompt, and the legal disclaimer.

## Retrieval and support thresholds
- Dense retrieval top 20, then cross-encoder reranking. Rerank logits are converted with sigmoid.
- Abstention threshold tau is read from `data/processed/c2/calibration.json`; fallback 0.1.
- Tau is calibrated on the 40-question test set by maximising abstention recall minus false-abstention using top rerank score. The evaluation report explicitly states that calibration and evaluation use the same questions, which is leakage.
- NLI support threshold: 0.5. The verifier reads the model's id2label mapping and uses the entailment class rather than assuming a fixed index.

## Drop and abstention rules
A sentence is dropped if it has no citation, cites a non-retrieved chunk, or has entailment below 0.5. Quotes are exact substrings of stored chunks. The service abstains for low retrieval, insufficient surviving support, specific legal-advice requests, or LLM unavailability. Abstentions include the closest three passages. Validity warnings are emitted for amended, repealed, unknown, non-statutory, or Other-State cited documents; every answer carries the legal disclaimer.

## Hybrid retrieval note

Hybrid retrieval does not bypass verification. It only changes candidate generation: dense and BM25 ranks are fused with RRF before cross-encoder reranking; the same calibrated low-retrieval-score threshold, NLI support checks, citation checks and legal-advice abstention rules apply.
