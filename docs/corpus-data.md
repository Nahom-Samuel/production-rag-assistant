# Raw corpus input

The Markdown files currently present are four explicitly labeled synthetic starter fixtures for exercising parsing, role filtering, and evaluation. No official FastAPI documentation or anonymized public issue corpus was present when Phase 1 was scaffolded, so these fixtures are not representative baseline data.

The planned full corpus remains 60 official FastAPI Markdown pages, 60 anonymized public issues/discussions plus 8 synthetic prompt-injection tickets, and 18 synthetic staff-only runbooks. Place Markdown under `data/raw/manual/`, `data/raw/tickets/`, and `data/raw/staff_runbooks/`; the top-level directory determines the corpus and access role. Optional scalar YAML front matter supports `doc_id`, `source_uri`, `source_group_id`, `title`, and `access_role`. A role that conflicts with the directory's default is rejected.
