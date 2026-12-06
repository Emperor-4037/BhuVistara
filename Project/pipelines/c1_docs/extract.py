import io
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path

import fitz

from api.app.config import PROCESSED_ROOT

TEXT_DIR = PROCESSED_ROOT / "c1" / "text"
C1 = PROCESSED_ROOT / "c1"

def configure_tesseract():
    try:
        import pytesseract
    except Exception:
        return None
    if shutil.which("tesseract"):
        return "tesseract"
    candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe",
    ]
    for p in candidates:
        if p.exists():
            pytesseract.pytesseract.tesseract_cmd = str(p)
            return str(p)
    return None

def norm_line(line):
    return re.sub(r"\s+", " ", line.strip().lower())

def repeating_lines(pages):
    counts = Counter()
    n = len(pages)
    for text in pages:
        for line in {norm_line(x) for x in text.splitlines() if len(norm_line(x)) >= 4}:
            counts[line] += 1
    return {x for x, c in counts.items() if c >= max(2, n * 0.5)}

def clean_page_text(text, repeated):
    out = []
    for line in text.splitlines():
        n = norm_line(line)
        if not n:
            continue
        if n in repeated or "latestlaws.com" in n or re.match(r"^page\s+\d+\s+of\s+\d+", n):
            continue
        out.append(line.rstrip())
    return "\n".join(out).strip()

def ocr_page(page):
    try:
        import pytesseract
        from PIL import Image
        pix = page.get_pixmap(dpi=300, alpha=False)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        return pytesseract.image_to_string(img, lang="eng") or ""
    except Exception as e:
        return ""

def extract_document(doc):
    path = Path(doc["file_path"])
    rows = []
    with fitz.open(path) as pdf:
        raw_text = [(i + 1, p.get_text("text") or "") for i, p in enumerate(pdf)]
        repeated = repeating_lines([x[1] for x in raw_text])
        ocr_pages, attempted = [], []
        tess = configure_tesseract()
        for page_no, text in raw_text:
            cleaned = clean_page_text(text, repeated)
            is_ocr = False
            if len(cleaned) < 50 and tess:
                attempted.append(page_no)
                # OCR while the owning PyMuPDF document is still open.
                ocr = clean_page_text(ocr_page(pdf[page_no - 1]), repeated)
                if len(ocr) >= 50:
                    cleaned = ocr
                    is_ocr = True
                    ocr_pages.append(page_no)
            rows.append({"doc_id": doc["doc_id"], "page": page_no, "text": cleaned, "is_ocr": is_ocr})
    return rows, ocr_pages, attempted

def run():
    docs = json.loads((C1 / "documents.json").read_text(encoding="utf-8"))
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    summary = {}
    for doc in docs:
        rows, ocr_pages, attempted = extract_document(doc)
        out = TEXT_DIR / f"{doc['doc_id']}.jsonl"
        with out.open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        doc["ocr_pages"] = ocr_pages
        doc["ocr_attempted_pages"] = attempted
        summary[doc["doc_id"]] = {"pages": len(rows), "ocr_pages": ocr_pages, "ocr_attempted_pages": attempted}
    (C1 / "documents.json").write_text(json.dumps(docs, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary

if __name__ == "__main__":
    run()
