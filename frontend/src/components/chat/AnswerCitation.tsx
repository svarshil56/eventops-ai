import type { CitationItem } from "@/types/rag";

interface AnswerCitationProps {
  citation: CitationItem;
}

export function AnswerCitation({ citation }: AnswerCitationProps) {
  const pageLabel =
    citation.page_number !== null
      ? citation.page_end && citation.page_end > citation.page_number
        ? `Pages ${citation.page_number}–${citation.page_end}`
        : `Page ${citation.page_number}`
      : "Page unavailable";

  return (
    <details className="group rounded-xl border border-[#303030] border-l-[3px] border-l-[#A6A6A6] bg-[#141414] px-3.5 py-3 text-xs transition-colors hover:border-[#424242] hover:border-l-[#A6A6A6]">
      <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="h-1.5 w-1.5 rounded-full bg-[#A6A6A6]" />
          <span className="font-medium text-[#E3DAC9]">{citation.document_name}</span>
          <span className="text-[11px] text-[#969696]">{pageLabel}</span>
        </div>
        <span className="text-[10px] text-[#969696] group-open:text-[#D2D2D2]">
          {citation.excerpt ? "View source chunk" : "Details"}
        </span>
      </summary>
      <div className="mt-2.5 space-y-2 border-t border-[var(--border-subtle)] pt-2.5 text-[11.5px] text-[#D2D2D2]">
        {citation.excerpt ? (
          <blockquote className="whitespace-pre-wrap rounded-lg border-l-2 border-[#A6A6A6]/60 bg-[#000F08]/70 px-3 py-2 leading-relaxed text-[#D2D2D2]">
            {citation.excerpt}
          </blockquote>
        ) : null}
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-[10.5px] text-[#969696]">
          <span>Source: {citation.source_reference}</span>
          {citation.event_id ? <span>Event ID: {citation.event_id}</span> : null}
          <span className="font-mono">Chunk: {citation.chunk_id}</span>
        </div>
      </div>
    </details>
  );
}
