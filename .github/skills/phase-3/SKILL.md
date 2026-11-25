---
name: phase-3
description: "Run ONLY when explicitly invoked by the user. Phase 3: Hybrid RRF, cross-encoder reranker, two-stage abstention calibration, offline eval metrics, and security tests."
---

# Phase 3: Hybrid + Reranker, Calibrated Abstention & Security Hardening

Follow all rules in `.github/copilot-instructions.md`. NEVER calibrate thresholds or debug prompts against `data/eval/held_out.jsonl`.

## Tasks
1. **Hybrid Retrieval + Cross-Encoder Reranker:**
   - Implement pre-filtered BM25 + Vector fused via Reciprocal Rank Fusion (top-20).
   - Pass top-20 into a cross-encoder reranker returning top-5 with calibrated relevance scores.
2. **Two-Stage Calibrated Abstention:**
   - **Gate 1 (Retrieval):** Fast-abstain before LLM generation if `max(reranker_score) < tau` (NEVER threshold raw RRF scores).
   - **Gate 2 (Generation):** Respect structured `status: "abstained"` when retrieved context lacks actual evidence.
   - Build a calibration script that sweeps `tau` **strictly on `data/eval/dev.jsonl`** and outputs precision/recall trade-offs.
3. **Complete Offline Eval Suite (`eval/run_eval.py`):**
   - Track all 9 required metrics with raw counts + percentages: Evidence Span Recall@5, MRR@5, Answer Correctness (offline rubric/judge), Online & Offline Citation Support, Abstention Precision & Recall, Permission Leakage (`0`), Prompt-Injection Hijack Rate (`0`), Latency (`p50`/`p95` E2E + per-stage breakdown), and **Cost per Correct Response** (separating offline judge cost from online app cost).
4. **Hardened Security Tests:**
   - Expand `tests/test_acl.py`: comprehensive customer-vs-staff probes asserting `0` permission leakage (fail tests if `> 0`).
   - Build `tests/test_injection.py`: test queries retrieving seeded indirect prompt-injection tickets and verify `0` hijacked responses or RBAC bypasses.

## Verification & Stop Gate
Run `make test`, calibrate `tau` on `dev.jsonl`, and show the full `dev.jsonl` comparison table (BM25 vs. Vector vs. Hybrid+Reranker). Only run `held_out.jsonl` once I confirm you should run the milestone benchmark. Then **STOP**.