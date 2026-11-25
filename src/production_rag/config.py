from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = Path(os.getenv("RAW_DATA_DIR", PROJECT_ROOT / "data" / "raw"))
EVAL_DATA_DIR = Path(os.getenv("EVAL_DATA_DIR", PROJECT_ROOT / "data" / "eval"))
REPORT_DIR = Path(os.getenv("REPORT_DIR", PROJECT_ROOT / "eval" / "reports"))
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://rag:rag_dev_password@localhost:5432/rag",
)
CHUNK_SIZE_CHARS = int(os.getenv("CHUNK_SIZE_CHARS", "1200"))
PARSER_VERSION = "markdown-it-py-default-v1"

