---
name: phase-2
description: "Run ONLY when explicitly invoked by the user. Phase 2: Pre-filtered vector retrieval, chunking ablation, structured citations with deterministic verifier, and FastAPI service."
---

# Phase 2: Vector Retrieval, Chunking Ablation, Verified Citations & API

Follow all rules in `.github/copilot-instructions.md`. NEVER inspect `data/eval/held_out.jsonl` to tune prompts or chunking parameters.

## Tasks
1. **Pre-Filtered Vector Retrieval:** Add embedding ingestion (logging ingestion token usage & cost separately) and vector retrieval enforcing `access_role` pre-filtering inside the index query, explicitly configuring filtered-ANN recall handling.
2. **One-Variable-at-a-Time Ablations:** Add clean CLI/config flags to `eval/run_eval.py` so we can compare on `dev.jsonl`:
   - BM25 vs. Vector retrieval
   - Fixed-size chunking vs. structure/header-aware chunking
   Save versioned comparison reports.
3. **Hardened Structured Generation:** Build the prompt template wrapping retrieved passages in `<context id="..." source_type="...">` tags with explicit untrusted-data isolation for support tickets, returning the exact Pydantic structured JSON schema (`status`, `abstention_reason`, `claims` with `chunk_id` + verbatim `quote`).
4. **Deterministic Citation Verifier (`src/generation/verifier.py`):**
   - Check in Python (<5 ms, $0): (a) `chunk_id` exists in this query's retrieved set, and (b) normalized `quote` appears verbatim (or >= 90% fuzzy containment) inside that chunk.
   - Implement logged fallback policy: allow at most **1** targeted repair retry; if still unverified, strip unverified claims or downgrade to abstention if zero verified claims remain.
   - Do **NOT** add a second LLM call on the hot path for valid answers.
5. **FastAPI Service (`src/api/`):** Expose `POST /query` (accepting `question` and `user_role`) and `GET /health`, returning verified answer, citations, retrieved passages, and full per-stage latency/cost trace.
6. **Automated Tests:**
   - `tests/test_citations.py`: cover valid quotes, hallucinated chunk IDs, misquoted text, 1-shot repair, and abstention fallback.
   - Initial `tests/test_acl.py`: assert `0` `staff` chunks retrieved for `customer` queries.

## Verification & Stop Gate
Run `make test` and run the `dev.jsonl` ablation comparison table (raw counts + percentages). Report results clearly and **STOP**. Do not start Phase 3.