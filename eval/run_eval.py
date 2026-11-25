from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from production_rag.config import EVAL_DATA_DIR, REPORT_DIR
from production_rag.database import connect
from production_rag.retriever import BM25Retriever

from eval.metrics import compute_metrics
from eval.validation import load_jsonl, validate_no_split_leakage


def _corpus_snapshot() -> dict[str, Any]:
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT d.corpus, count(*) AS document_count,
                   count(*) FILTER (WHERE d.source_uri LIKE 'fixture://%')
                       AS fixture_count
            FROM documents AS d
            WHERE EXISTS (
                SELECT 1
                FROM chunks AS c
                WHERE c.document_id = d.document_id
                  AND c.corpus_version = d.corpus_version
                  AND c.is_current = TRUE
            )
            GROUP BY d.corpus
            ORDER BY d.corpus
            """
        ).fetchall()
    by_corpus = {
        row[0]: {"documents": row[1], "synthetic_fixtures": row[2]}
        for row in rows
    }
    document_count = sum(counts["documents"] for counts in by_corpus.values())
    fixture_count = sum(
        counts["synthetic_fixtures"] for counts in by_corpus.values()
    )
    note = (
        "All active corpus documents are synthetic starter fixtures; "
        "these scores are a smoke-test baseline, not representative corpus metrics."
        if document_count and fixture_count == document_count
        else "Metrics reflect the active corpus snapshot listed below."
    )
    return {
        "active_document_count": document_count,
        "synthetic_fixture_count": fixture_count,
        "by_corpus": by_corpus,
        "note": note,
    }


def _markdown_report(
    split_name: str,
    metrics: dict[str, Any],
    corpus_snapshot: dict[str, Any],
) -> str:
    recall = metrics["evidence_span_recall_at_5"]
    mrr = metrics["mrr_at_5"]
    corpus_counts = ", ".join(
        f"{corpus}={counts['documents']}"
        for corpus, counts in corpus_snapshot["by_corpus"].items()
    )
    return "\n".join(
        [
            f"# BM25 Baseline - {split_name}",
            "",
            (
                f"Active corpus: {corpus_snapshot['active_document_count']} documents "
                f"({corpus_counts}); synthetic fixtures: "
                f"{corpus_snapshot['synthetic_fixture_count']}."
            ),
            f"Note: {corpus_snapshot['note']}",
            "",
            "| Metric | Raw count | Rate |",
            "| --- | ---: | ---: |",
            (
                "| Evidence Span Recall@5 | "
                f"{recall['matched']}/{recall['total']} evidence spans | "
                f"{recall['percentage']:.2f}% |"
            ),
            (
                "| MRR@5 | "
                f"{mrr['reciprocal_rank_sum']:.4f}/{mrr['query_count']} queries | "
                f"{mrr['percentage']:.2f}% |"
            ),
            "",
            (
                "Evidence matches use normalized token containment "
                "(threshold 0.85) against `(doc_id, quote)` labels."
            ),
            "",
        ]
    )


def run(split_name: str = "dev") -> dict[str, Any]:
    dev_records = load_jsonl(EVAL_DATA_DIR / "dev.jsonl", "dev")
    held_out_records = load_jsonl(
        EVAL_DATA_DIR / "held_out.jsonl", "held_out"
    )
    validate_no_split_leakage(dev_records, held_out_records)
    records = dev_records if split_name == "dev" else held_out_records

    retriever = BM25Retriever()
    retrieved: dict[str, list[dict[str, Any]]] = {}
    traces: list[dict[str, Any]] = []
    for record in records:
        response = retriever.search(
            record["query"],
            access_role=record["access_role"],
            limit=5,
        )
        response_dict = response.as_dict()
        retrieved[record["query_id"]] = response_dict["passages"]
        traces.append(
            {
                "query_id": record["query_id"],
                "access_role": record["access_role"],
                "trace": response_dict["trace"],
                "retrieved_doc_ids": [
                    passage["doc_id"] for passage in response_dict["passages"]
                ],
                "retrieved_chunk_ids": [
                    passage["chunk_id"] for passage in response_dict["passages"]
                ],
            }
        )

    metrics = compute_metrics(records, retrieved, k=5)
    corpus_snapshot = _corpus_snapshot()
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "split": split_name,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "query_count": len(records),
        "corpus": corpus_snapshot,
        "metrics": metrics,
        "traces": traces,
    }
    json_path = REPORT_DIR / f"{split_name}.json"
    markdown_path = REPORT_DIR / f"{split_name}.md"
    trace_path = REPORT_DIR / f"{split_name}-traces.jsonl"
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    markdown_report = _markdown_report(split_name, metrics, corpus_snapshot)
    markdown_path.write_text(markdown_report, encoding="utf-8")
    trace_path.write_text(
        "".join(json.dumps(trace, ensure_ascii=False) + "\n" for trace in traces),
        encoding="utf-8",
    )
    print(markdown_report, end="")
    print(f"JSON report: {json_path}")
    print(f"Structured traces: {trace_path}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run BM25 evidence-span evaluation.")
    parser.add_argument("--split", choices=("dev", "held_out"), default="dev")
    arguments = parser.parse_args()
    run(arguments.split)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
