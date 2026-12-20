"use client";

import { useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { IconSpark } from "@/components/ui/Icons";
import { queryAssistant } from "@/services/assistant";
import type { ChatTurn, SourceType } from "@/types/rag";
import { ChatInput } from "./ChatInput";
import { ChatMessage } from "./ChatMessage";
import { LoadingIndicator } from "./LoadingIndicator";

const INTENT_TO_SOURCE: Record<string, SourceType> = {
  DATABASE_QUERY: "database",
  DOCUMENT_QUERY: "document",
  COMBINED_QUERY: "combined",
  ALERT_QUERY: "database",
  UNSUPPORTED_QUERY: "unsupported",
};

const SUGGESTED_QUESTIONS = [
  "What are the rules for Robo Soccer?",
  "How many people have registered for Treasure Hunt, and what are its rules?",
  "Compare registrations across all events.",
  "What is the schedule and venue for i.Quiz?",
] as const;

export function ChatContainer() {
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns, loading]);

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
      subtitle="Grounded in i.Fest rulebooks and live Neon metrics"
      actions={
        turns.length > 0 ? (
          <button
            type="button"
            onClick={() => setTurns([])}
            className="rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-[#1a1423] px-3 py-1.5 text-xs text-[#b8adc5] transition hover:bg-[#281f35] hover:text-[#f4eff8]"
          >
            New chat
          </button>
        ) : null
      }
    >
      <div className="mx-auto flex min-h-[calc(100vh-10.5rem)] max-w-3xl flex-col">
        {/* Scrollable Conversation Thread */}
        <div className="flex-1 space-y-7 pb-6 pt-2">
          {turns.length === 0 ? (
            <div className="flex min-h-[52vh] flex-col items-center justify-center space-y-8 text-center">
              <div className="space-y-3">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl border border-[#d48374]/35 bg-gradient-to-br from-[#d48374]/20 to-[#221a2d] shadow-[0_0_28px_rgba(212,131,116,0.2)]">
                  <IconSpark className="h-5 w-5 text-[#e09688]" />
                </div>
                <h2 className="font-display text-4xl tracking-tight text-[#f4eff8] sm:text-5xl">
                  What can I help you run <span className="italic text-[#d48374]">today?</span>
                </h2>
                <p className="mx-auto max-w-md text-sm text-[#827592]">
                  Ask about i.Fest rulebooks, live registrations, venues, or combined queries with
                  verified citations.
                </p>
              </div>

              <div className="grid w-full max-w-2xl gap-2.5 text-left sm:grid-cols-2">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => void handleSearch(q)}
                    disabled={loading}
                    className="rounded-xl border border-[var(--border-subtle)] bg-[#1a1423]/80 px-4 py-3 text-xs leading-relaxed text-[#d9d0e4] transition hover:border-[#d48374]/40 hover:bg-[#221a2d] hover:text-[#f4eff8] disabled:opacity-50"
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
          {loading ? (
            <div className="pl-10">
              <LoadingIndicator />
            </div>
          ) : null}
          <div ref={bottomRef} />
        </div>

        {/* Sticky Floating Composer (Claude / ChatGPT Style) */}
        <div className="sticky bottom-0 bg-gradient-to-t from-[#0f0b14] via-[#0f0b14]/95 to-transparent pb-2 pt-4">
          <ChatInput disabled={loading} onSubmit={handleSearch} />
          <p className="mt-2 text-center text-[10px] tracking-wide text-[#827592]">
            Live answers distinguish <span className="text-[#b8adc5]">Neon PostgreSQL</span>{" "}
            metrics from <span className="text-[#b8adc5]">Qdrant rulebook</span> citations.
          </p>
        </div>
      </div>
    </AppShell>
  );
}
