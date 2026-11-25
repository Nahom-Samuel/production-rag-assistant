from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Any, Sequence


def normalized_tokens(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return re.findall(r"[^\W_]+", normalized, flags=re.UNICODE)


def token_containment(quote: str, passage: str) -> float:
    quote_tokens = normalized_tokens(quote)
    if not quote_tokens:
        return 0.0
    available = Counter(normalized_tokens(passage))
    expected = Counter(quote_tokens)
    contained = sum(min(count, available[token]) for token, count in expected.items())
    return contained / len(quote_tokens)


def passage_supports_label(
    passage: dict[str, Any],
    label: dict[str, str],
    containment_threshold: float = 0.85,
) -> bool:
    return (
        passage["doc_id"] == label["doc_id"]
        and token_containment(label["quote"], passage["content"])
        >= containment_threshold
    )


def compute_metrics(
    records: Sequence[dict[str, Any]],
    retrieved: dict[str, Sequence[dict[str, Any]]],
    k: int = 5,
    containment_threshold: float = 0.85,
) -> dict[str, dict[str, float | int]]:
    if k < 1:
        raise ValueError("k must be positive")
    evidence_total = 0
    evidence_matched = 0
    reciprocal_rank_sum = 0.0

    for record in records:
        labels = record["evidence"]
        top_passages = list(retrieved.get(record["query_id"], ()))[:k]
        evidence_total += len(labels)
        evidence_matched += sum(
            any(
                passage_supports_label(passage, label, containment_threshold)
                for passage in top_passages
            )
            for label in labels
        )

        for rank, passage in enumerate(top_passages, start=1):
            if any(
                passage_supports_label(passage, label, containment_threshold)
                for label in labels
            ):
                reciprocal_rank_sum += 1 / rank
                break

    query_count = len(records)
    recall = evidence_matched / evidence_total if evidence_total else 0.0
    mrr = reciprocal_rank_sum / query_count if query_count else 0.0
    return {
        "evidence_span_recall_at_5": {
            "matched": evidence_matched,
            "total": evidence_total,
            "rate": recall,
            "percentage": recall * 100,
        },
        "mrr_at_5": {
            "reciprocal_rank_sum": reciprocal_rank_sum,
            "query_count": query_count,
            "value": mrr,
            "percentage": mrr * 100,
        },
    }

