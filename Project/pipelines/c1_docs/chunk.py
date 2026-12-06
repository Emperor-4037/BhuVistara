import json
import re
from api.app.config import PROCESSED_ROOT

TEXT_DIR = PROCESSED_ROOT / "c1" / "text"
OUT = PROCESSED_ROOT / "chunks" / "chunks.jsonl"
STATUTE_TYPES = {"act", "amendment"}
SECTION_RE = re.compile(r"^\s*(\d+[A-Z]?)\.\s*(\D|$)")
CHAPTER_RE = re.compile(r"^\s*(CHAPTER\s+[IVXLCDM0-9]+.*|Chapter\s+[IVXLCDM0-9]+.*)", re.I)
SCHEDULE_RE = re.compile(r"^\s*(THE\s+)?SCHEDULE\b", re.I)
SUB_RE = re.compile(r"^\s*\((\d+|[ivxlcdm]+)\)\s+")
HEADING_RE = re.compile(r"^(\d+(\.\d+)*\s+[A-Z].{3,80}|[A-Z][A-Z\s&,-]{8,80})$")

def load_pages(doc_id):
    with (TEXT_DIR / f"{doc_id}.jsonl").open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]

def words_with_pages(text, page):
    return [(w, page) for w in re.findall(r"\S+", text)]

def split_token_segment(tokens, max_words=600):
    if len(tokens) <= max_words:
        return [tokens]
    return [tokens[i:i + max_words] for i in range(0, len(tokens), max_words)]

def make_chunk(doc, ordinal, tokens, section_path, ocr_pages):
    if not tokens:
        return None
    text = " ".join(w for w, _ in tokens)
    if len(text) < 50:
        return None
    pages = [p for _, p in tokens]
    return {
        "chunk_id": f"c_{doc['doc_id']}_{ordinal:04d}", "doc_id": doc["doc_id"], "ordinal": ordinal,
        "section_path": section_path or "", "page_start": min(pages), "page_end": max(pages),
        "text": text, "n_chars": len(text), "is_ocr": any(p in set(ocr_pages) for p in pages)
    }

def fra_rules_start(pages):
    for row in pages:
        sample = row["text"][:1800].upper()
        if "RULES" in sample and ("2008" in sample or "FOREST RIGHTS" in sample) and row["page"] > 10:
            return row["page"]
    return 10**9

def decorate_path(doc, path, page, rules_start):
    if doc["doc_id"] == "act_ap_pattadar_passbooks_1971" and 13 <= page <= 15:
        return "Amendment Act 8 of 2025 > " + (path or "unnumbered")
    if doc["doc_id"] == "act_central_fra_2006":
        return ("Rules > " if page >= rules_start else "Act > ") + (path or "unnumbered")
    return path

def statute_chunks(doc, pages):
    rules_start = fra_rules_start(pages) if doc["doc_id"] == "act_central_fra_2006" else 10**9
    segments = []
    current, current_path = [], ""
    chapter = ""
    def flush():
        nonlocal current, current_path
        if current:
            segments.append((current_path, current))
            current = []
    for row in pages:
        for line in row["text"].splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            cm = CHAPTER_RE.match(stripped)
            sm = SECTION_RE.match(stripped)
            sch = SCHEDULE_RE.match(stripped)
            sub = SUB_RE.match(stripped)
            if cm or sm or sch:
                flush()
                if cm:
                    chapter = re.sub(r"\s+", " ", cm.group(1))
                    path = chapter
                elif sch:
                    chapter = "Schedule"
                    path = "Schedule"
                else:
                    path = (chapter + " > " if chapter else "") + f"s.{sm.group(1)}"
                current_path = decorate_path(doc, path, row["page"], rules_start)
            elif sub and current_path:
                base = re.sub(r" > \([^)]+\)$", "", current_path)
                current_path = base + f" > ({sub.group(1)})"
            current.extend(words_with_pages(stripped, row["page"]))
    flush()
    chunks, ordinal = [], 1
    for path, tokens in segments:
        for part in split_token_segment(tokens):
            ch = make_chunk(doc, ordinal, part, path, doc.get("ocr_pages", []))
            if ch:
                chunks.append(ch); ordinal += 1
    return chunks

def generic_chunks(doc, pages):
    tokens, page_text = [], {}
    for row in pages:
        tokens.extend(words_with_pages(row["text"], row["page"]))
        page_text[row["page"]] = row["text"]
    chunks, ordinal = [], 1
    size, overlap = 430, 65
    if not tokens:
        return []
    for start in range(0, len(tokens), size - overlap):
        part = tokens[start:start + size]
        if len(part) < 40 and chunks:
            break
        heading = ""
        for line in page_text.get(part[0][1], "").splitlines()[:15]:
            if HEADING_RE.match(line.strip()):
                heading = line.strip()[:120]
                break
        ch = make_chunk(doc, ordinal, part, heading, doc.get("ocr_pages", []))
        if ch:
            chunks.append(ch); ordinal += 1
        if start + size >= len(tokens):
            break
    return chunks

def run():
    docs = json.loads((PROCESSED_ROOT / "c1" / "documents.json").read_text(encoding="utf-8"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    all_chunks, perdoc = [], {}
    types = {d["doc_id"]: d.get("doc_type") for d in docs}
    for doc in docs:
        pages = load_pages(doc["doc_id"])
        chunks = statute_chunks(doc, pages) if doc.get("doc_type") in STATUTE_TYPES else generic_chunks(doc, pages)
        all_chunks.extend(chunks)
        perdoc[doc["doc_id"]] = len(chunks)
    with OUT.open("w", encoding="utf-8") as fh:
        for ch in all_chunks:
            fh.write(json.dumps(ch, ensure_ascii=False) + "\n")
    statute = [c for c in all_chunks if types[c["doc_id"]] in STATUTE_TYPES]
    fill = sum(bool(c["section_path"]) for c in statute) / max(len(statute), 1)
    short = [c["chunk_id"] for c in all_chunks if c["n_chars"] < 50]
    quality = {"documents_chunked": sum(1 for v in perdoc.values() if v > 0), "documents_total": len(docs), "chunks": len(all_chunks), "per_document": perdoc, "chunks_under_50_chars": len(short), "statute_section_path_fill": round(fill, 4)}
    print(json.dumps(quality, indent=2))
    return quality

if __name__ == "__main__":
    run()
