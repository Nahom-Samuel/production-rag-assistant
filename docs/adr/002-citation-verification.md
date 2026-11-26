# ADR 002: Deterministic citation verification

- **Status:** Accepted
- **Decision:** Verify generated claims locally against the retrieved chunk's
  quoted text. Allow one targeted repair, then remove unsupported claims or
  abstain. Keep an LLM judge in offline evaluation only.

## Context

The verifier checks chunk identity and normalized quote containment without an
additional model call. In the frozen held-out run, deterministic citation
verification had p95 latency of 0.826 ms. The optional offline judge cost
$0.016086 for 79 judgments ($0.00020362 per judgment); this cost and its
latency are outside online application latency. Online app cost was
$0.06687592 for that run. A runtime LLM judge would add the measured judge
completion cost and another network completion to user-facing latency without
providing the deterministic quote-integrity guarantee.

## Decision details

The production response is trusted only after deterministic verification. The
offline evaluator can optionally ask a separate LLM judge to assess semantic
correctness; its tokens and cost are reported separately from online app cost
and it is excluded from user-facing latency. This preserves measurable
deterministic behavior while allowing offline comparison.

The deterministic rubric scored 63/79 overall and the optional LLM judge
scored 66/79; the judge remains a diagnostic rather than a production gate.
Evidence: [`held_out-comparison-20261126T153143759490Z.md`](../../eval/reports/held_out-comparison-20261126T153143759490Z.md)
and the implementation in
[`verifier.py`](../../src/production_rag/generation/verifier.py).
