---
name: phase-1
description: "Run ONLY when explicitly invoked by the user. Phase 1: Scaffold repo, structure-aware ingestion, BM25 baseline, and chunk-independent span eval harness."
---

# Phase 1: Scaffold, Ingestion, BM25 Baseline & Core Eval Harness

Follow all rules in `.github/copilot-instructions.md` (and `docs/architecture-plan.md` if present). Do **NOT** add vector retrieval, rerankers, or LLM generation yet.

## Tasks
1. **Project Scaffold:** Create `pyproject.toml`, `docker-compose.yml`, `Makefile` (`make ingest`, `make test`, `make eval`, `make serve`), and the package structure under `src/`, `eval/`, and `tests/`.
2. **Structure-Aware Ingestion:** Implement Markdown parsing (preserving headings, tables, code blocks, and `section_path`), versioned chunking (`corpus_version`, `chunker_config_hash`, `access_role`), and BM25 ingestion wired to `make ingest`.
3. **Pre-Filtered BM25 Retrieval:** Implement the retriever interface enforcing `access_role` filtering *inside the index query* (never in prompts) and returning retrieved passages plus per-stage latency traces.
4. **Chunk-Independent Eval Harness (`eval/run_eval.py`, `eval/metrics.py`):**
   - Implement **Evidence Span Recall@5** using normalized token containment (>= 0.85) against immutable `(doc_id, quote)` spans—never `chunk_id`s.
   - Implement **MRR@5**, structured trace logging, and Markdown/JSON report output showing **raw counts + percentages**.
   - Implement a schema & split-leakage validator ensuring zero `source_group_id` overlap between `data/eval/dev.jsonl` and `data/eval/held_out.jsonl`.
5. **Starter Tests:** Add unit tests for parsing, chunk versioning, span-overlap scoring, schema validation, and leakage detection.

## Verification & Stop Gate
Run `make ingest && make test && make eval` (using the available corpus and starter eval data), fix any errors, report the exact BM25 baseline metrics, and **STOP**. Do not start Phase 2.