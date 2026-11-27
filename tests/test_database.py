from contextlib import nullcontext

from production_rag import database


def test_connect_reuses_one_shared_pool(monkeypatch) -> None:
    created_pools = []

    class FakePool:
        check_connection = staticmethod(database.ConnectionPool.check_connection)

        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.connection_calls = 0
            created_pools.append(self)

        def connection(self):
            self.connection_calls += 1
            return nullcontext(object())

    monkeypatch.setattr(database, "_POOL", None)
    monkeypatch.setattr(database, "ConnectionPool", FakePool)

    with database.connect():
        pass
    with database.connect():
        pass

    assert len(created_pools) == 1
    assert created_pools[0].connection_calls == 2
    assert created_pools[0].kwargs["max_size"] == database.DB_POOL_MAX_SIZE
    assert (
        created_pools[0].kwargs["check"]
        is database.ConnectionPool.check_connection
    )


def test_initialize_schema_selects_fts_lexical_schema(monkeypatch) -> None:
    statements = []

    class FakeConnection:
        def execute(self, statement):
            statements.append(statement)

    monkeypatch.setattr(database, "LEXICAL_BACKEND", "fts")

    database.initialize_schema(FakeConnection())

    assert "CREATE EXTENSION IF NOT EXISTS pg_search" not in statements[0]
    assert "to_tsvector('english', search_text)" in statements[0]
    assert "CREATE INDEX IF NOT EXISTS chunks_search_vector_idx" in statements[1]
    assert "USING GIN (search_vector)" in statements[1]
