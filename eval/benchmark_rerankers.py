from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from time import perf_counter
from typing import Any

from production_rag.config import (
    EVAL_DATA_DIR,
    RERANKER_CANDIDATE_LIMIT,
    REPORT_DIR,
)
from production_rag.openai_client import OpenAIClient
from production_rag.retriever import CrossEncoderReranker, HybridRetriever

from eval.calibrate_abstention import sweep_thresholds
from eval.metrics import compute_metrics
from eval.validation import load_jsonl

_MINILM_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
_BGE_MODEL = "BAAI/bge-reranker-base"


def _percentile(values: list[float], percentile: int) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    return ordered[max(0, math.ceil(percentile / 100 * len(ordered)) - 1)]


def _configurations() -> list[dict[str, Any]]:
    configurations = [
        {
            "model": _BGE_MODEL,
            "candidate_limit": RERANKER_CANDIDATE_LIMIT,
            "max_length": 512,
        },
        {"model": _BGE_MODEL, "candidate_limit": 15, "max_length": 512},
        {"model": _BGE_MODEL, "candidate_limit": 12, "max_length": 512},
        {"model": _BGE_MODEL, "candidate_limit": 20, "max_length": 256},
        {"model": _MINILM_MODEL, "candidate_limit": 20, "max_length": 512},
    ]
    unique: dict[tuple[str, int, int], dict[str, Any]] = {}
    for configuration in configurations:
        key = (
            configuration["model"],
            configuration["candidate_limit"],
            configuration["max_length"],
        )
        unique[key] = configuration
    return list(unique.values())


def _benchmark_configuration(
    records: list[dict[str, Any]],
    embeddings: list[list[float]],
    configuration: dict[str, Any],
) -> dict[str, Any]:
    hybrid = HybridRetriever(
        reranker=CrossEncoderReranker(
            model_name=configuration["model"],
            max_length=configuration["max_length"],
        ),
        candidate_limit=configuration["candidate_limit"],
    )
    hybrid.warmup()
    retrieved: dict[str, list[dict[str, Any]]] = {}
    scores: dict[str, float] = {}
    total_ms: list[float] = []
    rerank_ms: list[float] = []

    for record, embedding in zip(records, embeddings, strict=True):
        started = perf_counter()
        response = hybrid.search(
            record["query"],
            embedding,
            access_role=record["access_role"],
        )
        total_ms.append((perf_counter() - started) * 1000)
        rerank_ms.append(
            float(response.trace["stages_ms"]["cross_encoder_rerank"])
        )
        passage_dicts = response.as_dict()["passages"]
        retrieved[record["query_id"]] = passage_dicts
        scores[record["query_id"]] = max(
            (passage.score for passage in response.passages),
            default=0.0,
        )

    evidence_metrics = compute_metrics(records, retrieved, k=5)
    calibration = sweep_thresholds(records, scores)
    selected_threshold = max(
        calibration,
        key=lambda row: (
            float(row["f1"]),
            float(row["precision"]),
            -float(row["tau"]),
        ),
    )
    return {
        **configuration,
        "score_domain": "sigmoid_probability",
        "evidence_span_recall_at_5": evidence_metrics[
            "evidence_span_recall_at_5"
        ],
        "mrr_at_5": evidence_metrics["mrr_at_5"],
        "latency_ms": {
            "hybrid_search": {
                "p50": round(_percentile(total_ms, 50), 3),
                "p95": round(_percentile(total_ms, 95), 3),
            },
            "cross_encoder_rerank": {
                "p50": round(_percentile(rerank_ms, 50), 3),
                "p95": round(_percentile(rerank_ms, 95), 3),
            },
        },
        "observed_max_score_range": {
            "minimum": min(scores.values()),
            "maximum": max(scores.values()),
        },
        "calibrated_tau": selected_threshold["tau"],
        "abstention_f1": selected_threshold["f1"],
        "abstention_precision": selected_threshold["precision"],
        "abstention_recall": selected_threshold["recall"],
    }


def _markdown_report(report: dict[str, Any]) -> str:
    lines = [
        "# Dev Reranker Performance Comparison",
        "",
        (
            f"Split: `{report['split']}`; queries: {report['query_count']}; "
            "query embeddings are excluded from reranker latency."
        ),
        "",
        "| Model | Candidates | Max length | Recall@5 | MRR@5 | "
        "Rerank p50/p95 ms | Hybrid p50/p95 ms | Calibrated tau |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for result in report["results"]:
        recall = result["evidence_span_recall_at_5"]
        mrr = result["mrr_at_5"]
        rerank = result["latency_ms"]["cross_encoder_rerank"]
        hybrid = result["latency_ms"]["hybrid_search"]
        lines.append(
            f"| {result['model']} | {result['candidate_limit']} | "
            f"{result['max_length']} | {recall['matched']}/{recall['total']} "
            f"({recall['percentage']:.2f}%) | "
            f"{mrr['reciprocal_rank_sum']:.4f}/{mrr['query_count']} "
            f"({mrr['percentage']:.2f}%) | "
            f"{rerank['p50']:.3f}/{rerank['p95']:.3f} | "
            f"{hybrid['p50']:.3f}/{hybrid['p95']:.3f} | "
            f"{float(result['calibrated_tau']):.6f} |"
        )
    lines.extend(
        [
            "",
            "All scores are sigmoid probabilities; each configuration's tau "
            "maximizes dev abstention F1, then precision, then prefers a lower "
            "threshold. No held-out split is loaded or evaluated.",
            "",
        ]
    )
    return "\n".join(lines)


def run() -> dict[str, Any]:
    records = load_jsonl(EVAL_DATA_DIR / "dev.jsonl", "dev")
    client = OpenAIClient()
    embeddings, usage = client.embed_texts([record["query"] for record in records])
    if len(embeddings) != len(records):
        raise ValueError("Expected one query embedding for every dev record")

    results = [
        _benchmark_configuration(records, embeddings, configuration)
        for configuration in _configurations()
    ]
    report_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    report = {
        "report_id": report_id,
        "split": "dev",
        "query_count": len(records),
        "embedding_usage": {
            "tokens": usage.prompt_tokens,
            "estimated_cost_usd": round(usage.embedding_cost_usd, 8),
        },
        "selection_rule": (
            "maximum dev abstention F1, then precision, then lower tau"
        ),
        "results": results,
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORT_DIR / f"reranker-benchmark-{report_id}.json"
    markdown_path = REPORT_DIR / f"reranker-benchmark-{report_id}.md"
    markdown = _markdown_report(report)
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    markdown_path.write_text(markdown, encoding="utf-8")
    print(markdown, end="")
    print(f"Versioned JSON report: {json_path}")
    print(f"Versioned Markdown report: {markdown_path}")
    return report


if __name__ == "__main__":
    run()
