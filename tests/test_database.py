from contextlib import nullcontext

from production_rag import database


def test_connect_reuses_one_shared_pool(monkeypatch) -> None:
    created_pools = []

    class FakePool:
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
