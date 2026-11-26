# ADR 003: Calibrated abstention threshold

- **Status:** Accepted
- **Decision:** Do not threshold raw Reciprocal Rank Fusion scores. Gate
  generation using the maximum sigmoid-transformed cross-encoder relevance
  score and a threshold calibrated on `dev.jsonl`.

## Context

RRF is a sum of reciprocal ranks, not a calibrated relevance probability; its
magnitude depends on rank positions and the fusion constant. A fixed cutoff on
that score would not express a stable confidence boundary. The reranker emits
scores in `[0, 1]`, so its maximum score can be swept against labeled
answerable/unanswerable dev probes.

The recorded 79-query dev calibration selected `tau=0.12999088432582126`.
At that operating point it recorded TP=33, FP=4, and FN=1 (precision 89.19%,
recall 97.06%). This is the selected point under the logged F1, then precision,
then lower-threshold tie-break rule; calibration never reads the frozen
held-out split.

The selected threshold and sweep are in
[`abstention-calibration-20261126T140426681110Z.json`](../../eval/reports/abstention-calibration-20261126T140426681110Z.json);
retrieval and reranking measurements are in
[`dev-comparison-20261126T141528030050Z.md`](../../eval/reports/dev-comparison-20261126T141528030050Z.md).
