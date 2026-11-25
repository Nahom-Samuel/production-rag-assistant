from pathlib import Path

import pytest

from production_rag.ingestion import load_documents


def test_loader_strips_crlf_front_matter_and_enforces_directory_acl(
    tmp_path: Path,
) -> None:
    manual = tmp_path / "manual" / "guide.md"
    manual.parent.mkdir(parents=True)
    manual.write_bytes(
        (
            "---\r\n"
            "doc_id: stable-guide\r\n"
            "source_uri: https://example.invalid/guide\r\n"
            "source_group_id: guide-group\r\n"
            "title: Guide Title\r\n"
            "---\r\n"
            "# Body Heading\r\n"
            "\r\n"
            "A body paragraph.\r\n"
        ).encode("utf-8")
    )

    [document] = load_documents(tmp_path)

    assert document.document_id == "stable-guide"
    assert document.source_group_id == "guide-group"
    assert document.title == "Guide Title"
    assert document.source_text.startswith("# Body Heading\n")
    assert "---" not in document.source_text
    assert document.access_role == "public"


def test_staff_directory_rejects_public_acl_override(tmp_path: Path) -> None:
    runbook = tmp_path / "staff_runbooks" / "runbook.md"
    runbook.parent.mkdir(parents=True)
    runbook.write_text(
        "---\ndoc_id: runbook\naccess_role: public\n---\n# Internal\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="requires 'staff'"):
        load_documents(tmp_path)
