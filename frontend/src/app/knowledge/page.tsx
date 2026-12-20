"use client";

import { useState, type FormEvent } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { DropZone } from "@/components/knowledge/DropZone";
import { EventFilter } from "@/components/chat/EventFilter";
import { SourceCitation } from "@/components/chat/SourceCitation";
import { searchDocuments } from "@/services/rag";
import type { RagSearchResultItem } from "@/types/rag";

export default function KnowledgePage() {
  const [query, setQuery] = useState("");
  const [eventId, setEventId] = useState("");
  const [documentType, setDocumentType] = useState("");
  const [results, setResults] = useState<RagSearchResultItem[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSearch(e: FormEvent) {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed || loading) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await searchDocuments({
        query: trimmed,
        top_k: 5,
        event_id: eventId.trim() || undefined,
        document_type: documentType || undefined,
      });
      setResults(resp.results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to search knowledge base.");
      setResults(null);
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell
      title="Knowledge Base"
      subtitle="Search indexed event rulebooks, guidelines, and FAQs via POST /api/rag/search"
    >
      <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
        <aside className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/40 p-4 lg:self-start">
          <EventFilter
            eventId={eventId}
            documentType={documentType}
            onEventIdChange={setEventId}
            onDocumentTypeChange={setDocumentType}
          />
          <p className="border-t border-slate-800 pt-3 text-[11px] leading-relaxed text-slate-400">
            Note: Full indexed-document listing (<code className="text-slate-300">GET /api/rag/documents</code>)
            is not yet exposed by the backend. Use semantic search to inspect indexed chunks.
          </p>
        </aside>

        <section className="space-y-4">
          <DropZone />
          <form onSubmit={handleSearch} className="flex gap-2">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search rulebooks, team size, campus entry, check-in documents…"
              className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-4 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading || !query.trim()}
              className="rounded-lg bg-sky-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-sky-500 disabled:opacity-50"
            >
              {loading ? "Searching…" : "Search"}
            </button>
          </form>

          {error ? (
            <div className="rounded-xl border border-rose-800/70 bg-rose-950/40 p-4 text-sm text-rose-200">
              {error}
            </div>
          ) : results === null ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6 text-sm text-slate-400">
              Enter a search phrase to inspect matching document chunks and similarity scores.
            </div>
          ) : results.length === 0 ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6 text-sm text-slate-400">
              No matching document chunks found for this query and filter selection.
            </div>
          ) : (
            <div className="space-y-3">
              {results.map((item) => (
                <SourceCitation key={item.chunk_id} citation={item} />
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
