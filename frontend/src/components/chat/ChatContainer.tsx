"use client";

import Link from "next/link";
import { useState } from "react";
import { searchDocuments } from "@/services/rag";
import type { ChatTurn } from "@/types/rag";
import { ChatInput } from "./ChatInput";
import { ChatMessage } from "./ChatMessage";
import { EventFilter } from "./EventFilter";
import { LoadingIndicator } from "./LoadingIndicator";

export function ChatContainer() {
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [loading, setLoading] = useState(false);
  const [eventId, setEventId] = useState("");
  const [documentType, setDocumentType] = useState("");

  async function handleSearch(query: string) {
    const userTurn: ChatTurn = {
      id: `u-${Date.now()}`,
      role: "user",
      content: query,
    };
    setTurns((prev) => [...prev, userTurn]);
    setLoading(true);

    try {
      const response = await searchDocuments({
        query,
        top_k: 5,
        event_id: eventId.trim() || undefined,
        document_type: documentType || undefined,
      });

      const assistantTurn: ChatTurn = {
        id: `a-${Date.now()}`,
        role: "assistant",
        content:
          response.results.length > 0
            ? `Retrieved ${response.results.length} matching chunk(s) (dense retrieval baseline — no LLM synthesis yet).`
            : "No matching document chunks were found for this query and filter selection.",
        citations: response.results,
      };
      setTurns((prev) => [...prev, assistantTurn]);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unable to reach backend search API.";
      setTurns((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          role: "assistant",
          content: "",
          error: message,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <aside className="w-full border-b border-slate-800 bg-slate-950/70 p-6 md:w-72 md:border-b-0 md:border-r">
        <div className="space-y-6">
          <div>
            <Link href="/" className="text-lg font-semibold text-white hover:text-sky-300">
              EventOps AI
            </Link>
            <p className="mt-1 text-xs text-slate-400">
              Phase 2 dense retrieval explorer. Queries return ranked source chunks without LLM
              answer generation.
            </p>
          </div>

          <EventFilter
            eventId={eventId}
            documentType={documentType}
            onEventIdChange={setEventId}
            onDocumentTypeChange={setDocumentType}
          />

          <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-3 text-xs text-slate-400">
            Tip: Results require indexed documents in Pinecone and a reachable FastAPI backend on
            port 8000.
          </div>
        </div>
      </aside>

      <main className="flex flex-1 flex-col">
        <div className="flex-1 space-y-4 overflow-y-auto p-6">
          {turns.length === 0 ? (
            <div className="mx-auto max-w-xl rounded-xl border border-slate-800 bg-slate-900/40 p-6 text-center">
              <h1 className="text-lg font-medium text-white">Search Event Documents</h1>
              <p className="mt-2 text-sm text-slate-400">
                Enter an organiser question below to inspect the top-5 retrieved chunks and source
                metadata from <code className="text-slate-200">POST /api/rag/search</code>.
              </p>
            </div>
          ) : (
            turns.map((turn) => <ChatMessage key={turn.id} turn={turn} />)
          )}
          {loading ? <LoadingIndicator /> : null}
        </div>

        <div className="border-t border-slate-800 bg-slate-950/80 p-4">
          <div className="mx-auto max-w-3xl">
            <ChatInput disabled={loading} onSubmit={handleSearch} />
          </div>
        </div>
      </main>
    </div>
  );
}
