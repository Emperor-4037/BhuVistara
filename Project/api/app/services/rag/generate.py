import json
import re

from .prompts import SYSTEM_PROMPT, USER_TEMPLATE, PASSAGE_TEMPLATE
from ...config import LLM_PROVIDER, LLM_MODEL, LLM_API_KEY

class LlmUnavailable(RuntimeError):
    pass

def _passages_text(passages):
    return "\n\n".join(PASSAGE_TEMPLATE.format(**p) for p in passages)

def _query_terms(question):
    stop = {
        "what", "when", "where", "which", "were", "does", "did", "say", "said", "about", "under",
        "with", "from", "that", "this", "these", "those", "have", "has", "are", "how", "the", "and"
    }
    terms = []
    for x in re.findall(r"[A-Za-z][A-Za-z-]{2,}", question.lower()):
        x = _normal_token(x.strip("-"))
        if len(x) >= 3 and x not in stop and x not in terms:
            terms.append(x)
    return terms

def _normal_token(tok):
    tok = re.sub(r"^[^a-z0-9]+|[^a-z0-9]+$", "", tok.lower())
    # Light morphological normalisation; enough for release/released and plural variants
    # without introducing a stemming dependency.
    if len(tok) > 5 and tok.endswith("ing"):
        tok = tok[:-3]
    elif len(tok) > 4 and tok.endswith("ed"):
        tok = tok[:-2]
    elif len(tok) > 4 and tok.endswith("es"):
        tok = tok[:-2]
    elif len(tok) > 3 and tok.endswith("s"):
        tok = tok[:-1]
    return tok

def _term_windows(text, terms, before=10, after=55):
    """Exact-substring windows centred on rare query-term occurrences.

    OCR prose often loses sentence punctuation and the chunk representation is a single
    line, so punctuation-only sentence splitting can produce a whole 400-word chunk as
    one 'sentence'.  These word-boundary windows keep the extractive answer verbatim
    while making it short enough for the NLI verifier's context limit.
    """
    tokens = list(re.finditer(r"\S+", text or ""))
    if not tokens or not terms:
        return []
    hit_indexes = []
    positions = []
    for i, m in enumerate(tokens):
        norm = _normal_token(m.group(0))
        if norm in terms:
            hit_indexes.append(i)
            positions.append(m.start())
    if not hit_indexes:
        return []
    spans = []
    for i in hit_indexes:
        lo, hi = max(0, i - before), min(len(tokens), i + after)
        if spans and lo <= spans[-1][1] + 8:
            spans[-1] = (spans[-1][0], max(spans[-1][1], hi))
        else:
            spans.append((lo, hi))
    out = []
    for lo, hi in spans:
        start, end = tokens[lo].start(), tokens[hi - 1].end()
        snippet = text[start:end].strip()
        # Avoid very noisy boilerplate windows; otherwise preserve exact source characters.
        if len(snippet) >= 40:
            out.append(snippet)
    return out

def _sentence_parts(text):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", text or "") if len(x.strip()) >= 40]

def _score_candidate(question_terms, text):
    words = {_normal_token(x) for x in re.findall(r"\S+", text)}
    overlap = len(set(question_terms) & words) / max(len(question_terms), 1)
    qphrase = " ".join(question_terms)
    compact = re.sub(r"[^a-z0-9 ]+", " ", text.lower())
    phrase_bonus = 0.18 if qphrase and qphrase in re.sub(r"\s+", " ", compact) else 0.0
    definition_bonus = 0.08 if re.search(r"\b(means|represents|defined as|refers to|comprises|includes)\b", text, re.I) else 0.0
    noise_penalty = min(0.12, sum(1 for c in text if ord(c) > 127) / max(len(text), 1) * 2)
    return overlap + phrase_bonus + definition_bonus - noise_penalty

def extractive_answer(question, passages, max_sentences=3):
    terms = _query_terms(question)
    candidates = []
    for rank, p in enumerate(passages[:3]):
        text = p.get("text", "")
        units = _sentence_parts(text)
        # Discard unusably long punctuation units, replacing them with exact term-centred windows.
        units = [u for u in units if len(u) <= 650]
        units.extend(_term_windows(text, terms))
        for sent in units:
            score = _score_candidate(terms, sent)
            if score > 0.04:
                candidates.append((score, -rank, len(sent), sent, p["chunk_id"]))
    candidates.sort(reverse=True)
    out, seen = [], set()
    for score, _, length, sent, cid in candidates:
        key = re.sub(r"\W+", "", sent.lower())[:160]
        if not key or key in seen:
            continue
        seen.add(key)
        out.append({"text": sent, "citations": [cid]})
        if len(out) >= max_sentences:
            break
    return out

def generate_answer(question, passages):
    if not passages:
        return []
    provider = LLM_PROVIDER.lower()
    if provider == "extractive":
        return extractive_answer(question, passages)
    prompt = USER_TEMPLATE.format(question=question, passages=_passages_text(passages))
    try:
        if provider == "gemini":
            if not LLM_API_KEY: raise LlmUnavailable("missing LLM_API_KEY")
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=LLM_API_KEY)
            resp = client.models.generate_content(model=LLM_MODEL, contents=SYSTEM_PROMPT + "\n\n" + prompt, config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"), timeout=20)
            return json.loads(resp.text)
        if provider == "openai":
            if not LLM_API_KEY: raise LlmUnavailable("missing LLM_API_KEY")
            from openai import OpenAI
            client = OpenAI(api_key=LLM_API_KEY, timeout=20)
            resp = client.chat.completions.create(model=LLM_MODEL, temperature=0, response_format={"type": "json_object"}, messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}])
            txt = resp.choices[0].message.content
            data = json.loads(txt)
            return data if isinstance(data, list) else data.get("answer", [])
        raise LlmUnavailable(f"unknown provider {provider}")
    except LlmUnavailable:
        raise
    except Exception as e:
        raise LlmUnavailable(str(e)) from e

def advice_by_llm(question):
    provider = LLM_PROVIDER.lower()
    if provider == "extractive" or not LLM_API_KEY:
        return False
    from .prompts import ADVICE_CLASSIFIER_PROMPT
    try:
        if provider == "gemini":
            from google import genai
            client = genai.Client(api_key=LLM_API_KEY)
            resp = client.models.generate_content(model=LLM_MODEL, contents=ADVICE_CLASSIFIER_PROMPT.format(question=question), timeout=10)
            return "YES" in (resp.text or "").upper()
        if provider == "openai":
            from openai import OpenAI
            client = OpenAI(api_key=LLM_API_KEY, timeout=10)
            resp = client.chat.completions.create(model=LLM_MODEL, temperature=0, messages=[{"role": "user", "content": ADVICE_CLASSIFIER_PROMPT.format(question=question)}])
            return "YES" in resp.choices[0].message.content.upper()
    except Exception:
        return False
    return False
