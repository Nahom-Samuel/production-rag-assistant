from eval.run_eval import _answer_is_correct
from production_rag.generation.models import Claim, StructuredAnswer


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
