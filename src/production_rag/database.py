from __future__ import annotations

from pathlib import Path

import psycopg

from production_rag.config import DATABASE_URL


def connect() -> psycopg.Connection:
    return psycopg.connect(DATABASE_URL)


def initialize_schema(connection: psycopg.Connection) -> None:
    schema_path = Path(__file__).with_name("schema.sql")
    connection.execute(schema_path.read_text(encoding="utf-8"))

