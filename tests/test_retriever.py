from production_rag import retriever as retriever_module
from production_rag.retriever import BM25Retriever


class FakeConnection:
    def __init__(self) -> None:
        self.statement = ""
        self.parameters: tuple[object, ...] = ()

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def execute(
        self,
        statement: str,
        parameters: tuple[object, ...],
    ) -> "FakeConnection":
        self.statement = statement
        self.parameters = parameters
        return self

    def fetchall(self) -> list[tuple[object, ...]]:
        return []


def test_access_role_is_a_predicate_in_the_bm25_index_query(
    monkeypatch,
) -> None:
    fake_connection = FakeConnection()
    monkeypatch.setattr(retriever_module, "connect", lambda: fake_connection)

    result = BM25Retriever().search("release procedure", access_role="public")

    assert "c.search_text ||| %s" in fake_connection.statement
    assert "c.access_role IN (%s)" in fake_connection.statement
    assert "c.is_current = TRUE" in fake_connection.statement
    assert fake_connection.parameters == ("release procedure", "public", 5)
    assert result.passages == ()


def test_staff_scope_includes_public_and_staff_records(monkeypatch) -> None:
    fake_connection = FakeConnection()
    monkeypatch.setattr(retriever_module, "connect", lambda: fake_connection)

    BM25Retriever().search("release procedure", access_role="staff")

    assert "c.access_role IN (%s, %s)" in fake_connection.statement
    assert fake_connection.parameters == (
        "release procedure",
        "public",
        "staff",
        5,
    )
