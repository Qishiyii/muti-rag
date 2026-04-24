"""Retriever tool for Agentic-RAG"""

from langchain_core.tools import tool
from .vectorstore import FAISSVectorStore
from .config import load_config

config = load_config()


@tool
def retriever_tool(query: str) -> str:
    """
    Retrieve relevant knowledge graph facts for the given query.
    Returns formatted string of relevant extractions.
    """
    vectorstore = FAISSVectorStore()
    results = vectorstore.similarity_search(query, k=config.top_k)

    if not results:
        return "No relevant facts found in knowledge graph."

    formatted = []
    for r in results:
        metadata = r.get("metadata", {})
        formatted.append(
            f"- {metadata.get('extraction_class', 'UNKNOWN')}: "
            f"{metadata.get('extraction_text', r.get('text', ''))} "
            f"(page {metadata.get('page_idx', '?')})"
        )

    return "\n".join(formatted)