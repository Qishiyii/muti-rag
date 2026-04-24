"""Agent state definition for LangGraph"""

from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage


def add_messages(left: list[BaseMessage], right: list[BaseMessage]) -> list[BaseMessage]:
    """Append messages list"""
    return left + right


class AgentState(TypedDict):
    """State for the Agentic-RAG agent"""

    messages: Annotated[Sequence[BaseMessage], add_messages]
    retrieval_context: list[str]
    should_retrieve: bool
    source_documents: list[dict]
    last_node: str