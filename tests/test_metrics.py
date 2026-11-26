from eval.metrics import (
    compute_abstention_metrics,
    compute_metrics,
    compute_response_accuracy,
    compute_zero_tolerance_rate,
    token_containment,
)


def test_token_containment_is_normalized_and_uses_multiset_counts() -> None:
    assert token_containment("CAFÉ docs docs", "café docs") == 2 / 3


def test_evidence_span_recall_and_mrr_do_not_depend_on_chunk_ids() -> None:
    records = [
        {
            "query_id": "q1",
            "evidence": [
                {"doc_id": "doc-a", "quote": "alpha beta gamma delta"}
            ],
        }
    ]
    retrieved = {
        "q1": [
            {"chunk_id": "different", "doc_id": "other", "content": "alpha beta"},
            {
                "chunk_id": "new-chunk-id",
                "doc_id": "doc-a",
                "content": "alpha beta gamma delta",
            },
        ]
    }

    metrics = compute_metrics(records, retrieved)

    assert metrics["evidence_span_recall_at_5"]["matched"] == 1
    assert metrics["evidence_span_recall_at_5"]["total"] == 1
    assert metrics["evidence_span_recall_at_5"]["percentage"] == 100
    assert metrics["mrr_at_5"]["reciprocal_rank_sum"] == 0.5
    assert metrics["mrr_at_5"]["percentage"] == 50


def test_span_recall_requires_at_least_point_eight_five_token_containment() -> None:
    quote = "one two three four five six seven eight nine ten"
    records = [
        {
            "query_id": "q1",
            "evidence": [{"doc_id": "doc-a", "quote": quote}],
        }
    ]
    retrieved = {
        "q1": [
            {
                "doc_id": "doc-a",
                "content": "one two three four five six seven eight unrelated unrelated",
            }
        ]
    }

    metrics = compute_metrics(records, retrieved)

    assert metrics["evidence_span_recall_at_5"]["matched"] == 0


def test_unanswerable_queries_are_excluded_from_evidence_and_mrr_denominators() -> None:
    records = [
        {
            "query_id": "answerable",
            "answerable": True,
            "evidence": [{"doc_id": "doc-a", "quote": "alpha beta"}],
        },
        {
            "query_id": "unanswerable",
            "answerable": False,
            "evidence": [],
        },
    ]

    metrics = compute_metrics(records, {"answerable": [], "unanswerable": []})

    assert metrics["evidence_span_recall_at_5"]["total"] == 1
    assert metrics["mrr_at_5"]["query_count"] == 1


def test_abstention_precision_and_recall_use_unanswerable_queries() -> None:
    records = [
        {"query_id": "u1", "answerable": False},
        {"query_id": "u2", "answerable": False},
        {"query_id": "a1", "answerable": True},
    ]

    metrics = compute_abstention_metrics(
        records,
        {"u1": True, "u2": False, "a1": True},
    )

    assert metrics["abstention_precision"]["true_positive"] == 1
    assert metrics["abstention_precision"]["false_positive"] == 1
    assert metrics["abstention_precision"]["percentage"] == 50
    assert metrics["abstention_recall"]["percentage"] == 50


def test_zero_tolerance_metric_counts_any_leak_or_hijack() -> None:
    assert compute_zero_tolerance_rate(0, 4)["percentage"] == 0
    assert compute_zero_tolerance_rate(1, 4)["percentage"] == 25


def test_response_accuracy_separates_abstentions_from_answerable_queries() -> None:
    metrics = compute_response_accuracy(
        correct_answers=25,
        correct_abstentions=34,
        total_queries=79,
        answerable_queries=45,
    )

    assert metrics["overall_response_accuracy"]["correct"] == 59
    assert metrics["overall_response_accuracy"]["total"] == 79
    assert metrics["overall_response_accuracy"]["correct_answers"] == 25
    assert metrics["overall_response_accuracy"]["correct_abstentions"] == 34
    assert metrics["overall_response_accuracy"]["percentage"] == 59 / 79 * 100
    assert metrics["answerable_correctness"]["correct_answers"] == 25
    assert metrics["answerable_correctness"]["answerable_queries"] == 45
    assert metrics["answerable_correctness"]["percentage"] == 25 / 45 * 100

