from __future__ import annotations

import atexit
from contextlib import AbstractContextManager
from pathlib import Path
from threading import Lock

import psycopg
from psycopg_pool import ConnectionPool

from production_rag.config import (
    DATABASE_URL,
    DB_POOL_MAX_SIZE,
    DB_POOL_MIN_SIZE,
    DB_POOL_TIMEOUT_SECONDS,
    LEXICAL_BACKEND,
)

_POOL: ConnectionPool | None = None
_POOL_LOCK = Lock()


def _get_pool() -> ConnectionPool:
    global _POOL
    with _POOL_LOCK:
        if _POOL is None:
            _POOL = ConnectionPool(
                conninfo=DATABASE_URL,
                min_size=DB_POOL_MIN_SIZE,
                max_size=DB_POOL_MAX_SIZE,
                timeout=DB_POOL_TIMEOUT_SECONDS,
                check=ConnectionPool.check_connection,
                open=True,
            )
        return _POOL


def connect() -> AbstractContextManager[psycopg.Connection]:
    return _get_pool().connection()


def close_pool() -> None:
    global _POOL
    with _POOL_LOCK:
        pool = _POOL
        _POOL = None
    if pool is not None:
        pool.close()


def initialize_schema(connection: psycopg.Connection) -> None:
    schema_dir = Path(__file__).parent
    common_schema = schema_dir.joinpath("schema.sql")
    lexical_schema = schema_dir.joinpath(f"schema_{LEXICAL_BACKEND}.sql")
    connection.execute(common_schema.read_text(encoding="utf-8"))
    connection.execute(lexical_schema.read_text(encoding="utf-8"))


atexit.register(close_pool)

