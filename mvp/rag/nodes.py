"""LangGraph nodes for Agentic-RAG"""

from typing import Literal
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from .config import load_config
from .vectorstore import FAISSVectorStore

config = load_config()


def get_llm():
    """Get configured DeepSeek LLM via LangChain"""
    return ChatOpenAI(
        model=config.deepseek_model_id,
        api_key=config.deepseek_api_key,
        base_url=config.deepseek_base_url,
        temperature=0.0,
    )


def generate_query_or_respond(state: dict) -> dict:
    """
    LLM decides whether to retrieve or respond directly.
    Routes to 'retrieve' if question needs grounding, else 'generate_answer'.
    """
    messages = state["messages"]
    last_message = messages[-1].content if messages else ""

    llm = get_llm()

    decision_prompt = f"""Based on the user question, decide if you need to retrieve knowledge graph facts to answer accurately.

Question: {last_message}

If the question asks about specific facts, entities, relationships, or information that should come from a knowledge graph, respond with: RETRIEVE
If the question is conversational, requires opinions, or doesn't need factual grounding, respond with: RESPOND

Respond with exactly RETRIEVE or RESPOND."""

    decision = llm.invoke([HumanMessage(content=decision_prompt)])
    decision_text = decision.content.strip().upper()

    should_retrieve = "RETRIEVE" in decision_text

    return {
        "should_retrieve": should_retrieve,
        "last_node": "generate_query_or_respond"
    }


def retrieve(state: dict) -> dict:
    """
    Retrieve relevant extractions from the knowledge graph.
    Uses FAISS vector store with extraction embeddings.
    """
    messages = state["messages"]
    last_message = messages[-1].content if messages else ""

    vectorstore = FAISSVectorStore()

    # Search for relevant extractions
    results = vectorstore.similarity_search(last_message, k=config.top_k)

    retrieval_context = []
    source_documents = []

    for r in results:
        retrieval_context.append(r["text"])
        source_documents.append(r.get("metadata", {}))

    return {
        "retrieval_context": retrieval_context,
        "source_documents": source_documents,
        "last_node": "retrieve"
    }


def grade_documents(state: dict) -> dict:
    """
    Grade retrieved documents for relevance to the question.
    Routes to 'generate_answer' if relevant, else 'rewrite_question'.
    """
    messages = state["messages"]
    last_message = messages[-1].content if messages else ""
    retrieval_context = state.get("retrieval_context", [])
    source_documents = state.get("source_documents", [])

    if not retrieval_context:
        return {
            "should_retrieve": False,
            "last_node": "grade_documents"
        }

    llm = get_llm()

    context_text = "\n".join(retrieval_context)

    grade_prompt = f"""Evaluate whether the retrieved context is relevant to answering the question.

Question: {last_message}

Retrieved Context:
{context_text}

Is the context relevant? Respond with RELEVANT or NOT_RELEVANT."""

    grade = llm.invoke([HumanMessage(content=grade_prompt)])
    grade_text = grade.content.strip().upper()

    is_relevant = "RELEVANT" in grade_text

    return {
        "last_node": "grade_documents"
    }


def rewrite_question(state: dict) -> dict:
    """
    Rewrite the question to improve retrieval.
    Appends rewritten question to messages.
    """
    messages = state["messages"]
    last_message = messages[-1].content if messages else ""

    llm = get_llm()

    rewrite_prompt = f"""Rewrite this question to be more specific and clear for knowledge graph retrieval.

Original: {last_message}

Rewritten:"""

    rewritten = llm.invoke([HumanMessage(content=rewrite_prompt)])
    rewritten_text = rewritten.content.strip()

    new_messages = messages + [HumanMessage(content=f"Rewritten question: {rewritten_text}")]

    return {
        "messages": new_messages,
        "last_node": "rewrite_question"
    }


def generate_answer(state: dict) -> dict:
    """
    Generate final answer using retrieval context.
    """
    messages = state["messages"]
    last_message = messages[-1].content if messages else ""
    retrieval_context = state.get("retrieval_context", [])
    source_documents = state.get("source_documents", [])

    llm = get_llm()

    if retrieval_context:
        context_text = "\n".join(retrieval_context)
        answer_prompt = f"""Based on the following knowledge graph facts, answer the question.

Knowledge Graph Facts:
{context_text}

Question: {last_message}

Answer:"""
    else:
        answer_prompt = last_message

    answer = llm.invoke([HumanMessage(content=answer_prompt)])

    return {
        "messages": [AIMessage(content=answer.content)],
        "last_node": "generate_answer"
    }