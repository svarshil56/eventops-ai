"use client";

import { useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { SaarthiLogo } from "@/components/ui/SaarthiLogo";
import { SAARTHI_NAME, SAARTHI_TAGLINE, SAARTHI_WELCOME } from "@/lib/branding";
import { queryAssistant } from "@/services/assistant";
import type { ChatTurn, SourceType } from "@/types/rag";
import { ChatInput } from "./ChatInput";
import { ChatMessage } from "./ChatMessage";
import { LoadingIndicator } from "./LoadingIndicator";

const INTENT_TO_SOURCE: Record<string, SourceType> = {
  FESTIVAL_QUERY: "document",
  DATABASE_QUERY: "database",
  DOCUMENT_QUERY: "document",
  COMBINED_QUERY: "combined",
  ALERT_QUERY: "database",
  UNSUPPORTED_QUERY: "unsupported",
};

const SUGGESTED_QUESTIONS = [
  "What are the rules for Robo Soccer?",
  "What is the theme of i.FEST 2026?",
  "Which coding competitions are part of i.FEST?",
  "What is the schedule and venue for i.Quiz?",
] as const;

export function ChatContainer() {
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [loading, setLoading] = useState(false);
  const conversationRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (turns.length > 0) {
      const conversation = conversationRef.current;
      conversation?.scrollTo({ top: conversation.scrollHeight, behavior: "smooth" });
    }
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
        references: response.sources.festival?.references,
      };
      setTurns((prev) => [...prev, assistantTurn]);
    } catch {
      const message = "SAARTHI could not respond right now. Please try again.";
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
      viewport
      title={SAARTHI_NAME}
      subtitle="Your i.FEST Companion"
      actions={
        turns.length > 0 ? (
          <button
            type="button"
            onClick={() => setTurns([])}
            className="rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-[#1B1B1B] px-3 py-1.5 text-xs text-[#D2D2D2] transition hover:bg-[#292929] hover:text-[#E3DAC9]"
          >
            New chat
          </button>
        ) : null
      }
    >
      <div className="mx-auto flex h-full min-h-0 w-full max-w-3xl flex-col">
        {/* Scrollable Conversation Thread */}
        <div
          ref={conversationRef}
          className="chat-conversation min-h-0 flex-1 overflow-y-auto px-1 py-3 sm:px-3"
          role="region"
          aria-label="Conversation"
          tabIndex={0}
        >
          {turns.length === 0 ? (
            <div className="flex min-h-full flex-col items-center justify-center gap-4 py-2 text-center sm:gap-6">
              <div className="space-y-2">
                <SaarthiLogo size={64} className="mx-auto rounded-xl" priority />
                <h2 className="font-display text-3xl tracking-tight text-[#E3DAC9] sm:text-4xl">
                  {SAARTHI_NAME}
                </h2>
                <p className="text-sm italic text-[#D2D2D2]">{SAARTHI_TAGLINE}</p>
                <p className="mx-auto max-w-xl text-sm leading-6 text-[#D2D2D2]" lang="hi-Latn">
                  {SAARTHI_WELCOME}
                </p>
              </div>

              <div className="grid w-full max-w-2xl grid-cols-2 gap-2 text-left">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => void handleSearch(q)}
                    disabled={loading}
                    className="rounded-xl border border-[var(--border-subtle)] bg-[#1B1B1B]/80 px-2.5 py-2 text-xs leading-relaxed text-[#D2D2D2] transition-colors hover:border-[var(--border-strong)] hover:bg-[#252525] hover:text-[#E3DAC9] disabled:opacity-50 sm:px-4"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-6 pb-2">
              <div className="flex items-start gap-3.5">
                <SaarthiLogo size={32} className="mt-0.5 rounded-lg" />
                <div className="space-y-1.5">
                  <p className="text-xs font-semibold text-[#E3DAC9]">{SAARTHI_NAME}</p>
                  <p className="text-xs italic text-[#969696]">{SAARTHI_TAGLINE}</p>
                  <p className="text-sm leading-7 text-[#D2D2D2]" lang="hi-Latn">{SAARTHI_WELCOME}</p>
                </div>
              </div>
              {turns.map((turn, idx) => {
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
              })}
            </div>
          )}
          {loading ? (
            <div className="pl-10">
              <LoadingIndicator />
            </div>
          ) : null}
        </div>

        {/* Sticky Floating Composer (Claude / ChatGPT Style) */}
        <div className="shrink-0 border-t border-[var(--border-subtle)] bg-[#0A0A0A] pb-1 pt-2">
          <ChatInput disabled={loading} onSubmit={handleSearch} />
        </div>
      </div>
    </AppShell>
  );
}
