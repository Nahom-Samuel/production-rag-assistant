from __future__ import annotations

import asyncio

from production_rag import service
from production_rag.mcp_server import server
from production_rag.openai_client import Usage
from production_rag.retriever import Passage, SearchResponse
from production_rag.service import RAGService


class _FakeClient:
    def embed_texts(self, texts, model):
        return [[0.1] * 1536], Usage(prompt_tokens=2)

    def close(self):
        return None


class _AclRetriever:
    def __init__(self) -> None:
        self.access_role = None

    def search(self, query, embedding, access_role, candidate_limit, result_limit):
        self.access_role = access_role
        allowed = (
            ["public"]
            if access_role == "public"
            else ["public", "staff"]
        )
        passages = tuple(
            Passage(
                chunk_id=f"{role}-chunk",
                doc_id=f"{role}-doc",
                corpus_version="v1",
                content=f"{role} evidence",
                section_path=(),
                char_start=0,
                char_end=len(f"{role} evidence"),
                access_role=role,
                title=f"{role} title",
                source_type="manual",
                score=0.01,
            )
            for role in allowed
        )
        return SearchResponse(passages=passages, trace={"stages_ms": {}})


def test_mcp_tool_schemas_and_public_acl(monkeypatch) -> None:
    tools = asyncio.run(server.mcp.list_tools())
    schemas = {tool.name: tool.inputSchema for tool in tools}

    assert set(schemas) == {"search_docs", "answer"}
    assert schemas["search_docs"]["properties"]["user_role"]["enum"] == [
        "public",
        "staff",
    ]
    assert schemas["answer"]["properties"]["user_role"]["enum"] == [
        "public",
        "staff",
    ]

    retriever = _AclRetriever()
    monkeypatch.setattr(
        service,
        "rag_service",
        RAGService(retriever=retriever, client_factory=_FakeClient),
    )
    result = server.search_docs("public facts", user_role="public")

    assert retriever.access_role == "public"
    assert {passage["access_role"] for passage in result["passages"]} == {"public"}

    answer_result = server.answer("public facts", user_role="public")

    assert retriever.access_role == "public"
    assert answer_result["answer"]["status"] == "abstained"
    assert all(
        passage["access_role"] == "public"
        for passage in answer_result["retrieved_passages"]
    )
