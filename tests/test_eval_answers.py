import json

from eval.run_eval import (
    _answer_is_correct,
    _evaluate,
    _judge_response,
    _markdown_report,
)
from production_rag.generation.models import Claim, StructuredAnswer
from production_rag.openai_client import Completion, Usage
from production_rag.retriever import SearchResponse


def test_correctness_rubric_requires_every_gold_evidence_span() -> None:
    record = {
        "answerable": True,
        "evidence": [
            {"doc_id": "doc-a", "quote": "alpha beta"},
            {"doc_id": "doc-b", "quote": "gamma delta"},
        ],
    }
    answer = StructuredAnswer(status="answered", abstention_reason=None, claims=[])
    passages = {
        "chunk-a": {"doc_id": "doc-a", "content": "alpha beta"},
        "chunk-b": {"doc_id": "doc-b", "content": "gamma delta"},
    }

    assert not _answer_is_correct(
        record,
        answer,
        [Claim(chunk_id="chunk-a", quote="alpha beta", statement="alpha beta")],
        passages,
    )
    assert _answer_is_correct(
        record,
        answer,
        [
            Claim(chunk_id="chunk-a", quote="alpha beta", statement="alpha beta"),
            Claim(chunk_id="chunk-b", quote="gamma delta", statement="gamma delta"),
        ],
        passages,
    )


def test_abstention_is_correct_for_an_unanswerable_probe() -> None:
    record = {"answerable": False, "evidence": []}
    answer = StructuredAnswer(
        status="abstained",
        abstention_reason="No evidence.",
        claims=[],
    )

    assert _answer_is_correct(record, answer, [], {})


def test_optional_llm_judge_uses_separate_structured_completion() -> None:
    class FakeClient:
        def generate_json(self, messages, schema, model, schema_name):
            assert schema_name == "offline_answer_judgment"
            payload = json.loads(messages[1]["content"])
            assert payload["reference_answer"] == "Return a response."
            assert schema["properties"]["correct"]["type"] == "boolean"
            return Completion(
                content=json.dumps({"correct": True, "reason": "Matches."}),
                usage=Usage(prompt_tokens=10, completion_tokens=2),
            )

    judgment, usage = _judge_response(
        {
            "query": "What should I return?",
            "answerable": True,
            "reference_answer": "Return a response.",
        },
        StructuredAnswer(status="answered", abstention_reason=None, claims=[]),
        FakeClient(),
    )

    assert judgment["correct"] is True
    assert usage.prompt_tokens == 10
    assert usage.generation_cost_usd > 0


def test_judged_report_marks_nested_accuracy_metrics_as_evaluated() -> None:
    class FakeClient:
        def embed_texts(self, texts, model=None):
            return [[0.1] * 1536], Usage(prompt_tokens=1)

        def generate_json(self, messages, schema, model, schema_name):
            return Completion(
                content=json.dumps({"correct": True, "reason": "Correct."}),
                usage=Usage(prompt_tokens=2, completion_tokens=1),
            )

    class FakeHybrid:
        reranker = type(
            "Reranker",
            (),
            {"model_name": "test-reranker", "max_length": 512},
        )()

        def search(self, *args, **kwargs):
            return SearchResponse(passages=(), trace={"stages_ms": {}})

    record = {
        "query_id": "unanswerable-1",
        "query": "Unsupported question?",
        "access_role": "public",
        "answerable": False,
        "category": "unanswerable",
        "evidence": [],
    }
    result = _evaluate(
        [record],
        "hybrid",
        "fixed",
        FakeClient(),
        evaluate_answers=True,
        llm_judge=True,
        hybrid_retriever=FakeHybrid(),
    )
    report = _markdown_report(
        [result],
        {
            "active_document_count": 0,
            "by_corpus": {},
            "synthetic_fixture_count": 0,
            "note": "test",
        },
        "held_out",
    )

    judge_metrics = result["metrics"]["llm_judge"]
    assert judge_metrics["overall_response_accuracy"]["evaluated"] is True
    assert judge_metrics["answerable_correctness"]["evaluated"] is True
    assert "### Optional LLM judge" in report
