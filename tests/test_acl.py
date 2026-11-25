from production_rag import retriever as retriever_module
from production_rag.retriever import VectorRetriever


def _row(access_role: str, chunk_id: str) -> tuple[object, ...]:
    return (
        chunk_id,
        "doc",
        "v1",
        "content",
        [],
        0,
        7,
        access_role,
        "title",
        "manual",
        0.9,
    )


class FakeConnection:
    def __init__(self) -> None:
        self.statement = ""
        self.parameters: tuple[object, ...] = ()

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def execute(
        self,
        statement: str,
        parameters: tuple[object, ...] = (),
    ) -> "FakeConnection":
        self.statement = statement
        self.parameters = parameters
        return self

    def fetchall(self) -> list[tuple[object, ...]]:
        assert "c.access_role IN (%s)" in self.statement
        allowed_roles = self.parameters[1:2]
        return [
            row
            for row in (_row("public", "public-chunk"), _row("staff", "staff-chunk"))
            if row[7] in allowed_roles
        ]


def test_public_vector_query_never_returns_staff_chunks(monkeypatch) -> None:
    fake_connection = FakeConnection()
    monkeypatch.setattr(retriever_module, "connect", lambda: fake_connection)

    response = VectorRetriever().search([0.1] * 1536, access_role="public")

    assert "c.access_role IN (%s)" in fake_connection.statement
    assert fake_connection.parameters[1] == "public"
    assert all(passage.access_role != "staff" for passage in response.passages)
    assert [passage.chunk_id for passage in response.passages] == ["public-chunk"]
    assert response.trace["filtered_ann"]["iterative_scan"] == "strict_order"
