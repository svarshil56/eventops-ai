"use client";

import Link from "next/link";
import { useState } from "react";
import { queryAssistant } from "@/services/assistant";
import type { ChatTurn, SourceType } from "@/types/rag";
import { ChatInput } from "./ChatInput";
import { ChatMessage } from "./ChatMessage";
import { EventFilter } from "./EventFilter";
import { LoadingIndicator } from "./LoadingIndicator";

const INTENT_TO_SOURCE: Record<string, SourceType> = {
  DATABASE_QUERY: "database",
  DOCUMENT_QUERY: "document",
  COMBINED_QUERY: "combined",
  ALERT_QUERY: "database",
  UNSUPPORTED_QUERY: "unsupported",
};

export function ChatContainer() {
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [loading, setLoading] = useState(false);
  const [eventId, setEventId] = useState("");
  const [documentType, setDocumentType] = useState("");

  async function handleSearch(query: string) {
    const recentUserContext = turns
      .filter((t) => t.role === "user")
      .slice(-5)
      .map((t) => t.content);

    const userTurn: ChatTurn = {
      id: `u-${Date.now()}`,
      role: "user",
      content: query,
    };
    setTurns((prev) => [...prev, userTurn]);
    setLoading(true);

    try {
      const response = await queryAssistant({
        question: query,
        context_messages: recentUserContext,
        top_k: 5,
        document_type: documentType || undefined,
      });

      const docSource = response.sources.documents;
      const dbSource = response.sources.database;

      const assistantTurn: ChatTurn = {
        id: `a-${Date.now()}`,
        role: "assistant",
        content: response.answer,
        sourceType: INTENT_TO_SOURCE[response.intent] ?? "unsupported",
        dataRetrievedAt: dbSource?.retrieved_at ?? null,
        metrics: dbSource?.metrics,
        warnings: response.warnings,
        conflictDetected: docSource?.conflict_detected,
        answerCitations: docSource?.citations,
      };
      setTurns((prev) => [...prev, assistantTurn]);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unable to reach EventOps AI backend.";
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
              Unified assistant routing across live SQL metrics, document-grounded RAG, and
              capacity alerts.
            </p>
          </div>

          <EventFilter
            eventId={eventId}
            documentType={documentType}
            onEventIdChange={setEventId}
            onDocumentTypeChange={setDocumentType}
          />

          <div className="space-y-2 text-xs">
            <Link href="/alerts" className="block text-sky-400 hover:text-sky-300">
              View Alerts Dashboard →
            </Link>
          </div>
        </div>
      </aside>

      <main className="flex flex-1 flex-col">
        <div className="flex-1 space-y-4 overflow-y-auto p-6">
          {turns.length === 0 ? (
            <div className="mx-auto max-w-xl rounded-xl border border-slate-800 bg-slate-900/40 p-6 text-center">
              <h1 className="text-lg font-medium text-white">EventOps AI Assistant</h1>
              <p className="mt-2 text-sm text-slate-400">
                Ask about event rulebooks, live registration counts, or active capacity alerts via{" "}
                <code className="text-slate-200">POST /api/assistant/query</code>.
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
