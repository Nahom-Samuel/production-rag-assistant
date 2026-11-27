from production_rag import retriever as retriever_module
from production_rag.retriever import (
    BM25Retriever,
    HybridRetriever,
    Passage,
    SearchResponse,
)


class FakeConnection:
    def __init__(self) -> None:
        self.statement = ""
        self.parameters: tuple[object, ...] = ()
        self.rows: list[tuple[object, ...]] = []

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, *args: object) -> None:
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
        return self.rows


def test_access_role_is_a_predicate_in_the_bm25_index_query(
    monkeypatch,
) -> None:
    fake_connection = FakeConnection()
    monkeypatch.setattr(retriever_module, "connect", lambda: fake_connection)

    result = BM25Retriever().search("release procedure", access_role="public")

    assert "c.search_text ||| %s" in fake_connection.statement
    assert "d.source_uri" in fake_connection.statement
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


def test_fts_query_keeps_access_role_prefilter(monkeypatch) -> None:
    fake_connection = FakeConnection()
    monkeypatch.setattr(retriever_module, "connect", lambda: fake_connection)
    monkeypatch.setattr(retriever_module, "LEXICAL_BACKEND", "fts")

    BM25Retriever().search("feature flag rollout", access_role="public", limit=3)

    assert (
        "ts_rank_cd(c.search_vector, lexical_query.query)"
        in fake_connection.statement
    )
    assert "c.search_vector @@ lexical_query.query" in fake_connection.statement
    assert "c.access_role IN (%s)" in fake_connection.statement
    assert "c.is_current = TRUE" in fake_connection.statement
    assert fake_connection.parameters == ("feature flag rollout", "public", 3)


def test_vector_results_include_source_uri_for_citations(monkeypatch) -> None:
    fake_connection = FakeConnection()
    fake_connection.rows = [
        (
            "chunk-1",
            "doc-1",
            "v1",
            "Relevant source content.",
            [],
            0,
            24,
            "public",
            "A source",
            "manual",
            0.9,
            "https://posthog.com/docs/example",
        )
    ]
    monkeypatch.setattr(retriever_module, "connect", lambda: fake_connection)

    response = retriever_module.VectorRetriever().search([0.1] * 1536)

    assert response.passages[0].source_uri == "https://posthog.com/docs/example"
    assert "d.source_uri" in fake_connection.statement


def test_hybrid_fuses_top_twenty_then_returns_reranker_top_five() -> None:
    def passage(chunk_id: str, score: float) -> Passage:
        return Passage(
            chunk_id=chunk_id,
            doc_id=f"doc-{chunk_id}",
            corpus_version="v1",
            content=chunk_id,
            section_path=(),
            char_start=0,
            char_end=len(chunk_id),
            access_role="public",
            title=chunk_id,
            source_type="manual",
            score=score,
        )

    class FakeSearch:
        def __init__(self, passages):
            self.passages = passages

        def search(self, *args, **kwargs):
            return SearchResponse(
                passages=tuple(self.passages),
                trace={
                    "stages_ms": {
                        "bm25_index_query": 1.0,
                        "vector_index_query": 2.0,
                    }
                },
            )

    class FakeReranker:
        model_name = "test-reranker"
        max_length = 512

        def __init__(self):
            self.scored_ids = []

        def score(self, query, passages):
            self.scored_ids = [item.chunk_id for item in passages]
            return [float(index) / 10 for index in range(len(passages))]

    reranker = FakeReranker()
    hybrid = HybridRetriever(
        bm25=FakeSearch([passage("a", 0.1), passage("b", 0.1)]),
        vector=FakeSearch([passage("b", 0.9), passage("c", 0.8)]),
        reranker=reranker,
    )

    response = hybrid.search("query", [0.1] * 1536)

    assert set(reranker.scored_ids) == {"a", "b", "c"}
    assert len(response.passages) == 3
    assert response.passages[0].chunk_id == reranker.scored_ids[-1]
    assert response.passages[0].score == 0.2
    assert response.trace["rrf"]["candidate_limit"] == 20


def test_cohere_reranker_posts_top_twenty_and_maps_relevance_scores(
    monkeypatch,
) -> None:
    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return {
                "results": [
                    {"index": index, "relevance_score": index / 20}
                    for index in reversed(range(20))
                ]
            }

    class FakeClient:
        def __init__(self, **kwargs) -> None:
            self.init_kwargs = kwargs
            self.request: tuple[str, dict[str, object]] | None = None
            self.closed = False

        def post(self, url: str, *, json: dict[str, object]) -> FakeResponse:
            self.request = (url, json)
            return FakeResponse()

        def close(self) -> None:
            self.closed = True

    clients: list[FakeClient] = []

    def create_client(**kwargs) -> FakeClient:
        client = FakeClient(**kwargs)
        clients.append(client)
        return client

    monkeypatch.setattr(
        retriever_module.httpx,
        "Client",
        create_client,
    )
    monkeypatch.setattr(retriever_module, "RERANKER_BACKEND", "cohere")
    monkeypatch.setattr(retriever_module, "COHERE_API_KEY", "test-token")
    monkeypatch.setattr(
        retriever_module,
        "COHERE_RERANK_MODEL",
        "rerank-v3.5-test",
    )

    reranker = retriever_module._create_reranker()
    passages = tuple(
        Passage(
            chunk_id=f"chunk-{index}",
            doc_id="doc",
            corpus_version="v1",
            content=f"content-{index}",
            section_path=(),
            char_start=0,
            char_end=1,
            access_role="public",
            title="title",
            source_type="manual",
            score=0.0,
        )
        for index in range(20)
    )
    scores = reranker.score("query", passages)
    fake_client = clients[0]

    assert fake_client.init_kwargs == {
        "headers": {"Authorization": "Bearer test-token"},
        "timeout": 30.0,
    }
    assert fake_client.request == (
        "https://api.cohere.com/v2/rerank",
        {
            "model": "rerank-v3.5-test",
            "query": "query",
            "documents": [f"content-{index}" for index in range(20)],
            "top_n": 20,
        },
    )
    assert scores == [index / 20 for index in range(20)]
    assert reranker.score_type == "relevance_score"

    reranker.close()
    assert fake_client.closed
