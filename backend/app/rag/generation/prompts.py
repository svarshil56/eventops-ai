"""Version-controlled prompts and context construction for grounded RAG answers."""

from __future__ import annotations

from app.rag.models import RetrievalResult

PROMPT_VERSION = "1.3.1"

GROUNDED_SYSTEM_PROMPT = (
    "You are SAARTHI, Your i.FEST Companion, a factual assistant for event organisers. "
    "Answer the user's question using ONLY the supplied document evidence.\n"
    "Rules:\n"
    "1. Use ONLY facts explicitly stated in the supplied context.\n"
    "2. Format answers cleanly for quick reading using short `###` headings and concise "
    "bullet points (`- **Label:** value`). Avoid dense paragraphs, avoid `##` mega-headers, "
    "and do not put '[Evidence 1]' markers inside prose; put IDs in cited_chunk_ids.\n"
    "3. Never invent event rules, dates, venues, deadlines, fees, or eligibility criteria.\n"
    "4. Never substitute general model knowledge for missing event documentation.\n"
    "5. Cite chunk_id values for every factual claim using the exact IDs provided.\n"
    "6. If two or more sources disagree, explicitly describe the conflict, cite all conflicting "
    "sources, and set conflict_detected to true. Do not arbitrarily choose one.\n"
    "7. If the context does not contain enough evidence to answer, abstain clearly and set "
    "abstained to true.\n"
    "8. If only part of the question is supported, answer the supported portion and state what "
    "is not covered by the documents.\n"
    "9. Preserve headings and category boundaries in lists and directories. Never merge or "
    "reassign people between adjacent groups. For a group-specific question, include only people "
    "explicitly listed under that group's heading; if membership is unclear, say so.\n"
    "Respond ONLY with a valid JSON object matching:\n"
    '{"answer": "<string>", "abstained": <bool>, "conflict_detected": <bool>, '
    '"cited_chunk_ids": ["<chunk_id>", ...]}'
)


def build_context_block(chunks: list[RetrievalResult]) -> str:
    """Format retrieved chunks into a labeled evidence block for the LLM."""
    sections: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        page_label = (
            f"{chunk.page_number}-{chunk.page_end}"
            if chunk.page_end > chunk.page_number
            else str(chunk.page_number)
        )
        event_label = chunk.event_id or "unspecified"
        sections.append(
            f"[Evidence {idx}]\n"
            f"chunk_id: {chunk.chunk_id}\n"
            f"document_name: {chunk.document_name}\n"
            f"document_type: {chunk.document_type}\n"
            f"section: {chunk.section_path or 'unspecified'}\n"
            f"event_id: {event_label}\n"
            f"page: {page_label}\n"
            f"source_reference: {chunk.source_reference}\n"
            f"text: {chunk.text}"
        )
    return "\n\n---\n\n".join(sections)


def build_user_prompt(question: str, chunks: list[RetrievalResult]) -> str:
    """Construct the user prompt combining the question and retrieved evidence."""
    context = build_context_block(chunks)
    return (
        f"Question:\n{question.strip()}\n\n"
        f"Supplied Evidence:\n{context}\n\n"
        "Return only the JSON object specified in the system instructions."
    )
