import json
from pathlib import Path

from api.app.config import PROCESSED_ROOT, DATASETS_ROOT

def newer_than_all(output: Path, inputs):
    if not output.exists():
        return False
    ot = output.stat().st_mtime
    return all((not Path(x).exists()) or Path(x).stat().st_mtime <= ot for x in inputs)

def run():
    print("seed: ingest")
    from pipelines.c1_ingest import ingest
    summary_path = PROCESSED_ROOT / "c1" / "ingest_summary.json"
    if summary_path.exists() and (PROCESSED_ROOT / "c1" / "documents.json").exists() and (PROCESSED_ROOT / "c1" / "datasets.json").exists():
        print("ingest outputs present; skipping copy/hash/PII pass")
    else:
        ingest.run(verbose=True)

    print("seed: extract")
    from pipelines.c1_docs import extract
    docs = json.loads((PROCESSED_ROOT / "c1" / "documents.json").read_text(encoding="utf-8"))
    text_dir = PROCESSED_ROOT / "c1" / "text"
    if not all((text_dir / f"{d['doc_id']}.jsonl").exists() for d in docs):
        extract.run()
    else:
        print("extract outputs present; skipping OCR pass")

    print("seed: chunk")
    from pipelines.c1_docs import chunk
    chunks_path = PROCESSED_ROOT / "chunks" / "chunks.jsonl"
    text_inputs = list(text_dir.glob("*.jsonl"))
    if not newer_than_all(chunks_path, text_inputs):
        chunk.run()
    else:
        print("chunks current")

    print("seed: c4 geo")
    from pipelines.c4_geo import load_geo
    geo_out = PROCESSED_ROOT / "c4" / "geo_unit_web.geojson"
    if geo_out.exists() and (PROCESSED_ROOT / "c4" / "geo_alias.csv").exists() and (PROCESSED_ROOT / "c4" / "crosswalk.csv").exists() and (PROCESSED_ROOT / "c4" / "wms_layers.json").exists():
        print("c4 geo current")
    else:
        load_geo.run()
        from pipelines.c4_geo import reference_data
        reference_data.run()

    print("seed: c3 indicators")
    from pipelines.c3_etl import etl as c3_etl
    c3_out = PROCESSED_ROOT / "c3" / "indicator_value.parquet"
    if c3_out.exists() and (PROCESSED_ROOT / "c3" / "indicator.csv").exists():
        print("c3 indicators current")
    else:
        c3_etl.run()

    print("seed: c2 index")
    from pipelines.c2_index import index as c2_index
    n_chunks = sum(1 for _ in chunks_path.open(encoding="utf-8"))
    if c2_index.collection_count() != n_chunks or not (PROCESSED_ROOT / "c2" / "doc_embeddings.parquet").exists():
        c2_index.run()
    else:
        print(f"qdrant collection current ({n_chunks} chunks)")

    print("seed: c5 train")
    from pipelines.c5_train import extract as c5_extract, backtest as c5_backtest, run as c5_run
    train_p = PROCESSED_ROOT / "c5" / "train.parquet"
    lus = DATASETS_ROOT / "Datasets_Separated" / "01_AP_Nine_Fold_LUS" / "ap_nine_fold_lus_clean.csv"
    if not newer_than_all(train_p, [lus, PROCESSED_ROOT / "c3" / "indicator_value.parquet"]):
        c5_extract.extract()
    else:
        print("c5 train current")
    if not (PROCESSED_ROOT / "c5" / "backtest_metric.csv").exists() or not (PROCESSED_ROOT / "c5" / "models.json").exists():
        c5_backtest.run()
    else:
        print("c5 backtest current")
    if not (PROCESSED_ROOT / "c5" / "projection_value.csv").exists() or not (PROCESSED_ROOT / "c5" / "model_fit_cache.csv").exists():
        c5_run.run()
    else:
        print("c5 projection runs current")

    # close embedded Qdrant cleanly; otherwise qdrant-client may fail in __del__ during interpreter shutdown
    try:
        c2_index.get_qdrant().close()
    except Exception:
        pass
    print("seed: complete")

if __name__ == "__main__":
    run()
