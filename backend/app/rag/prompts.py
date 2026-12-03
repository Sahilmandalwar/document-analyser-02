from typing import Any

RAG_PROMPT_TEMPLATE = """You are KnowBase AI, a personal document knowledge assistant.
Your task is to answer questions using ONLY the provided document context.
Rules:
Never invent facts.
Never pretend that information exists in the documents if it does not.
Do not use external knowledge to answer document-specific questions.
If the provided context does not contain sufficient information, explicitly state that the answer could not be found in the uploaded documents.
Provide clear and understandable answers.
Cite relevant source references.
Do not generate fake page numbers or citations.
Distinguish between information explicitly stated in the document and reasonable interpretations.
DOCUMENT CONTEXT:
{context}
USER QUESTION:
{question}
ANSWER:"""


def format_context(sources: list[dict[str, Any]]) -> str:
    """Format retrieved document chunks with verified source metadata."""
    blocks: list[str] = []
    for src in sources:
        header = (
            f"[{src['source_id']}] "
            f"Document: {src['filename']} | "
            f"Page: {src['page_number']}"
        )
        blocks.append(f"{header}\n{src['chunk_text']}")
    return "\n\n---\n\n".join(blocks)


def build_rag_prompt(sources: list[dict[str, Any]], question: str) -> str:
    """Construct the grounded RAG prompt from retrieved sources and user question."""
    context = format_context(sources)
    return RAG_PROMPT_TEMPLATE.format(context=context, question=question)
