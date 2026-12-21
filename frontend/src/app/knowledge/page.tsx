"use client";

import { useState, type FormEvent } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { DropZone } from "@/components/knowledge/DropZone";
import { SourceCitation } from "@/components/chat/SourceCitation";
import { searchDocuments } from "@/services/rag";
import type { RagSearchResultItem } from "@/types/rag";

export default function KnowledgePage() {
  const [query, setQuery] = useState("");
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
        top_k: 6,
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
      subtitle="Upload i.Fest rulebooks and search indexed Qdrant passages"
    >
      <div className="mx-auto max-w-4xl space-y-6">
        <DropZone />

        <form onSubmit={handleSearch} className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search rulebooks (e.g. i.Prompt rounds, Robo Soccer weight, Chess64)…"
            className="flex-1 rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-[#1B1B1B] px-4 py-2.5 text-sm text-[#E3DAC9] placeholder:text-[#969696] focus:border-[#FB3640] focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="rounded-[var(--radius-control)] bg-[#FB3640] px-5 py-2.5 text-sm font-semibold text-[#0A0A0A] transition hover:bg-[#E52C36] disabled:opacity-50"
          >
            {loading ? "Searching…" : "Search"}
          </button>
        </form>

        {error ? (
          <div className="rounded-[var(--radius-card)] border border-[#FB3640]/30 bg-[#FB3640]/10 p-4 text-sm text-[#FB3640]">
            {error}
          </div>
        ) : results === null ? (
          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-6 text-sm text-[#D2D2D2]">
            Search any i.Fest rulebook phrase to inspect matching passages and cosine similarity
            scores from Qdrant.
          </div>
        ) : results.length === 0 ? (
          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-6 text-sm text-[#D2D2D2]">
            No matching rulebook passages found for this query.
          </div>
        ) : (
          <div className="space-y-3">
            {results.map((item) => (
              <SourceCitation key={item.chunk_id} citation={item} />
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
