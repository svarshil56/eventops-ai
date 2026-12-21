"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { SaarthiLogo } from "@/components/ui/SaarthiLogo";
import type { ChatTurn } from "@/types/rag";
import { AnswerCitation } from "./AnswerCitation";
import { MarkdownMessage } from "./MarkdownMessage";
import { SourceCitation } from "./SourceCitation";

interface ChatMessageProps {
  turn: ChatTurn;
  onRetry?: () => void;
}

const SOURCE_LABELS: Record<string, { label: string; tone: "info" | "success" | "neutral" }> = {
  database: { label: "Festival information", tone: "success" },
  document: { label: "Festival sources", tone: "info" },
  combined: { label: "Festival sources", tone: "info" },
  unsupported: { label: "SAARTHI", tone: "neutral" },
};

export function ChatMessage({ turn, onRetry }: ChatMessageProps) {
  const [copied, setCopied] = useState(false);
  const isUser = turn.role === "user";
  const isConflict = turn.status === "CONFLICTING_EVIDENCE" || turn.conflictDetected;
  const isAbstained = turn.status === "INSUFFICIENT_EVIDENCE";

  const badgeMeta = turn.error
    ? { label: "Error", tone: "danger" as const }
    : isConflict
      ? { label: "Conflicting Sources", tone: "warning" as const }
      : isAbstained
        ? { label: "Insufficient Evidence", tone: "neutral" as const }
        : turn.sourceType
          ? (SOURCE_LABELS[turn.sourceType] ?? { label: "Assistant", tone: "neutral" as const })
          : { label: "Assistant", tone: "neutral" as const };

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(turn.error ?? turn.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard unavailable.
    }
  }

  if (isUser) {
    return (
      <div className="animate-fade-in-up flex justify-end">
        <div className="max-w-[82%] rounded-2xl rounded-br-md border border-[#303030] bg-[#1B1B1B] px-4 py-2.5 text-[14px] leading-relaxed text-[#E3DAC9] shadow-[0_2px_12px_rgba(0,0,0,0.2)]">
          <p className="whitespace-pre-wrap">{turn.content}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="animate-fade-in-up flex items-start gap-3.5">
      <SaarthiLogo size={32} className="mt-0.5 rounded-lg" />

      <div className="min-w-0 flex-1 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <Badge tone={badgeMeta.tone}>{badgeMeta.label}</Badge>
            {turn.dataRetrievedAt ? (
              <span className="tabular-nums font-mono text-[10px] text-[#A6A6A6]/90">
                {turn.dataRetrievedAt}
              </span>
            ) : null}
          </div>
          <div className="flex items-center gap-3">
            {turn.error && onRetry ? (
              <button
                type="button"
                onClick={onRetry}
                className="text-[11px] font-medium text-[#FB3640] hover:underline"
              >
                Retry
              </button>
            ) : null}
            <button
              type="button"
              onClick={() => void handleCopy()}
              className="text-[11px] text-[#969696] transition hover:text-[#E3DAC9]"
            >
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
        </div>

        {turn.error ? (
          <p className="whitespace-pre-wrap text-[14.5px] leading-[1.7] text-[#FB3640]">
            {turn.error}
          </p>
        ) : (
          <MarkdownMessage
            content={
              turn.sourceType === "document"
                ? turn.content.replace(/^Policy information:\s*/i, "")
                : turn.content
            }
          />
        )}

        {turn.warnings && turn.warnings.length > 0 ? (
          <p className="text-xs text-[#D2D2D2]">Some festival information may be incomplete.</p>
        ) : null}

        {turn.references?.length ? (
          <div className="flex flex-wrap gap-2 pt-1">
            {turn.references.map((reference) => reference.url.startsWith("https://") ? (
              <a key={reference.url} href={reference.url} target="_blank" rel="noopener noreferrer"
                className="rounded-lg border border-[var(--border-subtle)] px-3 py-1.5 text-xs text-[#D2D2D2] hover:text-[#E3DAC9]">
                {reference.title} ↗
              </a>
            ) : null)}
          </div>
        ) : null}

        {turn.answerCitations && turn.answerCitations.length > 0 ? (
          <div className="space-y-2 pt-1">
            {turn.answerCitations.map((citation) => (
              <AnswerCitation key={citation.chunk_id} citation={citation} />
            ))}
          </div>
        ) : null}

        {turn.citations && turn.citations.length > 0 ? (
          <div className="space-y-2 pt-1">
            {turn.citations.map((citation) => (
              <SourceCitation key={citation.chunk_id} citation={citation} />
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
}
