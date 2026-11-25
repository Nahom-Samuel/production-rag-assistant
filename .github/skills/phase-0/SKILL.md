---
name: phase-0
description: "Run ONLY when explicitly invoked by the user. Phase 0: Confirm stack, database schema, parsing/chunking plan, and corpus layout before writing code."
---

# Phase 0: Architecture & Plan Confirmation

Follow all rules in `.github/copilot-instructions.md`. Do **NOT** create or edit application code in this phase.

## Tasks
1. **Confirm Configuration:** Review the corpus, storage engine, and model settings in `.github/copilot-instructions.md`. Suggest concrete defaults for any unfilled placeholders and ask only essential clarifying questions.
2. **Database & Index Schema:** Propose the exact schema—including tables, `access_role` ACL columns, `corpus_version`, `chunker_config_hash`, BM25/FTS index, filtered-ANN vector index configuration, and how hard deletes stay consistent across both indexes.
3. **Structure-Aware Parsing & Chunking:** Propose how Markdown headings, tables, code blocks, `section_path`, and character spans will be preserved without breaking chunk-independent eval labels.
4. **Corpus Plan (`data/raw/`):** Outline the folder layout for:
   - `manual/` (40–100 real OSS Markdown docs)
   - `tickets/` (50–100 anonymized public issues/FAQs + 5–10 seeded indirect prompt-injection tickets)
   - `staff_runbooks/` (15–20 synthetic `staff`-only internal docs)

## Completion Gate
Present the concise plan and **STOP**. Wait for my explicit approval (and optionally offer to save the approved plan to `docs/architecture-plan.md`). Do not start Phase 1.