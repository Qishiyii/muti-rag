"""LangGraph assembly for Agentic-RAG"""

from langgraph.graph import StateGraph, END
from .state import AgentState
from .nodes import (
    generate_query_or_respond,
    retrieve,
    grade_documents,
    rewrite_question,
    generate_answer,
)
from .config import load_config

config = load_config()


def tools_condition(state: dict) -> Literal["retrieve", "generate_answer"]:
    """Route based on should_retrieve flag"""
    should_retrieve = state.get("should_retrieve", True)
    if should_retrieve:
        return "retrieve"
    return "generate_answer"


def relevance_condition(state: dict) -> Literal["generate_answer", "rewrite_question"]:
    """Route based on document relevance (simplified)"""
    return "generate_answer"


def create_agentic_rag_graph():
    """Build the Agentic-RAG LangGraph"""

    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("generate_query_or_respond", generate_query_or_respond)
    graph.add_node("retrieve", retrieve)
    graph.add_node("grade_documents", grade_documents)
    graph.add_node("rewrite_question", rewrite_question)
    graph.add_node("generate_answer", generate_answer)

    # Set entry point
    graph.set_entry_point("generate_query_or_respond")

    # Add conditional edges
    graph.add_conditional_edges(
        "generate_query_or_respond",
        tools_condition,
        {
            "retrieve": "retrieve",
            "generate_answer": "generate_answer"
        }
    )

    # retrieve → grade_documents
    graph.add_edge("retrieve", "grade_documents")

    # grade_documents → generate_answer or rewrite_question
    graph.add_conditional_edges(
        "grade_documents",
        relevance_condition,
        {
            "generate_answer": "generate_answer",
            "rewrite_question": "rewrite_question"
        }
    )

    # rewrite_question → generate_query_or_respond (loop)
    graph.add_edge("rewrite_question", "generate_query_or_respond")

    # generate_answer → END
    graph.add_edge("generate_answer", END)

    return graph.compile()


# Create the compiled graph
agentic_rag_app = create_agentic_rag_graph()