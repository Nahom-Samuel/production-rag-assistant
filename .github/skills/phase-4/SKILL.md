---
name: phase-4
description: "Run ONLY when explicitly invoked by the user. Phase 4: Hard-delete consistency, MCP server, async load test, ADRs, failure analysis, and final README."
---

# Phase 4: Lifecycle Ops, MCP Server, Load Testing & Documentation

Follow all rules in `.github/copilot-instructions.md`. NEVER fabricate benchmark numbers or example failures—populate all tables and failure analyses strictly from actual recorded eval outputs.

## Tasks
1. **Document Update & Hard-Delete Lifecycle (`src/ingestion/deleter.py`):**
   - Implement clean document update and hard-delete removing all associated chunks from both BM25 and vector indexes.
   - Prove deletion consistency in `tests/test_deletion.py` (deleted passages must return 0 hits across BM25, vector, and hybrid retrieval).
2. **Thin MCP Server (`src/mcp_server/`):**
   - Expose `search_docs` and `answer` tools wrapping the exact same core service layer (preserving pre-retrieval RBAC, two-stage abstention, and deterministic citation verification).
   - Add a smoke/unit test verifying MCP tool schemas and ACL enforcement.
3. **Async Concurrency Load Test (`eval/load_test.py`):**
   - Run concurrent client requests (e.g., 5–10 workers) measuring client-side `p50`/`p95` E2E latency, per-stage breakdown, and cold vs. cached behavior.
4. **Architecture Decision Records (`docs/adr/`):** Write 3 concise, grounded ADRs:
   - `001-storage-acl.md`: Storage stack & filtered-ANN pre-retrieval RBAC mechanics.
   - `002-citation-verification.md`: Deterministic structured-quote verifier vs. runtime LLM judge latency/cost trade-off.
   - `003-abstention.md`: Why raw RRF isn't thresholded + `dev.jsonl` calibration curve for `tau`.
5. **Failure Analysis & Final README:**
   - Populate `docs/failure-analysis.md` from actual logged evaluation failures grouped by failure mode (retrieval miss, parsing truncation, over-abstention, citation repair failure, etc.).
   - Write a crisp, reproducible `README.md` with setup commands, architecture diagram, and final held-out benchmark table (raw counts + percentages, latency, and cost per correct response).

## Verification & Stop Gate
Run full end-to-end verification (`make ingest && make test && make eval`) and confirm a clean checkout reproduces everything. Summarize final results and **STOP**.