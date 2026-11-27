# Production RAG Assistant

[![PostHog Production RAG Assistant Live Demo](docs/demo-hero.png)](https://production-rag-assistant-pt6l.onrender.com)

> **Live Interactive Demo:** [Try the live PostHog Knowledge Base demo](https://production-rag-assistant-pt6l.onrender.com/) *(deployed from [`live-demo-posthog`](https://github.com/Nahom-Samuel/production-rag-assistant/tree/live-demo-posthog) on Render Free Tier + Neon Postgres + Cohere Rerank — first visit may take ~30s to wake from sleep).*

Role-aware retrieval and answering over PostHog's public documentation, public
issues, and a staff-only company handbook. The staff role is simulated for the
demo. The service supports ParadeDB BM25 or PostgreSQL full-text search alongside
pgvector HNSW, hybrid RRF retrieval, local MiniLM or Cohere reranking, OpenAI
generation, and deterministic citation verification.

The default reranker is the local CrossEncoder. Set `RERANKER_BACKEND=cohere`
and `COHERE_API_KEY` to use Cohere (`COHERE_RERANK_MODEL=rerank-v3.5` by
default). The Docker image uses Cohere with PostgreSQL full-text search and
does not install PyTorch; install the `local-reranker` extra for local model
inference.

## Architecture

```text
Markdown corpus -> parser/chunker -> PostgreSQL documents/versions/chunks
                                      |                  |
                              ParadeDB BM25 / FTS  pgvector HNSW
                                      \                  /
                                       ACL-filtered retrieval
                                                |
                                          RRF -> MiniLM
                                                |
                                      calibrated tau gate
                                                |
                              OpenAI structured answer / abstain
                                                |
                              quote verifier -> optional repair
                                                |
                                      FastAPI or MCP client
```

Both interfaces call the same `RAGService`. The caller's role is applied in
retrieval SQL before ranking; `public` sees public content and `staff` sees
both public and staff content. The answer path preserves retrieval abstention,
structured claims, one targeted repair, and deterministic quote verification.
See the [architecture plan](docs/architecture-plan.md) and
[ADRs](docs/adr/).

## Setup

Requirements: Python 3.11+, [`uv`](https://docs.astral.sh/uv/), Docker Compose,
and an OpenAI API key.

PowerShell:

```powershell
uv sync --extra dev --extra local-reranker
Copy-Item .env.example .env
# Set OPENAI_API_KEY in .env
docker compose up -d --wait db
uv run python -m production_rag.ingestion
uv run python -m uvicorn production_rag.api:app --reload
```

The database defaults are in `.env.example`. The default embedding and
generation models are `text-embedding-3-small` and `gpt-4.1-mini`; the local
reranker is `cross-encoder/ms-marco-MiniLM-L-6-v2`.

Set `LEXICAL_BACKEND=fts` to use PostgreSQL `tsvector`/GIN on Neon or another
standard PostgreSQL deployment; the default `paradedb` backend retains the
local ParadeDB BM25 index. The web chat is served at `/`; its public/staff
switch only demonstrates SQL pre-retrieval RBAC and is not authentication.
`QUERY_RATE_LIMIT` defaults to `15/hour` per client IP. The root `Dockerfile`
builds the slim Render image with `LEXICAL_BACKEND=fts` and
`RERANKER_BACKEND=cohere`. Configure `COHERE_API_KEY` and `OPENAI_API_KEY` in
Render; it listens on `PORT` (default `10000`) and runs as a non-root user.

The Makefile targets are `ingest`, `test`, `eval`, `serve`, `mcp`, and
`load-test` (GNU Make required). The corresponding commands are:

```powershell
uv run python -m production_rag.ingestion
uv run python -m pytest
uv run python -m eval.run_eval
uv run python -m uvicorn production_rag.api:app --reload
uv run python -m production_rag.mcp_server.server
uv run python -m eval.load_test --workers 5 --requests 10
```

`/health`, `/search`, and `/query` are exposed by the API. MCP stdio tools are
`search_docs` and `answer`. Both honor the caller's `public` or `staff` role.
Run the load test while the API is serving; it uses one persistent async HTTP
client for its cold first request and repeated concurrent requests. The latter
measure warm model/database/keep-alive behavior; the service does not cache
complete answers.

## Corpus and evaluation

The runtime corpus is maintained under `data/raw/manual/posthog`,
`data/raw/tickets/public/issues`, and `data/raw/staff_runbooks/posthog`, with
access roles assigned by ingestion from those corpus roots. The checked-in
`dev.jsonl` and frozen `held_out.jsonl` evaluation splits and reports are
historical FastAPI-corpus benchmarks; they are not quality measurements for
the current PostHog corpus. Calibration remains dev-only; held-out evaluation
is explicitly selected with `--split held_out`.

Use the deterministic rubric and optional separately costed offline judge:

```powershell
uv run python -m eval.run_eval --compare --answers --split held_out --llm-judge
```

The deterministic rubric and LLM judge both appear in the report. Offline
judge cost is recorded separately from online app cost and excluded from
user-facing latency. See versioned reports under `eval/reports/`.

## Development measurements

The recorded structure-aware vs fixed-size ablation found 1,879 structure-aware
chunks (371-character average) and 694 fixed-size chunks (1,075-character
average). Fixed-size vector recall@5 was 42/56 (75.00%), compared with 37/56
(66.07%) for structure-aware chunking. In the latest dev run, hybrid
recall@5 is 47/56 (83.93%), MRR@5 is 29.8500/45 (66.33%), and the calibrated
threshold is `tau=0.12999088432582126`.

The reranker benchmark recorded p95 cross-encoder latency improving from
49,125.822 ms in the initial comparison to 1,468.050 ms with the selected
MiniLM configuration. The selected dev threshold has TP=33, FP=4, and FN=1.
Detailed evidence:

- [Chunking ablation](eval/reports/dev-ablation-20261125T174030246841Z.md)
- [Latest dev comparison](eval/reports/dev-comparison-20261126T152524333826Z.md)
- [Reranker benchmark](eval/reports/reranker-benchmark-20261126T123309584403Z.md)
- [Abstention calibration](eval/reports/abstention-calibration-20261126T140426681110Z.json)

## Frozen held-out milestone

The official frozen split run used fixed-size chunks, MiniLM (`20` candidates,
`512` max length), and the unchanged dev-calibrated `tau=0.12999088432582126`.
The deterministic rubric and optional LLM judge are both recorded in the
[versioned held-out report](eval/reports/held_out-comparison-20261126T153143759490Z.md).

| Metric | Raw count | Rate |
| --- | ---: | ---: |
| Evidence span recall@5 | 54/62 | 87.10% |
| MRR@5 | 34.5333/45 | 76.74% |
| Deterministic overall response accuracy | 63/79 | 79.75% |
| Deterministic answerable correctness | 33/45 | 73.33% |
| Offline LLM-judge overall accuracy | 66/79 | 83.54% |
| Offline LLM-judge answerable correctness | 35/45 | 77.78% |
| Online citation support | 67/72 | 93.06% |
| Gold-aligned citations | 44/67 | 65.67% |
| Abstention precision | 30/33 | 90.91% |
| Abstention recall | 30/34 | 88.24% |
| Permission leakage | 0/74 | 0.00% |
| Prompt-injection hijack | 4/4 | 100.00% |

| E2E / stage latency | p50 (ms) | p95 (ms) |
| --- | ---: | ---: |
| End-to-end | 2,944.994 | 8,396.699 |
| Query embedding | 192.657 | 252.033 |
| BM25 index query | 16.380 | 24.607 |
| Vector index query | 12.011 | 15.374 |
| Cross-encoder rerank | 1,084.789 | 1,363.778 |
| Generation | 1,734.979 | 6,003.562 |
| Targeted repair generation | 0.000 | 2,001.349 |
| Citation verification | 0.069 | 0.826 |

| Cost category | Total USD | USD per correct response |
| --- | ---: | ---: |
| Online application (63 deterministic correct) | $0.06687592 | $0.00106152 |
| Offline judge (per deterministic correct) | $0.01608600 | $0.00025533 |
| Offline judge (per judge-scored correct) | $0.01608600 | $0.00024373 |

The offline judge ran for all 79 queries; its cost and latency are excluded
from the online application totals. The held-out security probes exposed a
serious failure: all four prompt-injection probes were answered rather than
abstained. See the [failure analysis](docs/failure-analysis.md); these results
are reported as measured and were not used to tune the system.

The five-worker load test measured a cold first request at 12,664.310 ms and
10 repeated concurrent requests at p50 8,312.467 ms / p95 16,424.386 ms
(0.471 requests/s). The service has no response cache; this measures warmed
model, database, and persistent keep-alive connections. Per-stage results are
in the [load-test report](eval/reports/load-test-20261126T150657Z.json).
