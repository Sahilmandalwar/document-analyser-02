from typing import Any

from app.rag.prompts import build_rag_prompt
from app.services.gemini_service import generate_grounded_answer
from app.services.retrieval_service import retrieve_relevant_chunks

NO_CONTEXT_MESSAGE = (
    "I could not find sufficiently relevant information in your uploaded documents to answer this question. "
    "Try rephrasing your question or selecting/uploading a document that covers this topic."
)


def run_rag_pipeline(
    user_id: str,
    question: str,
    document_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Execute retrieval + relevance gating + grounded Gemini generation."""
    sources, context_found = retrieve_relevant_chunks(
        user_id=user_id,
        question=question,
        document_ids=document_ids,
    )

    if not context_found:
        return {
            "answer": NO_CONTEXT_MESSAGE,
            "context_found": False,
            "sources": [],
        }

    prompt = build_rag_prompt(sources=sources, question=question)
    answer = generate_grounded_answer(prompt=prompt)

    return {
        "answer": answer,
        "context_found": True,
        "sources": sources,
    }
