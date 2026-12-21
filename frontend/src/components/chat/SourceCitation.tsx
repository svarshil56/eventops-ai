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
    <article className="rounded-xl border border-[#303030] border-l-[3px] border-l-[#A6A6A6] bg-[#141414] p-5 text-xs transition-colors hover:border-[#424242] hover:border-l-[#A6A6A6]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-[#969696]">
            Retrieved source
          </div>
          <span className="mt-1 inline-block font-semibold text-[#E3DAC9]">{citation.document_name}</span>
        </div>
        <div className="flex items-center gap-2 text-[#D2D2D2]">
          <span>{pageLabel}</span>
          <span className="rounded bg-[#1B1B1B] px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-[#969696]">
            {citation.document_type}
          </span>
          <span className="tabular-nums rounded bg-[#A6A6A6]/15 px-1.5 py-0.5 font-mono text-[10px] text-[#C4C4C4]">
            {citation.score.toFixed(3)}
          </span>
        </div>
      </div>
      <p className="mt-3 whitespace-pre-wrap text-[13px] leading-[1.75] text-[#D2D2D2]">
        {citation.text || "Chunk text unavailable in store."}
      </p>
      <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 border-t border-[#303030] pt-2.5 text-[10px] tracking-wide text-[#969696]">
        <span>Source: {citation.source_reference}</span>
        {citation.event_id ? <span>Event: {citation.event_id}</span> : null}
      </div>
    </article>
  );
}
