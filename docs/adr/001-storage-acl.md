# ADR 001: PostgreSQL storage and pre-retrieval ACLs

- **Status:** Accepted
- **Decision:** Keep documents, versions, chunks, BM25, and vectors in PostgreSQL.
  Use ParadeDB `pg_search` for BM25 and pgvector HNSW for cosine retrieval.

## Context

The fixed-size chunking dev ablation produced 694 chunks averaging 1,075
characters; the unmerged structure-aware variant produced 1,879 averaging 371
characters. On the same 56 labeled evidence spans, fixed-size vector recall@5
was 42/56 (75.00%), versus 37/56 (66.07%) for structure-aware chunks. This
favors the more cohesive fixed-size units and a single row store for both
retrieval indexes.

## Decision details

ACL is applied in the BM25 and vector SQL predicates before candidate ranking.
`public` searches only `public` rows; `staff` searches both `public` and `staff`.
Vector search enables pgvector's strict-order iterative HNSW scan so the
pre-filtered search can continue scanning when rows are excluded by ACL.
Hard deletion removes the logical document in a transaction; foreign-key
cascades delete every version and chunk, which removes rows from both indexes
without independently maintained index state.

The recorded ablation and current retrieval comparison are
[`dev-ablation-20261125T174030246841Z.md`](../../eval/reports/dev-ablation-20261125T174030246841Z.md)
and [`dev-comparison-20261126T141528030050Z.md`](../../eval/reports/dev-comparison-20261126T141528030050Z.md).
