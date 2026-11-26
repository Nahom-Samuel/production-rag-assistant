from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

RAW_DATA_DIR = Path(os.getenv("RAW_DATA_DIR", PROJECT_ROOT / "data" / "raw"))
EVAL_DATA_DIR = Path(os.getenv("EVAL_DATA_DIR", PROJECT_ROOT / "data" / "eval"))
REPORT_DIR = Path(os.getenv("REPORT_DIR", PROJECT_ROOT / "eval" / "reports"))
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://rag:rag_dev_password@localhost:5432/rag",
)
CHUNK_SIZE_CHARS = int(os.getenv("CHUNK_SIZE_CHARS", "1200"))
PARSER_VERSION = "markdown-it-py-default-v1"
CHUNKING_STRATEGY = os.getenv("CHUNKING_STRATEGY", "fixed")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "gpt-4.1-mini")
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-base")
RERANKER_ABSTENTION_TAU = float(
    os.getenv("RERANKER_ABSTENTION_TAU", "0.09541047961860079")
)
if not 0.0 <= RERANKER_ABSTENTION_TAU <= 1.0:
    raise ValueError("RERANKER_ABSTENTION_TAU must be between 0 and 1")
EMBEDDING_DIMENSIONS = 1536
EMBEDDING_INPUT_USD_PER_MILLION = float(
    os.getenv("EMBEDDING_INPUT_USD_PER_MILLION", "0.02")
)
GENERATION_INPUT_USD_PER_MILLION = float(
    os.getenv("GENERATION_INPUT_USD_PER_MILLION", "0.40")
)
GENERATION_OUTPUT_USD_PER_MILLION = float(
    os.getenv("GENERATION_OUTPUT_USD_PER_MILLION", "1.60")
)
HNSW_EF_SEARCH = int(os.getenv("HNSW_EF_SEARCH", "100"))
HNSW_MAX_SCAN_TUPLES = int(os.getenv("HNSW_MAX_SCAN_TUPLES", "20000"))

