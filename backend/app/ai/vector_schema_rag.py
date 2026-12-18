"""Vector-based schema retrieval using pgvector embeddings (pending pgvector extension)."""
from typing import Any


def retrieve_top_k_tables_vector(question: str, table_docs: list[dict[str, Any]], k: int = 5) -> list[dict[str, Any]]:
    return table_docs[:k]
