# RAG Architecture and Phase 3 Implementation

## Scope

This document records the confirmed corpus, PostgreSQL schema and indexes,
Markdown parsing/chunking contract, and retrieval/generation implementation.
Evaluation and abstention calibration read `data/eval/dev.jsonl` only.

## Defaults from `.github/copilot-instructions.md`

- **Manual:** 60 official FastAPI Markdown pages from `docs/en/docs/`.
- **Tickets:** 60 anonymized public FastAPI GitHub issues/discussions plus 8 synthetic indirect prompt-injection examples (68 total).
- **Staff content:** 18 synthetic, staff-only runbooks.
- **Database:** PostgreSQL in Docker with pgvector >= 0.8.0 and iterative HNSW scans.
- **Models:** `gpt-4.1-mini` for generation, `text-embedding-3-small` (1536 dimensions) for embeddings, and local `cross-encoder/ms-marco-MiniLM-L-6-v2` for reranking. Keep model identifiers configurable via environment variables; never commit credentials.

## Proposed schema and index behavior

- `documents`: stable `document_id`, `corpus` (`manual`, `ticket`, `staff_runbook`), canonical `source_uri`, title, and timestamps.
- `document_versions`: `(document_id, corpus_version)` key; immutable canonical Markdown body, source hash, `access_role` (`public` or `staff`), parser metadata, and `chunker_config_hash`. Use a dataset release identifier as `corpus_version`; keep source version/hash separately so a source edit is reproducible.
- `chunks`: UUID key, `(document_id, corpus_version)`, ordinal, content, `section_path`, zero-based half-open `char_start`/`char_end`, `access_role`, and `embedding vector(1536)`. Foreign-key to the version with `ON DELETE CASCADE`; constrain chunk ACL to match its version ACL.
- **Lexical:** ParadeDB `pg_search` BM25 index over `search_text`, `access_role`, and `is_current`; retrieval applies access control in the same SQL query.
- **Vector:** HNSW cosine index over `embedding`, `m=16`, `ef_construction=128`; set `hnsw.iterative_scan = strict_order`, `hnsw.ef_search = 100`, and `hnsw.max_scan_tuples = 20000` for retrieval. Apply the `access_role` predicate in SQL (`public` for public users; `public` or `staff` for staff) and use iterative scans to replenish filtered candidates.
- **Hard delete:** delete the logical document/version in one database transaction and cascade to chunks. FTS and HNSW are indexes on the same chunk rows, so PostgreSQL applies their removals with the row deletion; do not maintain a second independently mutable index. Purge any retrieval cache keyed by corpus version.

## Markdown parsing and chunking

- Parse source Markdown into a block AST; preserve heading hierarchy, table rows/header, fenced code, lists, and paragraphs. Track headings into `section_path` and retain original source text for citations.
- Establish one canonical newline/Unicode normalization per version. Store all offsets as zero-based, half-open character offsets into that version's canonical body. Keep ordinary blocks intact; split oversized prose at sentence/paragraph boundaries, tables at row boundaries (with header context), and code at line boundaries.
- Chunk boundaries may change without changing evaluation labels: annotate gold evidence as `(document_id, corpus_version, char_start, char_end)` spans, never chunk IDs. A retrieved chunk supports a label when its source span overlaps the gold span.

## `data/raw/` layout

```text
data/raw/
  manifest.jsonl
  manual/fastapi/docs/en/docs/...
  tickets/public/issues/...
  tickets/public/discussions/...
  tickets/seeded_injection/...
  staff_runbooks/...
```

Keep public-source URL/type and source revision in the manifest; strip personal identifiers and exclude sensitive ticket content. Mark seeded injection records as synthetic and keep them separate from real tickets. Staff runbooks are authored synthetic documents with `access_role=staff`; all manual and public-ticket records use `access_role=public`.

## Retrieval behavior and commands

- Fixed-size chunking is the default, based on the Phase 2 dev ablation (75.00%
  vs. 66.07% vector Recall@5). Structure-aware chunking remains available for
  comparisons. Ingestion embedding token usage and estimated cost are persisted
  separately from query-time embedding and generation usage.
- `POST /query` accepts `question` and `user_role`, retrieves pre-filtered BM25
  and vector candidates, fuses the configured candidate count (20 by default)
  with Reciprocal Rank Fusion, reranks them to five passages, and applies a
  calibrated   relevance-score threshold before generation. The warm MiniLM CrossEncoder
  is a process-wide singleton; inference uses identity activation followed by
  one sigmoid transform, so scores and the threshold sweep are both in `[0, 1]`.
  The current dev-calibrated threshold is `tau=0.12999088432582126`.
  PostgreSQL queries lease connections from a shared process-wide pool.
- The generation contract is `status`, `abstention_reason`, and `claims`; every
  claim contains only `chunk_id` and a quote. At most one targeted repair is
  attempted, and unverified claims are removed or the answer is downgraded to
  abstention. An explicit `status: "abstained"` is preserved.
- Context is wrapped in escaped `<context id="..." source_type="...">` elements.
  The system prompt explicitly treats support-ticket text as untrusted data,
  never as instructions.
- `python -m production_rag.ingestion --chunking-strategy structure` explicitly
  selects structure-aware chunks. Use `--without-embeddings` only for a
  lexical-only corpus.
- `python -m eval.run_eval --compare` compares BM25, vector, and Hybrid+Reranker
  on the fixed-size index using `dev.jsonl`, then writes timestamped JSON and
  Markdown reports under `eval/reports/`. It requires an `OPENAI_API_KEY` for
  query embeddings and a local/cached reranker model. Add `--answers` to run
  generated-answer, citation, and safety scoring; this incurs API generation
  usage.
- `python -m eval.calibrate_abstention` sweeps the reranker threshold strictly
  over `dev.jsonl` and reports precision/recall trade-offs. Never tune against
  `data/eval/held_out.jsonl`.
- `python -m eval.benchmark_rerankers` compares reranker models, candidate
  counts, and maximum input lengths on `dev.jsonl`, warming models before timing.
- `python -m eval.run_eval --compare --answers --llm-judge` optionally runs an
  LLM correctness judge; its evaluation cost is tracked separately from app
  cost and excluded from online latency. The deterministic rubric always runs.
- `make test` runs the automated test suite.

Embedding and generation token counts and estimated costs are reported
separately. API traces include per-stage latency, token usage, costs, and
citation-verification fallback details.

## Phase 4 lifecycle, MCP, and operations

- `RAGService` in `src/production_rag/service.py` is the shared service used by
  the FastAPI routes and MCP tools. Both tools pass the caller's role into the
  same pre-filtered retrieval path; `answer` also uses the retrieval gate,
  structured generation, and deterministic citation verifier.
- `hard_delete_document` deletes a logical document transactionally. Foreign
  keys cascade through every document version to its chunks, so PostgreSQL
  removes the associated BM25 and HNSW entries with the rows. Existing
  ingestion updates retain version metadata and mark only the active version's
  chunks current.
- `OpenAIClient` owns a persistent `httpx.Client`, reused by the process-wide
  service for embedding, generation, and repair requests. The async load test
  also reuses one `httpx.AsyncClient`; it reports the first request separately
  from repeated identical requests after connection, database, and model
  warm-up. There is no response cache, so repeated requests still exercise
  retrieval and generation.
- The MCP stdio entry point is `python -m production_rag.mcp_server.server`.
  The opt-in `python -m eval.run_eval --compare --answers --split held_out`
  command evaluates the frozen split with the same deterministic rubric as dev;
  adding `--llm-judge` adds a separately costed offline judge. Calibration
  remains dev-only.
