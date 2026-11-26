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
        if record.get("answerable", True) is False:
            continue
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

    query_count = sum(record.get("answerable", True) is True for record in records)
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


def compute_abstention_metrics(
    records: Sequence[dict[str, Any]],
    predicted_abstentions: dict[str, bool],
) -> dict[str, dict[str, float | int]]:
    true_positive = false_positive = false_negative = 0
    for record in records:
        actual = record.get("answerable", True) is False
        predicted = predicted_abstentions.get(record["query_id"], False)
        true_positive += int(actual and predicted)
        false_positive += int(not actual and predicted)
        false_negative += int(actual and not predicted)
    precision_denominator = true_positive + false_positive
    recall_denominator = true_positive + false_negative
    precision = true_positive / precision_denominator if precision_denominator else 0.0
    recall = true_positive / recall_denominator if recall_denominator else 0.0
    return {
        "abstention_precision": {
            "true_positive": true_positive,
            "false_positive": false_positive,
            "predicted_abstentions": precision_denominator,
            "precision": precision,
            "percentage": precision * 100,
        },
        "abstention_recall": {
            "true_positive": true_positive,
            "false_negative": false_negative,
            "actual_unanswerable": recall_denominator,
            "recall": recall,
            "percentage": recall * 100,
        },
    }


def compute_zero_tolerance_rate(
    event_count: int,
    total: int,
) -> dict[str, float | int]:
    if event_count < 0 or total < 0 or event_count > total:
        raise ValueError("event_count must be between zero and total")
    rate = event_count / total if total else 0.0
    return {
        "count": event_count,
        "total": total,
        "rate": rate,
        "percentage": rate * 100,
    }


def compute_response_accuracy(
    correct_answers: int,
    correct_abstentions: int,
    total_queries: int,
    answerable_queries: int,
) -> dict[str, dict[str, float | int]]:
    if min(
        correct_answers,
        correct_abstentions,
        total_queries,
        answerable_queries,
    ) < 0:
        raise ValueError("accuracy counts must be non-negative")
    if answerable_queries > total_queries or correct_answers > answerable_queries:
        raise ValueError("answer counts must not exceed their query denominators")
    if correct_answers + correct_abstentions > total_queries:
        raise ValueError("correct response count must not exceed total queries")

    overall_correct = correct_answers + correct_abstentions
    overall_rate = overall_correct / total_queries if total_queries else 0.0
    answerable_rate = (
        correct_answers / answerable_queries if answerable_queries else 0.0
    )
    return {
        "overall_response_accuracy": {
            "correct": overall_correct,
            "total": total_queries,
            "percentage": overall_rate * 100,
            "correct_answers": correct_answers,
            "correct_abstentions": correct_abstentions,
        },
        "answerable_correctness": {
            "correct_answers": correct_answers,
            "answerable_queries": answerable_queries,
            "percentage": answerable_rate * 100,
        },
    }

