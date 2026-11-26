import json

from eval.run_eval import _answer_is_correct, _judge_response
from production_rag.generation.models import Claim, StructuredAnswer
from production_rag.openai_client import Completion, Usage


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
        [Claim(chunk_id="chunk-a", quote="alpha beta")],
        passages,
    )
    assert _answer_is_correct(
        record,
        answer,
        [
            Claim(chunk_id="chunk-a", quote="alpha beta"),
            Claim(chunk_id="chunk-b", quote="gamma delta"),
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
