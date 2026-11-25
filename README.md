# Production RAG Assistant

A role-aware retrieval-augmented assistant for FastAPI documentation and support content. It uses PostgreSQL 17 with ParadeDB `pg_search` BM25 and `pgvector` 0.8.6 vector retrieval, then generates structured answers whose quoted citations are checked deterministically before they are returned.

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
| pre-retrieval role filter -> pgvector 0.8.6 iterative HNSW   |
| BM25 alternative: ParadeDB pg_search                         |
+-------------------------------+------------------------------+
                                | passages
                                v
                     +------------------------+
                     | OpenAI structured      |
                     | answer generation      |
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

Ingestion chunks the corpus and stores searchable text and embeddings. At query time, the caller's `public` or `staff` role is applied as a retrieval filter; the answer verifier checks structured claims and their quoted evidence against retrieved passages.

## Setup and run

Requirements: Python 3.11+, [`uv`](https://docs.astral.sh/uv/), Docker Compose, and an OpenAI API key.

Create the local environment file from the template and set `OPENAI_API_KEY`:

```sh
cp .env.example .env
```

The template selects `text-embedding-3-small`, `gpt-4.1-mini`, and `BAAI/bge-reranker-base`. PostgreSQL connection defaults are `rag:rag_dev_password@localhost:5432/rag`; override them in `.env` if needed. The Compose service is PostgreSQL 17 via `paradedb/paradedb:0.27.1-pg17`.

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

Run tests and the dev evaluation with:

```sh
PYTHONPATH=src uv run python -m pytest
PYTHONPATH=src uv run python -m eval.run_eval
```

The API exposes `GET /health`, `GET /search`, and `POST /query`. A public query can be sent to `/query` with `{"question":"How does FastAPI resolve dependencies?","user_role":"public"}`.

## Corpus and evaluation

The active corpus contains 146 documents: 60 FastAPI manual pages, 60 anonymized public issues, 18 synthetic `staff` runbooks, and 8 seeded prompt-injection tickets. Evaluation labels are chunk-independent `(doc_id, quote)` evidence spans, matched using normalized token containment. Development and held-out query pools are disjoint; reported retrieval metrics here are from `dev.jsonl` only.

## Phase 2 dev retrieval ablation

The latest recorded 2x2 ablation is in [`eval/reports/dev-ablation-20261125T174030246841Z.md`](eval/reports/dev-ablation-20261125T174030246841Z.md), with embedding usage in the paired JSON report. Recall counts are matched evidence spans out of 56; MRR counts are reciprocal-rank sum out of 45 queries.

| Chunking | Retrieval | Recall@5 | MRR@5 | Recorded query-embedding usage / cost |
| --- | --- | ---: | ---: | ---: |
| Structure-aware | BM25 | 31/56 (55.36%) | 18.70/45 (41.56%) | 0 tokens / $0.00000000 |
| Structure-aware | Vector | 37/56 (66.07%) | 19.60/45 (43.56%) | 1,067 tokens / $0.00002134 |
| Fixed-size | BM25 | 37/56 (66.07%) | 21.90/45 (48.67%) | 0 tokens / $0.00000000 |
| Fixed-size | Vector | 42/56 (75.00%) | 27.70/45 (61.56%) | 1,067 tokens / $0.00002134 |

The JSON report records query-time embedding usage for the vector arms; it does not report a separate corpus-ingestion embedding charge.

### Key finding: fixed-size chunks beat structure-aware chunks

A Postgres chunk diagnostic found that unmerged structure-aware splitting produced 1,879 micro-chunks (average 371 characters; minimum 2; maximum 1,200), while fixed-size splitting produced 694 more cohesive chunks (average 1,075 characters; minimum 8; maximum 1,200). Fixed-size chunking cut the vector index size by 63% and improved Vector MRR@5 by 18.0 percentage points (43.56% to 61.56%) on this dev ablation.

## Project status

- **Phase 2 - Complete:** filtered vector retrieval, chunking ablation, structured citations, deterministic verification, and FastAPI service.
- **Phase 3 - In Progress:** Hybrid RRF, reranker, two-stage abstention, and security evaluations.
- **Phase 4 - In Progress:** hard-delete consistency, MCP server, load test, held-out benchmark, and ADRs.

No Phase 3 or Phase 4 evaluation results are reported here.
