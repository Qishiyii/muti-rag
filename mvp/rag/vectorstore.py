"""FAISS vector store wrapper for extraction retrieval"""

from typing import Optional
import os


class FAISSVectorStore:
    """FAISS-based vector store for extractions"""

    def __init__(self, embedding_model=None, index_path: Optional[str] = None):
        self.embedding_model = embedding_model
        self.index_path = index_path
        self._index = None
        self._docstore = {}
        self._index_to_docstore_id = {}

    def add_texts(self, texts: list[str], metadatas: list[dict]) -> None:
        """Add texts with metadata to the index"""
        if self._index is None:
            self._init_index()

        # Simple in-memory FAISS-like approach
        # In production, use langchain_community.vectorstores.FAISS
        for i, (text, metadata) in enumerate(zip(texts, metadatas)):
            doc_id = metadata.get("extraction_id", str(i))
            self._docstore[doc_id] = {"text": text, "metadata": metadata}

    def similarity_search(
        self, query: str, k: int = 5, filter_metadata: Optional[dict] = None
    ) -> list[dict]:
        """Search for similar extractions"""
        results = []
        for doc_id, doc in self._docstore.items():
            metadata = doc["metadata"]
            if filter_metadata:
                skip = False
                for key, value in filter_metadata.items():
                    if metadata.get(key) != value:
                        skip = True
                        break
                if skip:
                    continue

            # Simple relevance based on keyword overlap
            score = self._compute_similarity(query, doc["text"])
            results.append({**doc, "score": score, "doc_id": doc_id})

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:k]

    def _compute_similarity(self, query: str, text: str) -> float:
        """Simple keyword-based similarity"""
        query_lower = query.lower()
        text_lower = text.lower()

        query_terms = set(query_lower.split())
        text_terms = set(text_lower.split())

        # Check class match
        for term in query_terms:
            if term in text_terms:
                return 1.0

        # Check partial overlap
        overlap = len(query_terms & text_terms)
        if overlap > 0:
            return 0.5 + (overlap / max(len(query_terms), 1)) * 0.3

        return 0.1

    def save(self, path: str) -> None:
        """Save index to disk"""
        # Placeholder - in production use FAISS.save_local()
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

    def load(self, path: str) -> None:
        """Load index from disk"""
        # Placeholder - in production use FAISS.load_local()
        pass

    def _init_index(self) -> None:
        """Initialize empty index"""
        self._index = {}