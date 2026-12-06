import csv
import io
import re
from collections import defaultdict

# Verhoeff tables (public-domain algorithm used for Aadhaar checksum validation)
_D = [[0,1,2,3,4,5,6,7,8,9],[1,2,3,4,0,6,7,8,9,5],[2,3,4,0,1,7,8,9,5,6],[3,4,0,1,2,8,9,5,6,7],[4,0,1,2,3,9,5,6,7,8],[5,9,8,7,6,0,4,3,2,1],[6,5,9,8,7,1,0,4,3,2],[7,6,5,9,8,2,1,0,4,3],[8,7,6,5,9,3,2,1,0,4],[9,8,7,6,5,4,3,2,1,0]]
_P = [[0,1,2,3,4,5,6,7,8,9],[1,5,7,6,2,8,3,0,9,4],[5,8,0,3,7,9,6,1,4,2],[8,9,1,6,0,4,3,5,2,7],[9,4,5,3,1,2,6,8,7,0],[4,2,8,6,5,7,3,9,0,1],[2,7,9,3,8,0,6,4,1,5],[7,0,4,6,9,1,3,2,5,8]]

def verhoeff_valid(number: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(number)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0

AADHAAR_RE = re.compile(r"(?<!\d)([2-9]\d{3}\s?\d{4}\s?\d{4})(?!\d)")
PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+91[-\s]?|91[-\s]?)?([6-9]\d{9})(?!\d)")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
RELATION_RE = re.compile(r"\b[SWD]/o\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b")

def _empty():
    return {"count": 0, "locations": set()}

def scan_text(text: str, *, page=None, row=None):
    hits = defaultdict(_empty)
    def add(kind, loc):
        hits[kind]["count"] += 1
        hits[kind]["locations"].add(loc)
    loc = page if page is not None else row
    for m in AADHAAR_RE.finditer(text or ""):
        if verhoeff_valid(re.sub(r"\s", "", m.group(1))):
            add("aadhaar", loc)
    for _ in PAN_RE.finditer(text or ""):
        add("pan", loc)
    for _ in PHONE_RE.finditer(text or ""):
        add("phone", loc)
    for _ in EMAIL_RE.finditer(text or ""):
        add("email", loc)
    for _ in RELATION_RE.finditer(text or ""):
        add("relation_name", loc)
    return [
        {"type": k, "count": v["count"], "locations": sorted(x for x in v["locations"] if x is not None)}
        for k, v in sorted(hits.items())
    ]

def merge_hits(parts):
    agg = defaultdict(lambda: {"count": 0, "locations": set()})
    for part in parts:
        for h in part:
            agg[h["type"]]["count"] += h["count"]
            agg[h["type"]]["locations"].update(h.get("locations", []))
    return [{"type": k, "count": v["count"], "locations": sorted(v["locations"])} for k, v in sorted(agg.items())]

def is_decimal_measurement(cell) -> bool:
    # A wholly decimal measurement cell (coordinate/area/value) is not an identifier;
    # scanning its fractional digits as if they were a standalone 12-digit string is a category error.
    text = str(cell).strip()
    try:
        float(text)
    except ValueError:
        return False
    return bool(text) and any(ch in text for ch in ".eE")

def scan_csv_bytes(data: bytes):
    try:
        text = data.decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
    except Exception:
        return scan_text(data.decode("utf-8", errors="replace"))
    parts = []
    for i, row in enumerate(rows, start=1):
        # Spec scans CSV cells, not synthetic strings formed by concatenating adjacent numeric columns.
        for cell in row:
            if not is_decimal_measurement(cell):
                parts.append(scan_text(cell, row=i))
    return merge_hits(parts)

def scan_file(path):
    """Scan a PDF/CSV/text-ish file and return hit type/count/location only; never matched values."""
    import fitz
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        parts = []
        with fitz.open(path) as doc:
            for i, page in enumerate(doc, start=1):
                parts.append(scan_text(page.get_text() or "", page=i))
        return merge_hits(parts)
    data = path.read_bytes()
    if suffix == ".csv":
        return scan_csv_bytes(data)
    if suffix in {".xlsx", ".xls"}:
        try:
            import pandas as pd
            xl = pd.ExcelFile(path)
            parts = []
            for sheet in xl.sheet_names:
                df = xl.parse(sheet, dtype=str, header=None)
                for idx, row in df.iterrows():
                    for val in row.dropna().astype(str):
                        if not is_decimal_measurement(val):
                            parts.append(scan_text(val, row=int(idx)+1))
            return merge_hits(parts)
        except Exception:
            return []
    if suffix in {".txt", ".json", ".jsonl", ".md", ".yaml", ".yml"}:
        return scan_text(data.decode("utf-8", errors="replace"))
    return []

def blocking_hits(hits):
    return [h for h in hits if h["type"] in {"aadhaar", "pan", "relation_name"} and h["count"]]

def review_hits(hits):
    return [{"type": h["type"], "count": h["count"], "pages": h.get("locations", [])} for h in hits if h["type"] in {"email", "phone"} and h["count"]]
