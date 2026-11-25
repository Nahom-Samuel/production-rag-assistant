from eval.metrics import compute_metrics, token_containment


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

