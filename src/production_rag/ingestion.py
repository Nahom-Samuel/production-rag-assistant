from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from production_rag.config import CHUNK_SIZE_CHARS, RAW_DATA_DIR
from production_rag.database import connect, initialize_schema
from production_rag.parsing import build_chunks, chunker_config_hash, parse_markdown

_CORPUS_BY_DIRECTORY = {
    "manual": ("manual", "public"),
    "tickets": ("ticket", "public"),
    "staff_runbooks": ("staff_runbook", "staff"),
}


@dataclass(frozen=True)
class SourceDocument:
    document_id: str
    corpus: str
    source_uri: str
    source_group_id: str | None
    title: str
    source_text: str
    source_sha256: str
    corpus_version: str
    chunker_hash: str
    access_role: str


def _read_frontmatter(raw_text: str) -> tuple[dict[str, str], str]:
    if not raw_text.startswith("---\n"):
        return {}, raw_text
    closing = raw_text.find("\n---\n", 4)
    if closing == -1:
        return {}, raw_text

    metadata: dict[str, str] = {}
    for line in raw_text[4:closing].splitlines():
        key, separator, value = line.partition(":")
        if separator:
            metadata[key.strip()] = value.strip().strip("\"'")
    return metadata, raw_text[closing + 5 :]


def _title_from_markdown(markdown: str, fallback: str) -> str:
    for line in markdown.splitlines():
        match = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if match:
            return match.group(1).strip()
    return fallback


def load_documents(raw_dir: Path = RAW_DATA_DIR) -> list[SourceDocument]:
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"Raw corpus directory does not exist: {raw_dir}")

    paths = sorted(path for path in raw_dir.rglob("*.md") if path.is_file())
    if not paths:
        raise ValueError(f"No Markdown corpus files found under {raw_dir}")

    documents: list[SourceDocument] = []
    seen_ids: set[str] = set()
    for path in paths:
        relative = path.relative_to(raw_dir)
        if relative.parts[0] not in _CORPUS_BY_DIRECTORY:
            raise ValueError(f"Unsupported corpus directory in path: {relative}")
        corpus, access_role = _CORPUS_BY_DIRECTORY[relative.parts[0]]
        raw_bytes = path.read_bytes()
        raw_text = raw_bytes.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        metadata, markdown = _read_frontmatter(raw_text)
        source_text, _ = parse_markdown(markdown)
        document_id = metadata.get("doc_id", relative.with_suffix("").as_posix())
        if document_id in seen_ids:
            raise ValueError(f"Duplicate document id: {document_id}")
        seen_ids.add(document_id)

        declared_role = metadata.get("access_role", access_role)
        if declared_role != access_role:
            raise ValueError(
                f"{relative} declares access_role={declared_role!r}; "
                f"the {relative.parts[0]!r} directory requires {access_role!r}"
            )

        source_sha256 = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()
        documents.append(
            SourceDocument(
                document_id=document_id,
                corpus=corpus,
                source_uri=metadata.get("source_uri", relative.as_posix()),
                source_group_id=metadata.get("source_group_id") or None,
                title=metadata.get(
                    "title",
                    _title_from_markdown(source_text, path.stem.replace("-", " ")),
                ),
                source_text=source_text,
                source_sha256=source_sha256,
                corpus_version="",
                chunker_hash=chunker_config_hash(CHUNK_SIZE_CHARS),
                access_role=access_role,
            )
        )
    release_manifest = [
        (
            document.document_id,
            document.corpus,
            document.source_uri,
            document.source_group_id,
            document.title,
            document.source_sha256,
            document.chunker_hash,
            document.access_role,
        )
        for document in documents
    ]
    corpus_version = hashlib.sha256(
        json.dumps(release_manifest, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return [
        replace(document, corpus_version=corpus_version)
        for document in documents
    ]


def ingest(raw_dir: Path = RAW_DATA_DIR) -> tuple[int, int]:
    documents = load_documents(raw_dir)
    chunk_count = 0
    with connect() as connection:
        initialize_schema(connection)
        with connection.transaction():
            connection.execute(
                "UPDATE chunks SET is_current = FALSE WHERE is_current"
            )
            for document in documents:
                connection.execute(
                    """
                    INSERT INTO documents (
                        document_id, corpus, source_uri, source_group_id, title,
                        source_text, source_sha256, corpus_version,
                        chunker_config_hash, access_role
                    ) VALUES (
                        %(document_id)s, %(corpus)s, %(source_uri)s,
                        %(source_group_id)s, %(title)s, %(source_text)s,
                        %(source_sha256)s, %(corpus_version)s,
                        %(chunker_hash)s, %(access_role)s
                    )
                    ON CONFLICT (document_id) DO UPDATE SET
                        corpus = EXCLUDED.corpus,
                        source_uri = EXCLUDED.source_uri,
                        source_group_id = EXCLUDED.source_group_id,
                        title = EXCLUDED.title,
                        source_text = EXCLUDED.source_text,
                        source_sha256 = EXCLUDED.source_sha256,
                        corpus_version = EXCLUDED.corpus_version,
                        chunker_config_hash = EXCLUDED.chunker_config_hash,
                        access_role = EXCLUDED.access_role
                    """,
                    document.__dict__,
                )
                connection.execute(
                    """
                    INSERT INTO document_versions (
                        document_id, corpus_version, source_text, source_sha256,
                        chunker_config_hash, access_role
                    ) VALUES (
                        %(document_id)s, %(corpus_version)s, %(source_text)s,
                        %(source_sha256)s, %(chunker_hash)s, %(access_role)s
                    )
                    ON CONFLICT (document_id, corpus_version) DO NOTHING
                    """,
                    document.__dict__,
                )
                _, blocks = parse_markdown(document.source_text)
                chunks = build_chunks(
                    document.document_id,
                    document.source_text,
                    blocks,
                    CHUNK_SIZE_CHARS,
                    document.corpus_version,
                )
                for chunk in chunks:
                    connection.execute(
                        """
                        INSERT INTO chunks (
                            chunk_id, document_id, corpus_version,
                            chunker_config_hash, ordinal, content, search_text,
                            section_path, char_start, char_end, access_role
                            , is_current
                        ) VALUES (
                            %(chunk_id)s, %(document_id)s, %(corpus_version)s,
                            %(chunker_hash)s, %(ordinal)s, %(content)s,
                            %(search_text)s, %(section_path)s, %(char_start)s,
                            %(char_end)s, %(access_role)s, TRUE
                        )
                        ON CONFLICT (document_id, corpus_version, ordinal)
                        DO UPDATE SET
                            chunk_id = EXCLUDED.chunk_id,
                            chunker_config_hash = EXCLUDED.chunker_config_hash,
                            content = EXCLUDED.content,
                            search_text = EXCLUDED.search_text,
                            section_path = EXCLUDED.section_path,
                            char_start = EXCLUDED.char_start,
                            char_end = EXCLUDED.char_end,
                            access_role = EXCLUDED.access_role,
                            is_current = TRUE
                        """,
                        {
                            "chunk_id": chunk.chunk_id,
                            "document_id": document.document_id,
                            "corpus_version": document.corpus_version,
                            "chunker_hash": document.chunker_hash,
                            "ordinal": chunk.ordinal,
                            "content": chunk.content,
                            "search_text": chunk.search_text,
                            "section_path": list(chunk.section_path),
                            "char_start": chunk.char_start,
                            "char_end": chunk.char_end,
                            "access_role": document.access_role,
                        },
                    )
                chunk_count += len(chunks)
    return len(documents), chunk_count


def main() -> int:
    try:
        document_count, chunk_count = ingest()
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Ingestion failed: {error}", file=sys.stderr)
        return 1
    print(f"Ingested {document_count} documents into {chunk_count} BM25 chunks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
