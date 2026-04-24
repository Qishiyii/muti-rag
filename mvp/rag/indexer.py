"""IndexedExtraction data model and indexer"""

from dataclasses import dataclass, field
from typing import Optional
import uuid


@dataclass
class IndexedExtraction:
    """An extraction with full metadata for indexing and retrieval"""

    extraction_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    extraction_class: str = ""
    extraction_text: str = ""
    document_id: str = ""
    page_idx: int = 0
    block_type: str = ""
    pixel_bbox: list = field(default_factory=list)
    normalized_bbox: list = field(default_factory=list)
    char_interval: dict = field(default_factory=dict)
    attributes: dict = field(default_factory=dict)

    def to_embedding_text(self) -> str:
        """Text used for embedding vector"""
        return f"{self.extraction_class}: {self.extraction_text}"

    def to_metadata_dict(self) -> dict:
        """Metadata stored with the vector"""
        return {
            "extraction_id": self.extraction_id,
            "extraction_class": self.extraction_class,
            "extraction_text": self.extraction_text,
            "document_id": self.document_id,
            "page_idx": self.page_idx,
            "block_type": self.block_type,
        }

    @classmethod
    def from_extraction(cls, extraction: dict) -> "IndexedExtraction":
        """Create from Bridge Pipeline enhanced extraction"""
        return cls(
            extraction_id=str(uuid.uuid4()),
            extraction_class=extraction.get("extraction_class", ""),
            extraction_text=extraction.get("extraction_text", ""),
            document_id=extraction.get("document_id", ""),
            page_idx=extraction.get("page_idx", 0),
            block_type=extraction.get("block_type", ""),
            pixel_bbox=extraction.get("pixel_bbox", []),
            normalized_bbox=extraction.get("normalized_bbox", []),
            char_interval=extraction.get("char_interval", {}),
            attributes=extraction.get("attributes", {}),
        )


class ExtractionIndexer:
    """Index extractions to vector store"""

    def __init__(self, vectorstore):
        self.vectorstore = vectorstore

    def index_extractions(self, extractions: list[dict]) -> int:
        """Index a list of enhanced extractions from Bridge Pipeline"""
        indexed = []
        for ext in extractions:
            indexed_ext = IndexedExtraction.from_extraction(ext)
            indexed.append(indexed_ext)

        texts = [e.to_embedding_text() for e in indexed]
        metadatas = [e.to_metadata_dict() for e in indexed]

        self.vectorstore.add_texts(texts, metadatas)
        return len(indexed)