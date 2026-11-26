from __future__ import annotations

from production_rag.database import connect


def hard_delete_document(document_id: str) -> bool:
    """Delete a document and cascade to every version and indexed chunk."""
    if not document_id.strip():
        raise ValueError("document_id must not be blank")

    with connect() as connection:
        with connection.transaction():
            result = connection.execute(
                "DELETE FROM documents WHERE document_id = %s",
                (document_id,),
            )
            return result.rowcount > 0
