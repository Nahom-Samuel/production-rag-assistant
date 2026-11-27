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
LEXICAL_BACKEND = os.getenv("LEXICAL_BACKEND", "paradedb").lower()
if LEXICAL_BACKEND not in {"paradedb", "fts"}:
    raise ValueError("LEXICAL_BACKEND must be 'paradedb' or 'fts'")
RERANKER_BACKEND = os.getenv("RERANKER_BACKEND", "local").lower()
if RERANKER_BACKEND not in {"local", "cohere"}:
    raise ValueError("RERANKER_BACKEND must be 'local' or 'cohere'")
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
COHERE_RERANK_MODEL = os.getenv("COHERE_RERANK_MODEL", "rerank-v3.5")
QUERY_RATE_LIMIT = os.getenv("QUERY_RATE_LIMIT", "15/hour")
PORT = int(os.getenv("PORT", "10000"))
CHUNK_SIZE_CHARS = int(os.getenv("CHUNK_SIZE_CHARS", "1200"))
PARSER_VERSION = "markdown-it-py-default-v1"
CHUNKING_STRATEGY = os.getenv("CHUNKING_STRATEGY", "fixed")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "gpt-4.1-mini")
RERANKER_MODEL = os.getenv(
    "RERANKER_MODEL",
    "cross-encoder/ms-marco-MiniLM-L-6-v2",
)
RERANKER_MAX_LENGTH = int(os.getenv("RERANKER_MAX_LENGTH", "512"))
if not 1 <= RERANKER_MAX_LENGTH <= 512:
    raise ValueError("RERANKER_MAX_LENGTH must be between 1 and 512")
RERANKER_CANDIDATE_LIMIT = int(os.getenv("RERANKER_CANDIDATE_LIMIT", "20"))
if not 5 <= RERANKER_CANDIDATE_LIMIT <= 100:
    raise ValueError("RERANKER_CANDIDATE_LIMIT must be between 5 and 100")
RERANKER_ABSTENTION_TAU = float(
    os.getenv("RERANKER_ABSTENTION_TAU", "0.12999088432582126")
)
if not 0.0 <= RERANKER_ABSTENTION_TAU <= 1.0:
    raise ValueError("RERANKER_ABSTENTION_TAU must be between 0 and 1")
DB_POOL_MIN_SIZE = int(os.getenv("DB_POOL_MIN_SIZE", "1"))
DB_POOL_MAX_SIZE = int(os.getenv("DB_POOL_MAX_SIZE", "10"))
DB_POOL_TIMEOUT_SECONDS = float(os.getenv("DB_POOL_TIMEOUT_SECONDS", "30"))
if DB_POOL_MIN_SIZE < 0 or DB_POOL_MAX_SIZE < 1:
    raise ValueError("Database pool sizes must be non-negative and max must be positive")
if DB_POOL_MIN_SIZE > DB_POOL_MAX_SIZE:
    raise ValueError("DB_POOL_MIN_SIZE must not exceed DB_POOL_MAX_SIZE")
if DB_POOL_TIMEOUT_SECONDS <= 0:
    raise ValueError("DB_POOL_TIMEOUT_SECONDS must be positive")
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

