# BM25 Baseline - dev

Active corpus: 146 documents (manual=60, staff_runbook=18, ticket=68); synthetic fixtures: 0.
Note: Metrics reflect the active corpus snapshot listed below.

| Metric | Raw count | Rate |
| --- | ---: | ---: |
| Evidence Span Recall@5 | 30/56 evidence spans | 53.57% |
| MRR@5 | 17.7500/45 queries | 39.44% |

Evidence matches use normalized token containment (threshold 0.85) against `(doc_id, quote)` labels.
