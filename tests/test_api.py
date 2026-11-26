from production_rag import api, service as service_module
from production_rag.generation.models import StructuredAnswer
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
