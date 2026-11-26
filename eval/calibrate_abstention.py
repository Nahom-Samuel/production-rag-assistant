from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from production_rag.config import (
    EVAL_DATA_DIR,
    RERANKER_CANDIDATE_LIMIT,
    RERANKER_MAX_LENGTH,
    RERANKER_MODEL,
    REPORT_DIR,
)
from production_rag.openai_client import OpenAIClient
from production_rag.retriever import HybridRetriever

from eval.validation import load_jsonl


def sweep_thresholds(
    records: list[dict[str, Any]],
    max_scores: dict[str, float],
) -> list[dict[str, float | int]]:
    expected_ids = {record["query_id"] for record in records}
    if set(max_scores) != expected_ids:
        raise ValueError("A reranker score is required for every dev query")
    if any(not 0.0 <= score <= 1.0 for score in max_scores.values()):
        raise ValueError("Reranker scores must be probabilities between zero and one")

    thresholds = sorted({0.0, 1.0, *max_scores.values()})
    rows: list[dict[str, float | int]] = []
    actual_unanswerable = sum(
        record.get("answerable", True) is False for record in records
    )
    for threshold in thresholds:
        true_positive = false_positive = 0
        predicted_count = 0
        for record in records:
            predicted_abstention = max_scores[record["query_id"]] < threshold
            actual_abstention = record.get("answerable", True) is False
            predicted_count += int(predicted_abstention)
            true_positive += int(predicted_abstention and actual_abstention)
            false_positive += int(predicted_abstention and not actual_abstention)
        false_negative = actual_unanswerable - true_positive
        precision = true_positive / predicted_count if predicted_count else 0.0
        recall = (
            true_positive / actual_unanswerable if actual_unanswerable else 0.0
        )
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )
        rows.append(
            {
                "tau": threshold,
                "true_positive": true_positive,
                "false_positive": false_positive,
                "false_negative": false_negative,
                "predicted_abstentions": predicted_count,
                "precision": precision,
                "precision_percentage": precision * 100,
                "recall": recall,
                "recall_percentage": recall * 100,
                "f1": f1,
            }
        )
    return rows


def collect_dev_scores() -> tuple[list[dict[str, Any]], dict[str, float]]:
    records = load_jsonl(EVAL_DATA_DIR / "dev.jsonl", "dev")
    client = OpenAIClient()
    retriever = HybridRetriever()
    retriever.warmup()
    scores: dict[str, float] = {}
    embeddings, _ = client.embed_texts([record["query"] for record in records])
    if len(embeddings) != len(records):
        raise ValueError("Expected one query embedding for every dev record")
    for record, embedding in zip(records, embeddings, strict=True):
        response = retriever.search(
            record["query"],
            embedding,
            access_role=record["access_role"],
            candidate_limit=RERANKER_CANDIDATE_LIMIT,
            result_limit=5,
        )
        scores[record["query_id"]] = max(
            (passage.score for passage in response.passages),
            default=0.0,
        )
    return records, scores


def run() -> dict[str, Any]:
    records, scores = collect_dev_scores()
    sweep = sweep_thresholds(records, scores)
    best = max(
        sweep,
        key=lambda row: (
            float(row["f1"]),
            float(row["precision"]),
            -float(row["tau"]),
        ),
    )
    report = {
        "split": "dev",
        "method": "maximum sigmoid cross-encoder relevance score",
        "reranker_model": RERANKER_MODEL,
        "reranker_max_length": RERANKER_MAX_LENGTH,
        "candidate_limit": RERANKER_CANDIDATE_LIMIT,
        "score_domain": (
            "probability in [0, 1]; CrossEncoder uses Identity activation so "
            "raw logits are sigmoid-transformed exactly once"
        ),
        "selection_rule": "maximum abstention F1, then precision, then lower tau",
        "query_count": len(records),
        "max_scores": scores,
        "observed_max_score_range": {
            "minimum": min(scores.values()),
            "maximum": max(scores.values()),
        },
        "threshold_sweep_range": {
            "minimum": min(float(row["tau"]) for row in sweep),
            "maximum": max(float(row["tau"]) for row in sweep),
        },
        "threshold_sweep": sweep,
        "selected_tau": best["tau"],
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = REPORT_DIR / f"abstention-calibration-{timestamp}.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        "| tau | TP | FP | FN | precision | recall | F1 | "
        "predicted abstentions |"
    )
    print("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in sweep:
        print(
            f"| {float(row['tau']):.6f} | "
            f"{int(row['true_positive'])} | "
            f"{int(row['false_positive'])} | "
            f"{int(row['false_negative'])} | "
            f"{float(row['precision_percentage']):.2f}% | "
            f"{float(row['recall_percentage']):.2f}% | "
            f"{float(row['f1']):.4f} | "
            f"{int(row['predicted_abstentions'])} |"
        )
    print(
        "Observed reranker max-score range: "
        f"{min(scores.values()):.6f} to {max(scores.values()):.6f} "
        "(sigmoid probabilities)"
    )
    print(f"Selected tau: {float(best['tau']):.6f}")
    print(f"Set RERANKER_ABSTENTION_TAU={float(best['tau']):.6f} to apply it.")
    print(f"Calibration report: {path}")
    return report


if __name__ == "__main__":
    run()
