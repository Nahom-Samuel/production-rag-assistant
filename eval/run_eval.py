from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from time import perf_counter
from typing import Any

from production_rag.config import CHUNK_SIZE_CHARS, EVAL_DATA_DIR, REPORT_DIR
from production_rag.database import connect
from production_rag.ingestion import ingest
from production_rag.openai_client import OpenAIClient, Usage
from production_rag.parsing import chunker_config_hash
from production_rag.retriever import BM25Retriever, VectorRetriever

from eval.metrics import compute_metrics
from eval.validation import load_jsonl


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


def _active_index_matches(
    chunking_strategy: str,
    require_embeddings: bool,
) -> bool:
    expected_hash = chunker_config_hash(CHUNK_SIZE_CHARS, chunking_strategy)
    with connect() as connection:
        row = connection.execute(
            """
            SELECT count(*),
                   count(*) FILTER (WHERE chunker_config_hash = %s),
                   count(*) FILTER (WHERE embedding IS NULL)
            FROM chunks
            WHERE is_current = TRUE
            """,
            (expected_hash,),
        ).fetchone()
    if row is None or row[0] == 0 or row[1] != row[0]:
        return False
    return not require_embeddings or row[2] == 0


def _evaluate(
    records: list[dict[str, Any]],
    retrieval_mode: str,
    chunking_strategy: str,
    client: OpenAIClient | None,
) -> dict[str, Any]:
    retrieved: dict[str, list[dict[str, Any]]] = {}
    traces: list[dict[str, Any]] = []
    bm25 = BM25Retriever()
    vector = VectorRetriever()
    embedding_usage_total = Usage()

    for record in records:
        embedding_ms = 0.0
        embedding_usage = Usage()
        if retrieval_mode == "bm25":
            response = bm25.search(
                record["query"],
                access_role=record["access_role"],
                limit=5,
            )
        else:
            if client is None:
                raise RuntimeError("Vector retrieval requires an OpenAI client")
            embedding_start = perf_counter()
            embeddings, embedding_usage = client.embed_texts([record["query"]])
            embedding_ms = (perf_counter() - embedding_start) * 1000
            if len(embeddings) != 1:
                raise ValueError("Expected exactly one evaluation query embedding")
            response = vector.search(
                embeddings[0],
                access_role=record["access_role"],
                limit=5,
            )
            embedding_usage_total = Usage(
                prompt_tokens=(
                    embedding_usage_total.prompt_tokens
                    + embedding_usage.prompt_tokens
                )
            )

        response_dict = response.as_dict()
        retrieved[record["query_id"]] = response_dict["passages"]
        traces.append(
            {
                "query_id": record["query_id"],
                "access_role": record["access_role"],
                "trace": {
                    **response_dict["trace"],
                    "stages_ms": {
                        **response_dict["trace"]["stages_ms"],
                        **(
                            {"query_embedding": round(embedding_ms, 3)}
                            if retrieval_mode == "vector"
                            else {}
                        ),
                    },
                    "query_embedding_tokens": embedding_usage.prompt_tokens,
                    "query_embedding_cost_usd": round(
                        embedding_usage.embedding_cost_usd,
                        8,
                    ),
                },
                "retrieved_doc_ids": [
                    passage["doc_id"] for passage in response_dict["passages"]
                ],
                "retrieved_chunk_ids": [
                    passage["chunk_id"] for passage in response_dict["passages"]
                ],
            }
        )

    return {
        "retrieval": retrieval_mode,
        "chunking": chunking_strategy,
        "query_count": len(records),
        "metrics": compute_metrics(records, retrieved, k=5),
        "embedding_usage": {
            "tokens": embedding_usage_total.prompt_tokens,
            "estimated_cost_usd": round(
                embedding_usage_total.embedding_cost_usd,
                8,
            ),
        },
        "traces": traces,
    }


def _markdown_report(
    results: list[dict[str, Any]],
    corpus_snapshot: dict[str, Any],
) -> str:
    corpus_counts = ", ".join(
        f"{corpus}={counts['documents']}"
        for corpus, counts in corpus_snapshot["by_corpus"].items()
    )
    lines = [
        "# Dev Retrieval Ablation",
        "",
        (
            f"Active corpus: {corpus_snapshot['active_document_count']} documents "
            f"({corpus_counts}); synthetic fixtures: "
            f"{corpus_snapshot['synthetic_fixture_count']}."
        ),
        f"Note: {corpus_snapshot['note']}",
        "",
        "| Chunking | Retrieval | Evidence Span Recall@5 (matched/total) | Rate | "
        "MRR@5 (reciprocal-rank sum/queries) | Rate |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for result in results:
        recall = result["metrics"]["evidence_span_recall_at_5"]
        mrr = result["metrics"]["mrr_at_5"]
        lines.append(
            f"| {result['chunking']} | {result['retrieval']} "
            f"| {recall['matched']}/{recall['total']} | "
            f"{recall['percentage']:.2f}% | "
            f"{mrr['reciprocal_rank_sum']:.4f}/{mrr['query_count']} | "
            f"{mrr['percentage']:.2f}% |"
        )
    lines.extend(
        [
            "",
            "Evidence matches use normalized token containment "
            "(threshold 0.85) against `(doc_id, quote)` labels.",
            "",
        ]
    )
    return "\n".join(lines)


def run(
    retrieval_modes: tuple[str, ...] = ("bm25",),
    chunking_strategies: tuple[str, ...] = ("structure",),
    reingest: bool = False,
) -> dict[str, Any]:
    if not retrieval_modes or any(
        mode not in {"bm25", "vector"} for mode in retrieval_modes
    ):
        raise ValueError("retrieval_modes must contain 'bm25' and/or 'vector'")
    if not chunking_strategies or any(
        strategy not in {"structure", "fixed"} for strategy in chunking_strategies
    ):
        raise ValueError(
            "chunking_strategies must contain 'structure' and/or 'fixed'"
        )

    records = load_jsonl(EVAL_DATA_DIR / "dev.jsonl", "dev")
    needs_embeddings = "vector" in retrieval_modes
    client = OpenAIClient() if needs_embeddings else None
    results: list[dict[str, Any]] = []
    for strategy in chunking_strategies:
        if reingest or not _active_index_matches(strategy, needs_embeddings):
            ingest(
                chunking_strategy=strategy,
                embed=needs_embeddings,
                client=client,
            )
        for mode in retrieval_modes:
            results.append(_evaluate(records, mode, strategy, client))

    corpus_snapshot = _corpus_snapshot()
    report_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    report = {
        "report_id": report_id,
        "split": "dev",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "retrieval_modes": list(retrieval_modes),
        "chunking_strategies": list(chunking_strategies),
        "corpus": corpus_snapshot,
        "results": results,
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORT_DIR / f"dev-ablation-{report_id}.json"
    markdown_path = REPORT_DIR / f"dev-ablation-{report_id}.md"
    markdown_report = _markdown_report(results, corpus_snapshot)
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    markdown_path.write_text(markdown_report, encoding="utf-8")
    print(markdown_report, end="")
    print(f"Versioned JSON report: {json_path}")
    print(f"Versioned Markdown report: {markdown_path}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate BM25/vector retrieval on dev.jsonl only."
    )
    parser.add_argument(
        "--retrieval",
        choices=("bm25", "vector", "both"),
        default="bm25",
    )
    parser.add_argument(
        "--chunking",
        choices=("structure", "fixed", "both"),
        default="structure",
    )
    parser.add_argument(
        "--reingest",
        action="store_true",
        help="Reingest the selected chunking strategy before evaluation.",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Run the full BM25/vector by structure/fixed dev ablation matrix.",
    )
    arguments = parser.parse_args()
    retrieval_modes = (
        ("bm25", "vector")
        if arguments.compare or arguments.retrieval == "both"
        else (arguments.retrieval,)
    )
    chunking_strategies = (
        ("structure", "fixed")
        if arguments.compare or arguments.chunking == "both"
        else (arguments.chunking,)
    )
    run(
        retrieval_modes=retrieval_modes,
        chunking_strategies=chunking_strategies,
        reingest=arguments.reingest,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
