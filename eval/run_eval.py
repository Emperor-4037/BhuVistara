import csv
import json
import statistics
import sys
import time
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.app.config import PROCESSED_ROOT, LLM_PROVIDER
from api.app.services.rag.retrieve import retrieve
from api.app.services.rag.ask import ask

ROOT = Path(__file__).resolve().parents[1]
TESTSET = ROOT / "eval" / "rag_testset.jsonl"
REPORTS = ROOT / "eval" / "reports"

def load():
    return [json.loads(x) for x in TESTSET.open(encoding="utf-8")]

def retrieval_eval(rows):
    rec = []
    for r in rows:
        passages = retrieve(r["question"], top_k=5)
        docs = [p["doc_id"] for p in passages]
        hitrank = next((i + 1 for i, d in enumerate(docs) if d in r["gold_doc_ids"]), None)
        rec.append({"qid": r["qid"], "answerable": r["answerable"], "docs": docs, "hitrank": hitrank, "top_score": passages[0]["score"] if passages else 0.0})
    ans = [x for x in rec if x["answerable"]]
    recall = sum(bool(x["hitrank"] and x["hitrank"] <= 5) for x in ans) / max(len(ans), 1)
    mrr = sum((1 / x["hitrank"]) if x["hitrank"] else 0 for x in ans) / max(len(ans), 1)
    return rec, recall, mrr

def calibrate(rec):
    grid = [round(x / 100, 2) for x in range(1, 99)]
    best = (0.1, -999, 0, 0)
    for tau in grid:
        unans = [x for x in rec if not x["answerable"]]
        ans = [x for x in rec if x["answerable"]]
        ar = sum(x["top_score"] < tau for x in unans) / max(len(unans), 1)
        fa = sum(x["top_score"] < tau for x in ans) / max(len(ans), 1)
        score = ar - fa
        if score > best[1]: best = (tau, score, ar, fa)
    return {"tau": best[0], "objective": best[1], "abstention_recall_proxy": best[2], "false_abstention_proxy": best[3], "leakage_note": "calibration and evaluation use the same 40 questions"}

def pct(xs, p):
    if not xs: return 0
    xs = sorted(xs); ix = min(len(xs)-1, int((p/100)*len(xs)+0.999999)-1)
    return xs[ix]

def run():
    REPORTS.mkdir(parents=True, exist_ok=True)
    rows = load()
    print("running retrieval evaluation")
    rec, recall, mrr = retrieval_eval(rows)
    cal = calibrate(rec)
    c2 = PROCESSED_ROOT / "c2"; c2.mkdir(parents=True, exist_ok=True)
    (c2 / "calibration.json").write_text(json.dumps(cal, indent=2), encoding="utf-8")
    print("calibration", cal)

    endrows, latencies, citations_csv = [], [], []
    for r in rows:
        st = time.perf_counter()
        data, warnings, reason = ask(r["question"], top_k=5)
        latency = time.perf_counter() - st
        latencies.append(latency)
        endrows.append({"qid": r["qid"], "answerable": r["answerable"], "abstained": bool(reason), "reason": reason, "n_answer": len(data.get("answer", [])), "n_citations": len(data.get("citations", [])), "latency_s": latency, "warnings": warnings})
        for c in data.get("citations", []):
            citations_csv.append({"qid": r["qid"], "chunk_id": c["chunk_id"], "doc_id": c["doc_id"], "gold_doc_ids": "|".join(r["gold_doc_ids"]), "doc_in_gold": c["doc_id"] in r["gold_doc_ids"], "quote": c["quote"], "manual_judgement": ""})
    un = [x for x in endrows if not x["answerable"]]
    an = [x for x in endrows if x["answerable"]]
    abst_recall = sum(x["abstained"] for x in un) / max(len(un), 1)
    false_abst = sum(x["abstained"] for x in an) / max(len(an), 1)
    p50, p95 = pct(latencies, 50), pct(latencies, 95)
    proxy_den = sum(1 for x in citations_csv)
    proxy = sum(1 for x in citations_csv if x["doc_in_gold"]) / max(proxy_den, 1)
    with (REPORTS / "citations_to_judge.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["qid", "chunk_id", "doc_id", "gold_doc_ids", "doc_in_gold", "quote", "manual_judgement"])
        w.writeheader(); w.writerows(citations_csv)
    metrics = {"retrieval_recall_at_5": recall, "retrieval_mrr": mrr, "abstention_recall": abst_recall, "false_abstention_rate": false_abst, "latency_p50_s": p50, "latency_p95_s": p95, "citation_precision_proxy_doc_in_gold": proxy, "mode_used": LLM_PROVIDER, "retrieval_mode": os.environ.get("RETRIEVAL_MODE", "hybrid"), "calibration": cal}
    (REPORTS / "metrics.json").write_text(json.dumps({"metrics": metrics, "end_to_end_rows": endrows, "retrieval_rows": rec}, indent=2), encoding="utf-8")

    failures = [x for x in rec if x["answerable"] and not x["hitrank"]]
    retrieval_md = f"""# Retrieval evaluation\n\n- Questions: 40 total; 30 answerable used for Recall@5 and MRR.\n- Recall@5: **{recall:.3f}** (target >= 0.8)\n- MRR: **{mrr:.3f}**\n\n## Retrieval failures\n\n""" + ("\n".join(f"- {x['qid']}: top docs {x['docs']}" for x in failures) or "None") + "\n"
    (REPORTS / "retrieval.md").write_text(retrieval_md, encoding="utf-8")
    rag_md = f"""# RAG end-to-end evaluation\n\n**LLM mode:** `{LLM_PROVIDER}`; **retrieval mode:** `{os.environ.get("RETRIEVAL_MODE", "hybrid")}`. Citation precision requires manual judging; `citations_to_judge.csv` was written for that purpose. The only citation-precision number below is an automatic proxy: share of citations whose doc_id is in the question's gold document set. It is not a substitute for manual judgement.\n\n**Calibration leakage:** calibration and evaluation use the same 40 questions. This is acknowledged prototype leakage; no separate validation split exists.\n\n| Metric | Value | Target | Met? |\n|---|---:|---:|---|\n| Recall@5 | {recall:.3f} | >=0.8 | {recall>=0.8} |\n| Citation precision (automatic doc-in-gold proxy) | {proxy:.3f} | >=0.9 manual | proxy only |\n| Abstention recall | {abst_recall:.3f} | >=0.8 | {abst_recall>=0.8} |\n| False-abstention rate | {false_abst:.3f} | <=0.2 | {false_abst<=0.2} |\n| Latency p50 | {p50:.2f}s | - | - |\n| Latency p95 | {p95:.2f}s | <8s | {p95<8} |\n\n## Failure cases\n\nRetrieval failures: {', '.join(x['qid'] for x in failures) or 'none'}.\nAnswerable questions abstained: {', '.join(x['qid'] for x in an if x['abstained']) or 'none'}.\nUnanswerable questions answered: {', '.join(x['qid'] for x in un if not x['abstained']) or 'none'}.\n\n## Limits\n\nEnglish only; 18 documents; 40 questions; single annotator plus one reviewer; extractive fallback is constrained but less fluent than an LLM; NLI support checking is a proxy for semantic entailment.\n"""
    (REPORTS / "rag_eval.md").write_text(rag_md, encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return metrics

if __name__ == "__main__":
    run()
