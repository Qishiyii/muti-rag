"""Configuration for Agentic-RAG"""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class AgenticRAGConfig:
    """Configuration for Agentic-RAG using DeepSeek via LangChain"""

    # DeepSeek API via LangChain OpenAI-compatible
    deepseek_api_key: str = os.getenv("DEEPSEEK_API_KEY", "")
    deepseek_base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    deepseek_model_id: str = os.getenv("DEEPSEEK_MODEL_ID", "deepseek-chat")

    # FAISS index
    faiss_index_path: str = os.getenv("FAISS_INDEX_PATH", "mvp/rag/index.faiss")

    # Retrieval
    top_k: int = 5
    similarity_threshold: float = 0.7

    # Agent
    max_retrieve_attempts: int = 3
    should_retrieve: bool = True

    @property
    def is_configured(self) -> bool:
        return bool(self.deepseek_api_key)


def load_config() -> AgenticRAGConfig:
    return AgenticRAGConfig()