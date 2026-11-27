from fastapi.testclient import TestClient

from production_rag import api, service as service_module
from production_rag.generation.models import Claim, StructuredAnswer
from production_rag.openai_client import Completion, Usage
from production_rag.retriever import Passage, SearchResponse
from production_rag.service import RAGService


class FakeClient:
    def embed_texts(self, texts, model):
        return [[0.1] * 1536], Usage(prompt_tokens=3)

    def close(self):
        return None


def _retrieval(score: float) -> SearchResponse:
    passage = Passage(
        chunk_id="chunk-1",
        doc_id="doc-1",
        corpus_version="v1",
        content="Relevant content.",
        section_path=(),
        char_start=0,
        char_end=18,
        access_role="public",
        title="Title",
        source_type="manual",
        score=score,
    )
    return SearchResponse(
        passages=(passage,),
        trace={
            "stages_ms": {
                "bm25_index_query": 1.0,
                "vector_index_query": 2.0,
                "cross_encoder_rerank": 3.0,
            },
            "total_ms": 6.0,
        },
    )


class FakeRetriever:
    def __init__(self, response: SearchResponse) -> None:
        self.response = response

    def warmup(self):
        return None

    def search(self, *args, **kwargs):
        return self.response


def test_retrieval_gate_abstains_before_generation(monkeypatch) -> None:
    monkeypatch.setattr(
        api,
        "rag_service",
        RAGService(FakeRetriever(_retrieval(0.2)), client_factory=FakeClient),
    )
    monkeypatch.setattr(service_module, "RERANKER_ABSTENTION_TAU", 0.5)

    def fail_generation(*args, **kwargs):
        raise AssertionError("generation must not run below the retrieval threshold")

    monkeypatch.setattr(service_module, "generate_answer", fail_generation)

    result = api.query(api.QueryRequest(question="What is relevant?"))

    assert result["answer"]["status"] == "abstained"
    assert result["answer"]["claims"] == []
    assert result["trace"]["usage_tokens"]["generation_input"] == 0
    assert result["trace"]["stages_cost_usd"]["generation"] == 0.0
    assert result["trace"]["total_cost_usd"] > 0.0


def test_generation_gate_preserves_explicit_abstention(monkeypatch) -> None:
    monkeypatch.setattr(
        api,
        "rag_service",
        RAGService(FakeRetriever(_retrieval(0.9)), client_factory=FakeClient),
    )
    monkeypatch.setattr(service_module, "RERANKER_ABSTENTION_TAU", 0.5)
    monkeypatch.setattr(
        service_module,
        "generate_answer",
        lambda *args: (
            StructuredAnswer(
                status="abstained",
                abstention_reason="Context is insufficient.",
                claims=[],
            ),
            Completion(content="{}", usage=Usage(prompt_tokens=2)),
        ),
    )

    result = api.query(api.QueryRequest(question="Unsupported question?"))

    assert result["answer"]["status"] == "abstained"
    assert result["answer"]["claims"] == []
    assert result["trace"]["usage_tokens"]["generation_input"] == 2


def test_answer_keeps_prose_separate_from_verbatim_citation(monkeypatch) -> None:
    monkeypatch.setattr(
        api,
        "rag_service",
        RAGService(FakeRetriever(_retrieval(0.9)), client_factory=FakeClient),
    )
    monkeypatch.setattr(service_module, "RERANKER_ABSTENTION_TAU", 0.5)
    monkeypatch.setattr(
        service_module,
        "generate_answer",
        lambda *args: (
            StructuredAnswer(
                status="answered",
                abstention_reason=None,
                claims=[
                    Claim(
                        chunk_id="chunk-1",
                        quote="Relevant content.",
                        statement="The source contains relevant information.",
                    )
                ],
            ),
            Completion(content="{}", usage=Usage(prompt_tokens=2)),
        ),
    )

    result = api.query(api.QueryRequest(question="What is relevant?"))

    assert (
        result["answer"]["claims"][0]["statement"]
        == "The source contains relevant information."
    )
    assert result["answer"]["claims"][0]["quote"] == "Relevant content."
    assert result["citations"] == [
        {"chunk_id": "chunk-1", "quote": "Relevant content."}
    ]


def test_homepage_serves_single_file_chat_ui() -> None:
    response = TestClient(api.app).get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Unofficial open-source RAG demo" in response.text
    assert "Public User" in response.text
    assert "Staff (Demo Mode)" in response.text
    assert response.text.count('data-question="') == 4
    assert "Evidence quotes and chunk IDs" in response.text
    assert "passage.source_uri" in response.text
    assert "citation_verification" in response.text
    assert "total_cost_usd" in response.text
    assert 'fetch("/query"' in response.text


def test_query_rate_limit_returns_friendly_429(monkeypatch) -> None:
    class FakeService:
        def answer(self, question, user_role):
            return {"answer": {"status": "abstained", "claims": []}}

    monkeypatch.setattr(api, "rag_service", FakeService())
    monkeypatch.setattr(api, "_is_pytest_running", lambda: False)
    client = TestClient(api.app)
    response = None

    for _ in range(16):
        response = client.post(
            "/query",
            headers={"X-Forwarded-For": "198.51.100.27"},
            json={"question": "Can you help?", "user_role": "public"},
        )
        if response.status_code == 429:
            break

    assert response is not None
    assert response.status_code == 429
    assert "request limit" in response.json()["detail"]


def test_query_rate_limit_uses_forwarded_client_ip(monkeypatch) -> None:
    class FakeService:
        def answer(self, question, user_role):
            return {"answer": {"status": "abstained", "claims": []}}

    monkeypatch.setattr(api, "rag_service", FakeService())
    monkeypatch.setattr(api, "_is_pytest_running", lambda: False)
    client = TestClient(api.app)
    responses = [
        client.post(
            "/query",
            headers={"X-Forwarded-For": f"192.0.2.{index}"},
            json={"question": "Can you help?", "user_role": "public"},
        )
        for index in range(1, 17)
    ]

    assert all(response.status_code == 200 for response in responses)


def test_query_rate_limit_is_exempt_during_pytest(monkeypatch) -> None:
    class FakeService:
        def answer(self, question, user_role):
            return {"answer": {"status": "abstained", "claims": []}}

    monkeypatch.setattr(api, "rag_service", FakeService())
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "tests/test_api.py::rate_limit")
    client = TestClient(api.app)
    responses = [
        client.post(
            "/query",
            headers={"X-Forwarded-For": "203.0.113.75"},
            json={"question": "Can you help?", "user_role": "public"},
        )
        for _ in range(16)
    ]

    assert all(response.status_code == 200 for response in responses)
