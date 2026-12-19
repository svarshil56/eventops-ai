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
    <article className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-medium text-sky-300">{citation.document_name}</span>
        <div className="flex items-center gap-2 text-slate-400">
          <span>{pageLabel}</span>
          <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[11px] uppercase tracking-wide text-slate-300">
            {citation.document_type}
          </span>
          <span className="rounded bg-emerald-950/70 px-1.5 py-0.5 font-mono text-[11px] text-emerald-300">
            {citation.score.toFixed(3)}
          </span>
        </div>
      </div>
      <p className="mt-2 whitespace-pre-wrap leading-relaxed text-slate-300">
        {citation.text || "Chunk text unavailable in store."}
      </p>
      <div className="mt-2 flex flex-wrap gap-3 text-[11px] text-slate-500">
        <span>Source: {citation.source_reference}</span>
        {citation.event_id ? <span>Event: {citation.event_id}</span> : null}
      </div>
    </article>
  );
}
