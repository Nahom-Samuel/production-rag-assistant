from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable

from markdown_it import MarkdownIt

from production_rag.config import CHUNK_SIZE_CHARS, PARSER_VERSION

_BLOCK_TYPES = {
    "blockquote_open",
    "bullet_list_open",
    "fence",
    "heading_open",
    "hr",
    "html_block",
    "ordered_list_open",
    "paragraph_open",
    "table_open",
}


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    ordinal: int
    content: str
    search_text: str
    section_path: tuple[str, ...]
    char_start: int
    char_end: int


@dataclass(frozen=True)
class ParsedBlock:
    kind: str
    text: str
    section_path: tuple[str, ...]
    char_start: int
    char_end: int
    context_text: str = ""


def canonicalize_markdown(markdown: str) -> str:
    normalized = unicodedata.normalize("NFC", markdown)
    return normalized.replace("\r\n", "\n").replace("\r", "\n")


def chunker_config_hash(
    max_chars: int = CHUNK_SIZE_CHARS,
    strategy: str = "structure",
) -> str:
    if strategy not in {"structure", "fixed"}:
        raise ValueError("strategy must be 'structure' or 'fixed'")
    config = {
        "max_chars": max_chars,
        "parser_version": PARSER_VERSION,
        "split_policy": (
            "block-sentence-line-v1" if strategy == "structure" else "fixed-size-v1"
        ),
    }
    return hashlib.sha256(
        json.dumps(config, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _line_offsets(text: str) -> list[int]:
    offsets = [0]
    offsets.extend(index + 1 for index, char in enumerate(text) if char == "\n")
    return offsets


def parse_markdown(markdown: str) -> tuple[str, list[ParsedBlock]]:
    source = canonicalize_markdown(markdown)
    line_offsets = _line_offsets(source)
    tokens = MarkdownIt("default").parse(source)
    blocks: list[ParsedBlock] = []
    headings: list[str] = []

    for index, token in enumerate(tokens):
        if token.level != 0 or token.map is None or token.type not in _BLOCK_TYPES:
            continue

        start_line, end_line = token.map
        if start_line >= len(line_offsets):
            continue
        char_start = line_offsets[start_line]
        char_end = line_offsets[end_line] if end_line < len(line_offsets) else len(source)
        text = source[char_start:char_end]

        if token.type == "heading_open":
            level = int(token.tag[1:])
            title = ""
            if index + 1 < len(tokens) and tokens[index + 1].type == "inline":
                title = tokens[index + 1].content.strip()
            headings[:] = headings[: level - 1]
            headings.append(title)
            blocks.append(
                ParsedBlock("heading", text, tuple(headings), char_start, char_end)
            )
            continue

        if token.type == "fence":
            kind = "code"
            context_text = f"```{token.info}".rstrip()
        elif token.type == "table_open":
            kind = "table"
            context_text = "\n".join(text.splitlines()[:2])
        elif token.type in {"bullet_list_open", "ordered_list_open"}:
            kind = "list"
            context_text = ""
        elif token.type == "blockquote_open":
            kind = "blockquote"
            context_text = ""
        else:
            kind = "prose"
            context_text = ""
        blocks.append(
            ParsedBlock(
                kind,
                text,
                tuple(headings),
                char_start,
                char_end,
                context_text,
            )
        )

    return source, blocks


def _sentence_ranges(text: str, max_chars: int) -> Iterable[tuple[int, int]]:
    cursor = 0
    while cursor < len(text):
        hard_limit = min(cursor + max_chars, len(text))
        if hard_limit == len(text):
            yield cursor, hard_limit
            return

        candidates = [
            match.end()
            for match in re.finditer(r"(?<=[.!?])\s+", text[cursor:hard_limit])
        ]
        boundary = cursor + candidates[-1] if candidates else hard_limit
        if boundary <= cursor:
            boundary = hard_limit
        yield cursor, boundary
        cursor = boundary


def _block_ranges(block: ParsedBlock, max_chars: int) -> list[tuple[int, int]]:
    if len(block.text) <= max_chars:
        return [(block.char_start, block.char_end)]

    ranges: list[tuple[int, int]] = []
    if block.kind in {"table", "code", "list", "blockquote"}:
        cursor = 0
        for line in block.text.splitlines(keepends=True):
            if len(line) > max_chars:
                for start, end in _sentence_ranges(line, max_chars):
                    ranges.append(
                        (block.char_start + cursor + start, block.char_start + cursor + end)
                    )
            else:
                start = block.char_start + cursor
                end = start + len(line)
                if ranges and end - ranges[-1][0] <= max_chars:
                    ranges[-1] = (ranges[-1][0], end)
                else:
                    ranges.append((start, end))
            cursor += len(line)
        return ranges

    return [
        (block.char_start + start, block.char_start + end)
        for start, end in _sentence_ranges(block.text, max_chars)
    ]


def build_chunks(
    document_id: str,
    source: str,
    blocks: list[ParsedBlock],
    max_chars: int = CHUNK_SIZE_CHARS,
    corpus_version: str | None = None,
    strategy: str = "structure",
) -> list[Chunk]:
    if max_chars < 1:
        raise ValueError("max_chars must be a positive integer")
    if strategy not in {"structure", "fixed"}:
        raise ValueError("strategy must be 'structure' or 'fixed'")

    version = corpus_version or hashlib.sha256(source.encode("utf-8")).hexdigest()
    config_hash = chunker_config_hash(max_chars, strategy)
    chunk_specs: list[tuple[int, int, tuple[str, ...], str]] = []
    pending_start: int | None = None
    pending_end = 0
    pending_section: tuple[str, ...] = ()

    def flush() -> None:
        nonlocal pending_start, pending_end, pending_section
        if pending_start is not None and pending_end > pending_start:
            chunk_specs.append((pending_start, pending_end, pending_section, ""))
        pending_start = None
        pending_end = 0

    if strategy == "fixed":
        chunk_specs = [
            (start, min(start + max_chars, len(source)), (), "")
            for start in range(0, len(source), max_chars)
        ]
    else:
        for block in blocks:
            if block.kind == "heading":
                flush()
                continue
            if not block.text.strip():
                continue

            ranges = _block_ranges(block, max_chars)
            if block.kind in {"table", "code"}:
                flush()
                for index, (start, end) in enumerate(ranges):
                    context = block.context_text if index else ""
                    chunk_specs.append((start, end, block.section_path, context))
                continue

            for start, end in ranges:
                if end <= start:
                    continue
                if end - start > max_chars:
                    raise ValueError("Chunk splitter exceeded the configured character limit")
                if (
                    pending_start is not None
                    and (
                        pending_section != block.section_path
                        or end - pending_start > max_chars
                    )
                ):
                    flush()
                if pending_start is None:
                    pending_start = start
                    pending_section = block.section_path
                pending_end = end
        flush()

    chunks: list[Chunk] = []
    for ordinal, (start, end, section_path, context_text) in enumerate(chunk_specs):
        content = source[start:end]
        search_text = " > ".join(section_path)
        if search_text:
            search_text += "\n"
        if context_text:
            search_text += context_text + "\n"
        search_text += content
        identity = "\0".join(
            (document_id, version, config_hash, str(start), str(end))
        )
        chunk_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        chunks.append(
            Chunk(
                chunk_id=chunk_id,
                ordinal=ordinal,
                content=content,
                search_text=search_text,
                section_path=section_path,
                char_start=start,
                char_end=end,
            )
        )
    return chunks
