"use client";

import { useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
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

const SUGGESTED_QUESTIONS = [
  "What are the registration rules for SYNAPSE?",
  "Compare registrations across all events.",
  "How many people have registered for SYNAPSE, and what are its registration rules?",
  "Are any events approaching capacity?",
] as const;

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
    <AppShell
      title="AI Assistant"
      subtitle="Unified orchestration across documents, read-only SQL metrics, and capacity alerts"
      actions={
        turns.length > 0 ? (
          <button
            type="button"
            onClick={() => setTurns([])}
            className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
          >
            Clear Conversation
          </button>
        ) : null
      }
    >
      <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
        <aside className="space-y-5 rounded-xl border border-slate-800 bg-slate-900/40 p-4 lg:self-start">
          <EventFilter
            eventId={eventId}
            documentType={documentType}
            onEventIdChange={setEventId}
            onDocumentTypeChange={setDocumentType}
          />
          <div className="border-t border-slate-800 pt-4 text-[11px] leading-relaxed text-slate-400">
            Responses distinguish <strong className="text-slate-200">Live Database</strong>,{" "}
            <strong className="text-slate-200">Document Evidence</strong>, and{" "}
            <strong className="text-slate-200">Combined Sources</strong>.
          </div>
        </aside>

        <section className="flex min-h-[65vh] flex-col rounded-xl border border-slate-800 bg-slate-900/30">
          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {turns.length === 0 ? (
              <div className="mx-auto max-w-2xl space-y-5 py-8 text-center">
                <div>
                  <h2 className="text-lg font-medium text-white">Ask EventOps AI</h2>
                  <p className="mt-1 text-sm text-slate-400">
                    Queries route through <code className="text-slate-200">POST /api/assistant/query</code>.
                  </p>
                </div>
                <div className="grid gap-2 text-left sm:grid-cols-2">
                  {SUGGESTED_QUESTIONS.map((q) => (
                    <button
                      key={q}
                      type="button"
                      onClick={() => void handleSearch(q)}
                      disabled={loading}
                      className="rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-xs text-slate-300 transition hover:border-sky-700 hover:text-white disabled:opacity-50"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              turns.map((turn, idx) => {
                const prevUser = turns
                  .slice(0, idx)
                  .reverse()
                  .find((t) => t.role === "user");
                return (
                  <ChatMessage
                    key={turn.id}
                    turn={turn}
                    onRetry={
                      turn.error && prevUser ? () => void handleSearch(prevUser.content) : undefined
                    }
                  />
                );
              })
            )}
            {loading ? <LoadingIndicator /> : null}
          </div>

          <div className="border-t border-slate-800 bg-slate-950/60 p-4">
            <ChatInput disabled={loading} onSubmit={handleSearch} />
          </div>
        </section>
      </div>
    </AppShell>
  );
}
