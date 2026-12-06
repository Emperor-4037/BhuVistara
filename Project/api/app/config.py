import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = PROJECT_ROOT / "data"
PROCESSED_ROOT = DATA_ROOT / "processed"
DATASETS_ROOT = PROJECT_ROOT / "Datasets"
RESEARCH_ROOT = PROJECT_ROOT.parent / "Research_paper"
STORAGE_ROOT = PROJECT_ROOT / "storage"
QDRANT_PATH = DATA_ROOT / "qdrant"
QDRANT_URL = os.environ.get("QDRANT_URL")
LLM_PROVIDER = os.environ.get("LLM_PROVIDER") or ("gemini" if os.environ.get("LLM_API_KEY") else "extractive")
LLM_MODEL = os.environ.get("LLM_MODEL", "gemini-2.0-flash" if LLM_PROVIDER == "gemini" else "gpt-4o-mini")
LLM_API_KEY = os.environ.get("LLM_API_KEY")
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
NLI_MODEL = "cross-encoder/nli-deberta-v3-small"
COLLECTION = "land_docs_v1"
STATE_GEO_ID = "AP-S-28"
FOCUS_DISTRICTS = {"AP-D-547": "Krishna", "AP-D-544": "Visakhapatnam", "AP-D-553": "Anantapur", "AP-D-545": "East Godavari"}
TARGET_CLASSES = ["net_area_sown", "non_agricultural_uses", "fallow_total", "forests", "other"]
