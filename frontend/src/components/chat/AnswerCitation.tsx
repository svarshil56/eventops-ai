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
    <details className="rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-2 text-xs">
      <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2 text-sky-300">
        <span className="font-medium">{citation.document_name}</span>
        <span className="text-slate-400">{pageLabel}</span>
      </summary>
      <div className="mt-2 space-y-1 border-t border-slate-800 pt-2 text-[11px] text-slate-400">
        <div>Source: {citation.source_reference}</div>
        <div>Chunk ID: {citation.chunk_id}</div>
        {citation.event_id ? <div>Event: {citation.event_id}</div> : null}
      </div>
    </details>
  );
}
