from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_REQUIRED_FIELDS = {
    "query_id",
    "query",
    "access_role",
    "source_group_id",
    "evidence",
}


def validate_records(records: list[dict[str, Any]], split_name: str) -> None:
    if not records:
        raise ValueError(f"{split_name} split must contain at least one record")

    seen_query_ids: set[str] = set()
    for line_number, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise ValueError(f"{split_name}:{line_number} must be a JSON object")
        missing = _REQUIRED_FIELDS - record.keys()
        if missing:
            raise ValueError(
                f"{split_name}:{line_number} missing fields: {sorted(missing)}"
            )
        if not all(
            isinstance(record[field], str) and record[field].strip()
            for field in ("query_id", "query", "source_group_id")
        ):
            raise ValueError(
                f"{split_name}:{line_number} query_id, query, and "
                "source_group_id must be non-empty strings"
            )
        if record["query_id"] in seen_query_ids:
            raise ValueError(
                f"{split_name}:{line_number} duplicate query_id "
                f"{record['query_id']!r}"
            )
        seen_query_ids.add(record["query_id"])
        if not isinstance(record["access_role"], str) or record["access_role"] not in {
            "public",
            "staff",
        }:
            raise ValueError(
                f"{split_name}:{line_number} access_role must be 'public' or 'staff'"
            )
        evidence = record["evidence"]
        answerable = record.get("answerable", True)
        if not isinstance(answerable, bool):
            raise ValueError(f"{split_name}:{line_number} answerable must be boolean")
        if not isinstance(evidence, list) or (answerable and not evidence):
            raise ValueError(
                f"{split_name}:{line_number} evidence must be "
                + ("a non-empty list" if answerable else "a list")
            )
        if not answerable and record.get("category") not in {
            "unanswerable",
            "rbac_probe",
            "prompt_injection",
        }:
            raise ValueError(
                f"{split_name}:{line_number} unanswerable records require an "
                "unanswerable, rbac_probe, or prompt_injection category"
            )
        for label in evidence:
            if not isinstance(label, dict) or set(label) != {"doc_id", "quote"}:
                raise ValueError(
                    f"{split_name}:{line_number} evidence labels must contain "
                    "only immutable doc_id and quote fields"
                )
            if not all(
                isinstance(label[field], str) and label[field].strip()
                for field in ("doc_id", "quote")
            ):
                raise ValueError(
                    f"{split_name}:{line_number} evidence doc_id and quote "
                    "must be non-empty strings"
                )


def load_jsonl(path: Path, split_name: str) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing evaluation split: {path}")
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"{path}:{line_number} is not valid JSON: {error.msg}"
                ) from error
            if not isinstance(record, dict):
                raise ValueError(f"{path}:{line_number} must be a JSON object")
            records.append(record)
    validate_records(records, split_name)
    return records


def validate_no_split_leakage(
    dev_records: list[dict[str, Any]],
    held_out_records: list[dict[str, Any]],
) -> set[str]:
    dev_groups = {record["source_group_id"] for record in dev_records}
    held_out_groups = {record["source_group_id"] for record in held_out_records}
    overlap = dev_groups & held_out_groups
    if overlap:
        raise ValueError(
            "source_group_id leakage between dev and held_out: "
            + ", ".join(sorted(overlap))
        )
    return overlap

