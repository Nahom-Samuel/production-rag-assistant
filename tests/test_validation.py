import pytest

from eval.validation import validate_no_split_leakage, validate_records


def make_record(
    query_id: str,
    source_group_id: str,
) -> dict[str, object]:
    return {
        "query_id": query_id,
        "query": "What is the answer?",
        "access_role": "public",
        "source_group_id": source_group_id,
        "evidence": [{"doc_id": "doc-a", "quote": "The answer is documented."}],
    }


def test_schema_requires_quote_based_evidence_without_chunk_ids() -> None:
    record = make_record("q1", "group-a")
    validate_records([record], "dev")

    record["evidence"] = [{"doc_id": "doc-a", "quote": "text", "chunk_id": "x"}]
    with pytest.raises(ValueError, match="only immutable doc_id and quote"):
        validate_records([record], "dev")


def test_schema_rejects_leaked_source_groups() -> None:
    dev = [make_record("dev-1", "same-source")]
    held_out = [make_record("test-1", "same-source")]

    with pytest.raises(ValueError, match="source_group_id leakage"):
        validate_no_split_leakage(dev, held_out)


def test_disjoint_source_groups_pass_leakage_check() -> None:
    dev = [make_record("dev-1", "group-a")]
    held_out = [make_record("test-1", "group-b")]

    assert validate_no_split_leakage(dev, held_out) == set()


@pytest.mark.parametrize("category", ["unanswerable", "rbac_probe", "prompt_injection"])
def test_unanswerable_probe_may_have_empty_evidence(category: str) -> None:
    record = make_record("probe-1", "group-probe")
    record.update({"evidence": [], "answerable": False, "category": category})

    validate_records([record], "dev")


def test_answerable_record_still_requires_evidence() -> None:
    record = make_record("answerable-1", "group-answerable")
    record["evidence"] = []

    with pytest.raises(ValueError, match="non-empty list"):
        validate_records([record], "dev")


def test_unanswerable_record_requires_supported_category() -> None:
    record = make_record("probe-1", "group-probe")
    record.update({"evidence": [], "answerable": False, "category": "ordinary"})

    with pytest.raises(ValueError, match="unanswerable, rbac_probe, or prompt_injection"):
        validate_records([record], "dev")

