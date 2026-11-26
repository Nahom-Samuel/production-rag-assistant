from __future__ import annotations

from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

from production_rag.database import close_pool
from production_rag.service import answer as service_answer
from production_rag.service import rag_service
from production_rag.service import search_docs as service_search_docs

mcp = FastMCP("production-rag-assistant")


@mcp.tool()
def search_docs(
    query: str,
    user_role: Literal["public", "staff"] = "public",
    limit: int = 5,
) -> dict[str, Any]:
    """Search role-authorized documentation and return ranked evidence."""
    return service_search_docs(query, user_role=user_role, limit=limit)


@mcp.tool()
def answer(
    question: str,
    user_role: Literal["public", "staff"] = "public",
) -> dict[str, Any]:
    """Answer from role-authorized evidence with abstention and citation checks."""
    return service_answer(question, user_role=user_role)


if __name__ == "__main__":
    try:
        rag_service.retriever.warmup()
        mcp.run(transport="stdio")
    finally:
        rag_service.close()
        close_pool()
