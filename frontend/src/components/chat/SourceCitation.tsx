import type { RagSearchResultItem } from "@/types/rag";

interface SourceCitationProps {
  citation: RagSearchResultItem;
}

export function SourceCitation({ citation }: SourceCitationProps) {
  const pageLabel =
    citation.page_end > citation.page_number
      ? `Pages ${citation.page_number}–${citation.page_end}`
      : `Page ${citation.page_number}`;

  return (
    <article className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-4 text-xs transition hover:border-[var(--border-strong)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-medium text-[#c84b31]">{citation.document_name}</span>
        <div className="flex items-center gap-2 text-[#5e5b55]">
          <span>{pageLabel}</span>
          <span className="rounded bg-[#ebe7df] px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-[#5e5b55]">
            {citation.document_type}
          </span>
          <span className="tabular-nums rounded bg-[#2d6a4f]/10 px-1.5 py-0.5 font-mono text-[10px] text-[#1f513b]">
            {citation.score.toFixed(3)}
          </span>
        </div>
      </div>
      <p className="mt-2 whitespace-pre-wrap leading-relaxed text-[#171614]">
        {citation.text || "Chunk text unavailable in store."}
      </p>
      <div className="mt-2 flex flex-wrap gap-3 text-[11px] text-[#8e8a82]">
        <span>Source: {citation.source_reference}</span>
        {citation.event_id ? <span>Event: {citation.event_id}</span> : null}
      </div>
    </article>
  );
}
