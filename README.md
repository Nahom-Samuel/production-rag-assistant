# Production RAG Assistant

A role-aware retrieval-augmented assistant for FastAPI documentation and support content. It uses PostgreSQL 17 with ParadeDB `pg_search` BM25 and `pgvector` 0.8.6, fuses role-filtered results with Reciprocal Rank Fusion, reranks candidates with `cross-encoder/ms-marco-MiniLM-L-6-v2`, and verifies structured citations before returning them.

## Architecture

```text
                    +----------------------------+
                    | FastAPI POST /query        |
                    | question + public/staff role|
                    +-------------+--------------+
                                  |
                    query embedding
                                  |
                                  v
+--------------------------------------------------------------+
| PostgreSQL 17                                                |
| pre-filtered BM25 + pgvector iterative HNSW -> RRF top 20    |
+-------------------------------+------------------------------+
                                | candidates
                                v
                     +------------------------+
                     | MiniLM cross-encoder    |
                     | reranker -> top 5       |
                     +-----------+------------+
                                 | calibrated scores
                                 v
                     +------------------------+
                     | OpenAI structured      |
                     | answer generation      |
                     | after retrieval gate   |
                     +-----------+------------+
                                 | claims + quoted citations
                                 v
                     +------------------------+
                     | Deterministic citation |
                     | verifier (quote check) |
                     +-----------+------------+
                                 | verified response
                                 v
                              API client
```

Ingestion uses the fixed-size chunking configuration that won the Phase 2 dev ablation and stores searchable text and embeddings. It records corpus-embedding usage separately from query-time embeddings. At query time, the caller's `public` or `staff` role is applied in both retrieval SQL queries; the dev-calibrated MiniLM reranker-score gate defaults to `0.12999088432582126` and can abstain before generation. The generation schema also supports explicit abstention, and the answer verifier checks structured claims and their quoted evidence against retrieved passages.

## Setup and run

Requirements: Python 3.11+, [`uv`](https://docs.astral.sh/uv/), Docker Compose, and an OpenAI API key.

Create the local environment file from the template and set `OPENAI_API_KEY`:

```sh
cp .env.example .env
```

The template selects `text-embedding-3-small`, `gpt-4.1-mini`, and `cross-encoder/ms-marco-MiniLM-L-6-v2`. PostgreSQL connection defaults are `rag:rag_dev_password@localhost:5432/rag`; override them in `.env` if needed. The Compose service is PostgreSQL 17 via `paradedb/paradedb:0.27.1-pg17`.

### Make

```sh
uv sync --extra dev
uv run make db-up
uv run make ingest
uv run make serve
```

`make ingest` also ensures the database is running. The API is served by Uvicorn with reload enabled. Other targets are `uv run make test`, `uv run make eval`, and `uv run make db-down`.

### Windows Git Bash with `uv`

These are the direct equivalents for the Make targets:

```sh
uv sync --extra dev
cp .env.example .env
# Edit .env and set OPENAI_API_KEY before ingestion or querying.
docker compose up -d --wait db
PYTHONPATH=src uv run python -m production_rag.ingestion
PYTHONPATH=src uv run python -m uvicorn production_rag.api:app --reload
```

Run tests, the dev comparison, and the dev-only abstention calibration with:

```sh
PYTHONPATH=src uv run python -m pytest
PYTHONPATH=src uv run python -m eval.run_eval --compare
PYTHONPATH=src uv run python -m eval.calibrate_abstention
```

`eval.run_eval --answers` additionally generates hybrid answers and reports deterministic overall response accuracy, answerable correctness, citation support, safety metrics, latency, and online app cost. It incurs OpenAI generation usage. Add `--llm-judge` to also run an optional structured answer judge; its cost is reported separately and excluded from online latency and app cost. The judge option requires `--answers`.

`PYTHONPATH=src uv run python -m eval.benchmark_rerankers` compares BGE candidate/length variants against MiniLM using only `data/eval/dev.jsonl`. It warms each model before timing and reports retrieval quality, reranker latency, and a dev-calibrated threshold for each configuration. Calibration also reads only `dev.jsonl` and reports the selected threshold; set `RERANKER_ABSTENTION_TAU` to override the calibrated default.

The reranker candidate limit and maximum length are configurable with `RERANKER_CANDIDATE_LIMIT` and `RERANKER_MAX_LENGTH`. PostgreSQL connections are reused through the process-wide pool, configurable with `DB_POOL_MIN_SIZE` and `DB_POOL_MAX_SIZE`.

The API exposes `GET /health`, `GET /search`, and `POST /query`. A public query can be sent to `/query` with `{"question":"How does FastAPI resolve dependencies?","user_role":"public"}`.

## Corpus and evaluation

The active corpus contains 146 documents: 60 FastAPI manual pages, 60 anonymized public issues, 18 synthetic `staff` runbooks, and 8 seeded prompt-injection tickets. Evaluation labels are chunk-independent `(doc_id, quote)` evidence spans, matched using normalized token containment. The dev set includes unanswerable, public RBAC, and seeded-injection probes; these have empty evidence and are excluded from evidence-retrieval denominators. Development and held-out query pools are disjoint; all Phase 3 calibration and comparison commands read `dev.jsonl` only.

## Phase 2 dev retrieval ablation

The recorded Phase 2 2x2 ablation is in [`eval/reports/dev-ablation-20261125T174030246841Z.md`](eval/reports/dev-ablation-20261125T174030246841Z.md), with embedding usage in the paired JSON report. It predates the 34 Phase 3 unanswerable/security probes; its evidence denominator is 56 spans and its MRR denominator is 45 answerable queries.

| Chunking | Retrieval | Recall@5 | MRR@5 | Recorded query-embedding usage / cost |
| --- | --- | ---: | ---: | ---: |
| Structure-aware | BM25 | 31/56 (55.36%) | 18.70/45 (41.56%) | 0 tokens / $0.00000000 |
| Structure-aware | Vector | 37/56 (66.07%) | 19.60/45 (43.56%) | 1,067 tokens / $0.00002134 |
| Fixed-size | BM25 | 37/56 (66.07%) | 21.90/45 (48.67%) | 0 tokens / $0.00000000 |
| Fixed-size | Vector | 42/56 (75.00%) | 27.70/45 (61.56%) | 1,067 tokens / $0.00002134 |

The JSON report records query-time embedding usage for the vector arms. Ingestion embedding usage and estimated cost are now persisted independently in PostgreSQL.

### Key finding: fixed-size chunks beat structure-aware chunks

A Postgres chunk diagnostic found that unmerged structure-aware splitting produced 1,879 micro-chunks (average 371 characters; minimum 2; maximum 1,200), while fixed-size splitting produced 694 more cohesive chunks (average 1,075 characters; minimum 8; maximum 1,200). Fixed-size chunking cut the vector index size by 63% and improved Vector MRR@5 by 18.0 percentage points (43.56% to 61.56%) on this dev ablation.

## Project status

- **Phase 2 - Complete:** filtered vector retrieval, chunking ablation, structured citations, deterministic verification, and FastAPI service.
- **Phase 3 - In Progress:** Hybrid RRF, cross-encoder reranker, calibrated two-stage abstention, expanded offline evaluation, and security tests.
- **Phase 4 - In Progress:** hard-delete consistency, MCP server, load test, held-out benchmark, and ADRs.

No Phase 3 or Phase 4 evaluation results are reported here.
