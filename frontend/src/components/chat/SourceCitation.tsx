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
        </div>
      </div>
      <p className="mt-3 whitespace-pre-wrap text-[13px] leading-[1.75] text-[#D2D2D2]">
        {citation.text || "Source excerpt unavailable."}
      </p>
    </article>
  );
}
