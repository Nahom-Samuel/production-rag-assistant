# BM25 Baseline - dev

Active corpus: 4 documents (manual=2, staff_runbook=1, ticket=1); synthetic fixtures: 4.
Note: All active corpus documents are synthetic starter fixtures; these scores are a smoke-test baseline, not representative corpus metrics.

| Metric | Raw count | Rate |
| --- | ---: | ---: |
| Evidence Span Recall@5 | 2/2 evidence spans | 100.00% |
| MRR@5 | 2.0000/2 queries | 100.00% |

Evidence matches use normalized token containment (threshold 0.85) against `(doc_id, quote)` labels.
