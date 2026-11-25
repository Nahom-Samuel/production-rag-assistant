from production_rag.parsing import (
    build_chunks,
    chunker_config_hash,
    parse_markdown,
)


def test_parser_preserves_heading_table_and_code_structure() -> None:
    markdown = (
        "# Guide\n\n"
        "## Configuration\n\n"
        "Set the timeout value.\n\n"
        "| Name | Value |\n"
        "| --- | --- |\n"
        "| timeout | 30 |\n\n"
        "```python\n"
        "timeout = 30\n"
        "```\n"
    )

    source, blocks = parse_markdown(markdown)
    chunks = build_chunks("guide", source, blocks)

    assert [block.kind for block in blocks] == [
        "heading",
        "heading",
        "prose",
        "table",
        "code",
    ]
    assert all(chunk.content == source[chunk.char_start : chunk.char_end] for chunk in chunks)
    assert any("timeout" in chunk.content for chunk in chunks)
    assert all(
        chunk.section_path == ("Guide", "Configuration")
        for chunk in chunks
    )


def test_chunk_hash_and_ids_are_deterministic_and_configuration_sensitive() -> None:
    source, blocks = parse_markdown(
        "# Details\n\nThis paragraph contains enough useful material to split into "
        "multiple pieces while preserving exact source offsets and stable chunk ids.\n"
    )

    first = build_chunks("doc-1", source, blocks, max_chars=35)
    repeated = build_chunks("doc-1", source, blocks, max_chars=35)
    changed = build_chunks("doc-1", source, blocks, max_chars=45)

    assert [chunk.chunk_id for chunk in first] == [
        chunk.chunk_id for chunk in repeated
    ]
    other_release = build_chunks(
        "doc-1",
        source,
        blocks,
        max_chars=35,
        corpus_version="another-release",
    )
    assert [chunk.chunk_id for chunk in first] != [
        chunk.chunk_id for chunk in other_release
    ]
    assert chunker_config_hash(35) != chunker_config_hash(45)
    assert [chunk.chunk_id for chunk in first] != [
        chunk.chunk_id for chunk in changed
    ]
    changed_source, changed_blocks = parse_markdown(
        source + "\nAdditional source content changes the document version.\n"
    )
    changed_version = build_chunks("doc-1", changed_source, changed_blocks, max_chars=35)
    assert [chunk.chunk_id for chunk in first] != [
        chunk.chunk_id for chunk in changed_version
    ]
    assert all(chunk.char_end - chunk.char_start <= 35 for chunk in first)


def test_oversized_tables_and_code_keep_structure_as_search_context() -> None:
    markdown = (
        "# Reference\n\n"
        "| Name | Description |\n"
        "| --- | --- |\n"
        "| alpha | A detailed table row describing an operation. |\n"
        "| beta | Another detailed row with searchable context. |\n\n"
        "```python\n"
        "first_value = 1\n"
        "second_value = 2\n"
        "third_value = 3\n"
        "```\n"
    )
    source, blocks = parse_markdown(markdown)
    chunks = build_chunks("reference", source, blocks, max_chars=48)

    table_chunks = [chunk for chunk in chunks if "|" in chunk.content]
    code_chunks = [chunk for chunk in chunks if "value" in chunk.content]
    assert any("| Name | Description |" in chunk.search_text for chunk in table_chunks[1:])
    assert any("```python" in chunk.search_text for chunk in code_chunks[1:])
    assert all(
        chunk.content == source[chunk.char_start : chunk.char_end]
        for chunk in chunks
    )

